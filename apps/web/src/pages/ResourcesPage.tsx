import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
    Alert,
    Badge,
    Button,
    Divider,
    Drawer,
    Group,
    List,
    Loader,
    Paper,
    Select,
    SimpleGrid,
    Stack,
    Text,
    ThemeIcon,
    Title,
} from '@mantine/core';
import {
    IconAlertTriangle,
    IconArrowUpRight,
    IconBook2,
    IconChecklist,
    IconCopy,
    IconMapPin,
    IconPhoneCall,
    IconSparkles,
} from '@tabler/icons-react';
import { resourcesApi } from '../services/api';
import type { ResourceItem, ResourceLibraryResponse } from '../types/api';

function buildFallbackLibrary(): ResourceLibraryResponse {
    return {
        categories: [
            'Outreach Playbooks',
            'South Africa Context',
            'Biostatistics Briefing',
            'Escalation Workflow',
        ],
        total: 6,
        items: [
            {
                id: 'resource-001',
                title: 'Shared-Phone Outreach Script Pack',
                category: 'Outreach Playbooks',
                description: 'Call and SMS templates for participants who rely on a family member or community device.',
                tags: ['shared phone', 'participant contact', 'retention'],
                audience: ['study_ops', 'field_team'],
                format: 'Script pack',
                updated_at: '2026-04-16T10:00:00Z',
                province: 'South Africa',
                linked_alert_types: ['contactability', 'high_risk'],
            },
            {
                id: 'resource-002',
                title: 'No-Phone Escalation Decision Tree',
                category: 'Escalation Workflow',
                description: 'Field escalation checklist for participants who cannot be reached through direct mobile access.',
                tags: ['no phone', 'field workflow', 'escalation'],
                audience: ['study_ops', 'field_team'],
                format: 'Workflow',
                updated_at: '2026-04-15T08:30:00Z',
                province: 'South Africa',
                linked_alert_types: ['contactability'],
            },
            {
                id: 'resource-003',
                title: 'Province-Level Brief Template',
                category: 'Biostatistics Briefing',
                description: 'A reusable reporting structure for converting model outputs into province-specific weekly reviews.',
                tags: ['briefing', 'reporting', 'province'],
                audience: ['biostatistics', 'executive'],
                format: 'Template',
                updated_at: '2026-04-14T12:45:00Z',
                province: 'Gauteng',
                linked_alert_types: ['weekly_review'],
            },
            {
                id: 'resource-004',
                title: 'Language Match Review Checklist',
                category: 'South Africa Context',
                description: 'Checklist for validating whether outreach language and coordinator capacity match participant preference.',
                tags: ['language', 'cultural fit', 'engagement'],
                audience: ['study_ops', 'field_team'],
                format: 'Checklist',
                updated_at: '2026-04-13T09:20:00Z',
                province: 'KwaZulu-Natal',
                linked_alert_types: ['language_mismatch'],
            },
            {
                id: 'resource-005',
                title: 'Transport Barrier Triage Guide',
                category: 'Outreach Playbooks',
                description: 'Structured guide for separating transport friction from broader disengagement signals.',
                tags: ['transport', 'missed visits', 'mitigation'],
                audience: ['study_ops'],
                format: 'Guide',
                updated_at: '2026-04-12T14:10:00Z',
                province: 'Eastern Cape',
                linked_alert_types: ['late_visit'],
            },
            {
                id: 'resource-006',
                title: 'Friday Working Session Agenda',
                category: 'Biostatistics Briefing',
                description: 'Agenda outline for reviewing alerts, mitigations, and model insights with stakeholders.',
                tags: ['working session', 'stakeholder review', 'agenda'],
                audience: ['executive', 'study_ops', 'biostatistics'],
                format: 'Agenda',
                updated_at: '2026-04-11T11:00:00Z',
                province: 'South Africa',
                linked_alert_types: ['weekly_review', 'high_risk'],
            },
        ],
    };
}

function countByCategory(items: ResourceItem[]): Record<string, number> {
    return items.reduce<Record<string, number>>((accumulator, item) => {
        accumulator[item.category] = (accumulator[item.category] || 0) + 1;
        return accumulator;
    }, {});
}

function MetricCard({ label, value, helper }: { label: string; value: string; helper: string }) {
    return (
        <Paper className="glass-card" p="md" radius="lg">
            <Text size="xs" c="dimmed" tt="uppercase" fw={700}>
                {label}
            </Text>
            <Text size="xl" fw={700} mt={4}>
                {value}
            </Text>
            <Text size="sm" c="dimmed" mt="xs">
                {helper}
            </Text>
        </Paper>
    );
}

