import { Task } from "../types";

import { StatusBadge } from "./StatusBadge";

type Props = {
  task: Task;
  canUpdateStatus?: boolean;
  onStatusChange?: (taskId: string, status: "todo" | "in_progress" | "review" | "completed") => void;
};

export function TaskCard({ task, canUpdateStatus = false, onStatusChange }: Props) {
  return (
    <article className="card">
      <div className="row" style={{ justifyContent: "space-between" }}>
        <h4>{task.title}</h4>
        <StatusBadge status={task.status} />
      </div>
      <p className="muted">{task.description || "No description"}</p>
      <p className="muted">Assigned To: {task.assigned_to || "Unassigned"}</p>
      <p className="muted">Due: {task.due_date ? new Date(task.due_date).toLocaleDateString() : "No due date"}</p>
      {canUpdateStatus && (
        <select
          className="select"
          value={task.status}
          onChange={(e) => onStatusChange?.(task.id, e.target.value as "todo" | "in_progress" | "review" | "completed")}
        >
          <option value="todo">todo</option>
          <option value="in_progress">in progress</option>
          <option value="review">review</option>
          <option value="completed">completed</option>
        </select>
      )}
    </article>
  );
}
