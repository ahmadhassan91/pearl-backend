import { useQuery } from '@tanstack/react-query';
import {
    Title,
    Text,
    Paper,
    Group,
    Table,
    Badge,
    Box,
    Loader,
    Alert,
    SimpleGrid,
    useMantineColorScheme,
} from '@mantine/core';
import {
    BarChart,
    Bar,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    ResponsiveContainer,
    Cell,
} from 'recharts';
import { IconAlertTriangle, IconCheck } from '@tabler/icons-react';
import { dashboardsApi } from '../services/api';

interface GroupMetric {
    group_name: string;
    group_value: string;
    count: number;
    auc: number | null;
    precision_at_k: number | null;
    fpr: number | null;
    fnr: number | null;
    disparity_flag: boolean;
}

function MetricsTable({ title, data }: { title: string; data: GroupMetric[] }) {
    if (!data || data.length === 0) return null;

    return (
        <Paper className="glass-card" p="lg" mb="md">
            <Text size="sm" fw={600} mb="md">
                {title}
            </Text>
            <Table>
                <Table.Thead>
                    <Table.Tr>
                        <Table.Th>Group</Table.Th>
                        <Table.Th>Count</Table.Th>
                        <Table.Th>AUC</Table.Th>
                        <Table.Th>Precision@K</Table.Th>
                        <Table.Th>FPR</Table.Th>
                        <Table.Th>FNR</Table.Th>
                        <Table.Th>Status</Table.Th>
                    </Table.Tr>
                </Table.Thead>
                <Table.Tbody>
                    {data.map((row) => (
                        <Table.Tr key={row.group_value}>
                            <Table.Td>
                                <Text fw={500}>{row.group_value}</Text>
                            </Table.Td>
                            <Table.Td>{row.count.toLocaleString()}</Table.Td>
                            <Table.Td>{row.auc?.toFixed(3) ?? 'N/A'}</Table.Td>
                            <Table.Td>{row.precision_at_k?.toFixed(3) ?? 'N/A'}</Table.Td>
                            <Table.Td>{row.fpr?.toFixed(3) ?? 'N/A'}</Table.Td>
                            <Table.Td>{row.fnr?.toFixed(3) ?? 'N/A'}</Table.Td>
                            <Table.Td>
                                {row.disparity_flag ? (
                                    <Badge color="red" variant="light" leftSection={<IconAlertTriangle size={12} />}>
                                        Disparity
                                    </Badge>
                                ) : (
                                    <Badge color="green" variant="light" leftSection={<IconCheck size={12} />}>
                                        OK
                                    </Badge>
                                )}
                            </Table.Td>
                        </Table.Tr>
                    ))}
                </Table.Tbody>
            </Table>
        </Paper>
    );
}

function AUCChart({ data, title }: { data: GroupMetric[]; title: string }) {
    const { colorScheme } = useMantineColorScheme();
    const isDark = colorScheme === 'dark';

    const chartColors = {
        grid: isDark ? '#2a2a30' : '#e5e7eb',
        axis: isDark ? '#71717a' : '#6b7280',
        tooltipBg: isDark ? '#1a1a1e' : '#ffffff',
        tooltipBorder: isDark ? '#2a2a30' : '#e5e7eb',
    };

    const chartData = data
        .filter((d) => d.auc !== null)
        .map((d) => ({
            name: d.group_value,
            auc: d.auc,
            disparity: d.disparity_flag,
        }));

    if (chartData.length === 0) return null;

    return (
        <Paper className="glass-card" p="lg">
            <Text size="sm" fw={600} mb="md">
                {title} AUC by Group
            </Text>
            <Box h={200}>
                <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData} layout="vertical">
                        <CartesianGrid strokeDasharray="3 3" stroke={chartColors.grid} />
                        <XAxis type="number" domain={[0.5, 1]} stroke={chartColors.axis} tick={{ fontSize: 12 }} />
                        <YAxis type="category" dataKey="name" stroke={chartColors.axis} width={60} tick={{ fontSize: 12 }} />
                        <Tooltip
                            contentStyle={{
                                background: chartColors.tooltipBg,
                                border: `1px solid ${chartColors.tooltipBorder}`,
                                borderRadius: 8,
                                color: isDark ? '#fff' : '#000',
                            }}
                            formatter={(value: number) => value.toFixed(3)}
                        />
                        <Bar dataKey="auc" radius={[0, 4, 4, 0]}>
                            {chartData.map((entry, index) => (
                                <Cell
                                    key={`cell-${index}`}
                                    fill={entry.disparity ? '#ef4444' : '#6366f1'}
                                />
                            ))}
                        </Bar>
                    </BarChart>
                </ResponsiveContainer>
            </Box>
        </Paper>
    );
}

