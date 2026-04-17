import axios, { type AxiosResponse } from 'axios';
import type {
    AlertListResponse,
    AlertSeverity,
    AlertStatus,
    AlertSummaryResponse,
    AlertUpdateRequest,
    ReportingAssistantBrief,
    ReportingAssistantQueryRequest,
    ReportingAssistantQueryResponse,
    ResourceLibraryResponse,
} from '../types/api';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export const api = axios.create({
    baseURL: API_BASE_URL,
    headers: {
        'Content-Type': 'application/json',
    },
});

// Add auth token to requests
api.interceptors.request.use((config) => {
    const token = localStorage.getItem('cite_token');
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

// Handle auth errors
api.interceptors.response.use(
    (response) => response,
    (error) => {
        if (error.response?.status === 401) {
            localStorage.removeItem('cite_token');
            localStorage.removeItem('cite_user');
            window.location.href = '/';
        }
        return Promise.reject(error);
    }
);

async function getFirstSuccessful<T>(
    requests: Array<() => Promise<AxiosResponse<T>>>
): Promise<AxiosResponse<T>> {
    let lastError: unknown;

    for (const request of requests) {
        try {
            return await request();
        } catch (error) {
            lastError = error;

            if (!axios.isAxiosError(error)) {
                throw error;
            }

            const status = error.response?.status;
            if (status !== 404 && status !== 405) {
                throw error;
            }
        }
    }

    throw lastError instanceof Error
        ? lastError
        : new Error('No matching API endpoint was available');
}

// Auth
export const authApi = {
    login: (email: string, password: string) =>
        api.post('/auth/login', { email, password }),
};

// Participants
export const participantsApi = {
    list: (params?: { risk_band?: string; page?: number; page_size?: number }) =>
        api.get('/participants', { params }),
    get: (id: string) => api.get(`/participants/${id}`),
};

// Dashboards
export const dashboardsApi = {
    siteRetention: (siteId?: string, accessTier?: string, province?: string) =>
        api.get('/dashboards/site-retention', { params: { site_id: siteId, access_tier: accessTier, province } }),
    ops: () => api.get('/dashboards/ops'),
    equity: () => api.get('/dashboards/equity'),
};

// Models
export const modelsApi = {
    list: () => api.get('/model_versions'),
};

// Predictions
export const predictionsApi = {
    run: (modelVersionId?: number, participantIds?: string[]) =>
        api.post('/predict/run', { model_version_id: modelVersionId, participant_ids: participantIds }),
};

// Alerts
export const alertsApi = {
    list: (params?: { status?: AlertStatus; severity?: AlertSeverity; limit?: number; province?: string }) =>
        getFirstSuccessful<AlertListResponse>([
            () => api.get('/alerts', { params }),
            () => api.get('/assistant/alerts', { params }),
        ]),
    summary: () => api.get<AlertSummaryResponse>('/alerts/summary'),
    update: (alertId: number | string, payload: AlertUpdateRequest) =>
        api.patch(`/alerts/${alertId}`, payload),
};

// Reporting Assistant
export const assistantApi = {
    reportingBrief: (params?: { audience?: string; focus?: string; province?: string }) =>
        getFirstSuccessful<ReportingAssistantBrief>([
            () => api.get('/assistant/reporting-brief', { params }),
            () => api.get('/assistant/reporting', { params }),
        ]),
    query: (payload: ReportingAssistantQueryRequest) =>
        api.post<ReportingAssistantQueryResponse>('/assistant/query', payload),
};

// Resource Library
export const resourcesApi = {
    list: (params?: { category?: string; audience?: string }) =>
        getFirstSuccessful<ResourceLibraryResponse>([
            () => api.get('/resources', { params }),
            () => api.get('/assistant/resources', { params }),
        ]),
};
