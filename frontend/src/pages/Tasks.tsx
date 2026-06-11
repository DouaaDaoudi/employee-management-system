import { FormEvent, useEffect, useMemo, useState } from "react";

import api from "../api/axios";
import { Modal } from "../components/Modal";
import { BlockedDependencyItem, Project, Task, TaskDependencyStatus, User } from "../types";
import { getCurrentUser } from "../utils/auth";

const columns: Array<{ key: Extract<Task["status"], "todo" | "in_progress" | "review" | "blocked" | "completed">; label: string }> = [
  { key: "todo", label: "Todo" },
  { key: "in_progress", label: "In Progress" },
  { key: "review", label: "Review" },
  { key: "blocked", label: "Blocked" },
  { key: "completed", label: "Completed" },
];

const DUE_SOON_DAYS = 3;

function isDueSoon(dueDate: string | null): boolean {
  if (!dueDate) {
    return false;
  }
  const now = new Date();
  const due = new Date(dueDate);
  const max = new Date(now);
  max.setDate(now.getDate() + DUE_SOON_DAYS);
  return due >= now && due <= max;
}

function isOverdue(dueDate: string | null): boolean {
  if (!dueDate) {
    return false;
  }
  return new Date(dueDate) < new Date();
}

export function TasksPage() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [employees, setEmployees] = useState<User[]>([]);
  const [blockedDependencies, setBlockedDependencies] = useState<BlockedDependencyItem[]>([]);

  const [projectId, setProjectId] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [assignedTo, setAssignedTo] = useState("");
  const [priority, setPriority] = useState<Task["priority"]>("medium");
  const [dueDate, setDueDate] = useState("");
  const [blockedByTaskId, setBlockedByTaskId] = useState("");
  const [dependencyNote, setDependencyNote] = useState("");
  const [openCreateModal, setOpenCreateModal] = useState(false);

  const [search, setSearch] = useState("");
  const [projectFilter, setProjectFilter] = useState("all");
  const [employeeFilter, setEmployeeFilter] = useState("all");
  const [priorityFilter, setPriorityFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [onlyBlocked, setOnlyBlocked] = useState(false);
  const [onlyDueSoon, setOnlyDueSoon] = useState(false);
  const [onlyOverdue, setOnlyOverdue] = useState(false);

  const [openCounts, setOpenCounts] = useState<Record<string, number>>({
    todo: 5,
    in_progress: 5,
    review: 5,
    blocked: 5,
    completed: 5,
  });

  const [selectedTask, setSelectedTask] = useState<Task | null>(null);
  const [detailStatus, setDetailStatus] = useState<Task["status"]>("todo");
  const [dependencyStatus, setDependencyStatus] = useState<TaskDependencyStatus | null>(null);

  const user = getCurrentUser();
  const canCreate = user?.role === "admin" || user?.role === "project_manager";

  const loadTasks = async () => {
    const response = await api.get<Task[]>("/tasks");
    setTasks(response.data);
  };

  const loadMeta = async () => {
    const [users, projectResponse, dependencyResponse] = await Promise.all([
      api.get<User[]>("/users"),
      api.get<Project[]>("/projects"),
      api.get<{ blocked_relationships: BlockedDependencyItem[] }>("/dashboard/blocked-dependencies"),
    ]);
    setEmployees(users.data.filter((item) => item.role === "employee"));
    setProjects(projectResponse.data);
    setBlockedDependencies(dependencyResponse.data.blocked_relationships || []);
  };

  useEffect(() => {
    loadTasks();
    loadMeta();
  }, []);

  const createTask = async (event: FormEvent) => {
    event.preventDefault();
    const blocker = tasks.find((item) => item.id === blockedByTaskId);

    await api.post("/tasks", {
      project_id: projectId,
      title,
      description,
      status: blocker ? "blocked" : "todo",
      priority,
      assigned_to: assignedTo || null,
      due_date: dueDate || null,
      blocked_by_task_id: blockedByTaskId || null,
      blocked_by_project_id: blocker?.project_id || null,
      dependency_note: dependencyNote || null,
    });

    setProjectId("");
    setTitle("");
    setDescription("");
    setAssignedTo("");
    setPriority("medium");
    setDueDate("");
    setBlockedByTaskId("");
    setDependencyNote("");
    setOpenCreateModal(false);
    loadTasks();
    loadMeta();
  };

  const updateTaskStatus = async (taskId: string, status: Task["status"]) => {
    await api.put(`/tasks/${taskId}`, { status });
    await loadTasks();
    await loadMeta();
    if (selectedTask?.id === taskId) {
      setSelectedTask((prev) => (prev ? { ...prev, status } : prev));
      setDetailStatus(status);
      const updated = await api.get<TaskDependencyStatus>(`/tasks/${taskId}/dependency-status`);
      setDependencyStatus(updated.data);
    }
  };

  const openTaskDetails = async (task: Task) => {
    setSelectedTask(task);
    setDetailStatus(task.status);
    const response = await api.get<TaskDependencyStatus>(`/tasks/${task.id}/dependency-status`);
    setDependencyStatus(response.data);
  };

  const filteredTasks = useMemo(() => {
    return tasks.filter((task) => {
      const searchMatch = task.title.toLowerCase().includes(search.toLowerCase());
      const projectMatch = projectFilter === "all" || task.project_id === projectFilter;
      const employeeMatch = employeeFilter === "all" || task.assigned_to === employeeFilter;
      const priorityMatch = priorityFilter === "all" || task.priority === priorityFilter;
      const statusMatch = statusFilter === "all" || task.status === statusFilter;
      const blockedMatch = !onlyBlocked || task.status === "blocked" || Boolean(task.blocked_by_task_id);
      const dueSoonMatch = !onlyDueSoon || isDueSoon(task.due_date);
      const overdueMatch = !onlyOverdue || task.status === "overdue" || isOverdue(task.due_date);

      return (
        searchMatch &&
        projectMatch &&
        employeeMatch &&
        priorityMatch &&
        statusMatch &&
        blockedMatch &&
        dueSoonMatch &&
        overdueMatch
      );
    });
  }, [tasks, search, projectFilter, employeeFilter, priorityFilter, statusFilter, onlyBlocked, onlyDueSoon, onlyOverdue]);

  const grouped = useMemo(() => {
    const map: Record<string, Task[]> = {
      todo: [],
      in_progress: [],
      review: [],
      blocked: [],
      completed: [],
      overdue: [],
    };
    filteredTasks.forEach((task) => {
      map[task.status].push(task);
    });
    return map;
  }, [filteredTasks]);

  const selectedBlocker = tasks.find((item) => item.id === blockedByTaskId);

  return (
    <section className="grid" style={{ gap: "1rem" }}>
      <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
        <div>
          <h1>Tasks Board</h1>
          <p className="muted">Search, filter, and explain cross-project dependencies quickly during demos.</p>
        </div>
        {canCreate && <button className="btn btn-primary" onClick={() => setOpenCreateModal(true)}>Create Task</button>}
      </div>

      <article className="card grid grid-cols-3">
        <input className="input" placeholder="Search task name..." value={search} onChange={(event) => setSearch(event.target.value)} />

        <select className="select" value={projectFilter} onChange={(event) => setProjectFilter(event.target.value)}>
          <option value="all">All projects</option>
          {projects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}
        </select>

        <select className="select" value={employeeFilter} onChange={(event) => setEmployeeFilter(event.target.value)}>
          <option value="all">All employees</option>
          {employees.map((employee) => <option key={employee.id} value={employee.id}>{employee.name}</option>)}
        </select>

        <select className="select" value={priorityFilter} onChange={(event) => setPriorityFilter(event.target.value)}>
          <option value="all">All priorities</option>
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
        </select>

        <select className="select" value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
          <option value="all">All statuses</option>
          <option value="todo">Todo</option>
          <option value="in_progress">In Progress</option>
          <option value="review">Review</option>
          <option value="blocked">Blocked</option>
          <option value="completed">Completed</option>
          <option value="overdue">Overdue</option>
        </select>

        <div className="row" style={{ alignItems: "center" }}>
          <label className="muted"><input type="checkbox" checked={onlyBlocked} onChange={(event) => setOnlyBlocked(event.target.checked)} /> Only blocked</label>
          <label className="muted"><input type="checkbox" checked={onlyDueSoon} onChange={(event) => setOnlyDueSoon(event.target.checked)} /> Only due soon</label>
          <label className="muted"><input type="checkbox" checked={onlyOverdue} onChange={(event) => setOnlyOverdue(event.target.checked)} /> Only overdue</label>
        </div>
      </article>

      <div className="kanban-grid">
        {columns.map((column) => {
          const columnTasks = grouped[column.key];
          const visibleCount = openCounts[column.key] || 5;
          const visibleTasks = columnTasks.slice(0, visibleCount);

          return (
            <article className="card" key={column.key}>
              <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
                <h3>{column.label}</h3>
                <span className="badge badge-not_started">{columnTasks.length}</span>
              </div>
              <div className="list">
                {visibleTasks.length === 0 && <p className="muted">No tasks</p>}
                {visibleTasks.map((task) => (
                  <button className="task-item task-card-compact" key={task.id} onClick={() => openTaskDetails(task)}>
                    <div className="row" style={{ justifyContent: "space-between" }}>
                      <strong>{task.title}</strong>
                      <span className={`badge badge-${task.status}`}>{task.status}</span>
                    </div>
                    <p className="muted">Project: {task.project_name}</p>
                    <p className="muted">Assigned: {task.assigned_to_name || "Unassigned"}</p>
                    <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
                      <span className={`badge badge-${task.priority}`}>{task.priority}</span>
                      <span className="muted">{task.due_date ? new Date(task.due_date).toLocaleDateString() : "No due date"}</span>
                    </div>
                    {task.blocked_by_task_id && (
                      <div className="warning dependency-banner">
                        <p><strong>Waiting on:</strong> {task.blocked_by_task_title || task.blocked_by_task_id}</p>
                        <p><strong>From project:</strong> {task.blocked_by_project_name || "Dependency from another project"}</p>
                      </div>
                    )}
                  </button>
                ))}

                {columnTasks.length > visibleCount && (
                  <button
                    className="btn btn-secondary"
                    onClick={() => setOpenCounts((prev) => ({ ...prev, [column.key]: prev[column.key] + 5 }))}
                  >
                    Show more
                  </button>
                )}
              </div>
            </article>
          );
        })}
      </div>

      <article className="card">
        <h3>Dependencies</h3>
        <p className="muted">Clear blocked relationships across projects for demo walkthroughs.</p>
        <div className="grid grid-cols-2">
          {blockedDependencies.map((item) => (
            <div key={item.task_id} className="task-item">
              <p><strong>Blocked:</strong> {item.task_name}</p>
              <p className="muted">Project: {item.task_project_name}</p>
              <p><strong>Waiting on:</strong> {item.blocked_by_task_name}</p>
              <p className="muted">Project: {item.blocked_by_project_name}</p>
              <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
                <span className={`badge badge-${item.blocker_status}`}>{item.blocker_status}</span>
                <span className={`badge ${item.blocker_status === "completed" ? "badge-completed" : "badge-overdue"}`}>
                  {item.blocker_status === "completed" ? "Dependency cleared" : "Risk"}
                </span>
              </div>
            </div>
          ))}
          {blockedDependencies.length === 0 && <p className="muted">No blocked dependencies.</p>}
        </div>
      </article>

      <Modal open={Boolean(selectedTask)} title={selectedTask?.title || "Task Details"} onClose={() => setSelectedTask(null)}>
        {selectedTask && (
          <div className="grid" style={{ gap: "0.6rem" }}>
            <p className="muted">{selectedTask.description || "No description"}</p>
            <p><strong>Project:</strong> {selectedTask.project_name}</p>
            <p><strong>Assigned employee:</strong> {selectedTask.assigned_to_name || "Unassigned"}</p>
            <p><strong>Priority:</strong> <span className={`badge badge-${selectedTask.priority}`}>{selectedTask.priority}</span></p>
            <p><strong>Due date:</strong> {selectedTask.due_date ? new Date(selectedTask.due_date).toLocaleDateString() : "No due date"}</p>

            <div className="task-item">
              <h4>Dependency Chain</h4>
              <p>{dependencyStatus?.task_project_name || selectedTask.project_name}</p>
              <p><strong>{dependencyStatus?.task_name || selectedTask.title}</strong></p>
              <p className="muted">⬅ waiting on</p>
              <p>{dependencyStatus?.blocked_by_project_name || "No blocker project"}</p>
              <p><strong>{dependencyStatus?.blocked_by_task_name || "No blocker task"}</strong></p>
              {dependencyStatus?.is_blocked ? (
                <div className="warning">
                  <p><strong>Blocked by</strong></p>
                  <p>Waiting on: {dependencyStatus.blocked_by_task_name || "Unknown task"}</p>
                  <p>From project: {dependencyStatus.blocked_by_project_name || "Unknown project"}</p>
                  <p>Status: Waiting until blocker is completed</p>
                </div>
              ) : (
                <div className="badge badge-completed">Dependency cleared - this task is ready.</div>
              )}
              <p className="muted">{dependencyStatus?.message || "Dependency from another project"}</p>
            </div>

            <label>
              <p className="muted">Update status</p>
              <select className="select" value={detailStatus} onChange={(event) => setDetailStatus(event.target.value as Task["status"])}>
                <option value="todo">todo</option>
                <option value="in_progress">in_progress</option>
                <option value="review">review</option>
                <option value="blocked">blocked</option>
                <option value="completed">completed</option>
              </select>
            </label>
            <button className="btn btn-primary" onClick={() => updateTaskStatus(selectedTask.id, detailStatus)}>Update Status</button>
          </div>
        )}
      </Modal>

      <Modal open={openCreateModal} title="Create Task" onClose={() => setOpenCreateModal(false)}>
        <form className="form" onSubmit={createTask}>
          <label>
            <p className="muted">Project</p>
            <select className="select" value={projectId} onChange={(event) => setProjectId(event.target.value)} required>
              <option value="">Select project</option>
              {projects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}
            </select>
          </label>
          <label>
            <p className="muted">Task title</p>
            <input className="input" placeholder="Task title" value={title} onChange={(event) => setTitle(event.target.value)} required />
          </label>
          <textarea className="textarea" placeholder="Description" value={description} onChange={(event) => setDescription(event.target.value)} />
          <label>
            <p className="muted">Assign employee</p>
            <select className="select" value={assignedTo} onChange={(event) => setAssignedTo(event.target.value)}>
              <option value="">Assign employee</option>
              {employees.map((employee) => <option key={employee.id} value={employee.id}>{employee.name}</option>)}
            </select>
          </label>
          <label>
            <p className="muted">Blocked by task</p>
            <select className="select" value={blockedByTaskId} onChange={(event) => setBlockedByTaskId(event.target.value)}>
              <option value="">No blocker</option>
              {tasks.map((task) => <option key={task.id} value={task.id}>{task.title} ({task.project_name})</option>)}
            </select>
          </label>
          {selectedBlocker && <div className="warning">Dependency from another project: waiting on {selectedBlocker.title}.</div>}
          <label>
            <p className="muted">Dependency note</p>
            <input className="input" placeholder="Waiting on login API from Authentication API" value={dependencyNote} onChange={(event) => setDependencyNote(event.target.value)} />
          </label>
          <label>
            <p className="muted">Priority</p>
            <select className="select" value={priority} onChange={(event) => setPriority(event.target.value as Task["priority"])}>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
            </select>
          </label>
          <label>
            <p className="muted">Due date</p>
            <input className="input" type="date" value={dueDate} onChange={(event) => setDueDate(event.target.value)} />
          </label>
          <button className="btn btn-primary" type="submit">Save Task</button>
        </form>
      </Modal>
    </section>
  );
}
