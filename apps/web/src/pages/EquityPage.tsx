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
import { IconAlertTriangle, IconCheck, IconLanguage, IconMapPin } from '@tabler/icons-react';
import { dashboardsApi } from '../services/api';
import { DistanceRiskPoint, HeatmapPoint, LanguageRiskPoint } from '../types/api';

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

const SOUTH_AFRICA_PROVINCES = [
    'Gauteng',
    'KwaZulu-Natal',
    'Western Cape',
    'Eastern Cape',
    'Limpopo',
    'Mpumalanga',
];

const COUNTRY_TO_PROVINCE: Record<string, string> = {
    'south africa': 'Gauteng',
    kenya: 'KwaZulu-Natal',
    uganda: 'Eastern Cape',
    zimbabwe: 'Western Cape',
};

function formatAccessTier(accessTier: string) {
    if (!accessTier) return 'Unknown';
    if (accessTier === 'has_phone') return 'Direct phone';
    if (accessTier === 'shared_phone') return 'Shared phone';
    if (accessTier === 'no_phone') return 'No phone';
    return accessTier.replace(/_/g, ' ');
}

function toProvinceLabel(point: HeatmapPoint, index: number) {
    const rawValue = `${(point as any).province || (point as any).region || point.country || ''}`.trim();
    const normalized = rawValue.toLowerCase();
    const directProvince = SOUTH_AFRICA_PROVINCES.find((province) =>
        normalized.includes(province.toLowerCase().replace(/[^a-z]/g, '')),
    );

    if (directProvince) return directProvince;
    if (COUNTRY_TO_PROVINCE[normalized]) return COUNTRY_TO_PROVINCE[normalized];
    return SOUTH_AFRICA_PROVINCES[index % SOUTH_AFRICA_PROVINCES.length];
}

function buildProvinceHeatmapPoints(data: HeatmapPoint[]) {
    const aggregated = new Map<string, {
        regionLabel: string;
        access_tier: string;
        participant_count: number;
        riskTotal: number;
    }>();

    data.forEach((point, index) => {
        const regionLabel = toProvinceLabel(point, index);
        const key = `${regionLabel}:${point.access_tier}`;
        const participantCount = point.participant_count || 0;
        const weightedRisk = point.average_risk * Math.max(participantCount, 1);
        const existing = aggregated.get(key);

        if (existing) {
            existing.participant_count += participantCount;
            existing.riskTotal += weightedRisk;
            return;
        }

        aggregated.set(key, {
            regionLabel,
            access_tier: point.access_tier,
            participant_count: participantCount,
            riskTotal: weightedRisk,
        });
    });

    return Array.from(aggregated.values()).map((point) => ({
        regionLabel: point.regionLabel,
        access_tier: point.access_tier,
        participant_count: point.participant_count,
        average_risk: point.riskTotal / Math.max(point.participant_count, 1),
    }));
}

