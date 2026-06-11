import { useEffect, useMemo, useState } from "react";
import { useParams } from "react-router-dom";

import api from "../api/axios";
import { DependencyWarning } from "../components/DependencyWarning";
import { ProgressBar } from "../components/ProgressBar";
import { StatusBadge } from "../components/StatusBadge";
import { Assignment, Budget, DependencyInfo, Project, Task, User } from "../types";
import { getCurrentUser } from "../utils/auth";

export function ProjectDetailsPage() {
  const { id } = useParams();
  const [project, setProject] = useState<Project | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [budgets, setBudgets] = useState<Budget[]>([]);
  const [assignments, setAssignments] = useState<Assignment[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [dependencies, setDependencies] = useState<DependencyInfo[]>([]);
  const [status, setStatus] = useState<Project["status"]>("not_started");
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState("");

  const currentUser = getCurrentUser();
  const canManageProject = currentUser?.role === "admin" || currentUser?.role === "project_manager";

  useEffect(() => {
    if (!id) {
      return;
    }

    const load = async () => {
      const [projectRes, tasksRes, budgetsRes, assignmentRes, usersRes, dependencyRes] = await Promise.all([
        api.get<Project>(`/projects/${id}`),
        api.get<Task[]>(`/tasks/project/${id}`),
        api.get<Budget[]>(`/budgets/project/${id}`),
        api.get<Assignment[]>(`/assignments/project/${id}`),
        api.get<User[]>("/users"),
        api.get<{ dependencies: DependencyInfo[] }>(`/projects/${id}/dependencies`),
      ]);

      setProject(projectRes.data);
      setStatus(projectRes.data.status);
      setProgress(projectRes.data.progress);
      setTasks(tasksRes.data);
      setBudgets(budgetsRes.data);
      setAssignments(assignmentRes.data);
      setUsers(usersRes.data);
      setDependencies(dependencyRes.data.dependencies);
    };

    load();
  }, [id]);

  const assignedUsers = useMemo(() => {
    const userMap = new Map(users.map((user) => [user.id, user]));
    const ids = new Set(assignments.map((assignment) => assignment.user_id));
    return Array.from(ids).map((uid) => userMap.get(uid)).filter(Boolean) as User[];
  }, [assignments, users]);

  const budgetSummary = useMemo(() => {
    return budgets.reduce(
      (acc, budget) => {
        acc.amount += budget.amount;
        acc.spent += budget.spent;
        return acc;
      },
      { amount: 0, spent: 0 }
    );
  }, [budgets]);

  if (!project) {
    return <section className="card">Loading project details...</section>;
  }

  const saveProjectUpdate = async () => {
    if (!id) {
      return;
    }
    setError("");
    try {
      const response = await api.put<Project>(`/projects/${id}`, {
        status,
        progress,
      });
      setProject(response.data);
      setStatus(response.data.status);
      setProgress(response.data.progress);
    } catch {
      setError("Could not save project updates.");
    }
  };

  return (
    <section className="grid" style={{ gap: "1rem" }}>
      <article className="card">
        <div className="row" style={{ justifyContent: "space-between" }}>
          <h1>{project.name}</h1>
          <StatusBadge status={project.status} />
        </div>
        <p className="muted">{project.description || "No description"}</p>
        <DependencyWarning blocked={project.is_blocked} count={project.blocking_dependencies.length} />
        <p className="muted">Progress: {project.progress}%</p>
        <ProgressBar value={project.progress} />
        <p className="muted">Start: {project.start_date ? new Date(project.start_date).toLocaleDateString() : "N/A"}</p>
        <p className="muted">Due: {project.due_date ? new Date(project.due_date).toLocaleDateString() : "N/A"}</p>
        <p className="muted">Manager: {project.assigned_manager_name || "Unassigned"}</p>
        <p className="muted">Employees: {project.assigned_employee_names.join(", ") || "None"}</p>
        {canManageProject && (
          <div className="form" style={{ marginTop: "0.75rem" }}>
            <h3>Update Progress</h3>
            <select className="select" value={status} onChange={(e) => setStatus(e.target.value as Project["status"])}>
              <option value="not_started">not_started</option>
              <option value="in_progress">in_progress</option>
              <option value="completed">completed</option>
              <option value="blocked">blocked</option>
              <option value="at_risk">at_risk</option>
              <option value="overdue">overdue</option>
            </select>
            <input
              className="input"
              type="number"
              min="0"
              max="100"
              value={progress}
              onChange={(e) => setProgress(Number(e.target.value))}
            />
            {error && <div className="warning">{error}</div>}
            <button className="btn btn-primary" onClick={saveProjectUpdate}>
              Save Updates
            </button>
          </div>
        )}
      </article>

      <article className="card">
        <h3>Dependency Map</h3>
        <div className="list">
          {dependencies.length === 0 && <p className="muted">No dependencies</p>}
          {dependencies.map((dep) => (
            <div key={dep.id} className="row" style={{ justifyContent: "space-between" }}>
              <span>{dep.is_completed ? "✅" : "⚠️"} {dep.name} - {dep.status.replace("_", " ")}</span>
              <span className={`badge badge-${dep.is_completed ? "completed" : "blocked"}`}>{dep.is_completed ? "completed" : "blocking"}</span>
            </div>
          ))}
          {project.blocking_dependency_names.length > 0 && (
            <div className="warning">Blocked by: {project.blocking_dependency_names.join(", ")}</div>
          )}
        </div>
      </article>

      <div className="grid grid-cols-2">
        <article className="card">
          <h3>Tasks ({tasks.length})</h3>
          <div className="list">
            {tasks.map((task) => (
              <div key={task.id} className="row" style={{ justifyContent: "space-between" }}>
                <span>{task.title}</span>
                <StatusBadge status={task.status} />
              </div>
            ))}
          </div>
        </article>

        <article className="card">
          <h3>Budget</h3>
          <p className="muted">Allocated: ${budgetSummary.amount.toFixed(2)}</p>
          <p className="muted">Spent: ${budgetSummary.spent.toFixed(2)}</p>
          <p className="muted">Remaining: ${(budgetSummary.amount - budgetSummary.spent).toFixed(2)}</p>
          <p className="muted">Spent Percentage: {project.budget_spent_percentage.toFixed(2)}%</p>
        </article>
      </div>

      <article className="card">
        <h3>Assigned Users</h3>
        {assignedUsers.length === 0 && <p className="muted">No users assigned yet.</p>}
        <div className="list">
          {assignedUsers.map((user) => (
            <div key={user.id} className="row" style={{ justifyContent: "space-between" }}>
              <span>{user.name}</span>
              <span className="muted">{user.role}</span>
            </div>
          ))}
        </div>
      </article>
    </section>
  );
}
