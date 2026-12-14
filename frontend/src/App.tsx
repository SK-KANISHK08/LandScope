import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ProjectProvider } from './context/ProjectContext';
import { AppShell } from './components/layout/AppShell';
import { LoginPage } from './pages/LoginPage';
import { DashboardPage } from './pages/DashboardPage';
import { ProjectsPage } from './pages/ProjectsPage';
import { UserManagementPage } from './pages/UserManagementPage';
import { DocumentInvestigationPage } from './pages/DocumentInvestigationPage';
import { LandIntelligencePage } from './pages/LandIntelligencePage';
import { GisMapPage } from './pages/GisMapPage';
import { RouteSimulatorPage } from './pages/RouteSimulatorPage';
import { RiskIntelligencePage } from './pages/RiskIntelligencePage';
import { SocialImpactPage } from './pages/SocialImpactPage';
import { EnvironmentalAnalysisPage } from './pages/EnvironmentalAnalysisPage';
import { DepartmentReviewsPage } from './pages/DepartmentReviewsPage';
import { RecommendationsPage } from './pages/RecommendationsPage';
import { ReportsPage } from './pages/ReportsPage';
import { NotificationsPage } from './pages/NotificationsPage';
import { SettingsPage } from './pages/SettingsPage';
const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-8 text-center text-sm text-slate-500">Verifying session...</div>;
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

const ModulePendingNotice: React.FC<{ title: string; phase: string }> = ({ title, phase }) => (
  <div className="bg-white border border-slate-200 rounded-lg p-6">
    <h2 className="text-base font-bold text-slate-900">{title}</h2>
    <p className="text-xs text-slate-600 mt-1">
      Database schema and navigation route active. Full module implementation builds next in <strong>{phase}</strong>.
    </p>
  </div>
);

export function App() {
  return (
    <AuthProvider>
      <ProjectProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route
              path="/"
              element={
                <ProtectedRoute>
                  <AppShell />
                </ProtectedRoute>
              }
            >
              <Route index element={<Navigate to="/dashboard" replace />} />
              <Route path="dashboard" element={<DashboardPage />} />
              <Route path="projects" element={<ProjectsPage />} />
              <Route path="documents" element={<ModulePendingNotice title="Document Investigation & OCR" phase="Phase 2" />} />
              <Route path="land-intelligence" element={<ModulePendingNotice title="Land Record Relationship Graph" phase="Phase 3" />} />
              <Route path="gis-map" element={<ModulePendingNotice title="Interactive Spatial GIS Map" phase="Phase 3" />} />
              <Route path="route-simulator" element={<ModulePendingNotice title="Corridor Routing & Scenario Simulator" phase="Phase 4" />} />
              <Route path="risk-intelligence" element={<ModulePendingNotice title="Explainable Acquisition Risk Engine" phase="Phase 5" />} />
              <Route path="social-impact" element={<ModulePendingNotice title="Social & Livelihood Impact" phase="Phase 5" />} />
              <Route path="environmental" element={<ModulePendingNotice title="Environmental & Ecological Overlay" phase="Phase 5" />} />
              <Route path="department-reviews" element={<ModulePendingNotice title="15-Department Review Workflow" phase="Phase 6" />} />
              <Route path="recommendations" element={<ModulePendingNotice title="Decision-Support Recommendations" phase="Phase 6" />} />
              <Route path="reports" element={<ModulePendingNotice title="PDF Decision-Support Reports" phase="Phase 6" />} />
              <Route path="notifications" element={<ModulePendingNotice title="Notifications Center" phase="Phase 6" />} />
              <Route path="users" element={<UserManagementPage />} />
              <Route path="settings" element={<ModulePendingNotice title="System & Environment Settings" phase="Phase 7" />} />
              <Route path="documents" element={<DocumentInvestigationPage />} />
              <Route path="land-intelligence" element={<LandIntelligencePage />} />
              <Route path="route-simulator" element={<RouteSimulatorPage />} />
              <Route path="gis-map" element={<GisMapPage />} />
              <Route path="risk-intelligence" element={<RiskIntelligencePage />} />
              <Route path="social-impact" element={<SocialImpactPage />} />
              <Route path="environmental" element={<EnvironmentalAnalysisPage />} />
              <Route path="department-reviews" element={<DepartmentReviewsPage />} />
              <Route path="settings" element={<SettingsPage />} />
<Route path="recommendations" element={<RecommendationsPage />} />
<Route path="reports" element={<ReportsPage />} />
<Route path="notifications" element={<NotificationsPage />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </ProjectProvider>
    </AuthProvider>
  );
}

export default App;