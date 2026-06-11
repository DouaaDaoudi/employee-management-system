import { FormEvent, useEffect, useState } from "react";

import api from "../api/axios";
import { Modal } from "../components/Modal";
import { User } from "../types";

export function UsersPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<User["role"]>("employee");
  const [openCreateModal, setOpenCreateModal] = useState(false);

  const load = async () => {
    const response = await api.get<User[]>("/users");
    setUsers(response.data);
  };

  useEffect(() => {
    load();
  }, []);

  const createUser = async (event: FormEvent) => {
    event.preventDefault();
    await api.post("/users", { name, email, password, role });
    setName("");
    setEmail("");
    setPassword("");
    setRole("employee");
    setOpenCreateModal(false);
    load();
  };

  const updateRole = async (userId: string, nextRole: User["role"]) => {
    await api.put(`/users/${userId}`, { role: nextRole });
    load();
  };

  const deleteUser = async (userId: string) => {
    await api.delete(`/users/${userId}`);
    load();
  };

  return (
    <section className="grid" style={{ gap: "1rem" }}>
      <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
        <div>
          <h1>Users Management</h1>
          <p className="muted">Admin controls for user lifecycle and role assignment.</p>
        </div>
        <button className="btn btn-primary" onClick={() => setOpenCreateModal(true)}>Create User</button>
      </div>

      <div className="grid grid-cols-2">
        {users.map((user) => (
          <article key={user.id} className="card">
            <h3>{user.name}</h3>
            <p className="muted">{user.email}</p>
            <div className="row">
              <select className="select" value={user.role} onChange={(e) => updateRole(user.id, e.target.value as User["role"])}>
                <option value="admin">Admin</option>
                <option value="project_manager">Project Manager</option>
                <option value="employee">Employee</option>
              </select>
              <button className="btn btn-secondary" onClick={() => deleteUser(user.id)}>Delete</button>
            </div>
          </article>
        ))}
      </div>

      <Modal open={openCreateModal} title="Create User" onClose={() => setOpenCreateModal(false)}>
        <form className="form" onSubmit={createUser}>
          <input className="input" placeholder="Name" value={name} onChange={(e) => setName(e.target.value)} required />
          <input className="input" placeholder="Email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          <input className="input" placeholder="Password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          <select className="select" value={role} onChange={(e) => setRole(e.target.value as User["role"])}>
            <option value="admin">Admin</option>
            <option value="project_manager">Project Manager</option>
            <option value="employee">Employee</option>
          </select>
          <button className="btn btn-primary" type="submit">Create User</button>
        </form>
      </Modal>
    </section>
  );
}