function buildResourcePreview(item: ResourceItem) {
    const linkedTypes = item.linked_alert_types?.length
        ? item.linked_alert_types.join(', ')
        : 'general retention workflow';

    return {
        overview: `${item.title} is positioned as a ${item.format?.toLowerCase() || 'resource'} for ${item.audience?.join(', ') || 'shared audiences'}. It is intended to help teams respond consistently when the current workspace shows ${linkedTypes}.`,
        sections: [
            {
                heading: 'How To Use It',
                bullets: [
                    `Use this during the ${item.category.toLowerCase()} review stage before next Friday's working session.`,
                    `Align the recommendations to the current province lens: ${item.province || 'South Africa-wide'}.`,
                    `Treat this as human-reviewed support material, not an automated outreach instruction.`,
                ],
            },
            {
                heading: 'What It Should Contain',
                bullets: [
                    'Clear owner and escalation path',
                    'Suggested outreach framing or review template',
                    'Notes tied to alert type and local operational constraints',
                ],
            },
            {
                heading: 'Best Fit Alerts',
                bullets: item.linked_alert_types?.length
                    ? item.linked_alert_types.map((entry) => `Use when ${entry.replace(/_/g, ' ')} is visible in the queue`)
                    : ['Use when a study team needs structured workflow guidance'],
            },
        ],
        workingSessionPrompt: `Use ${item.title} to prepare a short working-session brief focused on ${linkedTypes} in ${item.province || 'South Africa'}.`,
    };
}

