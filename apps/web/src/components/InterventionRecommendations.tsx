import { Paper, Text, Group, Badge, Stack, ThemeIcon, useMantineColorScheme, Button } from '@mantine/core';
import { IconBulb, IconPhone, IconAmbulance, IconUserCheck, IconMessage } from '@tabler/icons-react';
import { InterventionRecommendation } from '../types/api';

interface InterventionRecommendationsProps {
    recommendations?: InterventionRecommendation[];
}

export function InterventionRecommendations({ recommendations }: InterventionRecommendationsProps) {
    const { colorScheme } = useMantineColorScheme();
    const isDark = colorScheme === 'dark';

    const colors = {
        cardBg: isDark ? 'dark.6' : 'gray.0',
        borderColor: isDark ? 'dark.4' : 'gray.3',
    };

    if (!recommendations || recommendations.length === 0) {
        return null;
    }

    const getIcon = (action: string) => {
        if (action.includes('Phone') || action.includes('Call')) return <IconPhone size={18} />;
        if (action.includes('Transport')) return <IconAmbulance size={18} />;
        if (action.includes('Visit') || action.includes('Worker')) return <IconUserCheck size={18} />;
        if (action.includes('SMS')) return <IconMessage size={18} />;
        return <IconBulb size={18} />;
    };

    return (
        <Paper p="md" bg={colors.cardBg} radius="md" style={{ border: `1px solid var(--mantine-color-${isDark ? 'dark-4' : 'gray-2'})` }}>
            <Group mb="sm">
                <IconBulb size={20} color={isDark ? '#fbbf24' : '#d97706'} />
                <Text fw={700}>Recommended Interventions</Text>
            </Group>

            <Stack gap="md">
                {recommendations.map((rec, index) => (
                    <Paper
                        key={index}
                        p="sm"
                        radius="md"
                        withBorder
                        style={{
                            backgroundColor: isDark ? 'rgba(79, 70, 229, 0.1)' : 'rgba(79, 70, 229, 0.05)',
                            borderColor: isDark ? 'rgba(79, 70, 229, 0.3)' : 'rgba(79, 70, 229, 0.2)'
                        }}
                    >
                        <Group justify="space-between" align="flex-start" mb="xs">
                            <Group gap="xs">
                                <ThemeIcon variant="light" color="indigo" size="md">
                                    {getIcon(rec.action)}
                                </ThemeIcon>
                                <Text fw={600} size="sm">{rec.action}</Text>
                            </Group>
                            <Badge
                                color={rec.priority === 'Critical' ? 'red' : rec.priority === 'High' ? 'orange' : 'blue'}
                                variant="filled"
                            >
                                {rec.priority}
                            </Badge>
                        </Group>

                        <Text size="xs" c="dimmed" mb="xs">
                            Reason: {rec.reason}
                        </Text>

                        <Group justify="space-between" align="center">
                            <Text size="xs" fw={500}>Owner: {rec.owner}</Text>
                            <Button size="xs" variant="light">
                                Assign
                            </Button>
                        </Group>
                    </Paper>
                ))}
            </Stack>
        </Paper>
    );
}