import { HeatmapPoint, DistanceRiskPoint, LanguageRiskPoint } from '../types/api';
import { IconLanguage, IconMapPin } from '@tabler/icons-react';

function RiskHeatmap({ data }: { data: HeatmapPoint[] }) {
    const { colorScheme } = useMantineColorScheme();
    const isDark = colorScheme === 'dark';

    if (!data || data.length === 0) return null;

    // Group by country
    const countries = Array.from(new Set(data.map(d => d.country)));
    const tiers = ['has_phone', 'shared_phone', 'no_phone'];

    // Helper to get color based on risk
    const getRiskColor = (risk: number) => {
        if (risk > 60) return isDark ? '#ef4444' : '#fee2e2'; // High - Red
        if (risk > 30) return isDark ? '#f59e0b' : '#fef3c7'; // Medium - Yellow
        return isDark ? '#10b981' : '#d1fae5'; // Low - Green
    };

    const getRiskTextColor = (risk: number) => {
        if (risk > 60) return isDark ? '#fee2e2' : '#991b1b';
        if (risk > 30) return isDark ? '#fef3c7' : '#92400e';
        return isDark ? '#d1fae5' : '#065f46';
    };

    return (
        <Paper className="glass-card" p="lg" mb="xl">
            <Text size="sm" fw={600} mb="md">
                Equity Heatmap: Disengagement Risk by Country & Connectivity
            </Text>
            <SimpleGrid cols={countries.length} spacing="xs">
                {countries.map(country => (
                    <Box key={country}>
                        <Text ta="center" fw={700} mb="sm">{country}</Text>
                        <SimpleGrid cols={1} spacing={2}>
                            {tiers.map(tier => {
                                const point = data.find(d => d.country === country && d.access_tier === tier);
                                const risk = point?.average_risk || 0;
                                return (
                                    <Box
                                        key={tier}
                                        p="xs"
                                        bg={getRiskColor(risk)}
                                        style={{ borderRadius: 4, minHeight: 80 }}
                                    >
                                        <Text size="xs" c={getRiskTextColor(risk)} fw={600} tt="uppercase">
                                            {tier.replace('_', ' ')}
                                        </Text>
                                        <Group justify="space-between" mt={4}>
                                            <Text size="lg" fw={700} c={getRiskTextColor(risk)}>
                                                {risk.toFixed(1)}%
                                            </Text>
                                            <Text size="xs" c={getRiskTextColor(risk)}>
                                                n={point?.participant_count || 0}
                                            </Text>
                                        </Group>
                                    </Box>
                                );
                            })}
                        </SimpleGrid>
                    </Box>
                ))}
            </SimpleGrid>
        </Paper>
    );
}

function DistanceDecayChart({ data }: { data: DistanceRiskPoint[] }) {
    const { colorScheme } = useMantineColorScheme();
    const isDark = colorScheme === 'dark';

    if (!data || data.length === 0) return null;

    return (
        <Paper className="glass-card" p="lg" h="100%">
            <Group justify="space-between" mb="xs">
                <Text size="sm" fw={600}>Structural Barrier: Distance Decay</Text>
                <IconMapPin size={16} style={{ opacity: 0.5 }} />
            </Group>
            <Text size="xs" c="dimmed" mb="md">Average Disengagement Risk by Distance from Clinic</Text>
            <Box h={200}>
                <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                        <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={isDark ? '#373A40' : '#E9ECEF'} />
                        <XAxis dataKey="distance_range" stroke={isDark ? '#909296' : '#5C5F66'} fontSize={10} tickLine={false} axisLine={false} />
                        <YAxis stroke={isDark ? '#909296' : '#5C5F66'} fontSize={10} tickLine={false} axisLine={false} />
                        <Tooltip
                            cursor={{ fill: isDark ? '#FFFFFF10' : '#00000005' }}
                            contentStyle={{ backgroundColor: isDark ? '#25262B' : '#fff', borderColor: isDark ? '#373A40' : '#dee2e6', borderRadius: 8 }}
                            formatter={(val: number) => [`${val}%`, 'Avg Risk']}
                        />
                        <Bar dataKey="average_risk" radius={[4, 4, 0, 0]} barSize={40}>
                            {data.map((entry, index) => (
                                <Cell key={`cell-${index}`} fill={entry.average_risk > 45 ? '#FA5252' : '#4C6EF5'} />
                            ))}
                        </Bar>
                    </BarChart>
                </ResponsiveContainer>
            </Box>
        </Paper>
    );
}

