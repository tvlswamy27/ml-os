import * as React from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { ToastProvider } from "./components/Toast";
import { MarketingShell } from "./layouts/MarketingShell";
import { AppShell } from "./layouts/AppShell";
import { AuthGuard } from "./components/AuthGuard";

// Page Views
import { Home } from "./pages/Home";
import { Features } from "./pages/Features";

import { About } from "./pages/About";
import { Login } from "./pages/Login";
import { Signup } from "./pages/Signup";
import { ForgotPassword } from "./pages/ForgotPassword";
import { ResetPassword } from "./pages/ResetPassword";
import { ProjectSelection } from "./pages/ProjectSelection";
import { Dataset } from "./pages/Dataset";
import { Analyze } from "./pages/Analyze";
import { Build } from "./pages/Build";
import { Evaluate } from "./pages/Evaluate";
import { Artifacts } from "./pages/Artifacts";
import { GuidePage } from "./pages/guide/GuidePage";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: false,
      refetchOnWindowFocus: false,
    },
  },
});

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <ToastProvider>
        <BrowserRouter>
        <Routes>
          {/* Public / Marketing Routes */}
          <Route
            path="/"
            element={
              <MarketingShell>
                <Home />
              </MarketingShell>
            }
          />
          <Route
            path="/features"
            element={
              <MarketingShell>
                <Features />
              </MarketingShell>
            }
          />
          <Route path="/how-it-works" element={<Navigate to="/#stage-1" replace />} />
          <Route
            path="/about"
            element={
              <MarketingShell>
                <About />
              </MarketingShell>
            }
          />

          {/* Auth Routes */}
          <Route
            path="/login"
            element={
              <MarketingShell>
                <Login />
              </MarketingShell>
            }
          />
          <Route
            path="/signup"
            element={
              <MarketingShell>
                <Signup />
              </MarketingShell>
            }
          />
          <Route
            path="/forgot-password"
            element={
              <MarketingShell>
                <ForgotPassword />
              </MarketingShell>
            }
          />
          <Route
            path="/reset-password"
            element={
              <MarketingShell>
                <ResetPassword />
              </MarketingShell>
            }
          />

          {/* Authenticated Workspace App Layouts */}
          <Route
            path="/workspace"
            element={
              <AuthGuard>
                <AppShell>
                  <ProjectSelection />
                </AppShell>
              </AuthGuard>
            }
          />
          <Route
            path="/workspace/dataset"
            element={
              <AuthGuard>
                <AppShell>
                  <Dataset />
                </AppShell>
              </AuthGuard>
            }
          />
          <Route
            path="/workspace/analyze"
            element={
              <AuthGuard>
                <AppShell>
                  <Analyze />
                </AppShell>
              </AuthGuard>
            }
          />
          <Route
            path="/workspace/build"
            element={
              <AuthGuard>
                <AppShell>
                  <Build />
                </AppShell>
              </AuthGuard>
            }
          />
          <Route
            path="/workspace/evaluate"
            element={
              <AuthGuard>
                <AppShell>
                  <Evaluate />
                </AppShell>
              </AuthGuard>
            }
          />
          <Route
            path="/workspace/artifacts"
            element={
              <AuthGuard>
                <AppShell>
                  <Artifacts />
                </AppShell>
              </AuthGuard>
            }
          />

          <Route
            path="/guide"
            element={
              <AuthGuard>
                <GuidePage />
              </AuthGuard>
            }
          />

          {/* Fallback redirects */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </ToastProvider>
    </QueryClientProvider>
  );
};
export default App;
