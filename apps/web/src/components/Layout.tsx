import { ReactNode } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import {
    AppShell,
    Burger,
    Group,
    NavLink,
    Text,
    Badge,
    ActionIcon,
    Tooltip,
    Box,
    useMantineColorScheme,
    Switch,
    rem,
} from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import {
    IconUsers,
    IconChartLine,
    IconScale,
    IconSparkles,
    IconBook2,
    IconLogout,
    IconAlertTriangle,
    IconBellRinging,
    IconSun,
    IconMoon,
} from '@tabler/icons-react';
import { useAuth } from '../hooks/useAuth';

interface LayoutProps {
    children: ReactNode;
}

const navItems = [
    { path: '/risk-list', label: 'Risk List', icon: IconUsers },
    { path: '/dashboard', label: 'Site Dashboard', icon: IconChartLine },
    { path: '/alerts', label: 'Alert Center', icon: IconBellRinging },
    { path: '/equity', label: 'Equity', icon: IconScale },
    { path: '/reporting-assistant', label: 'Reporting Assistant', icon: IconSparkles },
    { path: '/resources', label: 'Resources', icon: IconBook2 },
];

export default function Layout({ children }: LayoutProps) {
    const [opened, { toggle }] = useDisclosure();
    const location = useLocation();
    const navigate = useNavigate();
    const { user, logout } = useAuth();
    const { colorScheme, toggleColorScheme } = useMantineColorScheme();
    const isDark = colorScheme === 'dark';

    // Theme colors
    const colors = {
        bg: isDark ? '#0f0f12' : '#f1f3f5',
        surface: isDark ? '#18181c' : '#ffffff',
        border: isDark ? '#2a2a30' : '#dee2e6',
        text: isDark ? '#e4e4e7' : '#212529',
        textMuted: isDark ? '#a1a1aa' : '#495057',
    };

    return (
        <AppShell
            header={{ height: 60 }}
            navbar={{ width: 260, breakpoint: 'sm', collapsed: { mobile: !opened } }}
            padding="md"
            styles={{
                main: {
                    backgroundColor: colors.bg,
                    color: colors.text,
                },
                navbar: {
                    backgroundColor: colors.surface,
                    borderColor: colors.border,
                },
                header: {
                    backgroundColor: colors.surface,
                    borderColor: colors.border,
                },
            }}
        >
            <AppShell.Header>
                <Group h="100%" px="md" justify="space-between">
                    <Group>
                        <Burger opened={opened} onClick={toggle} hiddenFrom="sm" size="sm" color={colors.text} />
                        <Text size="xl" fw={700} className="gradient-text">
                            CITE Drop-Off
                        </Text>
                        <Badge color="orange" variant="light" size="sm">
                            Decision Support Only
                        </Badge>
                    </Group>
                    <Group>
                        <Tooltip label={isDark ? 'Switch to Light Mode' : 'Switch to Dark Mode'}>
                            <ActionIcon
                                variant="light"
                                color={isDark ? 'yellow' : 'blue'}
                                onClick={() => toggleColorScheme()}
                                size="lg"
                            >
                                {isDark ? <IconSun size={20} /> : <IconMoon size={20} />}
                            </ActionIcon>
                        </Tooltip>

                        <Text size="sm" c={colors.textMuted}>
                            {user?.email}
                        </Text>
                        <Badge color={user?.role === 'admin' ? 'indigo' : 'gray'} variant="light">
                            {user?.role}
                        </Badge>
                        <Tooltip label="Logout">
                            <ActionIcon variant="subtle" color="gray" onClick={logout}>
                                <IconLogout size={18} />
                            </ActionIcon>
                        </Tooltip>
                    </Group>
                </Group>
            </AppShell.Header>

            <AppShell.Navbar p="sm">
                <Box
                    mb="md"
                    p="sm"
                    style={{
                        backgroundColor: 'rgba(245, 158, 11, 0.1)',
                        borderLeft: '4px solid #f59e0b',
                        borderRadius: rem(4),
                    }}
                >
                    <Group gap="xs">
                        <IconAlertTriangle size={18} color="#f59e0b" />
                        <Text size="xs" c={colors.text}>Human review required for all actions</Text>
                    </Group>
                </Box>

                {navItems.map((item) => (
                    <NavLink
                        key={item.path}
                        label={item.label}
                        leftSection={<item.icon size={18} />}
                        active={location.pathname === item.path}
                        onClick={() => navigate(item.path)}
                        style={{
                            borderRadius: 8,
                            marginBottom: 4,
                            color: colors.text,
                        }}
                        styles={{
                            root: {
                                '&[data-active]': {
                                    backgroundColor: isDark ? 'rgba(99, 102, 241, 0.2)' : 'rgba(99, 102, 241, 0.1)',
                                },
                                '&:hover': {
                                    backgroundColor: isDark ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.05)',
                                },
                            },
                            label: {
                                color: colors.text,
                            },
                        }}
                    />
                ))}

                <Box
                    mt="auto"
                    pt="md"
                    style={{
                        borderTop: `1px solid ${colors.border}`,
                    }}
                >
                    <Group justify="space-between" px="sm">
                        <Group gap="xs">
                            {isDark ? <IconMoon size={16} color={colors.text} /> : <IconSun size={16} color={colors.text} />}
                            <Text size="sm" c={colors.text}>{isDark ? 'Dark' : 'Light'} Mode</Text>
                        </Group>
                        <Switch
                            checked={!isDark}
                            onChange={() => toggleColorScheme()}
                            size="sm"
                        />
                    </Group>
                </Box>
            </AppShell.Navbar>

            <AppShell.Main>{children}</AppShell.Main>
        </AppShell>
    );
}