export default function ResourcesPage() {
    const [category, setCategory] = useState('all');
    const [audience, setAudience] = useState('all');
    const [selectedResource, setSelectedResource] = useState<ResourceItem | null>(null);

    const resourcesQuery = useQuery({
        queryKey: ['resources', category, audience],
        queryFn: async () => {
            try {
                const response = await resourcesApi.list({
                    category: category === 'all' ? undefined : category,
                    audience: audience === 'all' ? undefined : audience,
                });
                return response.data;
            } catch {
                return buildFallbackLibrary();
            }
        },
    });

    const library = resourcesQuery.data ?? buildFallbackLibrary();
    const filteredItems = library.items.filter((item) => {
        const categoryMatch = category === 'all' || item.category === category;
        const audienceMatch = audience === 'all' || item.audience?.includes(audience) || false;
        return categoryMatch && audienceMatch;
    });
    const categoryCounts = countByCategory(filteredItems);
    const mostCommonCategory = Object.entries(categoryCounts).sort((left, right) => right[1] - left[1])[0];
    const selectedPreview = selectedResource ? buildResourcePreview(selectedResource) : null;

    async function copyPreviewPrompt() {
        if (!selectedPreview) return;
        await navigator.clipboard.writeText(selectedPreview.workingSessionPrompt);
    }

    return (
        <Stack gap="lg">
            <Group justify="space-between" align="flex-start">
                <div>
                    <Title order={2}>Resource Library</Title>
                    <Text c="dimmed" size="sm">
                        Curated playbooks, briefing templates, and South Africa-ready workflow assets for the next demo.
                    </Text>
                </div>
                <Group>
                    <Select
                        value={category}
                        onChange={(value) => value && setCategory(value)}
                        data={[
                            { value: 'all', label: 'All categories' },
                            ...library.categories.map((entry) => ({ value: entry, label: entry })),
                        ]}
                        w={220}
                    />
                    <Select
                        value={audience}
                        onChange={(value) => value && setAudience(value)}
                        data={[
                            { value: 'all', label: 'All audiences' },
                            { value: 'study_ops', label: 'Study Operations' },
                            { value: 'biostatistics', label: 'Biostatistics' },
                            { value: 'executive', label: 'Executive' },
                            { value: 'field_team', label: 'Field Team' },
                        ]}
                        w={220}
                    />
                </Group>
            </Group>

            <Alert icon={<IconAlertTriangle size={16} />} color="blue" variant="light">
                These resources are meant to support human-led workflow design, not replace site-level judgment.
            </Alert>

            <Drawer
                opened={!!selectedResource}
                onClose={() => setSelectedResource(null)}
                title={selectedResource ? `${selectedResource.title} Preview` : 'Resource Preview'}
                position="right"
                size="lg"
            >
                {selectedResource && selectedPreview ? (
                    <Stack gap="md">
                        <Group justify="space-between" align="flex-start">
                            <div>
                                <Badge color="indigo" variant="light" mb="xs">
                                    {selectedResource.category}
                                </Badge>
                                <Text fw={700} size="lg">
                                    {selectedResource.title}
                                </Text>
                            </div>
                            {selectedResource.format ? (
                                <Badge variant="outline">{selectedResource.format}</Badge>
                            ) : null}
                        </Group>

                        <Text size="sm" c="dimmed" lh={1.8}>
                            {selectedResource.description}
                        </Text>

                        <Paper withBorder p="md" radius="md">
                            <Text size="xs" c="dimmed" tt="uppercase" fw={700} mb="xs">
                                Overview
                            </Text>
                            <Text size="sm" lh={1.8}>
                                {selectedPreview.overview}
                            </Text>
                        </Paper>

                        {selectedPreview.sections.map((section) => (
                            <Paper key={section.heading} withBorder p="md" radius="md">
                                <Text fw={700} mb="xs">
                                    {section.heading}
                                </Text>
                                <List spacing="xs">
                                    {section.bullets.map((bullet) => (
                                        <List.Item key={bullet}>
                                            <Text size="sm">{bullet}</Text>
                                        </List.Item>
                                    ))}
                                </List>
                            </Paper>
                        ))}

                        <Paper withBorder p="md" radius="md">
                            <Text size="xs" c="dimmed" tt="uppercase" fw={700} mb="xs">
                                Working Session Prompt
                            </Text>
                            <Text size="sm" lh={1.8}>
                                {selectedPreview.workingSessionPrompt}
                            </Text>
                            <Group mt="md">
                                <Button
                                    variant="light"
                                    leftSection={<IconCopy size={14} />}
                                    onClick={() => { void copyPreviewPrompt(); }}
                                >
                                    Copy Prompt
                                </Button>
                                <Button
                                    component="a"
                                    href="/reporting-assistant"
                                    leftSection={<IconSparkles size={14} />}
                                >
                                    Open Assistant
                                </Button>
                            </Group>
                        </Paper>

                        <Divider />

                        <Group gap="xs">
                            {selectedResource.tags.map((tag) => (
                                <Badge key={tag} variant="dot">
                                    {tag}
                                </Badge>
                            ))}
                        </Group>
                    </Stack>
                ) : null}
            </Drawer>

            <SimpleGrid cols={{ base: 1, md: 3 }}>
                <MetricCard
                    label="Visible Assets"
                    value={`${filteredItems.length}`}
                    helper="Items available for the current audience and category filter"
                />
                <MetricCard
                    label="Top Category"
                    value={mostCommonCategory?.[0] ?? 'None'}
                    helper={mostCommonCategory ? `${mostCommonCategory[1]} assets in view` : 'No resources available'}
                />
                <MetricCard
                    label="South Africa Ready"
                    value={`${filteredItems.filter((item) => item.province).length}`}
                    helper="Assets already framed around province or local operational context"
                />
            </SimpleGrid>

            {resourcesQuery.isLoading && !resourcesQuery.data ? (
                <Group justify="center" py="xl">
                    <Loader />
                </Group>
            ) : (
                <SimpleGrid cols={{ base: 1, md: 2, xl: 3 }}>
                    {filteredItems.map((item) => (
                        <Paper key={item.id} className="glass-card" p="lg" radius="lg">
                            <Stack gap="md" h="100%">
                                <Group justify="space-between" align="flex-start">
                                    <div>
                                        <Badge color="indigo" variant="light" mb="xs">
                                            {item.category}
                                        </Badge>
                                        <Text fw={700}>{item.title}</Text>
                                    </div>
                                    {item.format ? (
                                        <Badge variant="outline">
                                            {item.format}
                                        </Badge>
                                    ) : null}
                                </Group>

                                <Text size="sm" c="dimmed" lh={1.7}>
                                    {item.description}
                                </Text>

                                <Group gap="xs">
                                    <ThemeIcon color="orange" variant="light" radius="xl">
                                        <IconChecklist size={16} />
                                    </ThemeIcon>
                                    <Text size="sm">
                                        {item.linked_alert_types?.length
                                            ? `Supports: ${item.linked_alert_types.join(', ')}`
                                            : 'General workflow support'}
                                    </Text>
                                </Group>

                                {item.province ? (
                                    <Group gap="xs">
                                        <ThemeIcon color="blue" variant="light" radius="xl">
                                            <IconMapPin size={16} />
                                        </ThemeIcon>
                                        <Text size="sm">{item.province}</Text>
                                    </Group>
                                ) : null}

                                <Group gap="xs">
                                    <ThemeIcon color="green" variant="light" radius="xl">
                                        <IconPhoneCall size={16} />
                                    </ThemeIcon>
                                    <Text size="sm">
                                        {item.audience?.length ? `Audience: ${item.audience.join(', ')}` : 'Shared audience'}
                                    </Text>
                                </Group>

                                <Group gap="xs">
                                    {item.tags.map((tag) => (
                                        <Badge key={tag} variant="dot" size="sm">
                                            {tag}
                                        </Badge>
                                    ))}
                                </Group>

                                <Group justify="space-between" mt="auto">
                                    <Text size="xs" c="dimmed">
                                        Updated {item.updated_at ? new Date(item.updated_at).toLocaleDateString() : 'recently'}
                                    </Text>
                                    <Button
                                        variant="light"
                                        rightSection={<IconArrowUpRight size={14} />}
                                        onClick={() => setSelectedResource(item)}
                                    >
                                        Open
                                    </Button>
                                </Group>
                            </Stack>
                        </Paper>
                    ))}
                </SimpleGrid>
            )}

            {!filteredItems.length ? (
                <Paper className="glass-card" p="xl" radius="lg">
                    <Group gap="sm">
                        <ThemeIcon color="indigo" variant="light" radius="xl">
                            <IconBook2 size={18} />
                        </ThemeIcon>
                        <div>
                            <Text fw={600}>No resources match the current filter.</Text>
                            <Text size="sm" c="dimmed">
                                Try widening the audience or category filter to see the full working library.
                            </Text>
                        </div>
                    </Group>
                </Paper>
            ) : null}
        </Stack>
    );
}
