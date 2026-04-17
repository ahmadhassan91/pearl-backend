import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from './hooks/useAuth';
import Layout from './components/Layout';
import LoginPage from './pages/LoginPage';
import RiskListPage from './pages/RiskListPage';
import SiteDashboardPage from './pages/SiteDashboardPage';
import EquityPage from './pages/EquityPage';
import ReportingAssistantPage from './pages/ReportingAssistantPage';
import ResourcesPage from './pages/ResourcesPage';
import AlertCenterPage from './pages/AlertCenterPage';

function App() {
    const { isAuthenticated } = useAuth();

    if (!isAuthenticated) {
        return <LoginPage />;
    }

    return (
        <Layout>
            <Routes>
                <Route path="/" element={<Navigate to="/risk-list" replace />} />
                <Route path="/risk-list" element={<RiskListPage />} />
                <Route path="/dashboard" element={<SiteDashboardPage />} />
                <Route path="/alerts" element={<AlertCenterPage />} />
                <Route path="/equity" element={<EquityPage />} />
                <Route path="/reporting-assistant" element={<ReportingAssistantPage />} />
                <Route path="/resources" element={<ResourcesPage />} />
                <Route path="*" element={<Navigate to="/risk-list" replace />} />
            </Routes>
        </Layout>
    );
}

export default App;
