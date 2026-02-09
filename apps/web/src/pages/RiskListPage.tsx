import { useState } from 'react';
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
} from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import {
    IconCheck,
    IconX,
    IconAlertTriangle,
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
}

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

    const handleRowClick = (id: string) => {
        setSelectedId(id);
        openDrawer();
    };

    return (
        <Box>
            <Group justify="space-between" mb="lg">
                <div>
                    <Title order={2}>Participant Risk List</Title>
                    <Text c="dimmed" size="sm">
                        Prioritized list for coordinator review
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
                    w={160}
                />
            </Group>

            <Paper className="glass-card" p="md">
                {isLoading ? (
                    <Group justify="center" p="xl">
                        <Loader />
                    </Group>
                ) : (
                    <Table highlightOnHover>
                        <Table.Thead>
                            <Table.Tr>
                                <Table.Th>ID</Table.Th>
                                <Table.Th>Risk Score</Table.Th>
                                <Table.Th>Last Visit</Table.Th>
                                <Table.Th>Missed (30d)</Table.Th>
                                <Table.Th>Days Since Contact</Table.Th>
                                <Table.Th>Demographics</Table.Th>
                            </Table.Tr>
                        </Table.Thead>
                        <Table.Tbody>
                            {data?.items?.map((p: Participant) => (
                                <Table.Tr
                                    key={p.id}
                                    onClick={() => handleRowClick(p.id)}
                                    style={{ cursor: 'pointer' }}
                                >
                                    <Table.Td>
                                        <Text fw={500} size="sm" ff="monospace">
                                            {p.id.slice(0, 8)}...
                                        </Text>
                                    </Table.Td>
                                    <Table.Td>
                                        <RiskBadge band={p.risk_band} score={p.risk_score} />
                                    </Table.Td>
                                    <Table.Td>
                                        {p.last_completed_visit
                                            ? new Date(p.last_completed_visit).toLocaleDateString()
                                            : 'Never'}
                                    </Table.Td>
                                    <Table.Td>
                                        <Badge color={p.missed_visits_30d && p.missed_visits_30d > 1 ? 'red' : 'gray'}>
                                            {p.missed_visits_30d ?? 0}
                                        </Badge>
                                    </Table.Td>
                                    <Table.Td>
                                        {p.days_since_last_contact !== null
                                            ? `${p.days_since_last_contact} days`
                                            : 'N/A'}
                                    </Table.Td>
                                    <Table.Td>
                                        <Group gap="xs">
                                            <Badge variant="light" size="sm">{p.sex}</Badge>
                                            <Badge variant="light" size="sm">{p.age_band}</Badge>
                                            <Badge variant="light" size="sm">{p.language}</Badge>
                                        </Group>
                                    </Table.Td>
                                </Table.Tr>
                            ))}
                        </Table.Tbody>
                    </Table>
                )}
            </Paper>

            {/* Participant Detail Drawer */}
            <Drawer
                opened={drawerOpened}
                onClose={closeDrawer}
                title="Participant Details"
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

    const colors = {
        cardBg: isDark ? 'dark.6' : 'gray.0',
        borderColor: isDark ? 'dark.4' : 'gray.3',
    };

    return (
        <Stack gap="md">
            {/* Risk Score */}
            <Paper p="md" bg={colors.cardBg} radius="md" style={{ border: `1px solid var(--mantine-color-${isDark ? 'dark-4' : 'gray-2'})` }}>
                <Group justify="space-between">
                    <div>
                        <Text size="sm" c="dimmed">Risk Score</Text>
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

            {/* Recommendations */}
            <InterventionRecommendations recommendations={data.recommendations} />

            {/* Explanation */}
            {data.latest_prediction?.explanation && (
                <Paper p="md" bg={colors.cardBg} radius="md" style={{ border: `1px solid var(--mantine-color-${isDark ? 'dark-4' : 'gray-2'})` }}>
                    <Text size="sm" fw={600} mb="sm">Explanation</Text>
                    <Box
                        className="disclaimer-banner"
                        mb="sm"
                        style={{
                            background: isDark ? 'rgba(99, 102, 241, 0.1)' : 'rgba(99, 102, 241, 0.05)',
                            borderColor: '#6366f1'
                        }}
                    >
                        <IconAlertTriangle size={16} />
                        <Text size="xs">{data.latest_prediction.explanation.narrative_text}</Text>
                    </Box>
                    <Stack gap="xs">
                        {data.latest_prediction.explanation.top_features?.map((f: any, i: number) => (
                            <Group key={i} justify="space-between">
                                <Text size="sm">{f.feature}</Text>
                                <Badge color={f.contribution > 0 ? 'red' : 'green'} variant="light">
                                    {f.direction === 'increases' ? '↑' : '↓'} {Math.abs(f.contribution).toFixed(2)}
                                </Badge>
                            </Group>
                        ))}
                    </Stack>
                </Paper>
            )}

            <Divider label="Timeline" />

            {/* Timeline */}
            <Timeline bulletSize={24} lineWidth={2}>
                {data.visits?.slice(0, 10).map((v: any) => (
                    <Timeline.Item
                        key={v.id}
                        bullet={
                            <ThemeIcon
                                size={22}
                                radius="xl"
                                color={v.completed ? 'green' : 'red'}
                            >
                                {v.completed ? <IconCheck size={12} /> : <IconX size={12} />}
                            </ThemeIcon>
                        }
                        title={v.visit_type}
                    >
                        <Text size="xs" c="dimmed">
                            {new Date(v.scheduled_date).toLocaleDateString()}
                            {v.completed && v.completed_date && ` (completed ${new Date(v.completed_date).toLocaleDateString()})`}
                        </Text>
                    </Timeline.Item>
                ))}
            </Timeline>
        </Stack>
    );
}