function LanguageImpactCard({ data }: { data: LanguageRiskPoint[] }) {
    if (!data || data.length === 0) return null;

    const matched = data.find(d => d.status.includes('Matched'))?.average_risk || 0;
    const mismatched = data.find(d => !d.status.includes('Matched'))?.average_risk || 0;
    const diff = mismatched - matched;

    return (
        <Paper className="glass-card" p="lg" h="100%">
            <Group justify="space-between" mb="xs">
                <Text size="sm" fw={600}>Cultural Barrier: Language</Text>
                <IconLanguage size={16} style={{ opacity: 0.5 }} />
            </Group>
            <Text size="xs" c="dimmed" mb="lg">Risk impact of language mismatch</Text>

            <SimpleGrid cols={2}>
                <Box p="xs" bg="rgba(76, 110, 245, 0.1)" style={{ borderRadius: 8 }}>
                    <Text size="xs" c="dimmed" tt="uppercase" fw={700}>Native Speaker</Text>
                    <Text size="xl" fw={700} c="blue">{matched.toFixed(1)}%</Text>
                    <Text size="xs" c="dimmed">Avg Risk</Text>
                </Box>
                <Box p="xs" bg="rgba(250, 82, 82, 0.1)" style={{ borderRadius: 8 }}>
                    <Text size="xs" c="dimmed" tt="uppercase" fw={700}>Mismatch</Text>
                    <Text size="xl" fw={700} c="red">{mismatched.toFixed(1)}%</Text>
                    <Text size="xs" c="dimmed">Avg Risk</Text>
                </Box>
            </SimpleGrid>

            {diff > 0 && (
                <Alert color="orange" variant="light" mt="md" p="xs" title="Insight">
                    <Text size="xs">
                        Participants with language mismatch have <b>{diff.toFixed(1)}% higher risk</b> of disengagement.
                    </Text>
                </Alert>
            )}
        </Paper>
    );
}

export default function EquityPage() {
    const { data, isLoading } = useQuery({
        queryKey: ['dashboard', 'equity'],
        queryFn: async () => {
            const response = await dashboardsApi.equity();
            return response.data;
        },
    });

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
                    <Title order={2}>Equity & Fairness</Title>
                    <Text c="dimmed" size="sm">
                        Model performance metrics by demographic group
                    </Text>
                </div>
                <Badge color={data?.overall_disparity_flag ? 'red' : 'green'} size="lg" variant="filled">
                    {data?.overall_disparity_flag ? '⚠️ Disparity Detected' : '✓ Within Threshold'}
                </Badge>
            </Group>

            {data?.overall_disparity_flag && (
                <Alert
                    icon={<IconAlertTriangle size={20} />}
                    title="Disparity Alert"
                    color="red"
                    mb="lg"
                >
                    One or more demographic groups show performance differences exceeding the{' '}
                    {((data.disparity_threshold || 0.1) * 100).toFixed(0)}% threshold.
                    Review model performance before taking action.
                </Alert>
            )}

            {/* Risk Heatmap */}
            <RiskHeatmap data={data?.risk_heatmap || []} />

            {/* Structural Barriers */}
            <Title order={3} size="h4" mb="md">Structural Barriers Analysis</Title>
            <SimpleGrid cols={{ base: 1, md: 2 }} spacing="md" mb="xl">
                <DistanceDecayChart data={data?.risk_by_distance || []} />
                <LanguageImpactCard data={data?.risk_by_language_match || []} />
            </SimpleGrid>

            {/* AUC Charts */}
            <SimpleGrid cols={{ base: 1, md: 2, lg: 4 }} spacing="md" mb="xl">
                <AUCChart data={data?.by_sex || []} title="Sex" />
                <AUCChart data={data?.by_age_band || []} title="Age Band" />
                <AUCChart data={data?.by_language || []} title="Language" />
                <AUCChart data={data?.by_access_tier || []} title="Connectivity (Access Tier)" />
            </SimpleGrid>

            {/* Detailed Tables */}
            <MetricsTable title="By Sex" data={data?.by_sex || []} />
            <MetricsTable title="By Age Band" data={data?.by_age_band || []} />
            <MetricsTable title="By Language" data={data?.by_language || []} />
            <MetricsTable title="By Connectivity (Access Tier)" data={data?.by_access_tier || []} />

            {/* Disclaimer */}
            <Paper className="glass-card" p="md" mt="xl">
                <Group gap="sm">
                    <IconAlertTriangle size={20} color="#f59e0b" />
                    <Text size="sm" c="dimmed">
                        Disparity threshold: {((data?.disparity_threshold || 0.1) * 100).toFixed(0)}% absolute difference from overall AUC.
                        This is a decision support tool only. Human review is required for all interventions.
                    </Text>
                </Group>
            </Paper>
        </Box>
    );
}
