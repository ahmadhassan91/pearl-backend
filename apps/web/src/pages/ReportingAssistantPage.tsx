import { useEffect, useRef, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
    Alert,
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
    Textarea,
    Text,
    ThemeIcon,
    Timeline,
    Title,
} from '@mantine/core';
import {
    IconAlertTriangle,
    IconArrowRight,
    IconBellRinging,
    IconBulb,
    IconRefresh,
    IconRobot,
} from '@tabler/icons-react';
import { alertsApi, assistantApi } from '../services/api';
import type {
    AlertItem,
    AlertListResponse,
    AssistantAudience,
    ReportingAssistantAction,
    ReportingAssistantBrief,
    ReportingAssistantEvidence,
    ReportingAssistantMessage,
    ReportingAssistantSection,
} from '../types/api';

const provinceOptions = [
    { value: 'Gauteng', label: 'Gauteng' },
    { value: 'KwaZulu-Natal', label: 'KwaZulu-Natal' },
    { value: 'Western Cape', label: 'Western Cape' },
    { value: 'Eastern Cape', label: 'Eastern Cape' },
];

const focusOptions = [
    { value: 'dropout-overview', label: 'Dropout overview' },
    { value: 'site-alerts', label: 'Priority site alerts' },
    { value: 'mitigation-brief', label: 'Mitigation brief' },
];

const audienceLabels: Record<AssistantAudience, string> = {
    study_ops: 'Study Operations',
    biostatistics: 'Biostatistics',
    executive: 'Executive',
};

function buildFallbackAlerts(province: string): AlertItem[] {
    return [
        {
            id: 'alert-gp-001',
            title: 'Shared-phone outreach backlog is increasing',
            summary: `Three participants in ${province} were reached only through shared household devices this week, delaying consent-safe follow-up.`,
            severity: 'critical',
            status: 'active',
            created_at: '2026-04-17T08:30:00Z',
            participant_id: 'P-SA-1042',
            site_id: 'SITE-JHB-01',
            site_name: 'Johannesburg Central',
            province,
            risk_band: 'high',
            owner: 'Field retention lead',
            channel: 'community health worker',
            recommended_action: 'Trigger same-day field escalation with verified household contact window.',
            due_at: '2026-04-18T12:00:00Z',
        },
        {
            id: 'alert-gp-002',
            title: 'Late-visit cluster detected at peri-urban site',
            summary: `Missed follow-up visits are trending upward at one peri-urban site in ${province}, with transport burden showing up as the top driver.`,
            severity: 'high',
            status: 'acknowledged',
            created_at: '2026-04-17T07:10:00Z',
            participant_id: 'P-SA-0988',
            site_id: 'SITE-PTA-03',
            site_name: 'Pretoria North',
            province,
            risk_band: 'medium',
            owner: 'Site coordinator',
            channel: 'phone + transport voucher',
            recommended_action: 'Bundle reminder outreach with transport assistance review before next visit window.',
            due_at: '2026-04-19T09:00:00Z',
        },
        {
            id: 'alert-gp-003',
            title: 'Language-mismatch review needed',
            summary: `One site has a growing gap between preferred language and available outreach scripts, reducing response quality for medium-risk participants.`,
            severity: 'medium',
            status: 'active',
            created_at: '2026-04-16T16:45:00Z',
            participant_id: 'P-SA-1121',
            site_id: 'SITE-SOW-02',
            site_name: 'Soweto Community',
            province,
            risk_band: 'medium',
            owner: 'Regional operations manager',
            channel: 'script refresh',
            recommended_action: 'Update outreach script pack and route multilingual support to flagged coordinators.',
            due_at: '2026-04-20T15:00:00Z',
        },
    ];
}

