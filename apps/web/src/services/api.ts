import axios from 'axios';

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
    siteRetention: (siteId?: string, accessTier?: string) =>
        api.get('/dashboards/site-retention', { params: { site_id: siteId, access_tier: accessTier } }),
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
