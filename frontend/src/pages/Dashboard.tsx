import { FormEvent, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Bar,
  BarChart,
  Cell,
  CartesianGrid,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Activity, AlertTriangle, Briefcase, DollarSign, ListChecks, PlusCircle } from "lucide-react";

import api from "../api/axios";
import { KpiCard } from "../components/KpiCard";
import { Modal } from "../components/Modal";
import {
  BlockedDependenciesWidget,
  DashboardCharts,
  DashboardSummary,
  Project,
  RecentActivity,
  Task,
  UpcomingDeadlines,
  User,
} from "../types";
import { getCurrentUser, setCurrentUser } from "../utils/auth";

type ModalType = "project" | "task" | "budget" | "assignment" | "user" | null;

export function DashboardPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [charts, setCharts] = useState<DashboardCharts | null>(null);
  const [activity, setActivity] = useState<RecentActivity[]>([]);
  const [deadlines, setDeadlines] = useState<UpcomingDeadlines>({ projects: [], tasks: [] });
  const [riskProjects, setRiskProjects] = useState<Array<{ id: string; name: string; status: string; due_date: string | null }>>([]);
  const [user, setUser] = useState<User | null>(getCurrentUser());
  const [employees, setEmployees] = useState<User[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [blockedWidget, setBlockedWidget] = useState<BlockedDependenciesWidget | null>(null);
  const [openModal, setOpenModal] = useState<ModalType>(null);

  const [projectName, setProjectName] = useState("");
  const [taskTitle, setTaskTitle] = useState("");
  const [taskProjectId, setTaskProjectId] = useState("");
  const [taskEmployeeId, setTaskEmployeeId] = useState("");
  const [taskBlockedByTaskId, setTaskBlockedByTaskId] = useState("");
  const [taskDependencyNote, setTaskDependencyNote] = useState("");
  const [budgetProjectId, setBudgetProjectId] = useState("");
  const [budgetAmount, setBudgetAmount] = useState(0);
  const [budgetSpent, setBudgetSpent] = useState(0);
  const [budgetCategory, setBudgetCategory] = useState("");
  const [assignProjectId, setAssignProjectId] = useState("");
  const [assignEmployeeId, setAssignEmployeeId] = useState("");
  const [assignRole, setAssignRole] = useState("contributor");
  const [newUserName, setNewUserName] = useState("");
  const [newUserEmail, setNewUserEmail] = useState("");
  const [newUserPassword, setNewUserPassword] = useState("");
  const [newUserRole, setNewUserRole] = useState<User["role"]>("employee");

  const navigate = useNavigate();

  const load = async () => {
    const [
      meResponse,
      summaryResponse,
      chartsResponse,
      activityResponse,
      deadlinesResponse,
      riskResponse,
      userResponse,
      projectResponse,
      taskResponse,
      blockedWidgetResponse,
    ] = await Promise.all([
      api.get<User>("/auth/me"),
      api.get<DashboardSummary>("/dashboard/summary"),
      api.get<DashboardCharts>("/dashboard/charts"),
      api.get<RecentActivity[]>("/dashboard/recent-activity"),
      api.get<UpcomingDeadlines>("/dashboard/upcoming-deadlines"),
      api.get<Array<{ id: string; name: string; status: string; due_date: string | null }>>("/dashboard/at-risk"),
      api.get<User[]>("/users"),
      api.get<Project[]>("/projects"),
      api.get<Task[]>("/tasks"),
      api.get<BlockedDependenciesWidget>("/dashboard/blocked-dependencies"),
    ]);

    setCurrentUser(meResponse.data);
    setUser(meResponse.data);
    setSummary(summaryResponse.data);
    setCharts(chartsResponse.data);
    setActivity(activityResponse.data);
    setDeadlines(deadlinesResponse.data);
    setRiskProjects(riskResponse.data);
    setEmployees(userResponse.data.filter((item) => item.role === "employee"));
    setProjects(projectResponse.data);
    setTasks(taskResponse.data);
    setBlockedWidget(blockedWidgetResponse.data);
  };

  useEffect(() => {
    load();
  }, []);

  const cards = useMemo(() => {
    if (!summary) {
      return [];
    }
    if (summary.role === "admin") {
      return [
        { title: "Total Users", value: summary.total_users ?? 0, icon: <Briefcase size={18} /> },
        { title: "Total Projects", value: summary.total_projects ?? 0, icon: <ListChecks size={18} /> },
        { title: "Blocked", value: summary.blocked_projects ?? 0, icon: <AlertTriangle size={18} /> },
        { title: "Budget", value: `$${(summary.total_budget ?? 0).toFixed(0)}`, icon: <DollarSign size={18} /> },
      ];
    }
    if (summary.role === "project_manager") {
      return [
        { title: "My Projects", value: summary.my_projects ?? 0, icon: <Briefcase size={18} /> },
        { title: "Completed", value: summary.completed_projects ?? 0, icon: <ListChecks size={18} /> },
        { title: "Overdue", value: summary.overdue_projects ?? 0, icon: <AlertTriangle size={18} /> },
        { title: "Budget Spent", value: `$${(summary.budget_spent ?? 0).toFixed(0)}`, icon: <DollarSign size={18} /> },
      ];
    }
    return [
      { title: "My Tasks", value: summary.my_tasks ?? 0, icon: <ListChecks size={18} /> },
      { title: "Due Soon", value: summary.tasks_due_soon ?? 0, icon: <Activity size={18} /> },
      { title: "Overdue", value: summary.overdue_tasks ?? 0, icon: <AlertTriangle size={18} /> },
      { title: "Completed", value: summary.completed_tasks ?? 0, icon: <Briefcase size={18} /> },
    ];
  }, [summary]);

  if (!summary || !charts || !user) {
    return <section className="card">Loading dashboard...</section>;
  }

  const statusColors: Record<string, string> = {
    completed: "#43d69a",
    in_progress: "#1bb5e8",
    not_started: "#8f8fc6",
    blocked: "#ff5d7c",
    at_risk: "#ffb347",
    overdue: "#b3203f",
  };
  const statusTotal = charts.project_status.reduce((acc, item) => acc + item.value, 0);

  const canManage = user.role === "admin" || user.role === "project_manager";

  const submitCreateProject = async (event: FormEvent) => {
    event.preventDefault();
    await api.post("/projects", { name: projectName, description: "", progress: 0, status: "not_started", depends_on: [] });
    setProjectName("");
    setOpenModal(null);
    load();
  };

  const submitCreateTask = async (event: FormEvent) => {
    event.preventDefault();
    const blocker = tasks.find((item) => item.id === taskBlockedByTaskId);
    await api.post("/tasks", {
      project_id: taskProjectId,
      title: taskTitle,
      description: "",
      status: blocker ? "blocked" : "todo",
      priority: "medium",
      assigned_to: taskEmployeeId || null,
      due_date: null,
      blocked_by_task_id: taskBlockedByTaskId || null,
      blocked_by_project_id: blocker?.project_id || null,
      dependency_note: taskDependencyNote || null,
    });
    setTaskTitle("");
    setTaskProjectId("");
    setTaskEmployeeId("");
    setTaskBlockedByTaskId("");
    setTaskDependencyNote("");
    setOpenModal(null);
    load();
  };

  const submitCreateBudget = async (event: FormEvent) => {
    event.preventDefault();
    await api.post("/budgets", {
      project_id: budgetProjectId,
      amount: budgetAmount,
      spent: budgetSpent,
      category: budgetCategory,
    });
    setBudgetProjectId("");
    setBudgetAmount(0);
    setBudgetSpent(0);
    setBudgetCategory("");
    setOpenModal(null);
    load();
  };

  const submitAssign = async (event: FormEvent) => {
    event.preventDefault();
    await api.post("/assignments", {
      user_id: assignEmployeeId,
      project_id: assignProjectId,
      role: assignRole,
      task_id: null,
    });
    setAssignProjectId("");
    setAssignEmployeeId("");
    setAssignRole("contributor");
    setOpenModal(null);
    load();
  };

  const submitCreateUser = async (event: FormEvent) => {
    event.preventDefault();
    await api.post("/users", {
      name: newUserName,
      email: newUserEmail,
      password: newUserPassword,
      role: newUserRole,
    });
    setNewUserName("");
    setNewUserEmail("");
    setNewUserPassword("");
    setNewUserRole("employee");
    setOpenModal(null);
    load();
  };

  return (
    <section className="grid" style={{ gap: "1rem" }}>
      <article className="hero card">
        <h1>
          {user.role === "admin" && "ACME Inc Executive Dashboard"}
          {user.role === "project_manager" && "Project Delivery Dashboard"}
          {user.role === "employee" && "My Work Dashboard"}
        </h1>
        <p className="muted">
          {user.role === "admin" && `Organisation-wide performance and delivery overview, ${user.name}.`}
          {user.role === "project_manager" && `Project health and delivery insights for ${user.name}.`}
          {user.role === "employee" && `Your tasks, deadlines and workload, ${user.name}.`}
        </p>
        <div className="row" style={{ marginTop: "0.5rem" }}>
          {canManage && <button className="btn btn-primary" onClick={() => setOpenModal("project")}>Create Project</button>}
          {canManage && <button className="btn btn-secondary" onClick={() => setOpenModal("task")}>Add Task</button>}
          {canManage && <button className="btn btn-secondary" onClick={() => setOpenModal("budget")}>Add Budget</button>}
          {canManage && <button className="btn btn-secondary" onClick={() => setOpenModal("assignment")}>Assign Employee</button>}
          {user.role === "admin" && <button className="btn btn-secondary" onClick={() => setOpenModal("user")}>Create User</button>}
          <button className="btn btn-secondary" onClick={() => navigate("/projects")}>Open Projects</button>
        </div>
      </article>

      <div className="grid grid-cols-3">
        {cards.map((item) => (
          <KpiCard key={item.title} title={item.title} value={item.value} icon={item.icon} />
        ))}
      </div>

      <div className="grid grid-cols-2">
        <article className="card">
          <h3>Project Status</h3>
          <div style={{ width: "100%", height: 260 }}>
            <ResponsiveContainer>
              <PieChart>
                <Pie data={charts.project_status} dataKey="value" nameKey="name" outerRadius={90}>
                  {charts.project_status.map((entry) => (
                    <Cell key={entry.name} fill={statusColors[entry.name] || "#2ee6d6"} />
                  ))}
                </Pie>
                <Tooltip
                  formatter={(value: number, name: string) => {
                    const percentage = statusTotal > 0 ? ((value / statusTotal) * 100).toFixed(1) : "0.0";
                    return [`${value} (${percentage}%)`, name.replace("_", " ")];
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="list" style={{ marginTop: "0.5rem" }}>
            {charts.project_status.map((item) => (
              <div className="row" key={item.name} style={{ justifyContent: "space-between" }}>
                <span className="row" style={{ alignItems: "center" }}>
                  <span
                    style={{
                      width: 10,
                      height: 10,
                      borderRadius: "50%",
                      display: "inline-block",
                      background: statusColors[item.name] || "#2ee6d6",
                    }}
                  />
                  {item.name.replace("_", " ")}
                </span>
                <strong>{item.value}</strong>
              </div>
            ))}
          </div>
        </article>

        <article className="card">
          <h3>Budget Overview</h3>
          <div style={{ width: "100%", height: 260 }}>
            <ResponsiveContainer>
              <BarChart data={charts.budget}>
                <CartesianGrid strokeDasharray="3 3" stroke="#39437e" />
                <XAxis dataKey="name" stroke="#9da7d4" />
                <YAxis stroke="#9da7d4" />
                <Tooltip />
                <Bar dataKey="value" fill="#2ee6d6" radius={8} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>

        <article className="card">
          <h3>Task Workload by Employee</h3>
          <div style={{ width: "100%", height: 260 }}>
            <ResponsiveContainer>
              <BarChart data={charts.workload}>
                <CartesianGrid strokeDasharray="3 3" stroke="#39437e" />
                <XAxis dataKey="name" stroke="#9da7d4" />
                <YAxis stroke="#9da7d4" />
                <Tooltip />
                <Bar dataKey="tasks" fill="#1bb5e8" radius={8} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>

        <article className="card">
          <h3>Project Progress</h3>
          <div style={{ width: "100%", height: 260 }}>
            <ResponsiveContainer>
              <BarChart data={charts.project_progress}>
                <CartesianGrid strokeDasharray="3 3" stroke="#39437e" />
                <XAxis dataKey="name" stroke="#9da7d4" />
                <YAxis domain={[0, 100]} stroke="#9da7d4" />
                <Tooltip />
                <Bar dataKey="progress" fill="#43d69a" radius={8} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>
      </div>

      <div className="grid grid-cols-2">
        <article className="card">
          <h3>Recent Activity</h3>
          <div className="list">
            {activity.map((item, index) => (
              <div key={`${item.type}-${index}`} className="row" style={{ justifyContent: "space-between" }}>
                <span>{item.label}</span>
                <span className="muted">{item.timestamp ? new Date(item.timestamp).toLocaleString() : "-"}</span>
              </div>
            ))}
          </div>
        </article>

        <article className="card">
          <h3>Upcoming Deadlines</h3>
          <div className="list">
            {deadlines.projects.map((project) => (
              <div className="row" key={project.id} style={{ justifyContent: "space-between" }}>
                <span>{project.name}</span>
                <span className="muted">{project.due_date ? new Date(project.due_date).toLocaleDateString() : "N/A"}</span>
              </div>
            ))}
            {deadlines.tasks.map((task) => (
              <div className="row" key={task.id} style={{ justifyContent: "space-between" }}>
                <span>{task.title}</span>
                <span className="muted">{task.due_date ? new Date(task.due_date).toLocaleDateString() : "N/A"}</span>
              </div>
            ))}
          </div>
        </article>

        <article className="card">
          <h3>Blocked Dependencies</h3>
          <p className="muted">Total blocked tasks: {blockedWidget?.total_blocked_tasks ?? 0}</p>
          <div className="list">
            {(blockedWidget?.top_blocked_tasks || []).map((item) => (
              <div key={item.task_id} className="task-item">
                <strong>{item.task_name}</strong>
                <p className="muted">Waiting on: {item.blocked_by_task_name}</p>
                <p className="muted">From project: {item.blocked_by_project_name}</p>
                <span className={`badge badge-${item.blocker_status}`}>{item.blocker_status}</span>
              </div>
            ))}
            {(blockedWidget?.top_blocked_tasks.length || 0) === 0 && <p className="muted">No blocked dependencies right now.</p>}
          </div>
        </article>
      </div>

      <article className="card">
        <h3>At Risk / Blocked Projects</h3>
        <div className="list">
          {riskProjects.map((project) => (
            <div key={project.id} className="row" style={{ justifyContent: "space-between" }}>
              <span>{project.name}</span>
              <span className={`badge badge-${project.status}`}>{project.status}</span>
            </div>
          ))}
        </div>
      </article>

      <Modal open={openModal === "project"} title="Create Project" onClose={() => setOpenModal(null)}>
        <form className="form" onSubmit={submitCreateProject}>
          <input className="input" placeholder="Project name" value={projectName} onChange={(event) => setProjectName(event.target.value)} required />
          <button className="btn btn-primary" type="submit">Save Project</button>
        </form>
      </Modal>

      <Modal open={openModal === "task"} title="Add Task" onClose={() => setOpenModal(null)}>
        <form className="form" onSubmit={submitCreateTask}>
          <select className="select" value={taskProjectId} onChange={(event) => setTaskProjectId(event.target.value)} required>
            <option value="">Select project</option>
            {projects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}
          </select>
          <input className="input" placeholder="Task title" value={taskTitle} onChange={(event) => setTaskTitle(event.target.value)} required />
          <select className="select" value={taskEmployeeId} onChange={(event) => setTaskEmployeeId(event.target.value)}>
            <option value="">Assign employee</option>
            {employees.map((employee) => <option key={employee.id} value={employee.id}>{employee.name}</option>)}
          </select>
          <select className="select" value={taskBlockedByTaskId} onChange={(event) => setTaskBlockedByTaskId(event.target.value)}>
            <option value="">No blocker</option>
            {tasks.map((task) => <option key={task.id} value={task.id}>{task.title} ({task.project_name})</option>)}
          </select>
          <input className="input" placeholder="Dependency note (optional)" value={taskDependencyNote} onChange={(event) => setTaskDependencyNote(event.target.value)} />
          <button className="btn btn-primary" type="submit">Save Task</button>
        </form>
      </Modal>

      <Modal open={openModal === "budget"} title="Add Budget" onClose={() => setOpenModal(null)}>
        <form className="form" onSubmit={submitCreateBudget}>
          <select className="select" value={budgetProjectId} onChange={(event) => setBudgetProjectId(event.target.value)} required>
            <option value="">Select project</option>
            {projects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}
          </select>
          <input className="input" type="number" min="0" placeholder="Amount" value={budgetAmount} onChange={(event) => setBudgetAmount(Number(event.target.value))} required />
          <input className="input" type="number" min="0" placeholder="Spent" value={budgetSpent} onChange={(event) => setBudgetSpent(Number(event.target.value))} required />
          <input className="input" placeholder="Category" value={budgetCategory} onChange={(event) => setBudgetCategory(event.target.value)} required />
          <button className="btn btn-primary" type="submit">Save Budget</button>
        </form>
      </Modal>

      <Modal open={openModal === "assignment"} title="Assign Employee" onClose={() => setOpenModal(null)}>
        <form className="form" onSubmit={submitAssign}>
          <select className="select" value={assignProjectId} onChange={(event) => setAssignProjectId(event.target.value)} required>
            <option value="">Select project</option>
            {projects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}
          </select>
          <select className="select" value={assignEmployeeId} onChange={(event) => setAssignEmployeeId(event.target.value)} required>
            <option value="">Select employee</option>
            {employees.map((employee) => <option key={employee.id} value={employee.id}>{employee.name}</option>)}
          </select>
          <input className="input" placeholder="Role in project" value={assignRole} onChange={(event) => setAssignRole(event.target.value)} />
          <button className="btn btn-primary" type="submit">Save Assignment</button>
        </form>
      </Modal>

      <Modal open={openModal === "user"} title="Create User" onClose={() => setOpenModal(null)}>
        <form className="form" onSubmit={submitCreateUser}>
          <input className="input" placeholder="Name" value={newUserName} onChange={(event) => setNewUserName(event.target.value)} required />
          <input className="input" type="email" placeholder="Email" value={newUserEmail} onChange={(event) => setNewUserEmail(event.target.value)} required />
          <input className="input" type="password" placeholder="Password" value={newUserPassword} onChange={(event) => setNewUserPassword(event.target.value)} required />
          <select className="select" value={newUserRole} onChange={(event) => setNewUserRole(event.target.value as User["role"])}>
            <option value="admin">Admin</option>
            <option value="project_manager">Project Manager</option>
            <option value="employee">Employee</option>
          </select>
          <button className="btn btn-primary" type="submit">Save User</button>
        </form>
      </Modal>
    </section>
  );
}
