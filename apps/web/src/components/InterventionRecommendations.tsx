import { Badge, Group, Paper, Stack, Text, ThemeIcon, useMantineColorScheme } from '@mantine/core';
import { IconAmbulance, IconBulb, IconMessage, IconPhone, IconUserCheck } from '@tabler/icons-react';
import { InterventionRecommendation } from '../types/api';

interface InterventionRecommendationsProps {
    recommendations?: InterventionRecommendation[];
}

const PRIORITY_RANK: Record<string, number> = {
    critical: 0,
    high: 1,
    medium: 2,
    low: 3,
};

function getPriorityMeta(priority?: string) {
    const normalized = `${priority || ''}`.toLowerCase();
    if (normalized === 'critical') return { color: 'red', label: 'Immediate' };
    if (normalized === 'high') return { color: 'orange', label: 'High Priority' };
    if (normalized === 'medium') return { color: 'yellow', label: 'Planned Follow-Up' };
    return { color: 'blue', label: priority || 'Routine' };
}

function getIcon(action: string) {
    if (action.includes('Phone') || action.includes('Call')) return <IconPhone size={18} />;
    if (action.includes('Transport')) return <IconAmbulance size={18} />;
    if (action.includes('Visit') || action.includes('Worker')) return <IconUserCheck size={18} />;
    if (action.includes('SMS') || action.includes('WhatsApp') || action.includes('Text')) return <IconMessage size={18} />;
    return <IconBulb size={18} />;
}

function getWorkflowLane(action: string) {
    if (action.includes('Visit') || action.includes('Worker')) return 'Field / community outreach';
    if (action.includes('SMS') || action.includes('WhatsApp') || action.includes('Text')) return 'Low-friction digital outreach';
    if (action.includes('Phone') || action.includes('Call')) return 'Direct coordinator follow-up';
    if (action.includes('Transport')) return 'Barrier removal / logistics';
    return 'Coordinator decision support';
}

function getCadence(priority?: string) {
    const normalized = `${priority || ''}`.toLowerCase();
    if (normalized === 'critical') return 'Same day';
    if (normalized === 'high') return 'Within 24-48h';
    if (normalized === 'medium') return 'This week';
    return 'Routine cadence';
}

export function InterventionRecommendations({ recommendations }: InterventionRecommendationsProps) {
    const { colorScheme } = useMantineColorScheme();
    const isDark = colorScheme === 'dark';

    if (!recommendations || recommendations.length === 0) {
        return null;
    }

    const sortedRecommendations = [...recommendations].sort((left, right) => {
        const leftRank = PRIORITY_RANK[`${left.priority}`.toLowerCase()] ?? 99;
        const rightRank = PRIORITY_RANK[`${right.priority}`.toLowerCase()] ?? 99;
        return leftRank - rightRank;
    });

    return (
        <Paper
            p="md"
            bg={isDark ? 'dark.6' : 'gray.0'}
            radius="md"
            style={{ border: `1px solid var(--mantine-color-${isDark ? 'dark-4' : 'gray-2'})` }}
        >
            <Group mb="sm">
                <IconBulb size={20} color={isDark ? '#fbbf24' : '#d97706'} />
                <div>
                    <Text fw={700}>Mitigation Workflow</Text>
                    <Text size="xs" c="dimmed">
                        Ordered next-best actions for the retention team.
                    </Text>
                </div>
            </Group>

            <Stack gap="md">
                {sortedRecommendations.map((recommendation, index) => {
                    const priorityMeta = getPriorityMeta(recommendation.priority);
                    const workflowLane = getWorkflowLane(recommendation.action);

                    return (
                        <Paper
                            key={`${recommendation.action}-${index}`}
                            p="sm"
                            radius="md"
                            withBorder
                            style={{
                                backgroundColor: isDark ? 'rgba(79, 70, 229, 0.1)' : 'rgba(79, 70, 229, 0.05)',
                                borderColor: isDark ? 'rgba(79, 70, 229, 0.3)' : 'rgba(79, 70, 229, 0.2)',
                            }}
                        >
                            <Group justify="space-between" align="flex-start" mb="xs">
                                <Group gap="sm" align="flex-start" wrap="nowrap">
                                    <ThemeIcon variant="light" color="indigo" size="lg">
                                        {getIcon(recommendation.action)}
                                    </ThemeIcon>
                                    <div>
                                        <Group gap="xs" mb={4}>
                                            {index === 0 && (
                                                <Badge color="indigo" variant="filled">Next Best Action</Badge>
                                            )}
                                            <Badge color={priorityMeta.color} variant="light">
                                                {priorityMeta.label}
                                            </Badge>
                                            <Badge color="gray" variant="light">
                                                {getCadence(recommendation.priority)}
                                            </Badge>
                                        </Group>
                                        <Text fw={600} size="sm">{recommendation.action}</Text>
                                        <Text size="xs" c="dimmed">{workflowLane}</Text>
                                    </div>
                                </Group>
                            </Group>

                            <Text size="xs" c="dimmed" mb="sm">
                                Why this is recommended: {recommendation.reason}
                            </Text>

                            <Group justify="space-between" align="center">
                                <Text size="xs" fw={600}>Owner: {recommendation.owner}</Text>
                                <Badge variant="outline" color="indigo">
                                    Queue for review
                                </Badge>
                            </Group>
                        </Paper>
                    );
                })}
            </Stack>
        </Paper>
    );
}
