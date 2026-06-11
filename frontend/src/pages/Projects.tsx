import { FormEvent, useEffect, useMemo, useState } from "react";

import api from "../api/axios";
import { Modal } from "../components/Modal";
import { Project, ProjectOption, ProjectStatus, User, UsersOptions } from "../types";
import { ProjectCard } from "../components/ProjectCard";
import { getCurrentUser } from "../utils/auth";

export function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectOptions, setProjectOptions] = useState<ProjectOption[]>([]);
  const [managers, setManagers] = useState<Array<{ id: string; name: string }>>([]);
  const [employeesOptions, setEmployeesOptions] = useState<Array<{ id: string; name: string }>>([]);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [selectedDependencyId, setSelectedDependencyId] = useState("");
  const [dependsOn, setDependsOn] = useState<string[]>([]);
  const [selectedEmployeeId, setSelectedEmployeeId] = useState("");
  const [assignedEmployeeIds, setAssignedEmployeeIds] = useState<string[]>([]);
  const [progress, setProgress] = useState(0);
  const [status, setStatus] = useState<ProjectStatus>("not_started");
  const [startDate, setStartDate] = useState("");
  const [dueDate, setDueDate] = useState("");
  const [budgetAmount, setBudgetAmount] = useState(0);
  const [assignedManagerId, setAssignedManagerId] = useState("");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [managerFilter, setManagerFilter] = useState("all");
  const [employeeFilter, setEmployeeFilter] = useState("all");
  const [sortBy, setSortBy] = useState("due_date");
  const [selectedProject, setSelectedProject] = useState<Project | null>(null);
  const [openCreateModal, setOpenCreateModal] = useState(false);

  const user = getCurrentUser();
  const canManageProjects = user?.role === "admin" || user?.role === "project_manager";

  const loadProjects = async () => {
    const response = await api.get<Project[]>("/projects");
    setProjects(response.data);
  };

  const loadOptions = async () => {
    const [projectOptionsResponse, userOptionsResponse] = await Promise.all([
      api.get<ProjectOption[]>("/projects/options"),
      api.get<UsersOptions>("/users/options"),
    ]);

    setProjectOptions(projectOptionsResponse.data);
    setManagers(userOptionsResponse.data.managers);
    setEmployeesOptions(userOptionsResponse.data.employees);
  };

  useEffect(() => {
    loadProjects();
    loadOptions();
  }, []);

  const addDependency = () => {
    if (!selectedDependencyId) {
      return;
    }
    if (dependsOn.includes(selectedDependencyId)) {
      setSelectedDependencyId("");
      return;
    }
    setDependsOn((prev) => [...prev, selectedDependencyId]);
    setSelectedDependencyId("");
  };

  const removeDependency = (dependencyId: string) => {
    setDependsOn((prev) => prev.filter((item) => item !== dependencyId));
  };

  const addAssignedEmployee = () => {
    if (!selectedEmployeeId) {
      return;
    }
    if (assignedEmployeeIds.includes(selectedEmployeeId)) {
      setSelectedEmployeeId("");
      return;
    }
    setAssignedEmployeeIds((prev) => [...prev, selectedEmployeeId]);
    setSelectedEmployeeId("");
  };

  const removeAssignedEmployee = (employeeId: string) => {
    setAssignedEmployeeIds((prev) => prev.filter((item) => item !== employeeId));
  };

  const createProject = async (event: FormEvent) => {
    event.preventDefault();

    await api.post("/projects", {
      name,
      description,
      status,
      progress,
      start_date: startDate || null,
      due_date: dueDate || null,
      depends_on: dependsOn,
      assigned_manager_id: assignedManagerId || null,
      assigned_employee_ids: assignedEmployeeIds,
      budget_amount: budgetAmount,
    });

    setName("");
    setDescription("");
    setDependsOn([]);
    setAssignedEmployeeIds([]);
    setProgress(0);
    setStatus("not_started");
    setStartDate("");
    setDueDate("");
    setBudgetAmount(0);
    setAssignedManagerId("");
    setOpenCreateModal(false);
    loadProjects();
    loadOptions();
  };

  const filteredProjects = useMemo(() => {
    const items = projects.filter((project) => {
      const matchesSearch = project.name.toLowerCase().includes(search.toLowerCase()) || project.description.toLowerCase().includes(search.toLowerCase());
      const matchesStatus = statusFilter === "all" || project.status === statusFilter;
      const matchesManager = managerFilter === "all" || project.assigned_manager_id === managerFilter;
      const matchesEmployee = employeeFilter === "all" || project.assigned_employee_ids.includes(employeeFilter);
      return matchesSearch && matchesStatus && matchesManager && matchesEmployee;
    });

    items.sort((a, b) => {
      if (sortBy === "due_date") {
        return new Date(a.due_date || "9999-12-31").getTime() - new Date(b.due_date || "9999-12-31").getTime();
      }
      if (sortBy === "progress") {
        return b.progress - a.progress;
      }
      if (sortBy === "budget") {
        return b.budget_spent_percentage - a.budget_spent_percentage;
      }
      return a.status.localeCompare(b.status);
    });

    return items;
  }, [projects, search, statusFilter, managerFilter, employeeFilter, sortBy]);

  const employees = useMemo(() => {
    const map = new Map<string, string>();
    projects.forEach((project) => {
      project.assigned_employee_ids.forEach((id, index) => {
        map.set(id, project.assigned_employee_names[index] || id);
      });
    });
    return Array.from(map.entries()).map(([id, label]) => ({ id, label }));
  }, [projects]);

  const dependencyLookup = useMemo(() => {
    return new Map(projectOptions.map((item) => [item.id, item]));
  }, [projectOptions]);

  const incompleteDependencyNames = useMemo(() => {
    return dependsOn
      .map((id) => dependencyLookup.get(id))
      .filter((item): item is ProjectOption => item !== undefined && !item.is_completed)
      .map((item) => item.name);
  }, [dependsOn, dependencyLookup]);

  const selectedEmployeeNames = useMemo(() => {
    const map = new Map(employeesOptions.map((item) => [item.id, item.name]));
    return assignedEmployeeIds.map((id) => ({ id, name: map.get(id) || id }));
  }, [assignedEmployeeIds, employeesOptions]);

  return (
    <section className="grid" style={{ gap: "1.2rem" }}>
      <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
        <div>
          <h1>Projects</h1>
          <p className="muted">Search, filter, and inspect project health and dependencies.</p>
        </div>
        {canManageProjects && <button className="btn btn-primary" onClick={() => setOpenCreateModal(true)}>Create Project</button>}
      </div>

      <article className="card grid grid-cols-3">
        <input className="input" placeholder="Search projects..." value={search} onChange={(event) => setSearch(event.target.value)} />
        <select className="select" value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
          <option value="all">All statuses</option>
          <option value="not_started">Not Started</option>
          <option value="in_progress">In Progress</option>
          <option value="completed">Completed</option>
          <option value="blocked">Blocked</option>
          <option value="at_risk">At Risk</option>
          <option value="overdue">Overdue</option>
        </select>
        <select className="select" value={managerFilter} onChange={(event) => setManagerFilter(event.target.value)}>
          <option value="all">All managers</option>
          {managers.map((manager) => <option key={manager.id} value={manager.id}>{manager.name}</option>)}
        </select>
        <select className="select" value={employeeFilter} onChange={(event) => setEmployeeFilter(event.target.value)}>
          <option value="all">All employees</option>
          {employees.map((employee) => <option key={employee.id} value={employee.id}>{employee.label}</option>)}
        </select>
        <select className="select" value={sortBy} onChange={(event) => setSortBy(event.target.value)}>
          <option value="due_date">Sort by Due Date</option>
          <option value="progress">Sort by Progress</option>
          <option value="budget">Sort by Budget %</option>
          <option value="status">Sort by Status</option>
        </select>
      </article>

      <div className="grid grid-cols-2">
        {filteredProjects.map((project) => (
          <div key={project.id} onClick={() => setSelectedProject(project)} style={{ cursor: "pointer" }}>
            <ProjectCard project={project} />
          </div>
        ))}
        {filteredProjects.length === 0 && (
          <article className="card">
            <h3>No projects match these filters</h3>
            <p className="muted">Try changing status, manager, employee, or search terms.</p>
          </article>
        )}
      </div>

      <Modal open={Boolean(selectedProject)} title={selectedProject?.name || "Project Details"} onClose={() => setSelectedProject(null)}>
        {selectedProject && (
          <div className="grid" style={{ gap: "0.6rem" }}>
            <p className="muted">{selectedProject.description}</p>
            <p>Progress: {selectedProject.progress}%</p>
            <p>Status: <span className={`badge badge-${selectedProject.status}`}>{selectedProject.status}</span></p>
            <p>Start Date: {selectedProject.start_date ? new Date(selectedProject.start_date).toLocaleDateString() : "N/A"}</p>
            <p>Due Date: {selectedProject.due_date ? new Date(selectedProject.due_date).toLocaleDateString() : "N/A"}</p>
            <p>Budget: ${selectedProject.budget_total.toFixed(2)}</p>
            <p>Budget Spent: {selectedProject.budget_spent_percentage.toFixed(2)}%</p>
            <p>Manager: {selectedProject.assigned_manager_name || "Unassigned"}</p>
            <p>Employees: {selectedProject.assigned_employee_names.join(", ") || "None"}</p>
            <p>Blocked Tasks: {selectedProject.blocked_tasks_count}</p>
            {selectedProject.has_blocked_tasks && (
              <div className="warning">Dependencies are actively blocking one or more tasks.</div>
            )}
            <div className="list">
              <p>Dependencies:</p>
              {selectedProject.dependency_details.length === 0 && <p className="muted">No dependencies</p>}
              {selectedProject.dependency_details.map((dependency) => (
                <p className="muted" key={dependency.id}>{dependency.is_completed ? "✅" : "⚠️"} {dependency.name} - {dependency.status.replace("_", " ")}</p>
              ))}
            </div>
            {selectedProject.blocking_dependency_names.length > 0 && (
              <div className="warning">Blocked by: {selectedProject.blocking_dependency_names.join(", ")}</div>
            )}
          </div>
        )}
      </Modal>

      <Modal open={openCreateModal} title="Create Project" onClose={() => setOpenCreateModal(false)}>
        <form className="form" onSubmit={createProject}>
          <h3 style={{ marginBottom: 0 }}>Create Project</h3>
          <input className="input" placeholder="Project name" value={name} onChange={(event) => setName(event.target.value)} required />
          <textarea className="textarea" placeholder="Description" value={description} onChange={(event) => setDescription(event.target.value)} />
          <label>
            <p className="muted">Assigned project manager</p>
            <select className="select" value={assignedManagerId} onChange={(event) => setAssignedManagerId(event.target.value)}>
              <option value="">Assign manager</option>
              {managers.map((manager) => <option key={manager.id} value={manager.id}>{manager.name}</option>)}
            </select>
          </label>

          <label>
            <p className="muted">Assigned employees</p>
            <div className="row" style={{ alignItems: "center" }}>
              <select className="select" value={selectedEmployeeId} onChange={(event) => setSelectedEmployeeId(event.target.value)}>
                <option value="">Select employee</option>
                {employeesOptions.map((employee) => <option key={employee.id} value={employee.id}>{employee.name}</option>)}
              </select>
              <button type="button" className="btn btn-secondary" onClick={addAssignedEmployee}>Add</button>
            </div>
          </label>

          <div className="chips-wrap">
            {selectedEmployeeNames.length === 0 && <p className="muted">No employees selected.</p>}
            {selectedEmployeeNames.map((employee) => (
              <button key={employee.id} type="button" className="chip" onClick={() => removeAssignedEmployee(employee.id)}>
                {employee.name} x
              </button>
            ))}
          </div>

          <label>
            <p className="muted">Project dependencies</p>
            <div className="row" style={{ alignItems: "center" }}>
              <select className="select" value={selectedDependencyId} onChange={(event) => setSelectedDependencyId(event.target.value)}>
                <option value="">Select dependency project</option>
                {projectOptions.map((projectOption) => (
                  <option key={projectOption.id} value={projectOption.id}>{projectOption.name}</option>
                ))}
              </select>
              <button type="button" className="btn btn-secondary" onClick={addDependency}>Add</button>
            </div>
          </label>

          {projectOptions.length === 0 && <p className="muted">No dependencies available yet.</p>}
          <p className="muted">This project cannot start until selected dependencies are completed.</p>
          <div className="chips-wrap">
            {dependsOn.length === 0 && <p className="muted">No dependencies selected.</p>}
            {dependsOn.map((dependencyId) => {
              const dependency = dependencyLookup.get(dependencyId);
              return (
                <button key={dependencyId} type="button" className="chip" onClick={() => removeDependency(dependencyId)}>
                  {dependency?.name || dependencyId} x
                </button>
              );
            })}
          </div>
          {incompleteDependencyNames.map((nameItem) => (
            <p className="muted" key={nameItem}>This project will be blocked until {nameItem} is completed.</p>
          ))}

          <label>
            <p className="muted">Budget amount</p>
            <input className="input" type="number" min="0" step="0.01" placeholder="Budget amount" value={budgetAmount} onChange={(event) => setBudgetAmount(Number(event.target.value))} />
          </label>

          <div className="grid grid-cols-2">
            <label>
              <p className="muted">Start date</p>
              <input className="input" type="date" value={startDate} onChange={(event) => setStartDate(event.target.value)} />
            </label>
            <label>
              <p className="muted">Due date</p>
              <input className="input" type="date" value={dueDate} onChange={(event) => setDueDate(event.target.value)} />
            </label>
          </div>

          <label>
            <p className="muted">Initial progress percentage</p>
            <input className="input" type="number" min="0" max="100" placeholder="Progress" value={progress} onChange={(event) => setProgress(Number(event.target.value))} />
          </label>

          <label>
            <p className="muted">Status</p>
            <select className="select" value={status} onChange={(event) => setStatus(event.target.value as ProjectStatus)}>
              <option value="not_started">Not Started</option>
              <option value="in_progress">In Progress</option>
              <option value="completed">Completed</option>
              <option value="blocked">Blocked</option>
              <option value="at_risk">At Risk</option>
              <option value="overdue">Overdue</option>
            </select>
          </label>

          <button className="btn btn-primary" type="submit">Save Project</button>
        </form>
      </Modal>
    </section>
  );
}
