import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
    Title,
    Table,
    Badge,
    Group,
    Select,
    Paper,
    Text,
    Loader,
    Drawer,
    Stack,
    Box,
    Progress,
    Divider,
    Timeline,
    ThemeIcon,
    useMantineColorScheme,
    SimpleGrid,
} from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import {
    IconAlertTriangle,
    IconCheck,
    IconMapPin,
    IconPhone,
    IconUserCheck,
    IconX,
} from '@tabler/icons-react';
import { participantsApi } from '../services/api';
import { InterventionRecommendations } from '../components/InterventionRecommendations';

interface Participant {
    id: string;
    site_id: string;
    enrollment_date: string;
    age_band: string;
    sex: string;
    language: string;
    risk_score: number | null;
    risk_band: string | null;
    last_completed_visit: string | null;
    missed_visits_30d: number | null;
    days_since_last_contact: number | null;
    access_tier?: string | null;
    barrier_index?: number | null;
    retention_status?: string | null;
}

interface AlertState {
    color: string;
    label: string;
    nextStep: string;
    workflow: string;
    owner: string;
}

const SOUTH_AFRICA_PROVINCES = [
    'Gauteng',
    'KwaZulu-Natal',
    'Western Cape',
    'Eastern Cape',
    'Limpopo',
    'Mpumalanga',
];

const ACCESS_TIER_LABELS: Record<string, string> = {
    has_phone: 'Direct phone access',
    shared_phone: 'Shared-phone pathway',
    no_phone: 'No phone on record',
};

function RiskBadge({ band, score }: { band: string | null; score: number | null }) {
    if (!band) return <Badge color="gray">No Score</Badge>;

    return (
        <Badge
            className={`risk-${band}`}
            size="lg"
            variant="filled"
            style={{ minWidth: 80 }}
        >
            {score ?? '?'}
        </Badge>
    );
}

function formatAccessTier(accessTier?: string | null) {
    if (!accessTier) return 'Phone pathway unconfirmed';
    return ACCESS_TIER_LABELS[accessTier] || accessTier.replace(/_/g, ' ');
}

function deriveProvince(siteId?: string | null, seed = '') {
    const source = `${siteId ?? ''}${seed}`.toLowerCase();
    const directMatch = SOUTH_AFRICA_PROVINCES.find((province) =>
        source.includes(province.toLowerCase().replace(/[^a-z]/g, '')),
    );
    if (directMatch) return directMatch;

    const hash = Array.from(source || 'southafrica').reduce((sum, char) => sum + char.charCodeAt(0), 0);
    return SOUTH_AFRICA_PROVINCES[hash % SOUTH_AFRICA_PROVINCES.length];
}

function getAlertState(data: Partial<Participant> & { latest_prediction?: any }): AlertState {
    const riskBand = data.latest_prediction?.risk_band ?? data.risk_band ?? 'low';
    const missedVisits = data.missed_visits_30d ?? 0;
    const daysSinceContact = data.days_since_last_contact ?? 0;
    const accessTier = `${data.access_tier ?? ''}`.toLowerCase();

    if (riskBand === 'high' && (missedVisits >= 2 || daysSinceContact >= 10 || accessTier === 'no_phone')) {
        return {
            color: 'red',
            label: 'Immediate review',
            nextStep: accessTier === 'no_phone'
                ? 'Dispatch field tracer within 24h'
                : 'Coordinator call and escalation within 24h',
            workflow: 'Open alert, assign owner, and confirm outreach outcome',
            owner: accessTier === 'no_phone' ? 'Field operations' : 'Study coordinator',
        };
    }

    if (riskBand === 'high' || missedVisits >= 1 || daysSinceContact >= 7) {
        return {
            color: 'orange',
            label: 'Action this week',
            nextStep: accessTier === 'shared_phone'
                ? 'Confirm best contact window and household contact'
                : 'Phone or SMS outreach within 48h',
            workflow: 'Queue outreach and review response at the next huddle',
            owner: 'Retention coordinator',
        };
    }

    return {
        color: 'blue',
        label: 'Monitor',
        nextStep: 'Keep on the standard reminder cadence',
        workflow: 'Monitor during the weekly retention review',
        owner: 'Site team',
    };
}

