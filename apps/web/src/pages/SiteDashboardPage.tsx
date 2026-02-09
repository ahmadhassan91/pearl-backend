import { useState } from 'react';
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
} from '@tabler/icons-react';
import { dashboardsApi } from '../services/api';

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

    const isLoading = retentionLoading || opsLoading;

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
                    <Title order={2}>Site Dashboard</Title>
                    <Text c="dimmed" size="sm">
                        {retention?.site_name || 'NCT05154747-Location-0'}
                    </Text>
                </div>
                <Group>
                    <Select
                        placeholder="Stratify by Country"
                        data={['Kenya', 'South Africa']}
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
                    label="Currently Active"
                    value={retention?.currently_active || 0}
                    icon={<IconTrendingUp size={24} />}
                    color="green"
                />
                <KPICard
                    label="High Risk"
                    value={retention?.high_risk_count || 0}
                    icon={<IconAlertTriangle size={24} />}
                    color="red"
                    trend="up"
                />
                <KPICard
                    label="Missed Visits (30d)"
                    value={retention?.missed_visits_30d || 0}
                    icon={<IconCalendarX size={24} />}
                    color="orange"
                />
            </SimpleGrid>

            {/* Charts Row */}
            <SimpleGrid cols={{ base: 1, lg: 2 }} spacing="md">
                {/* Retention Curve */}
                <Paper className="glass-card" p="lg">
                    <Text size="sm" fw={600} mb="lg">
                        Retention Curve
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
                        Forecast vs Actual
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
                    Barrier vs. Engagement Risk (Stratified)
                </Text>
                <Text size="xs" c="dimmed" mb="md">
                    Is risk driven by structural barriers (X-axis) or behavioral disengagement (Y-axis)?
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
                    Risk Distribution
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