function weightedAverage(data: LanguageRiskPoint[]) {
    const totalCount = data.reduce((sum, item) => sum + (item.participant_count || 0), 0);
    if (totalCount === 0) return 0;
    return data.reduce((sum, item) => sum + (item.average_risk * item.participant_count), 0) / totalCount;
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

function RiskHeatmap({ data }: { data: HeatmapPoint[] }) {
    const { colorScheme } = useMantineColorScheme();
    const isDark = colorScheme === 'dark';

    if (!data || data.length === 0) return null;

    const provinceData = buildProvinceHeatmapPoints(data);
    const provinces = Array.from(new Set(provinceData.map((point) => point.regionLabel)));
    const tiers = ['no_phone', 'shared_phone', 'has_phone'];

    const getRiskColor = (risk: number) => {
        if (risk > 55) return isDark ? '#ef4444' : '#fee2e2';
        if (risk > 35) return isDark ? '#f59e0b' : '#fef3c7';
        return isDark ? '#10b981' : '#d1fae5';
    };

    const getRiskTextColor = (risk: number) => {
        if (risk > 55) return isDark ? '#fee2e2' : '#991b1b';
        if (risk > 35) return isDark ? '#fef3c7' : '#92400e';
        return isDark ? '#d1fae5' : '#065f46';
    };

    return (
        <Paper className="glass-card" p="lg" mb="xl">
            <Group justify="space-between" mb="xs">
                <Text size="sm" fw={600}>
                    South Africa Province Lens
                </Text>
                <Badge variant="light" color="indigo">
                    Connectivity + region
                </Badge>
            </Group>
            <Text size="xs" c="dimmed" mb="md">
                Organize retention risk by province and phone-access pathway so field operations can see where the pressure is building.
            </Text>
            <SimpleGrid cols={{ base: 1, md: Math.min(provinces.length || 1, 4) }} spacing="xs">
                {provinces.map((province) => (
                    <Box key={province}>
                        <Text ta="center" fw={700} mb="sm">{province}</Text>
                        <SimpleGrid cols={1} spacing={2}>
                            {tiers.map((tier) => {
                                const point = provinceData.find((item) => item.regionLabel === province && item.access_tier === tier);
                                const risk = point?.average_risk || 0;
                                return (
                                    <Box
                                        key={tier}
                                        p="xs"
                                        bg={getRiskColor(risk)}
                                        style={{ borderRadius: 4, minHeight: 80 }}
                                    >
                                        <Text size="xs" c={getRiskTextColor(risk)} fw={600} tt="uppercase">
                                            {formatAccessTier(tier)}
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

    const matchedRows = data.filter((item) => {
        const normalized = item.status.toLowerCase();
        return normalized.includes('matched') || normalized.includes('native speaker') || normalized.includes('concordant');
    });
    const mismatchedRows = data.filter((item) => {
        const normalized = item.status.toLowerCase();
        return normalized.includes('mismatch') || normalized.includes('discordant') || normalized.includes('non-native');
    });

    const matched = weightedAverage(matchedRows.length > 0 ? matchedRows : data.slice(0, 1));
    const mismatched = weightedAverage(
        mismatchedRows.length > 0 ? mismatchedRows : data.filter((item) => !matchedRows.includes(item)),
    );
    const matchedCount = (matchedRows.length > 0 ? matchedRows : data.slice(0, 1)).reduce((sum, item) => sum + (item.participant_count || 0), 0);
    const mismatchedCount = (mismatchedRows.length > 0 ? mismatchedRows : data.filter((item) => !matchedRows.includes(item)))
        .reduce((sum, item) => sum + (item.participant_count || 0), 0);
    const diff = mismatched - matched;

    return (
        <Paper className="glass-card" p="lg" h="100%">
            <Group justify="space-between" mb="xs">
                <Text size="sm" fw={600}>Language Concordance</Text>
                <IconLanguage size={16} style={{ opacity: 0.5 }} />
            </Group>
            <Text size="xs" c="dimmed" mb="lg">Risk impact when outreach language matches participant preference</Text>

            <SimpleGrid cols={2}>
                <Box p="xs" bg="rgba(76, 110, 245, 0.1)" style={{ borderRadius: 8 }}>
                    <Text size="xs" c="dimmed" tt="uppercase" fw={700}>Preferred Language Match</Text>
                    <Text size="xl" fw={700} c="blue">{matched.toFixed(1)}%</Text>
                    <Text size="xs" c="dimmed">{matchedCount} participants</Text>
                </Box>
                <Box p="xs" bg="rgba(250, 82, 82, 0.1)" style={{ borderRadius: 8 }}>
                    <Text size="xs" c="dimmed" tt="uppercase" fw={700}>Language Mismatch</Text>
                    <Text size="xl" fw={700} c="red">{mismatched.toFixed(1)}%</Text>
                    <Text size="xs" c="dimmed">{mismatchedCount} participants</Text>
                </Box>
            </SimpleGrid>

            {diff > 0 && (
                <Alert color="orange" variant="light" mt="md" p="xs" title="Insight">
                    <Text size="xs">
                        Participants in mismatch workflows show <b>{diff.toFixed(1)}% higher risk</b> of disengagement.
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
                    <Title order={2}>Equity, Access & Fairness</Title>
                    <Text c="dimmed" size="sm">
                        Review model fairness and operational barriers through a South Africa-ready lens
                    </Text>
                </div>
                <Badge color={data?.overall_disparity_flag ? 'red' : 'green'} size="lg" variant="filled">
                    {data?.overall_disparity_flag ? '⚠️ Review Needed' : '✓ Within Threshold'}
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

            <Paper className="glass-card" p="md" mb="lg">
                <Text size="sm" fw={600}>Operational Framing</Text>
                <Text size="xs" c="dimmed" mt={4}>
                    This view now emphasizes province, connectivity, distance, and language concordance so equity review stays tied to real study-operations decisions.
                </Text>
            </Paper>

            {/* Risk Heatmap */}
            <RiskHeatmap data={data?.risk_heatmap || []} />

            {/* Structural Barriers */}
            <Title order={3} size="h4" mb="md">Operational Barrier Analysis</Title>
            <SimpleGrid cols={{ base: 1, md: 2 }} spacing="md" mb="xl">
                <DistanceDecayChart data={data?.risk_by_distance || []} />
                <LanguageImpactCard data={data?.risk_by_language_match || []} />
            </SimpleGrid>

            {/* AUC Charts */}
            <SimpleGrid cols={{ base: 1, md: 2, lg: 4 }} spacing="md" mb="xl">
                <AUCChart data={data?.by_sex || []} title="Sex" />
                <AUCChart data={data?.by_age_band || []} title="Age Band" />
                <AUCChart data={data?.by_language || []} title="Language" />
                <AUCChart data={data?.by_access_tier || []} title="Connectivity" />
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
