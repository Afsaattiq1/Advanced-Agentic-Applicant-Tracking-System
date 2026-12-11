import React, { useEffect } from "react";
import { BrowserRouter, Route, Routes, useNavigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { applyTheme, useAppStore } from "./store/useAppStore";
import { AppLayout } from "./layouts/AppLayout";
import { LoginPage } from "./pages/LoginPage";
import { RegisterPage } from "./pages/RegisterPage";
import { WelcomePage } from "./pages/WelcomePage";
import { DashboardPage } from "./pages/DashboardPage";
import { JobsPage } from "./pages/JobsPage";
import { JobEditorPage } from "./pages/JobEditorPage";
import { ResumeUploadPage } from "./pages/ResumeUploadPage";
import { ProcessingStatusPage } from "./pages/ProcessingStatusPage";
import { RankedShortlistPage } from "./pages/RankedShortlistPage";
import { CandidateSearchPage } from "./pages/CandidateSearchPage";
import { CandidateProfilePage } from "./pages/CandidateProfilePage";
import { ShortlistPage } from "./pages/ShortlistPage";
import { AgentTracePage } from "./pages/AgentTracePage";
import { RetrievalInspectorPage } from "./pages/RetrievalInspectorPage";
import { ApprovalCenterPage } from "./pages/ApprovalCenterPage";
import { AdminSettingsPage } from "./pages/AdminSettingsPage";
import { ModelRegistryPage } from "./pages/ModelRegistryPage";
import { EvaluationPage } from "./pages/EvaluationPage";
import { ForbiddenPage, NotFoundPage, ProtectedRoute } from "./pages/UtilityPages";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 15_000,
    },
  },
});

const ReloadToWelcome: React.FC = () => {
  const navigate = useNavigate();
  useEffect(() => {
    if (window.location.pathname !== "/") {
      navigate("/", { replace: true });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  return null;
};

export const App: React.FC = () => {
  const theme = useAppStore((s) => s.theme);

  useEffect(() => {
    applyTheme(theme);
  }, [theme]);

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <ReloadToWelcome />
        <Routes>
          <Route path="/" element={<WelcomePage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/403" element={<ForbiddenPage />} />

          <Route
            element={
              <ProtectedRoute>
                <AppLayout />
              </ProtectedRoute>
            }
          >
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/jobs" element={<JobsPage />} />
            <Route path="/jobs/new" element={<JobEditorPage />} />
            <Route path="/jobs/:id/edit" element={<JobEditorPage />} />
            <Route path="/resumes/upload" element={<ResumeUploadPage />} />
            <Route path="/jobs/:id/resumes/upload" element={<ResumeUploadPage />} />
            <Route path="/jobs/:id/processing" element={<ProcessingStatusPage />} />
            <Route path="/jobs/:id/rankings/:runId" element={<RankedShortlistPage />} />
            <Route path="/jobs/:id/shortlist" element={<ShortlistPage />} />
            <Route path="/candidates" element={<CandidateSearchPage />} />
            <Route path="/candidates/:id" element={<CandidateProfilePage />} />
            <Route path="/runs/:runId/trace" element={<AgentTracePage />} />
            <Route path="/runs/:runId/retrieval" element={<RetrievalInspectorPage />} />
            <Route path="/approvals" element={<ApprovalCenterPage />} />
            <Route path="/models" element={<ModelRegistryPage />} />
            <Route path="/evaluation" element={<EvaluationPage />} />
            <Route path="/admin" element={<AdminSettingsPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
};

export default App;
