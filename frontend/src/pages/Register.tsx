import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import api from "../api/axios";
import { User } from "../types";
import { setCurrentUser, setToken } from "../utils/auth";

export function RegisterPage() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("employee");
  const [error, setError] = useState("");
  const navigate = useNavigate();

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    try {
      const response = await api.post("/auth/register", { name, email, password, role });
      setToken(response.data.access_token);
      const me = await api.get<User>("/auth/me");
      setCurrentUser(me.data);
      navigate("/");
    } catch {
      setError("Unable to register. Try another email.");
    }
  };

  return (
    <section className="form-wrap card">
      <h2>Create Account</h2>
      <p className="muted">Join your team workspace in under a minute.</p>
      <form className="form" onSubmit={submit}>
        <input className="input" placeholder="Name" value={name} onChange={(e) => setName(e.target.value)} required />
        <input className="input" placeholder="Email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        <input className="input" placeholder="Password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        <select className="select" value={role} onChange={(e) => setRole(e.target.value)}>
          <option value="employee">Employee</option>
          <option value="project_manager">Project Manager</option>
          <option value="admin">Admin</option>
        </select>
        {error && <div className="warning">{error}</div>}
        <button className="btn btn-primary" type="submit">Register</button>
      </form>
      <p className="muted">Already have an account? <Link to="/login" style={{ color: "var(--accent)" }}>Sign in</Link></p>
    </section>
  );
}
