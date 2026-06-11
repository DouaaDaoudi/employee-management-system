import { Link } from "react-router-dom";

import { Project } from "../types";
import { DependencyWarning } from "./DependencyWarning";
import { ProgressBar } from "./ProgressBar";
import { StatusBadge } from "./StatusBadge";

type Props = {
  project: Project;
};

export function ProjectCard({ project }: Props) {
  return (
    <article className="card">
      <div className="row" style={{ justifyContent: "space-between" }}>
        <h3>{project.name}</h3>
        <StatusBadge status={project.status} />
      </div>
      <p className="muted">{project.description || "No description"}</p>
      <DependencyWarning blocked={project.is_blocked} count={project.blocking_dependencies.length} />
      <p className="muted">Progress: {project.progress}%</p>
      <ProgressBar value={project.progress} />
      <p className="muted">Due: {project.due_date ? new Date(project.due_date).toLocaleDateString() : "N/A"}</p>
      <p className="muted">Budget: ${project.budget_total.toFixed(2)}</p>
      <p className="muted">Budget Spent: {project.budget_spent_percentage.toFixed(1)}%</p>
      <p className="muted">Manager: {project.assigned_manager_name || "Unassigned"}</p>
      <p className="muted">Employees: {project.assigned_employee_names.join(", ") || "None"}</p>
      <p className="muted">Blocked Tasks: {project.blocked_tasks_count}</p>
      {project.has_blocked_tasks && (
        <div className="warning">This project has tasks waiting on dependencies.</div>
      )}
      <div className="list">
        <p className="muted">Dependencies:</p>
        {project.dependency_details.length === 0 && <p className="muted">No dependencies</p>}
        {project.dependency_details.map((dep) => (
          <p className="muted" key={dep.id}>{dep.is_completed ? "✅" : "⚠️"} {dep.name} - {dep.status.replace("_", " ")}</p>
        ))}
      </div>
      {project.blocking_dependency_names.length > 0 && (
        <div className="warning">Blocked by: {project.blocking_dependency_names.join(", ")}</div>
      )}
      <Link to={`/projects/${project.id}`} className="btn btn-primary" style={{ display: "inline-block", marginTop: "0.4rem" }}>
        View Details
      </Link>
    </article>
  );
}