function buildReasonSummary(data: any) {
    const reasons: string[] = [];

    if ((data.missed_visits_30d ?? 0) > 0) {
        reasons.push(`${data.missed_visits_30d} missed visit${data.missed_visits_30d > 1 ? 's' : ''} in the last 30 days`);
    }

    if ((data.days_since_last_contact ?? 0) >= 7) {
        reasons.push(`${data.days_since_last_contact} days since last successful contact`);
    }

    if (data.access_tier === 'no_phone') {
        reasons.push('No reliable phone pathway is available');
    } else if (data.access_tier === 'shared_phone') {
        reasons.push('Shared-phone access may delay private outreach');
    }

    const topFeature = data.latest_prediction?.explanation?.top_features?.[0];
    if (topFeature?.feature) {
        reasons.push(`Model signal: ${topFeature.feature}`);
    }

    return reasons.slice(0, 4);
}

function formatContactOutcome(outcome?: string) {
    if (!outcome) return 'Pending';
    return outcome.replace(/_/g, ' ');
}

export default function RiskListPage() {
    const [riskFilter, setRiskFilter] = useState<string | null>(null);
    const [selectedId, setSelectedId] = useState<string | null>(null);
    const [drawerOpened, { open: openDrawer, close: closeDrawer }] = useDisclosure(false);

    const { data, isLoading } = useQuery({
        queryKey: ['participants', riskFilter],
        queryFn: async () => {
            const response = await participantsApi.list({
                risk_band: riskFilter || undefined,
                page_size: 50,
            });
            return response.data;
        },
    });

    const { data: participantDetail, isLoading: detailLoading } = useQuery({
        queryKey: ['participant', selectedId],
        queryFn: async () => {
            if (!selectedId) return null;
            const response = await participantsApi.get(selectedId);
            return response.data;
        },
        enabled: !!selectedId,
    });

    const queueSummary = useMemo(() => {
        const participants: Participant[] = data?.items || [];
        return participants.reduce((summary, participant) => {
            const alertState = getAlertState(participant);
            if (alertState.color === 'red') summary.urgent += 1;
            if ((participant.days_since_last_contact ?? 0) >= 7) summary.stale += 1;
            if ((participant.access_tier === 'shared_phone') || (participant.access_tier === 'no_phone')) summary.limitedAccess += 1;
            if (participant.risk_band === 'high') summary.highRisk += 1;
            return summary;
        }, {
            urgent: 0,
            stale: 0,
            limitedAccess: 0,
            highRisk: 0,
        });
    }, [data?.items]);

    const handleRowClick = (id: string) => {
        setSelectedId(id);
        openDrawer();
    };

    return (
        <Box>
            <Group justify="space-between" mb="lg" align="flex-end">
                <div>
                    <Title order={2}>Participant Risk Queue</Title>
                    <Text c="dimmed" size="sm">
                        South Africa-oriented review queue showing alert severity, contact pathway, and next action.
                    </Text>
                </div>
                <Select
                    placeholder="Filter by risk"
                    data={[
                        { value: '', label: 'All' },
                        { value: 'high', label: 'High Risk' },
                        { value: 'medium', label: 'Medium Risk' },
                        { value: 'low', label: 'Low Risk' },
                    ]}
                    value={riskFilter}
                    onChange={setRiskFilter}
                    clearable
                    w={180}
                />
            </Group>

            <SimpleGrid cols={{ base: 1, sm: 2, lg: 4 }} spacing="md" mb="md">
                <Paper className="glass-card" p="md">
                    <Text size="xs" c="dimmed" tt="uppercase" fw={700}>Immediate Alerts</Text>
                    <Text size="xl" fw={700} mt={4}>{queueSummary.urgent}</Text>
                    <Text size="xs" c="dimmed">Require same-day coordinator or field escalation</Text>
                </Paper>
                <Paper className="glass-card" p="md">
                    <Text size="xs" c="dimmed" tt="uppercase" fw={700}>High-Risk Participants</Text>
                    <Text size="xl" fw={700} mt={4}>{queueSummary.highRisk}</Text>
                    <Text size="xs" c="dimmed">Participants currently sitting in the red band</Text>
                </Paper>
                <Paper className="glass-card" p="md">
                    <Text size="xs" c="dimmed" tt="uppercase" fw={700}>Stale Contact Paths</Text>
                    <Text size="xl" fw={700} mt={4}>{queueSummary.stale}</Text>
                    <Text size="xs" c="dimmed">No successful contact recorded in 7+ days</Text>
                </Paper>
                <Paper className="glass-card" p="md">
                    <Text size="xs" c="dimmed" tt="uppercase" fw={700}>Shared / No Phone</Text>
                    <Text size="xl" fw={700} mt={4}>{queueSummary.limitedAccess}</Text>
                    <Text size="xs" c="dimmed">May need household, community, or field outreach</Text>
                </Paper>
            </SimpleGrid>

            <Paper className="glass-card" p="md">
                {isLoading ? (
                    <Group justify="center" p="xl">
                        <Loader />
                    </Group>
                ) : (
                    <Table highlightOnHover verticalSpacing="sm">
                        <Table.Thead>
                            <Table.Tr>
                                <Table.Th>Participant</Table.Th>
                                <Table.Th>Province Lens</Table.Th>
                                <Table.Th>Alert</Table.Th>
                                <Table.Th>Last Visit</Table.Th>
                                <Table.Th>Contact Pathway</Table.Th>
                                <Table.Th>Next Step</Table.Th>
                            </Table.Tr>
                        </Table.Thead>
                        <Table.Tbody>
                            {data?.items?.map((participant: Participant) => {
                                const alertState = getAlertState(participant);
                                const province = deriveProvince(participant.site_id, participant.id);

                                return (
                                    <Table.Tr
                                        key={participant.id}
                                        onClick={() => handleRowClick(participant.id)}
                                        style={{ cursor: 'pointer' }}
                                    >
                                        <Table.Td>
                                            <Text fw={600} size="sm" ff="monospace">
                                                {participant.id.slice(0, 8)}...
                                            </Text>
                                            <Group gap={6} mt={6}>
                                                <Badge variant="light" size="sm">{participant.sex}</Badge>
                                                <Badge variant="light" size="sm">{participant.age_band}</Badge>
                                                <Badge variant="light" size="sm">{participant.language}</Badge>
                                            </Group>
                                        </Table.Td>
                                        <Table.Td>
                                            <Group gap="xs" align="center">
                                                <IconMapPin size={15} style={{ opacity: 0.7 }} />
                                                <Text size="sm" fw={500}>{province}</Text>
                                            </Group>
                                            <Text size="xs" c="dimmed">{participant.site_id}</Text>
                                        </Table.Td>
                                        <Table.Td>
                                            <Group gap="xs" mb={6}>
                                                <RiskBadge band={participant.risk_band} score={participant.risk_score} />
                                                <Badge color={alertState.color} variant="light">
                                                    {alertState.label}
                                                </Badge>
                                            </Group>
                                            <Text size="xs" c="dimmed">{alertState.owner}</Text>
                                        </Table.Td>
                                        <Table.Td>
                                            <Text size="sm">
                                                {participant.last_completed_visit
                                                    ? new Date(participant.last_completed_visit).toLocaleDateString()
                                                    : 'No completed visit logged'}
                                            </Text>
                                            <Text size="xs" c="dimmed">
                                                Missed in 30d: {participant.missed_visits_30d ?? 0}
                                            </Text>
                                        </Table.Td>
                                        <Table.Td>
                                            <Text size="sm" fw={500}>{formatAccessTier(participant.access_tier)}</Text>
                                            <Text size="xs" c="dimmed">
                                                {participant.days_since_last_contact !== null
                                                    ? `${participant.days_since_last_contact} days since contact`
                                                    : 'Contact recency pending'}
                                            </Text>
                                        </Table.Td>
                                        <Table.Td>
                                            <Text size="sm" fw={500}>{alertState.nextStep}</Text>
                                            <Text size="xs" c="dimmed">{alertState.workflow}</Text>
                                        </Table.Td>
                                    </Table.Tr>
                                );
                            })}
                        </Table.Tbody>
                    </Table>
                )}
            </Paper>

            <Drawer
                opened={drawerOpened}
                onClose={closeDrawer}
                title={selectedId ? `Participant Workflow · ${selectedId.slice(0, 8)}` : 'Participant Workflow'}
                position="right"
                size="lg"
            >
                {detailLoading ? (
                    <Loader />
                ) : participantDetail ? (
                    <ParticipantDetail data={participantDetail} />
                ) : null}
            </Drawer>
        </Box>
    );
}