function buildFallbackSections(province: string, focus: string): ReportingAssistantSection[] {
    const focusNarrative =
        focus === 'site-alerts'
            ? 'The latest signals point to operational friction at the site level rather than a broad study-wide drift.'
            : focus === 'mitigation-brief'
                ? 'The strongest opportunity is to move from passive monitoring to channel-specific interventions.'
                : 'Dropout risk remains concentrated in a small number of operational scenarios that are already visible in the data.';

    return [
        {
            heading: 'Assistant Summary',
            body: `${focusNarrative} ${province} should be reviewed with phone-access, transport, and language matching as first-class operational inputs.`,
            bullets: [
                'Escalate participants who depend on shared phones into a same-day contact window.',
                'Separate late-visit risk caused by transport friction from true disengagement.',
                'Use province-specific reporting so site teams see local patterns instead of country-wide averages.',
            ],
            emphasis: 'warning',
        },
        {
            heading: 'What Changed Since Last Review',
            body: 'The model signals are stable, but the operational context around outreach reliability is shifting faster than the risk score itself.',
            bullets: [
                'Shared-phone dependency is now clustering among the highest-risk participants.',
                'Missed-visit patterns are strongest at peri-urban sites with transport burden.',
                'Language support gaps are showing up as lower response quality rather than outright no-contact.',
            ],
            emphasis: 'neutral',
        },
        {
            heading: 'Recommended Discussion Points',
            body: 'These are the highest-value talking points for a Friday working session.',
            bullets: [
                'Confirm what local teams consider a true dropout versus a delayed return window.',
                'Map alert ownership from coordinator to field worker to regional escalation lead.',
                'Agree on the minimum province-level dimensions the dashboard should always show.',
            ],
            emphasis: 'positive',
        },
    ];
}

function buildFallbackBrief(
    audience: AssistantAudience,
    province: string,
    focus: string
): ReportingAssistantBrief {
    const alerts = buildFallbackAlerts(province);

    return {
        title: 'Reporting Assistant Brief',
        generated_at: '2026-04-17T09:15:00Z',
        audience,
        focus,
        summary: `Prepared a ${audienceLabels[audience]} brief for ${province} using the latest participant risk, alert, and mitigation signals. The highest-leverage move is to make the alert workflow operational before adding more dashboard complexity.`,
        recommended_actions: [
            'Review the top three flagged participants and assign a named owner for each outreach step.',
            'Prioritize a South Africa province view over multi-country placeholders in all executive updates.',
            'Capture no-phone versus shared-phone versus direct-phone access as a standard alert dimension.',
        ],
        suggested_questions: [
            'Which participants need community-health-worker escalation rather than another standard reminder?',
            'Which sites are showing transport-related lateness versus true disengagement?',
            'What should the weekly South Africa brief always surface for biostatistics versus study operations?',
        ],
        sections: buildFallbackSections(province, focus),
        alerts,
    };
}

function severityColor(severity: AlertItem['severity']): string {
    if (severity === 'critical') {
        return 'red';
    }
    if (severity === 'high') {
        return 'orange';
    }
    if (severity === 'medium') {
        return 'yellow';
    }
    return 'blue';
}

