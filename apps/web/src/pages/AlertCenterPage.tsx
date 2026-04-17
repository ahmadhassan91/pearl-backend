import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
    Badge,
    Box,
    Button,
    Divider,
    Grid,
    Group,
    Loader,
    Paper,
    Select,
    SimpleGrid,
    Stack,
    Table,
    Text,
    Textarea,
    ThemeIcon,
    Title,
} from '@mantine/core';
import {
    IconAlertTriangle,
    IconBellRinging,
    IconCircleCheck,
    IconClockHour4,
    IconMapPin,
    IconRefresh,
    IconUserCheck,
} from '@tabler/icons-react';
import { alertsApi } from '../services/api';
import type { AlertItem, AlertSeverity, AlertStatus } from '../types/api';

const OWNER_OPTIONS = [
    'Regional retention lead',
    'Site coordinator',
    'Participant engagement lead',
    'Community liaison',
    'Field operations',
];

function severityColor(severity: AlertItem['severity']) {
    if (severity === 'critical') return 'red';
    if (severity === 'high') return 'orange';
    if (severity === 'medium') return 'yellow';
    return 'blue';
}

function SummaryCard({
    label,
    value,
    helper,
    color,
    icon,
}: {
    label: string;
    value: string | number;
    helper: string;
    color: string;
    icon: React.ReactNode;
}) {
    return (
        <Paper className="glass-card" p="md" radius="lg">
            <Group justify="space-between" align="flex-start">
                <div>
                    <Text size="xs" c="dimmed" tt="uppercase" fw={700}>
                        {label}
                    </Text>
                    <Text size="xl" fw={700} mt={4}>
                        {value}
                    </Text>
                    <Text size="xs" c="dimmed" mt={6}>
                        {helper}
                    </Text>
                </div>
                <ThemeIcon size={42} radius="md" variant="light" color={color}>
                    {icon}
                </ThemeIcon>
            </Group>
        </Paper>
    );
}

