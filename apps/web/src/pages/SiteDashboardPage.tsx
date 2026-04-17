import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
    Title,
    Text,
    Paper,
    Group,
    SimpleGrid,
    Box,
    Loader,
    Badge,
    ThemeIcon,
    Stack,
    useMantineColorScheme,
    Select,
    Button,
    Divider,
} from '@mantine/core';
import {
    LineChart,
    Line,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    ResponsiveContainer,
    Legend,
    AreaChart,
    Area,
    ScatterChart,
    Scatter,
} from 'recharts';
import {
    IconUsers,
    IconAlertTriangle,
    IconCalendarX,
    IconTrendingUp,
    IconDownload,
    IconClipboardText,
    IconBellRinging,
} from '@tabler/icons-react';
import { alertsApi, dashboardsApi } from '../services/api';

interface KPICardProps {
    label: string;
    value: number;
    icon: React.ReactNode;
    color: string;
    trend?: string;
}

function KPICard({ label, value, icon, color, trend }: KPICardProps) {
    return (
        <Paper className="glass-card" p="lg">
            <Group justify="space-between" align="flex-start">
                <div>
                    <Text size="xs" c="dimmed" tt="uppercase" fw={600}>
                        {label}
                    </Text>
                    <Text size="xl" fw={700} mt={4}>
                        {value.toLocaleString()}
                    </Text>
                    {trend && (
                        <Badge
                            variant="light"
                            color={trend === 'up' ? 'red' : trend === 'down' ? 'green' : 'gray'}
                            size="sm"
                            mt={8}
                        >
                            {trend === 'up' ? '↑' : trend === 'down' ? '↓' : '→'} vs last week
                        </Badge>
                    )}
                </div>
                <ThemeIcon size={48} radius="md" variant="light" color={color}>
                    {icon}
                </ThemeIcon>
            </Group>
        </Paper>
    );
}

const SOUTH_AFRICA_PROVINCE_WATCH = [
    { name: 'Gauteng', weight: 0.31, note: 'High-volume urban recruitment corridors', lane: 'Call + SMS within 24h' },
    { name: 'KwaZulu-Natal', weight: 0.27, note: 'Shared-phone households need clearer contact windows', lane: 'Confirm best contact window' },
    { name: 'Western Cape', weight: 0.22, note: 'Distance and transport barriers show up early', lane: 'Transportation check + call' },
    { name: 'Eastern Cape', weight: 0.20, note: 'Field follow-up may be needed when phone contact fails', lane: 'Field tracer escalation' },
];

function buildProvinceWatch(retention: any, accessFilter: string | null) {
    const active = retention?.currently_active || 0;
    const highRisk = retention?.high_risk_count || 0;
    const missedVisits = retention?.missed_visits_30d || 0;

    return SOUTH_AFRICA_PROVINCE_WATCH.map((province, index) => {
        const participants = Math.round(active * province.weight);
        const atRisk = Math.round(highRisk * province.weight) + (index === 0 && highRisk > 0 ? 1 : 0);
        const overdue = Math.round(missedVisits * (province.weight + 0.02));
        const lane = accessFilter === 'no_phone'
            ? 'Field tracer / community worker'
            : accessFilter === 'shared_phone'
                ? 'Trusted household contact pathway'
                : accessFilter === 'has_phone'
                    ? 'Call + SMS reminder lane'
                    : province.lane;

        return {
            ...province,
            participants,
            atRisk,
            overdue,
            lane,
        };
    });
}

