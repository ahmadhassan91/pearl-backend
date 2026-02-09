import { useState } from 'react';
import {
    Container,
    Paper,
    Title,
    Text,
    TextInput,
    PasswordInput,
    Button,
    Stack,
    Alert,
    Box,
    Badge,
} from '@mantine/core';
import { IconAlertTriangle, IconLogin } from '@tabler/icons-react';
import { useAuth } from '../hooks/useAuth';
import { authApi } from '../services/api';

export default function LoginPage() {
    const { login } = useAuth();
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError('');
        setLoading(true);

        try {
            const response = await authApi.login(email, password);
            const { access_token, user } = response.data;
            login(access_token, user);
        } catch (err: any) {
            setError(err.response?.data?.detail || 'Login failed');
        } finally {
            setLoading(false);
        }
    };

    return (
        <Box
            style={{
                minHeight: '100vh',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                background: 'linear-gradient(135deg, #0f0f12 0%, #1a1a2e 100%)',
            }}
        >
            <Container size={420}>
                <Box ta="center" mb="xl">
                    <Title className="gradient-text" order={1} mb="xs">
                        CITE Drop-Off Prediction
                    </Title>
                    <Text c="dimmed" size="sm">
                        Clinical Trial Participant Retention System
                    </Text>
                    <Badge color="orange" variant="light" mt="md" size="lg">
                        ⚠️ Decision Support Only
                    </Badge>
                </Box>

                <Paper className="glass-card" p="xl" radius="lg">
                    <form onSubmit={handleSubmit}>
                        <Stack gap="md">
                            {error && (
                                <Alert color="red" icon={<IconAlertTriangle size={16} />}>
                                    {error}
                                </Alert>
                            )}

                            <TextInput
                                label="Email"
                                placeholder="admin@cite.io"
                                value={email}
                                onChange={(e) => setEmail(e.target.value)}
                                required
                            />

                            <PasswordInput
                                label="Password"
                                placeholder="Enter password"
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
                                required
                            />

                            <Button
                                type="submit"
                                fullWidth
                                loading={loading}
                                leftSection={<IconLogin size={18} />}
                                gradient={{ from: 'indigo', to: 'violet' }}
                                variant="gradient"
                            >
                                Sign In
                            </Button>
                        </Stack>
                    </form>

                    <Text size="xs" c="dimmed" ta="center" mt="lg">
                        Demo credentials: admin@cite.io / admin123
                    </Text>
                </Paper>

                <Text size="xs" c="dimmed" ta="center" mt="xl">
                    Not for clinical decision-making. Synthetic data only.
                </Text>
            </Container>
        </Box>
    );
}
