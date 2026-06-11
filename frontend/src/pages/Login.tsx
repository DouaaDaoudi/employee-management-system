import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import api from "../api/axios";
import { User } from "../types";
import { setCurrentUser, setToken } from "../utils/auth";

const FEATURES = [
  { icon: "◈", label: "Project Tracking" },
  { icon: "◉", label: "Budget Management" },
  { icon: "◎", label: "Team Collaboration" },
  { icon: "⬡", label: "Dependency Management" },
];

function NetworkBackground() {
  return (
    <svg
      className="login-network-svg"
      viewBox="0 0 600 700"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      {/* grid dots */}
      {Array.from({ length: 10 }).map((_, row) =>
        Array.from({ length: 8 }).map((_, col) => (
          <circle
            key={`d-${row}-${col}`}
            cx={col * 75 + 20}
            cy={row * 75 + 20}
            r="1.5"
            fill="rgba(46,230,214,0.18)"
          />
        ))
      )}
      {/* flowing connector lines */}
      <line x1="20" y1="95" x2="170" y2="245" stroke="rgba(46,230,214,0.12)" strokeWidth="1" />
      <line x1="170" y1="245" x2="320" y2="170" stroke="rgba(27,181,232,0.14)" strokeWidth="1" />
      <line x1="320" y1="170" x2="470" y2="320" stroke="rgba(46,230,214,0.12)" strokeWidth="1" />
      <line x1="95" y1="395" x2="245" y2="320" stroke="rgba(27,181,232,0.10)" strokeWidth="1" />
      <line x1="245" y1="320" x2="395" y2="470" stroke="rgba(46,230,214,0.12)" strokeWidth="1" />
      <line x1="395" y1="470" x2="545" y2="395" stroke="rgba(27,181,232,0.10)" strokeWidth="1" />
      <line x1="170" y1="545" x2="320" y2="470" stroke="rgba(46,230,214,0.08)" strokeWidth="1" />
      <line x1="320" y1="470" x2="395" y2="620" stroke="rgba(27,181,232,0.08)" strokeWidth="1" />
      {/* accent nodes */}
      <circle cx="170" cy="245" r="5" fill="rgba(46,230,214,0.35)" />
      <circle cx="320" cy="170" r="4" fill="rgba(27,181,232,0.3)" />
      <circle cx="470" cy="320" r="5" fill="rgba(46,230,214,0.3)" />
      <circle cx="245" cy="320" r="4" fill="rgba(27,181,232,0.25)" />
      <circle cx="395" cy="470" r="5" fill="rgba(46,230,214,0.28)" />
      <circle cx="545" cy="395" r="3.5" fill="rgba(27,181,232,0.22)" />
      {/* large ambient rings */}
      <circle cx="300" cy="350" r="220" stroke="rgba(46,230,214,0.05)" strokeWidth="60" />
      <circle cx="300" cy="350" r="120" stroke="rgba(27,181,232,0.06)" strokeWidth="40" />
    </svg>
  );
}

export function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      const response = await api.post("/auth/login", { email, password });
      setToken(response.data.access_token);
      const me = await api.get<User>("/auth/me");
      setCurrentUser(me.data);
      navigate("/");
    } catch {
      setError("Invalid email or password. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-root">
      <div className="login-left">
        <NetworkBackground />

        <div className="login-left-content">
          {/* Logo */}
          <div className="login-logo-row">
            <svg width="42" height="42" viewBox="0 0 34 34" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
              <circle cx="17" cy="17" r="17" fill="#0d1a2e" />
              <circle cx="17" cy="17" r="16" stroke="rgba(46,230,214,0.3)" strokeWidth="1" />
              <circle cx="9" cy="22" r="2.8" fill="#2ee6d6" />
              <circle cx="17" cy="10" r="2.8" fill="#2ee6d6" />
              <circle cx="25" cy="22" r="2.8" fill="#2ee6d6" />
              <circle cx="17" cy="22" r="2" fill="#1bb5e8" />
              <line x1="9" y1="22" x2="17" y2="10" stroke="#2ee6d6" strokeWidth="1.4" strokeLinecap="round" />
              <line x1="17" y1="10" x2="25" y2="22" stroke="#2ee6d6" strokeWidth="1.4" strokeLinecap="round" />
              <line x1="9" y1="22" x2="17" y2="22" stroke="#1bb5e8" strokeWidth="1.2" strokeLinecap="round" strokeDasharray="2 1.5" />
              <line x1="17" y1="22" x2="25" y2="22" stroke="#1bb5e8" strokeWidth="1.2" strokeLinecap="round" strokeDasharray="2 1.5" />
            </svg>
            <span className="login-logo-name">ACME Inc</span>
          </div>

          {/* Hero text */}
          <div className="login-hero">
            <h1 className="login-hero-title">ACME Inc</h1>
            <p className="login-hero-product">Project Management Platform</p>
            <p className="login-hero-sub">Connected teams. Better delivery.</p>
          </div>

          {/* Feature bullets */}
          <ul className="login-features">
            {FEATURES.map((feature) => (
              <li key={feature.label} className="login-feature-item">
                <span className="login-feature-icon">{feature.icon}</span>
                <span>{feature.label}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="login-right">
        <div className="login-card">
          <div className="login-card-header">
            <h2 className="login-card-title">Welcome to ACME Inc</h2>
            <p className="login-card-sub">Sign in to access the Project Management Platform.</p>
          </div>

          <form className="form" onSubmit={submit}>
            <label className="login-label">
              <span className="login-label-text">Email address</span>
              <input
                className="input"
                placeholder="you@acme.com"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                autoComplete="username"
              />
            </label>

            <label className="login-label">
              <div className="login-label-row">
                <span className="login-label-text">Password</span>
                <button type="button" className="login-forgot">Forgot password?</button>
              </div>
              <input
                className="input"
                placeholder="••••••••"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                autoComplete="current-password"
              />
            </label>

            {error && <div className="warning">{error}</div>}

            <button className="btn btn-primary login-submit" type="submit" disabled={loading}>
              {loading ? "Signing in…" : "Sign in"}
            </button>
          </form>

          <p className="login-footer-text muted">
            No account?{" "}
            <Link to="/register" style={{ color: "var(--accent)" }}>
              Register here
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
