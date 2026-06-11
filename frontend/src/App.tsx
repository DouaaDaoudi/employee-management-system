import { Navigate, Route, Routes, useLocation } from "react-router-dom";

import { Navbar } from "./components/Navbar";
import { BudgetsPage } from "./pages/Budgets";
import { DashboardPage } from "./pages/Dashboard";
import { LoginPage } from "./pages/Login";
import { ProjectDetailsPage } from "./pages/ProjectDetails";
import { ProjectsPage } from "./pages/Projects";
import { RegisterPage } from "./pages/Register";
import { TasksPage } from "./pages/Tasks";
import { UsersPage } from "./pages/Users";
import { UserRole } from "./types";
import { getCurrentRole, getToken } from "./utils/auth";

function ProtectedRoute({ children, roles }: { children: JSX.Element; roles?: UserRole[] }) {
  const location = useLocation();
  const token = getToken();
  const role = getCurrentRole();

  if (!token) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (roles && role && !roles.includes(role)) {
    return <Navigate to="/" replace />;
  }

  return children;
}

function Layout({ children }: { children: JSX.Element }) {
  const location = useLocation();
  const hideNavbar = location.pathname === "/login" || location.pathname === "/register";

  return (
    <div className="app-shell">
      {!hideNavbar && <Navbar />}
      <main className="page-content">{children}</main>
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Layout><LoginPage /></Layout>} />
      <Route path="/register" element={<Layout><RegisterPage /></Layout>} />
      <Route
        path="/"
        element={
          <Layout>
            <ProtectedRoute>
              <DashboardPage />
            </ProtectedRoute>
          </Layout>
        }
      />
      <Route
        path="/projects"
        element={
          <Layout>
            <ProtectedRoute>
              <ProjectsPage />
            </ProtectedRoute>
          </Layout>
        }
      />
      <Route
        path="/projects/:id"
        element={
          <Layout>
            <ProtectedRoute>
              <ProjectDetailsPage />
            </ProtectedRoute>
          </Layout>
        }
      />
      <Route
        path="/tasks"
        element={
          <Layout>
            <ProtectedRoute>
              <TasksPage />
            </ProtectedRoute>
          </Layout>
        }
      />
      <Route
        path="/users"
        element={
          <Layout>
            <ProtectedRoute roles={["admin"]}>
              <UsersPage />
            </ProtectedRoute>
          </Layout>
        }
      />
      <Route
        path="/budgets"
        element={
          <Layout>
            <ProtectedRoute roles={["admin", "project_manager"]}>
              <BudgetsPage />
            </ProtectedRoute>
          </Layout>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