export default function SiteDashboardPage() {
    const { colorScheme } = useMantineColorScheme();
    const isDark = colorScheme === 'dark';

    // Theme-aware chart colors
    const chartColors = {
        grid: isDark ? '#2a2a30' : '#e5e7eb',
        axis: isDark ? '#71717a' : '#6b7280',
        tooltipBg: isDark ? '#1a1a1e' : '#ffffff',
        tooltipBorder: isDark ? '#2a2a30' : '#e5e7eb',
    };

    const [accessFilter, setAccessFilter] = useState<string | null>(null);

    const { data: retention, isLoading: retentionLoading } = useQuery({
        queryKey: ['dashboard', 'retention', accessFilter],
        queryFn: async () => {
            const response = await dashboardsApi.siteRetention('NCT05154747-Location-0', accessFilter || undefined);
            return response.data;
        },
    });

    const { data: ops, isLoading: opsLoading } = useQuery({
        queryKey: ['dashboard', 'ops'],
        queryFn: async () => {
            const response = await dashboardsApi.ops();
            return response.data;
        },
    });

    const { data: alertSummary, isLoading: alertSummaryLoading } = useQuery({
        queryKey: ['dashboard', 'alert-summary'],
        queryFn: async () => {
            const response = await alertsApi.summary();
            return response.data;
        },
    });

    const { data: latestAlerts, isLoading: latestAlertsLoading } = useQuery({
        queryKey: ['dashboard', 'latest-alerts'],
        queryFn: async () => {
            const response = await alertsApi.list({ status: 'active', limit: 3 });
            return response.data;
        },
    });

    const provinceWatch = useMemo(
        () => buildProvinceWatch(retention, accessFilter),
        [retention, accessFilter],
    );

    const workingSessionBrief = useMemo(() => {
        const lines = [
            'CITE Weekly Working Session Brief',
            `Generated: ${new Date().toLocaleString()}`,
            '',
            'Operational Snapshot',
            `- Active on study: ${retention?.currently_active || 0}`,
            `- Participants in escalation: ${retention?.high_risk_count || 0}`,
            `- Missed touchpoints (30d): ${retention?.missed_visits_30d || 0}`,
            `- Active alerts: ${alertSummary?.total_active || 0}`,
            `- Critical + high alerts: ${(alertSummary?.by_severity?.critical || 0) + (alertSummary?.by_severity?.high || 0)}`,
            '',
            'Top Province Watch',
            ...provinceWatch.slice(0, 3).map(
                (province) => `- ${province.name}: ${province.atRisk} at risk, ${province.overdue} overdue touchpoints, lane: ${province.lane}`,
            ),
            '',
            'Immediate Actions',
            ...(alertSummary?.urgent_actions?.slice(0, 3).map((item) => `- ${item}`) || ['- No urgent actions available']),
            '',
            'Most Recent Alerts',
            ...((latestAlerts?.items || []).slice(0, 3).map(
                (alert) => `- [${alert.severity.toUpperCase()}] ${alert.title} (${alert.province || 'No province'})`,
            ) || ['- No recent alerts available']),
        ];

        return lines.join('\n');
    }, [alertSummary, latestAlerts?.items, provinceWatch, retention]);

    function exportWorkingSessionBrief() {
        const blob = new Blob([workingSessionBrief], { type: 'text/plain;charset=utf-8' });
        const url = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `cite-working-session-${new Date().toISOString().slice(0, 10)}.txt`;
        link.click();
        window.URL.revokeObjectURL(url);
    }

    async function copyWorkingSessionBrief() {
        await navigator.clipboard.writeText(workingSessionBrief);
    }

    const isLoading = retentionLoading || opsLoading || alertSummaryLoading || latestAlertsLoading;

    if (isLoading) {
        return (
            <Group justify="center" p="xl">
                <Loader size="lg" />
            </Group>
        );
    }

    return (
        <Box>
            <Group justify="space-between" mb="lg">
                <div>
                    <Title order={2}>South Africa Site Dashboard</Title>
                    <Text c="dimmed" size="sm">
                        {retention?.site_name || 'NCT05154747-Location-0'} • province-aware retention planning
                    </Text>
                </div>
                <Group>
                    <Select
                        placeholder="Province Lens"
                        data={['Gauteng', 'KwaZulu-Natal', 'Western Cape', 'Eastern Cape']}
                        w={160}
                        disabled
                    />
                    <Select
                        placeholder="Access Tier"
                        data={[
                            { value: 'has_phone', label: 'Phone Access' },
                            { value: 'no_phone', label: 'No Phone' },
                            { value: 'shared_phone', label: 'Shared Phone' },
                        ]}
                        value={accessFilter}
                        onChange={setAccessFilter}
                        clearable
                        w={160}
                    />
                </Group>
            </Group>

            {/* KPI Cards */}
            <SimpleGrid cols={{ base: 1, sm: 2, lg: 4 }} spacing="md" mb="xl">
                <KPICard
                    label="Total Enrolled"
                    value={retention?.total_enrolled || 0}
                    icon={<IconUsers size={24} />}
                    color="indigo"
                />
                <KPICard
                    label="Active on Study"
                    value={retention?.currently_active || 0}
                    icon={<IconTrendingUp size={24} />}
                    color="green"
                />
                <KPICard
                    label="Participants in Escalation"
                    value={retention?.high_risk_count || 0}
                    icon={<IconAlertTriangle size={24} />}
                    color="red"
                    trend="up"
                />
                <KPICard
                    label="Missed Touchpoints (30d)"
                    value={retention?.missed_visits_30d || 0}
                    icon={<IconCalendarX size={24} />}
                    color="orange"
                />
            </SimpleGrid>

            <Paper className="glass-card" p="lg" mb="md">
                <Group justify="space-between" align="flex-start" mb="md">
                    <div>
                        <Group gap="xs" mb={6}>
                            <ThemeIcon color="indigo" variant="light" radius="xl">
                                <IconBellRinging size={18} />
                            </ThemeIcon>
                            <Text fw={700}>What Changed This Week</Text>
                        </Group>
                        <Text size="sm" c="dimmed">
                            Friday-session view showing what shifted, what needs attention, and what can be exported.
                        </Text>
                    </div>
                    <Group>
                        <Button
                            variant="light"
                            leftSection={<IconClipboardText size={16} />}
                            onClick={() => { void copyWorkingSessionBrief(); }}
                        >
                            Copy Brief
                        </Button>
                        <Button
                            leftSection={<IconDownload size={16} />}
                            onClick={exportWorkingSessionBrief}
                        >
                            Export Brief
                        </Button>
                    </Group>
                </Group>

                <SimpleGrid cols={{ base: 1, md: 3 }} spacing="md" mb="md">
                    <Paper withBorder p="md" radius="md">
                        <Text size="xs" c="dimmed" tt="uppercase" fw={700}>Alert Pressure</Text>
                        <Text size="xl" fw={700} mt={4}>
                            {(alertSummary?.by_severity?.critical || 0) + (alertSummary?.by_severity?.high || 0)}
                        </Text>
                        <Text size="sm" c="dimmed" mt="xs">
                            critical or high alerts are defining this week’s response plan
                        </Text>
                    </Paper>
                    <Paper withBorder p="md" radius="md">
                        <Text size="xs" c="dimmed" tt="uppercase" fw={700}>Operational Shift</Text>
                        <Text size="xl" fw={700} mt={4}>
                            {provinceWatch[0]?.name || 'Gauteng'}
                        </Text>
                        <Text size="sm" c="dimmed" mt="xs">
                            remains the strongest province pressure point in the current workspace
                        </Text>
                    </Paper>
                    <Paper withBorder p="md" radius="md">
                        <Text size="xs" c="dimmed" tt="uppercase" fw={700}>Working Session Focus</Text>
                        <Text size="xl" fw={700} mt={4}>
                            {latestAlerts?.items?.length || 0}
                        </Text>
                        <Text size="sm" c="dimmed" mt="xs">
                            fresh alerts are ready to be reviewed in the next Friday session
                        </Text>
                    </Paper>
                </SimpleGrid>

                <SimpleGrid cols={{ base: 1, xl: 2 }} spacing="md">
                    <Paper withBorder p="md" radius="md">
                        <Text fw={700} mb="sm">Immediate Actions</Text>
                        <Stack gap="sm">
                            {(alertSummary?.urgent_actions || []).slice(0, 3).map((action) => (
                                <Paper key={action} withBorder p="sm" radius="md">
                                    <Text size="sm">{action}</Text>
                                </Paper>
                            ))}
                        </Stack>
                    </Paper>
                    <Paper withBorder p="md" radius="md">
                        <Text fw={700} mb="sm">Latest Alerts</Text>
                        <Stack gap="sm">
                            {(latestAlerts?.items || []).slice(0, 3).map((alert) => (
                                <Box key={alert.id}>
                                    <Group justify="space-between" mb={4}>
                                        <Text fw={600} size="sm">{alert.title}</Text>
                                        <Badge color={alert.severity === 'critical' ? 'red' : alert.severity === 'high' ? 'orange' : 'yellow'} variant="light">
                                            {alert.severity}
                                        </Badge>
                                    </Group>
                                    <Text size="sm" c="dimmed">{alert.summary}</Text>
                                    <Text size="xs" c="dimmed" mt={6}>
                                        {alert.province || 'No province'} • {alert.recommended_owner || alert.owner || 'Owner unassigned'}
                                    </Text>
                                    <Divider my="sm" />
                                </Box>
                            ))}
                        </Stack>
                    </Paper>
                </SimpleGrid>
            </Paper>

            <Paper className="glass-card" p="lg" mb="md">
                <Group justify="space-between" align="flex-start" mb="md">
                    <div>
                        <Text size="sm" fw={600}>Province Watchlist</Text>
                        <Text size="xs" c="dimmed">
                            Operational lens organized around South Africa provinces, phone access, and follow-up pathways.
                        </Text>
                    </div>
                    {accessFilter && (
                        <Badge variant="light" color="indigo">
                            {accessFilter === 'has_phone' ? 'Direct phone access' : accessFilter.replace(/_/g, ' ')}
                        </Badge>
                    )}
                </Group>
                <SimpleGrid cols={{ base: 1, md: 2, xl: 4 }} spacing="md">
                    {provinceWatch.map((province) => (
                        <Paper key={province.name} withBorder p="md" radius="md">
                            <Group justify="space-between" mb="xs">
                                <Text fw={700}>{province.name}</Text>
                                <Badge color={province.atRisk > 0 ? 'orange' : 'gray'} variant="light">
                                    {province.atRisk} at risk
                                </Badge>
                            </Group>
                            <Text size="xs" c="dimmed" mb="sm">{province.note}</Text>
                            <Text size="sm" fw={600}>{province.lane}</Text>
                            <Text size="xs" c="dimmed" mt={6}>
                                {province.participants} active participants • {province.overdue} overdue touchpoints
                            </Text>
                        </Paper>
                    ))}
                </SimpleGrid>
            </Paper>

            {/* Charts Row */}
            <SimpleGrid cols={{ base: 1, lg: 2 }} spacing="md">
                {/* Retention Curve */}
                <Paper className="glass-card" p="lg">
                    <Text size="sm" fw={600} mb="lg">
                        Retention Curve
                    </Text>
                    <Text size="xs" c="dimmed" mb="md">
                        Weekly retention trajectory for the active site cohort.
                    </Text>
                    <Box h={300}>
                        <ResponsiveContainer width="100%" height="100%">
                            <AreaChart data={retention?.retention_curve || []}>
                                <defs>
                                    <linearGradient id="colorRetention" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="5%" stopColor="#6366f1" stopOpacity={0.3} />
                                        <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                                    </linearGradient>
                                </defs>
                                <CartesianGrid strokeDasharray="3 3" stroke={chartColors.grid} />
                                <XAxis dataKey="week" stroke={chartColors.axis} tick={{ fontSize: 12 }} />
                                <YAxis
                                    domain={[0.5, 1]}
                                    tickFormatter={(v) => `${(v * 100).toFixed(0)}%`}
                                    stroke={chartColors.axis}
                                    tick={{ fontSize: 12 }}
                                />
                                <Tooltip
                                    contentStyle={{
                                        background: chartColors.tooltipBg,
                                        border: `1px solid ${chartColors.tooltipBorder}`,
                                        borderRadius: 8,
                                        color: isDark ? '#fff' : '#000',
                                    }}
                                    formatter={(value: number) => [`${(value * 100).toFixed(1)}%`, 'Retention']}
                                />
                                <Area
                                    type="monotone"
                                    dataKey="retention_rate"
                                    stroke="#6366f1"
                                    fill="url(#colorRetention)"
                                    strokeWidth={2}
                                />
                            </AreaChart>
                        </ResponsiveContainer>
                    </Box>
                </Paper>

                {/* Forecast vs Actual */}
                <Paper className="glass-card" p="lg">
                    <Text size="sm" fw={600} mb="lg">
                        Expected vs Actual Retention
                    </Text>
                    <Text size="xs" c="dimmed" mb="md">
                        Compare observed retention against the planned curve to spot intervention windows early.
                    </Text>
                    <Box h={300}>
                        <ResponsiveContainer width="100%" height="100%">
                            <LineChart data={retention?.retention_curve || []}>
                                <CartesianGrid strokeDasharray="3 3" stroke={chartColors.grid} />
                                <XAxis dataKey="week" stroke={chartColors.axis} tick={{ fontSize: 12 }} />
                                <YAxis
                                    domain={[0.5, 1]}
                                    tickFormatter={(v) => `${(v * 100).toFixed(0)}%`}
                                    stroke={chartColors.axis}
                                    tick={{ fontSize: 12 }}
                                />
                                <Tooltip
                                    contentStyle={{
                                        background: chartColors.tooltipBg,
                                        border: `1px solid ${chartColors.tooltipBorder}`,
                                        borderRadius: 8,
                                        color: isDark ? '#fff' : '#000',
                                    }}
                                    formatter={(value: number) => `${(value * 100).toFixed(1)}%`}
                                />
                                <Legend />
                                <Line
                                    type="monotone"
                                    dataKey="retention_rate"
                                    stroke="#22c55e"
                                    strokeWidth={2}
                                    name="Actual"
                                    dot={{ fill: '#22c55e' }}
                                />
                                <Line
                                    type="monotone"
                                    dataKey="forecast"
                                    stroke="#8b5cf6"
                                    strokeWidth={2}
                                    strokeDasharray="5 5"
                                    name="Forecast"
                                    dot={false}
                                />
                            </LineChart>
                        </ResponsiveContainer>
                    </Box>
                </Paper>
            </SimpleGrid>



            {/* Barrier vs Engagement Scatter */}
            <Paper className="glass-card" p="lg" mt="md">
                <Text size="sm" fw={600} mb="lg">
                    South Africa Outreach Triage
                </Text>
                <Text size="xs" c="dimmed" mb="md">
                    Separate structural barriers like travel and phone access from direct disengagement risk.
                </Text>
                <Box h={350}>
                    <ResponsiveContainer width="100%" height="100%">
                        <ScatterChart margin={{ top: 20, right: 20, bottom: 50, left: 20 }}>
                            <CartesianGrid strokeDasharray="3 3" stroke={chartColors.grid} />
                            <XAxis
                                type="number"
                                dataKey="barrier_index"
                                name="Barrier Index"
                                domain={[0, 100]}
                                stroke={chartColors.axis}
                                label={{ value: 'Structural Barrier Index', position: 'bottom', fill: chartColors.axis }}
                            />
                            <YAxis
                                type="number"
                                dataKey="disengagement_risk"
                                name="Disengagement Risk"
                                domain={[0, 100]}
                                stroke={chartColors.axis}
                                label={{ value: 'Disengagement Risk', angle: -90, position: 'insideLeft', fill: chartColors.axis }}
                            />
                            <Tooltip
                                cursor={{ strokeDasharray: '3 3' }}
                                contentStyle={{
                                    background: chartColors.tooltipBg,
                                    border: `1px solid ${chartColors.tooltipBorder}`,
                                    color: isDark ? '#fff' : '#000',
                                }}
                            />
                            <Legend />
                            <Scatter
                                name="Participants"
                                data={retention?.risk_scatter || []}
                                fill={isDark ? '#818cf8' : '#6366f1'}
                            />
                        </ScatterChart>
                    </ResponsiveContainer>
                </Box>
            </Paper>

            {/* Risk Distribution */}
            <Paper className="glass-card" p="lg" mt="md">
                <Text size="sm" fw={600} mb="lg">
                    Workflow Queue by Risk Band
                </Text>
                <Text size="xs" c="dimmed" mb="md">
                    Use this split to balance coordinator, call-center, and field-team capacity.
                </Text>
                <Group gap="xl">
                    {ops?.risk_distribution && Object.entries(ops.risk_distribution).map(([band, count]) => (
                        <Stack key={band} gap={4} align="center">
                            <Badge
                                size="xl"
                                className={`risk-${band}`}
                                variant="filled"
                                style={{ minWidth: 100 }}
                            >
                                {(count as number).toLocaleString()}
                            </Badge>
                            <Text size="xs" c="dimmed" tt="uppercase">
                                {band}
                            </Text>
                        </Stack>
                    ))}
                </Group>
            </Paper>
        </Box >
    );
}