function emphasisColor(emphasis?: ReportingAssistantSection['emphasis']): string {
    if (emphasis === 'warning') {
        return 'orange';
    }
    if (emphasis === 'positive') {
        return 'green';
    }
    return 'indigo';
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

type TranscriptMessage = {
    id: string;
    role: 'assistant' | 'user';
    kind: 'brief' | 'reply' | 'thinking' | 'question';
    body: string;
    createdAt: string;
    evidence?: ReportingAssistantEvidence[];
    suggestedActions?: ReportingAssistantAction[];
    followUpPrompts?: string[];
    disclaimer?: string;
    provenance?: 'brief' | 'api' | 'fallback';
};

export default function ReportingAssistantPage() {
    const [audience, setAudience] = useState<AssistantAudience>('study_ops');
    const [province, setProvince] = useState('Gauteng');
    const [focus, setFocus] = useState('dropout-overview');
    const [question, setQuestion] = useState('');
    const [messages, setMessages] = useState<TranscriptMessage[]>([]);
    const [queryLoading, setQueryLoading] = useState(false);
    const seededContextRef = useRef<string | null>(null);
    const transcriptEndRef = useRef<HTMLDivElement | null>(null);

    const briefQuery = useQuery({
        queryKey: ['reporting-assistant', audience, province, focus],
        queryFn: async () => {
            try {
                const response = await assistantApi.reportingBrief({ audience, province, focus });
                return response.data;
            } catch {
                return buildFallbackBrief(audience, province, focus);
            }
        },
    });

    const alertsQuery = useQuery({
        queryKey: ['assistant-alerts', province],
        queryFn: async () => {
            try {
                const response = await alertsApi.list({ limit: 4, province });
                return response.data;
            } catch {
                const fallbackItems = buildFallbackAlerts(province);
                return {
                    items: fallbackItems,
                    total: fallbackItems.length,
                } satisfies AlertListResponse;
            }
        },
    });

    const brief = briefQuery.data ?? buildFallbackBrief(audience, province, focus);
    const alertItems = alertsQuery.data?.items?.length ? alertsQuery.data.items : brief.alerts;
    const criticalAlerts = alertItems.filter((alert) => alert.severity === 'critical').length;
    const conversationKey = `${audience}|${province}|${focus}`;

    useEffect(() => {
        setMessages([]);
        setQuestion('');
        seededContextRef.current = null;
    }, [conversationKey]);

    useEffect(() => {
        if (!briefQuery.data || seededContextRef.current === conversationKey) {
            return;
        }

        setMessages([
            {
                id: `brief-${conversationKey}`,
                role: 'assistant',
                kind: 'brief',
                body: briefQuery.data.summary,
                createdAt: briefQuery.data.generated_at,
                provenance: 'brief',
                followUpPrompts: briefQuery.data.suggested_questions,
            },
        ]);
        seededContextRef.current = conversationKey;
    }, [briefQuery.data, conversationKey]);

    useEffect(() => {
        transcriptEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
    }, [messages]);

    const latestReply = [...messages].reverse().find((message) => message.role === 'assistant' && message.kind === 'reply');
    const quickPrompts = Array.from(
        new Set([
            ...brief.suggested_questions,
            ...(latestReply?.followUpPrompts ?? []),
        ])
    ).slice(0, 6);

    async function handleAskAssistant(nextQuestion?: string) {
        const prompt = (nextQuestion ?? question).trim();

        if (!prompt || queryLoading) {
            return;
        }

        const requestId = `reply-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
        const userMessage: TranscriptMessage = {
            id: `question-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
            role: 'user',
            kind: 'question',
            body: prompt,
            createdAt: new Date().toISOString(),
        };
        const thinkingMessage: TranscriptMessage = {
            id: `${requestId}-thinking`,
            role: 'assistant',
            kind: 'thinking',
            body: `Thinking through ${province} signals and the current alert queue...`,
            createdAt: new Date().toISOString(),
        };

        setQuestion('');
        setMessages((current) => [...current, userMessage, thinkingMessage]);
        setQueryLoading(true);
        try {
            const conversationMessages: ReportingAssistantMessage[] = messages
                .filter((message) => message.kind !== 'thinking')
                .slice(-6)
                .map((message) => ({
                    role: message.role,
                    content: message.body,
                }));
            const response = await assistantApi.query({
                question: prompt,
                province,
                audience,
                focus,
                conversation_id: conversationKey,
                messages: [...conversationMessages, { role: 'user', content: prompt }],
            });
            setMessages((current) =>
                current.map((message) =>
                    message.id === thinkingMessage.id
                        ? {
                              id: `${requestId}-reply`,
                              role: 'assistant',
                              kind: 'reply',
                              body: response.data.answer,
                              createdAt: response.data.generated_at,
                              evidence: response.data.evidence,
                              suggestedActions: response.data.suggested_actions,
                              followUpPrompts: response.data.follow_up_prompts,
                              disclaimer: response.data.disclaimer,
                              provenance: 'api',
                          }
                        : message
                )
            );
        } catch {
            const fallbackMessage: TranscriptMessage = {
                id: `${requestId}-reply`,
                role: 'assistant',
                kind: 'reply',
                body: `${province} needs a tighter alert-to-action workflow. Prioritize shared-phone and no-phone participants, then review language-fit and transport drivers before the next study operations huddle.`,
                createdAt: new Date().toISOString(),
                evidence: [
                    { label: 'Priority province', value: province, context: 'Selected province focus for this thread' },
                    { label: 'Critical alerts', value: `${criticalAlerts}`, context: 'High-pressure items currently visible in the queue' },
                    { label: 'Primary intervention lane', value: 'Coordinator + field escalation', context: 'Suggested by the current alert mix' },
                ],
                suggestedActions: [
                    {
                        title: 'Review all critical contact-gap alerts',
                        owner: 'Study coordinator',
                        due_window: 'Within 24 hours',
                        rationale: 'These participants are the most likely to slip if the outreach window closes again.',
                    },
                    {
                        title: 'Separate transport friction from disengagement',
                        owner: 'Biostatistics + site operations',
                        due_window: 'Before next Friday review',
                        rationale: 'Operational barriers should be discussed differently from true retention deterioration.',
                    },
                ],
                followUpPrompts: brief.suggested_questions,
                disclaimer: 'Fallback response shown because the backend assistant query endpoint was unavailable.',
                provenance: 'fallback',
            };

            setMessages((current) =>
                current.map((message) => (message.id === thinkingMessage.id ? fallbackMessage : message))
            );
        } finally {
            setQueryLoading(false);
        }
    }

    return (
        <Stack gap="lg">
            <Group justify="space-between" align="flex-start">
                <div>
                    <Title order={2}>Reporting Assistant</Title>
                    <Text c="dimmed" size="sm">
                        Chat-first briefing for study operations, biostatistics, and executive reviews.
                    </Text>
                    <Group gap="xs" mt="xs">
                        <Badge color="indigo" variant="light">
                            {audienceLabels[audience]}
                        </Badge>
                        <Badge color="red" variant="light">
                            {criticalAlerts} critical alerts
                        </Badge>
                        <Badge color="green" variant="light">
                            {brief.recommended_actions.length} recommended actions
                        </Badge>
                    </Group>
                </div>
                <Group>
                    <Select
                        value={focus}
                        onChange={(value) => value && setFocus(value)}
                        data={focusOptions}
                        w={190}
                        disabled={queryLoading}
                    />
                    <Button
                        variant="light"
                        leftSection={<IconRefresh size={16} />}
                        onClick={() => {
                            void briefQuery.refetch();
                            void alertsQuery.refetch();
                        }}
                        disabled={queryLoading}
                    >
                        Refresh Brief
                    </Button>
                    <Button
                        leftSection={<IconRobot size={16} />}
                        onClick={() => {
                            void handleAskAssistant();
                        }}
                        loading={queryLoading}
                        disabled={!question.trim() || queryLoading}
                    >
                        Ask Assistant
                    </Button>
                </Group>
            </Group>

            <Alert icon={<IconAlertTriangle size={16} />} color="orange" variant="light">
                Decision support only. The assistant summarizes risk and alert signals, but all outreach and escalation
                steps still require human review.
            </Alert>

            <Grid align="stretch">
                <Grid.Col span={{ base: 12, lg: 8 }}>
                    <Paper className="glass-card" p="lg" radius="lg" h="100%">
                        <Group justify="space-between" align="flex-start" mb="sm">
                            <div>
                                <Group gap="xs" mb={6}>
                                    <ThemeIcon color="indigo" variant="light" radius="xl">
                                        <IconRobot size={18} />
                                    </ThemeIcon>
                                    <Text fw={700}>Conversation</Text>
                                </Group>
                                <Text size="sm" c="dimmed">
                                    Ask a question, then keep drilling into the assistant's answer with follow-up chips.
                                </Text>
                            </div>
                            <Badge color="indigo" variant="light">
                                Live thread
                            </Badge>
                        </Group>

                        <Stack gap="md">
                            {messages.map((message) => (
                                <Box key={message.id}>
                                    {message.role === 'user' ? (
                                        <Box ta="right">
                                            <Paper
                                                withBorder
                                                radius="lg"
                                                px="md"
                                                py="sm"
                                                ml="auto"
                                                maw={560}
                                                style={{
                                                    background:
                                                        'linear-gradient(135deg, rgba(33, 133, 208, 0.16), rgba(15, 23, 42, 0.08))',
                                                    borderColor: 'rgba(33, 133, 208, 0.22)',
                                                }}
                                            >
                                                <Group justify="space-between" mb={6}>
                                                    <Badge color="blue" variant="light" size="sm">
                                                        You
                                                    </Badge>
                                                    <Text size="xs" c="dimmed">
                                                        {new Date(message.createdAt).toLocaleTimeString([], {
                                                            hour: 'numeric',
                                                            minute: '2-digit',
                                                        })}
                                                    </Text>
                                                </Group>
                                                <Text size="sm" lh={1.7}>
                                                    {message.body}
                                                </Text>
                                            </Paper>
                                        </Box>
                                    ) : message.kind === 'thinking' ? (
                                        <Paper withBorder radius="lg" px="md" py="sm" maw={560}>
                                            <Group gap="sm" align="center">
                                                <ThemeIcon color="indigo" variant="light" radius="xl">
                                                    <IconRobot size={16} />
                                                </ThemeIcon>
                                                <Box style={{ flex: 1 }}>
                                                    <Group justify="space-between" mb={4}>
                                                        <Badge color="indigo" variant="light" size="sm">
                                                            Assistant thinking
                                                        </Badge>
                                                        <Loader size="xs" />
                                                    </Group>
                                                    <Text size="sm" c="dimmed">
                                                        {message.body}
                                                    </Text>
                                                </Box>
                                            </Group>
                                        </Paper>
                                    ) : (
                                        <Paper
                                            withBorder
                                            radius="lg"
                                            px="md"
                                            py="md"
                                            maw={760}
                                            style={{
                                                background:
                                                    message.kind === 'brief'
                                                        ? 'linear-gradient(135deg, rgba(99, 102, 241, 0.08), rgba(255, 255, 255, 0.92))'
                                                        : undefined,
                                            }}
                                        >
                                            <Group justify="space-between" align="flex-start" mb="xs">
                                                <Group gap="xs">
                                                    <ThemeIcon color={message.kind === 'brief' ? 'indigo' : 'teal'} variant="light" radius="xl">
                                                        <IconRobot size={16} />
                                                    </ThemeIcon>
                                                    <Badge color={message.kind === 'brief' ? 'indigo' : 'teal'} variant="light" size="sm">
                                                        {message.kind === 'brief' ? 'Brief context' : 'Assistant reply'}
                                                    </Badge>
                                                </Group>
                                                <Text size="xs" c="dimmed">
                                                    {new Date(message.createdAt).toLocaleString()}
                                                </Text>
                                            </Group>

                                            <Text size="sm" lh={1.75}>
                                                {message.body}
                                            </Text>

                                            {message.evidence?.length ? (
                                                <SimpleGrid cols={{ base: 1, md: 3 }} mt="md">
                                                    {message.evidence.map((item) => (
                                                        <Paper key={item.label} withBorder p="sm" radius="md">
                                                            <Text size="xs" c="dimmed" tt="uppercase" fw={700}>
                                                                {item.label}
                                                            </Text>
                                                            <Text fw={600} mt={4}>
                                                                {item.value}
                                                            </Text>
                                                            {item.context ? (
                                                                <Text size="xs" c="dimmed" mt={4}>
                                                                    {item.context}
                                                                </Text>
                                                            ) : null}
                                                        </Paper>
                                                    ))}
                                                </SimpleGrid>
                                            ) : null}

                                            {message.suggestedActions?.length ? (
                                                <Timeline active={message.suggestedActions.length} bulletSize={24} lineWidth={2} mt="md">
                                                    {message.suggestedActions.map((action) => (
                                                        <Timeline.Item key={action.title} bullet={<IconArrowRight size={12} />}>
                                                            <Text size="sm" fw={600}>
                                                                {action.title}
                                                            </Text>
                                                            <Text size="xs" c="dimmed">
                                                                {action.owner} • {action.due_window}
                                                            </Text>
                                                            <Text size="sm" mt={4}>
                                                                {action.rationale}
                                                            </Text>
                                                        </Timeline.Item>
                                                    ))}
                                                </Timeline>
                                            ) : null}

                                            {message.followUpPrompts?.length ? (
                                                <Stack gap="xs" mt="md">
                                                    <Text size="xs" c="dimmed" tt="uppercase" fw={700}>
                                                        Follow-up prompts
                                                    </Text>
                                                    <Group gap="xs" wrap="wrap">
                                                        {message.followUpPrompts.map((prompt) => (
                                                            <Button
                                                                key={prompt}
                                                                size="xs"
                                                                variant="light"
                                                                leftSection={<IconArrowRight size={12} />}
                                                                onClick={() => {
                                                                    void handleAskAssistant(prompt);
                                                                }}
                                                                disabled={queryLoading}
                                                            >
                                                                {prompt}
                                                            </Button>
                                                        ))}
                                                    </Group>
                                                </Stack>
                                            ) : null}

                                            {message.disclaimer ? (
                                                <Text size="xs" c="dimmed" mt="md">
                                                    {message.disclaimer}
                                                </Text>
                                            ) : null}
                                        </Paper>
                                    )}
                                </Box>
                            ))}

                            {!messages.length && briefQuery.isLoading ? (
                                <Paper withBorder radius="lg" px="md" py="sm" maw={560}>
                                    <Group gap="sm">
                                        <Loader size="sm" />
                                        <div>
                                            <Text fw={600} size="sm">
                                                Loading context
                                            </Text>
                                            <Text size="sm" c="dimmed">
                                                Pulling the latest brief and alert signals into the thread.
                                            </Text>
                                        </div>
                                    </Group>
                                </Paper>
                            ) : null}
                        </Stack>

                        <div ref={transcriptEndRef} />

                        <Divider my="lg" />

                        <Stack gap="sm">
                            <Group justify="space-between" align="flex-start">
                                <div>
                                    <Text fw={700} size="sm">
                                        Quick prompts
                                    </Text>
                                    <Text size="xs" c="dimmed">
                                        Start with the brief suggestions, or continue from the latest assistant reply.
                                    </Text>
                                </div>
                                <Badge variant="outline" size="sm">
                                    {quickPrompts.length} prompts
                                </Badge>
                            </Group>
                            <Group gap="xs" wrap="wrap">
                                {quickPrompts.map((prompt) => (
                                    <Button
                                        key={prompt}
                                        size="xs"
                                        variant="light"
                                        leftSection={<IconArrowRight size={12} />}
                                        onClick={() => {
                                            void handleAskAssistant(prompt);
                                        }}
                                        disabled={queryLoading}
                                    >
                                        {prompt}
                                    </Button>
                                ))}
                            </Group>
                        </Stack>

                        <Divider my="lg" />

                        <Stack gap="sm">
                            <Group justify="space-between" align="flex-start">
                                <div>
                                    <Text fw={700}>Ask the assistant</Text>
                                    <Text size="xs" c="dimmed">
                                        Keep the thread moving with one question at a time.
                                    </Text>
                                </div>
                                <Badge color="teal" variant="light">
                                    {province}
                                </Badge>
                            </Group>

                            <Textarea
                                value={question}
                                onChange={(event) => setQuestion(event.currentTarget.value)}
                                minRows={4}
                                placeholder={`Ask about ${province} dropout risks, site alerts, or mitigation steps...`}
                                disabled={queryLoading}
                            />

                            <Group justify="space-between" align="center">
                                <Text size="xs" c="dimmed">
                                    The assistant response will appear directly in this thread.
                                </Text>
                                <Button
                                    leftSection={<IconRobot size={16} />}
                                    onClick={() => {
                                        void handleAskAssistant();
                                    }}
                                    loading={queryLoading}
                                    disabled={!question.trim() || queryLoading}
                                >
                                    Ask Assistant
                                </Button>
                            </Group>
                        </Stack>
                    </Paper>
                </Grid.Col>

                <Grid.Col span={{ base: 12, lg: 4 }}>
                    <Stack gap="md">
                        <SimpleGrid cols={{ base: 1, sm: 3, lg: 1 }}>
                            <MetricCard
                                label="Brief Audience"
                                value={audienceLabels[audience]}
                                helper={`Focused on ${province} operational signals`}
                            />
                            <MetricCard
                                label="Priority Alerts"
                                value={`${alertItems.length}`}
                                helper={`${criticalAlerts} critical items need same-day attention`}
                            />
                            <MetricCard
                                label="Next Actions"
                                value={`${brief.recommended_actions.length}`}
                                helper="Pre-built talking points for the next working session"
                            />
                        </SimpleGrid>

                        <Paper className="glass-card" p="lg" radius="lg">
                            <Group gap="xs" mb="sm">
                                <ThemeIcon color="indigo" variant="light" radius="xl">
                                    <IconRobot size={18} />
                                </ThemeIcon>
                                <Text fw={700}>Context Brief</Text>
                            </Group>
                            <Group gap="xs" mb="sm">
                                <Select
                                    label="Audience"
                                    value={audience}
                                    onChange={(value) => value && setAudience(value as AssistantAudience)}
                                    data={Object.entries(audienceLabels).map(([value, label]) => ({ value, label }))}
                                    w={170}
                                    disabled={queryLoading}
                                />
                                <Select
                                    label="Province Focus"
                                    value={province}
                                    onChange={(value) => value && setProvince(value)}
                                    data={provinceOptions}
                                    w={170}
                                    disabled={queryLoading}
                                />
                            </Group>
                            <Text size="sm" c="dimmed">
                                Updated {new Date(brief.generated_at).toLocaleString()}
                            </Text>
                            <Text size="sm" lh={1.7} mt="sm">
                                {brief.summary}
                            </Text>
                            <Divider my="md" />
                            <Text size="xs" c="dimmed" tt="uppercase" fw={700} mb="xs">
                                Recommended actions
                            </Text>
                            <Timeline active={brief.recommended_actions.length} bulletSize={24} lineWidth={2}>
                                {brief.recommended_actions.map((action) => (
                                    <Timeline.Item key={action} bullet={<IconArrowRight size={12} />}>
                                        <Text size="sm">{action}</Text>
                                    </Timeline.Item>
                                ))}
                            </Timeline>
                        </Paper>

                        <Paper className="glass-card" p="lg" radius="lg">
                            <Group gap="xs" mb="sm">
                                <ThemeIcon color="red" variant="light" radius="xl">
                                    <IconBellRinging size={18} />
                                </ThemeIcon>
                                <Text fw={700}>Priority Alerts</Text>
                            </Group>
                            <Stack gap="sm">
                                {alertItems.map((alert) => (
                                    <Box key={alert.id}>
                                        <Group justify="space-between" align="flex-start" gap="xs">
                                            <Text fw={600} size="sm">
                                                {alert.title}
                                            </Text>
                                            <Badge color={severityColor(alert.severity)} variant="light">
                                                {alert.severity}
                                            </Badge>
                                        </Group>
                                        <Text size="sm" c="dimmed" mt={4}>
                                            {alert.summary}
                                        </Text>
                                        <Group gap="xs" mt="xs">
                                            {alert.site_name ? (
                                                <Badge variant="outline" size="sm">
                                                    {alert.site_name}
                                                </Badge>
                                            ) : null}
                                            {alert.risk_band ? (
                                                <Badge color={alert.risk_band === 'high' ? 'red' : 'orange'} variant="light" size="sm">
                                                    {alert.risk_band} risk
                                                </Badge>
                                            ) : null}
                                        </Group>
                                        {alert.recommended_action ? (
                                            <Text size="xs" mt="xs">
                                                Next step: {alert.recommended_action}
                                            </Text>
                                        ) : alert.next_step ? (
                                            <Text size="xs" mt="xs">
                                                Next step: {alert.next_step}
                                            </Text>
                                        ) : null}
                                        <Divider my="sm" />
                                    </Box>
                                ))}
                            </Stack>
                        </Paper>

                        <Paper className="glass-card" p="lg" radius="lg">
                            <Group gap="xs" mb="sm">
                                <ThemeIcon color="green" variant="light" radius="xl">
                                    <IconBulb size={18} />
                                </ThemeIcon>
                                <Text fw={700}>Reference Context</Text>
                            </Group>
                            <Stack gap="sm">
                                {brief.sections.map((section) => (
                                    <Box key={section.heading}>
                                        <Group gap="xs" mb="xs">
                                            <Badge color={emphasisColor(section.emphasis)} variant="light">
                                                {section.heading}
                                            </Badge>
                                        </Group>
                                        <Text size="sm" lh={1.7}>
                                            {section.body}
                                        </Text>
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