function ParticipantDetail({ data }: { data: any }) {
    const { colorScheme } = useMantineColorScheme();
    const isDark = colorScheme === 'dark';
    const alertState = getAlertState(data);
    const province = deriveProvince(data.site_id, data.id);
    const reasons = buildReasonSummary(data);
    const recentContacts = data.contact_events?.slice(0, 3) || [];
    const primaryRecommendation = data.recommendations?.[0]?.action || alertState.nextStep;

    const colors = {
        cardBg: isDark ? 'dark.6' : 'gray.0',
    };

    return (
        <Stack gap="md">
            <Paper
                p="md"
                bg={colors.cardBg}
                radius="md"
                style={{ border: `1px solid var(--mantine-color-${isDark ? 'dark-4' : 'gray-2'})` }}
            >
                <Group justify="space-between" mb="sm" align="flex-start">
                    <div>
                        <Text size="sm" c="dimmed">Alert & Next Step</Text>
                        <Text size="lg" fw={700}>{primaryRecommendation}</Text>
                    </div>
                    <Badge color={alertState.color} variant="filled" size="lg">
                        {alertState.label}
                    </Badge>
                </Group>
                <Text size="sm" c="dimmed" mb="md">{alertState.workflow}</Text>
                <SimpleGrid cols={{ base: 1, sm: 2 }} spacing="sm">
                    <Paper withBorder p="sm" radius="md" bg="transparent">
                        <Text size="xs" c="dimmed" tt="uppercase" fw={700}>Province Lens</Text>
                        <Text fw={600}>{province}</Text>
                    </Paper>
                    <Paper withBorder p="sm" radius="md" bg="transparent">
                        <Text size="xs" c="dimmed" tt="uppercase" fw={700}>Primary Owner</Text>
                        <Text fw={600}>{alertState.owner}</Text>
                    </Paper>
                    <Paper withBorder p="sm" radius="md" bg="transparent">
                        <Text size="xs" c="dimmed" tt="uppercase" fw={700}>Contact Pathway</Text>
                        <Text fw={600}>{formatAccessTier(data.access_tier)}</Text>
                    </Paper>
                    <Paper withBorder p="sm" radius="md" bg="transparent">
                        <Text size="xs" c="dimmed" tt="uppercase" fw={700}>Review Status</Text>
                        <Text fw={600}>{data.retention_status || 'Needs retention review'}</Text>
                    </Paper>
                </SimpleGrid>
            </Paper>

            <Paper
                p="md"
                bg={colors.cardBg}
                radius="md"
                style={{ border: `1px solid var(--mantine-color-${isDark ? 'dark-4' : 'gray-2'})` }}
            >
                <Group justify="space-between">
                    <div>
                        <Text size="sm" c="dimmed">Risk Signal</Text>
                        <Text size="xl" fw={700}>
                            {data.latest_prediction?.score_0_100 ?? 'N/A'}/100
                        </Text>
                    </div>
                    <RiskBadge
                        band={data.latest_prediction?.risk_band}
                        score={data.latest_prediction?.score_0_100}
                    />
                </Group>
                {data.latest_prediction && (
                    <Progress
                        value={data.latest_prediction.score_0_100}
                        color={
                            data.latest_prediction.risk_band === 'high' ? 'red' :
                                data.latest_prediction.risk_band === 'medium' ? 'orange' : 'green'
                        }
                        mt="md"
                        size="lg"
                        radius="md"
                    />
                )}
            </Paper>

            <InterventionRecommendations recommendations={data.recommendations} />

            <Paper
                p="md"
                bg={colors.cardBg}
                radius="md"
                style={{ border: `1px solid var(--mantine-color-${isDark ? 'dark-4' : 'gray-2'})` }}
            >
                <Text size="sm" fw={700} mb="sm">Why This Participant Is Flagged</Text>
                <Stack gap="xs">
                    {reasons.length > 0 ? reasons.map((reason) => (
                        <Group key={reason} gap="xs" align="flex-start" wrap="nowrap">
                            <ThemeIcon color="orange" variant="light" size="sm" mt={2}>
                                <IconAlertTriangle size={12} />
                            </ThemeIcon>
                            <Text size="sm">{reason}</Text>
                        </Group>
                    )) : (
                        <Text size="sm" c="dimmed">
                            Explanation signals will appear here as soon as the prediction service provides them.
                        </Text>
                    )}
                </Stack>
                {data.latest_prediction?.explanation?.narrative_text && (
                    <Box
                        className="disclaimer-banner"
                        mt="md"
                        style={{
                            background: isDark ? 'rgba(99, 102, 241, 0.1)' : 'rgba(99, 102, 241, 0.05)',
                            borderColor: '#6366f1',
                        }}
                    >
                        <IconAlertTriangle size={16} />
                        <Text size="xs">{data.latest_prediction.explanation.narrative_text}</Text>
                    </Box>
                )}
            </Paper>

            <Paper
                p="md"
                bg={colors.cardBg}
                radius="md"
                style={{ border: `1px solid var(--mantine-color-${isDark ? 'dark-4' : 'gray-2'})` }}
            >
                <Text size="sm" fw={700} mb="sm">Recent Outreach</Text>
                <Stack gap="sm">
                    {recentContacts.length > 0 ? recentContacts.map((event: any) => (
                        <Group key={event.id} justify="space-between" align="center">
                            <Group gap="xs">
                                <ThemeIcon
                                    size="md"
                                    variant="light"
                                    color={event.outcome === 'answered' ? 'green' : 'orange'}
                                >
                                    {event.outcome === 'answered' ? <IconPhone size={16} /> : <IconUserCheck size={16} />}
                                </ThemeIcon>
                                <div>
                                    <Text size="sm" fw={500}>{formatContactOutcome(event.outcome)}</Text>
                                    <Text size="xs" c="dimmed">{new Date(event.timestamp).toLocaleString()}</Text>
                                </div>
                            </Group>
                            <Badge variant="light">
                                {event.duration_seconds ? `${event.duration_seconds}s` : 'No duration'}
                            </Badge>
                        </Group>
                    )) : (
                        <Text size="sm" c="dimmed">
                            No outreach events are logged yet for this participant.
                        </Text>
                    )}
                </Stack>
            </Paper>

            <Divider label="Retention Timeline" />

            <Timeline bulletSize={24} lineWidth={2}>
                {data.visits?.slice(0, 10).map((visit: any) => (
                    <Timeline.Item
                        key={visit.id}
                        bullet={
                            <ThemeIcon
                                size={22}
                                radius="xl"
                                color={visit.completed ? 'green' : 'red'}
                            >
                                {visit.completed ? <IconCheck size={12} /> : <IconX size={12} />}
                            </ThemeIcon>
                        }
                        title={visit.visit_type}
                    >
                        <Text size="xs" c="dimmed">
                            {new Date(visit.scheduled_date).toLocaleDateString()}
                            {visit.completed && visit.completed_date && ` (completed ${new Date(visit.completed_date).toLocaleDateString()})`}
                        </Text>
                    </Timeline.Item>
                ))}
            </Timeline>
        </Stack>
    );
}
