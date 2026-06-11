import { NavLink, useNavigate } from "react-router-dom";

import { clearSession, getCurrentUser } from "../utils/auth";

const ROLE_LABELS: Record<string, string> = {
  admin: "Administrator",
  project_manager: "Project Manager",
  employee: "Employee",
};

function AcmeLogo() {
  return (
    <svg width="34" height="34" viewBox="0 0 34 34" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <circle cx="17" cy="17" r="17" fill="#0d1a2e" />
      <circle cx="17" cy="17" r="16" stroke="rgba(46,230,214,0.25)" strokeWidth="1" />
      {/* nodes */}
      <circle cx="9" cy="22" r="2.8" fill="#2ee6d6" />
      <circle cx="17" cy="10" r="2.8" fill="#2ee6d6" />
      <circle cx="25" cy="22" r="2.8" fill="#2ee6d6" />
      <circle cx="17" cy="22" r="2" fill="#1bb5e8" />
      {/* edges */}
      <line x1="9" y1="22" x2="17" y2="10" stroke="#2ee6d6" strokeWidth="1.4" strokeLinecap="round" />
      <line x1="17" y1="10" x2="25" y2="22" stroke="#2ee6d6" strokeWidth="1.4" strokeLinecap="round" />
      <line x1="9" y1="22" x2="17" y2="22" stroke="#1bb5e8" strokeWidth="1.2" strokeLinecap="round" strokeDasharray="2 1.5" />
      <line x1="17" y1="22" x2="25" y2="22" stroke="#1bb5e8" strokeWidth="1.2" strokeLinecap="round" strokeDasharray="2 1.5" />
    </svg>
  );
}

export function Navbar() {
  const navigate = useNavigate();
  const user = getCurrentUser();

  const logout = () => {
    clearSession();
    navigate("/login");
  };

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <div className="brand-block">
          <AcmeLogo />
          <div className="brand-text">
            <span className="brand-primary">ACME Inc</span>
            <span className="brand-sub">Project Management</span>
          </div>
        </div>

        <nav className="nav-links">
          <NavLink to="/" className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}>Dashboard</NavLink>
          <NavLink to="/projects" className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}>Projects</NavLink>
          <NavLink to="/tasks" className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}>Tasks</NavLink>
          {user?.role === "admin" && (
            <NavLink to="/users" className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}>Users</NavLink>
          )}
          {(user?.role === "admin" || user?.role === "project_manager") && (
            <NavLink to="/budgets" className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}>Budgets</NavLink>
          )}
        </nav>

        <div className="navbar-end">
          {user && (
            <div className="user-pill">
              <div className="user-avatar">{user.name.charAt(0).toUpperCase()}</div>
              <div className="user-info">
                <span className="user-name">{user.name}</span>
                <span className={`role-badge role-${user.role}`}>{ROLE_LABELS[user.role] ?? user.role}</span>
              </div>
            </div>
          )}
          <button className="btn btn-secondary" onClick={logout}>Sign out</button>
        </div>
      </div>
    </header>
  );
}