export default function AlertCenterPage() {
    const queryClient = useQueryClient();
    const [statusFilter, setStatusFilter] = useState<AlertStatus>('active');
    const [severityFilter, setSeverityFilter] = useState<AlertSeverity | null>(null);
    const [provinceFilter, setProvinceFilter] = useState<string | null>(null);
    const [draftOwner, setDraftOwner] = useState<Record<string | number, string>>({});
    const [draftNextStep, setDraftNextStep] = useState<Record<string | number, string>>({});

    const alertsQuery = useQuery({
        queryKey: ['alert-center', statusFilter, severityFilter, provinceFilter],
        queryFn: async () => {
            const response = await alertsApi.list({
                status: statusFilter,
                severity: severityFilter || undefined,
                province: provinceFilter || undefined,
            });
            return response.data;
        },
    });

    const summaryQuery = useQuery({
        queryKey: ['alert-summary'],
        queryFn: async () => {
            const response = await alertsApi.summary();
            return response.data;
        },
    });

    const updateMutation = useMutation({
        mutationFn: async ({
            alertId,
            payload,
        }: {
            alertId: number | string;
            payload: {
                status?: AlertStatus;
                recommended_owner?: string;
                next_step?: string;
            };
        }) => alertsApi.update(alertId, payload),
        onSuccess: () => {
            void queryClient.invalidateQueries({ queryKey: ['alert-center'] });
            void queryClient.invalidateQueries({ queryKey: ['alert-summary'] });
            void queryClient.invalidateQueries({ queryKey: ['assistant-alerts'] });
            void queryClient.invalidateQueries({ queryKey: ['reporting-assistant'] });
        },
    });

    const alerts = alertsQuery.data?.items ?? [];
    const summary = summaryQuery.data;

    const provinceOptions = useMemo(() => {
        const provinces = new Set<string>();
        alerts.forEach((alert) => {
            if (alert.province) provinces.add(alert.province);
        });
        Object.keys(summary?.by_province ?? {}).forEach((province) => provinces.add(province));
        return Array.from(provinces).sort().map((province) => ({ value: province, label: province }));
    }, [alerts, summary?.by_province]);

    const criticalHigh = (summary?.by_severity?.critical ?? 0) + (summary?.by_severity?.high ?? 0);
    const assignedOwners = new Set(alerts.map((alert) => alert.recommended_owner || alert.owner).filter(Boolean)).size;
    const dueSoon = alerts.filter((alert) => {
        if (!alert.due_at) return false;
        const due = new Date(alert.due_at).getTime();
        return due - Date.now() <= 1000 * 60 * 60 * 48;
    }).length;

    async function applyWorkflow(
        alert: AlertItem,
        payload: {
            status?: AlertStatus;
            recommended_owner?: string;
            next_step?: string;
        }
    ) {
        await updateMutation.mutateAsync({ alertId: alert.id, payload });
    }

    if (alertsQuery.isLoading || summaryQuery.isLoading) {
        return (
            <Group justify="center" p="xl">
                <Loader size="lg" />
            </Group>
        );
    }

    return (
        <Stack gap="lg">
            <Group justify="space-between" align="flex-end">
                <div>
                    <Title order={2}>Alert Center</Title>
                    <Text c="dimmed" size="sm">
                        Workflow-driven review for critical cases, assignment, escalation, and resolution.
                    </Text>
                </div>
                <Group>
                    <Select
                        label="Status"
                        value={statusFilter}
                        onChange={(value) => value && setStatusFilter(value as AlertStatus)}
                        data={[
                            { value: 'active', label: 'Active' },
                            { value: 'acknowledged', label: 'Acknowledged' },
                            { value: 'resolved', label: 'Resolved' },
                        ]}
                        w={150}
                    />
                    <Select
                        label="Severity"
                        value={severityFilter}
                        onChange={(value) => setSeverityFilter((value as AlertSeverity | null) ?? null)}
                        data={[
                            { value: 'critical', label: 'Critical' },
                            { value: 'high', label: 'High' },
                            { value: 'medium', label: 'Medium' },
                            { value: 'low', label: 'Low' },
                        ]}
                        clearable
                        w={150}
                    />
                    <Select
                        label="Province"
                        value={provinceFilter}
                        onChange={setProvinceFilter}
                        data={provinceOptions}
                        clearable
                        w={170}
                    />
                    <Button
                        variant="light"
                        leftSection={<IconRefresh size={16} />}
                        onClick={() => {
                            void alertsQuery.refetch();
                            void summaryQuery.refetch();
                        }}
                    >
                        Refresh
                    </Button>
                </Group>
            </Group>

            <SimpleGrid cols={{ base: 1, sm: 2, xl: 4 }}>
                <SummaryCard
                    label="Active Alerts"
                    value={summary?.total_active ?? 0}
                    helper="Current workflow queue"
                    color="indigo"
                    icon={<IconBellRinging size={20} />}
                />
                <SummaryCard
                    label="Critical + High"
                    value={criticalHigh}
                    helper="Need fastest attention"
                    color="red"
                    icon={<IconAlertTriangle size={20} />}
                />
                <SummaryCard
                    label="Due in 48h"
                    value={dueSoon}
                    helper="Escalations closing soon"
                    color="orange"
                    icon={<IconClockHour4 size={20} />}
                />
                <SummaryCard
                    label="Assigned Owners"
                    value={assignedOwners}
                    helper="Visible workflow ownership"
                    color="green"
                    icon={<IconUserCheck size={20} />}
                />
            </SimpleGrid>

            <Grid>
                <Grid.Col span={{ base: 12, lg: 8 }}>
                    <Paper className="glass-card" p="lg" radius="lg">
                        <Group justify="space-between" mb="md">
                            <div>
                                <Text fw={700}>Alert Queue</Text>
                                <Text size="sm" c="dimmed">
                                    Acknowledge, assign, and resolve operational alerts directly from the queue.
                                </Text>
                            </div>
                            <Badge color="indigo" variant="light">
                                {alerts.length} in view
                            </Badge>
                        </Group>

                        <Table highlightOnHover verticalSpacing="md">
                            <Table.Thead>
                                <Table.Tr>
                                    <Table.Th>Alert</Table.Th>
                                    <Table.Th>Scope</Table.Th>
                                    <Table.Th>Owner</Table.Th>
                                    <Table.Th>Workflow</Table.Th>
                                </Table.Tr>
                            </Table.Thead>
                            <Table.Tbody>
                                {alerts.map((alert) => (
                                    <Table.Tr key={alert.id}>
                                        <Table.Td>
                                            <Group gap="xs" mb={6}>
                                                <Badge color={severityColor(alert.severity)} variant="light">
                                                    {alert.severity}
                                                </Badge>
                                                <Badge variant="outline">{alert.status}</Badge>
                                            </Group>
                                            <Text fw={600} size="sm">
                                                {alert.title}
                                            </Text>
                                            <Text size="sm" c="dimmed" mt={4}>
                                                {alert.summary}
                                            </Text>
                                            <Text size="xs" c="dimmed" mt={8}>
                                                {alert.signal_source || 'workflow_monitor'} • created {new Date(alert.created_at).toLocaleString()}
                                            </Text>
                                        </Table.Td>
                                        <Table.Td>
                                            <Group gap="xs" mb={8}>
                                                {alert.province ? (
                                                    <Badge leftSection={<IconMapPin size={12} />} variant="light" color="grape">
                                                        {alert.province}
                                                    </Badge>
                                                ) : null}
                                                {alert.site_name ? (
                                                    <Badge variant="outline">{alert.site_name}</Badge>
                                                ) : null}
                                            </Group>
                                            <Text size="sm">
                                                Participant: <Text span fw={600}>{alert.participant_id || 'Not scoped'}</Text>
                                            </Text>
                                            <Text size="sm" c="dimmed">
                                                Channel: {alert.recommended_channel || alert.channel || 'Not assigned'}
                                            </Text>
                                            {alert.due_at ? (
                                                <Text size="sm" c="dimmed">
                                                    Due: {new Date(alert.due_at).toLocaleString()}
                                                </Text>
                                            ) : null}
                                        </Table.Td>
                                        <Table.Td>
                                            <Select
                                                placeholder="Assign owner"
                                                data={OWNER_OPTIONS}
                                                value={draftOwner[alert.id] ?? alert.recommended_owner ?? alert.owner ?? null}
                                                onChange={(value) =>
                                                    setDraftOwner((current) => ({ ...current, [alert.id]: value || '' }))
                                                }
                                                mb="xs"
                                            />
                                            <Textarea
                                                autosize
                                                minRows={2}
                                                value={draftNextStep[alert.id] ?? alert.next_step ?? alert.recommended_action ?? ''}
                                                onChange={(event) =>
                                                    setDraftNextStep((current) => ({ ...current, [alert.id]: event.currentTarget.value }))
                                                }
                                                placeholder="Next step / workflow note"
                                            />
                                        </Table.Td>
                                        <Table.Td>
                                            <Stack gap="xs">
                                                <Button
                                                    size="xs"
                                                    variant="light"
                                                    onClick={() =>
                                                        void applyWorkflow(alert, {
                                                            status: 'acknowledged',
                                                            recommended_owner: draftOwner[alert.id] ?? alert.recommended_owner ?? alert.owner,
                                                            next_step: draftNextStep[alert.id] ?? alert.next_step ?? alert.recommended_action,
                                                        })
                                                    }
                                                    loading={updateMutation.isPending}
                                                    disabled={alert.status === 'acknowledged'}
                                                >
                                                    Acknowledge
                                                </Button>
                                                <Button
                                                    size="xs"
                                                    color="green"
                                                    variant="light"
                                                    leftSection={<IconCircleCheck size={14} />}
                                                    onClick={() =>
                                                        void applyWorkflow(alert, {
                                                            status: 'resolved',
                                                            recommended_owner: draftOwner[alert.id] ?? alert.recommended_owner ?? alert.owner,
                                                            next_step: draftNextStep[alert.id] ?? alert.next_step ?? alert.recommended_action,
                                                        })
                                                    }
                                                    loading={updateMutation.isPending}
                                                    disabled={alert.status === 'resolved'}
                                                >
                                                    Resolve
                                                </Button>
                                                <Button
                                                    size="xs"
                                                    variant="subtle"
                                                    onClick={() =>
                                                        void applyWorkflow(alert, {
                                                            status: 'active',
                                                            recommended_owner: draftOwner[alert.id] ?? alert.recommended_owner ?? alert.owner,
                                                            next_step: draftNextStep[alert.id] ?? alert.next_step ?? alert.recommended_action,
                                                        })
                                                    }
                                                    loading={updateMutation.isPending}
                                                >
                                                    Reopen
                                                </Button>
                                            </Stack>
                                        </Table.Td>
                                    </Table.Tr>
                                ))}
                            </Table.Tbody>
                        </Table>
                    </Paper>
                </Grid.Col>

                <Grid.Col span={{ base: 12, lg: 4 }}>
                    <Stack gap="md">
                        <Paper className="glass-card" p="lg" radius="lg">
                            <Text fw={700} mb="sm">
                                Urgent Actions
                            </Text>
                            <Stack gap="sm">
                                {(summary?.urgent_actions ?? []).map((action) => (
                                    <Paper key={action} withBorder p="sm" radius="md">
                                        <Text size="sm">{action}</Text>
                                    </Paper>
                                ))}
                            </Stack>
                        </Paper>

                        <Paper className="glass-card" p="lg" radius="lg">
                            <Text fw={700} mb="sm">
                                Province Load
                            </Text>
                            <Stack gap="sm">
                                {Object.entries(summary?.by_province ?? {}).map(([province, count]) => (
                                    <Box key={province}>
                                        <Group justify="space-between" mb={6}>
                                            <Text size="sm">{province}</Text>
                                            <Badge variant="light">{count}</Badge>
                                        </Group>
                                        <Divider />
                                    </Box>
                                ))}
                            </Stack>
                        </Paper>
                    </Stack>
                </Grid.Col>
            </Grid>
        </Stack>
    );
}
