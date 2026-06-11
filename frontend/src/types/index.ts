export type UserRole = "admin" | "project_manager" | "employee";

export type ProjectStatus =
  | "not_started"
  | "in_progress"
  | "completed"
  | "blocked"
  | "at_risk"
  | "overdue";

export type User = {
  id: string;
  name: string;
  email: string;
  role: UserRole;
};

export type Project = {
  id: string;
  name: string;
  description: string;
  status: ProjectStatus;
  progress: number;
  start_date: string | null;
  due_date: string | null;
  depends_on: string[];
  created_by: string;
  assigned_manager_id: string | null;
  created_at: string;
  is_blocked: boolean;
  blocking_dependencies: string[];
  blocking_dependency_names: string[];
  dependency_details: DependencyInfo[];
  budget_total: number;
  budget_spent: number;
  budget_spent_percentage: number;
  assigned_manager_name: string | null;
  assigned_employee_ids: string[];
  assigned_employee_names: string[];
  blocked_tasks_count: number;
  has_blocked_tasks: boolean;
};

export type Task = {
  id: string;
  project_id: string;
  project_name: string;
  title: string;
  description: string;
  status: "todo" | "in_progress" | "review" | "completed" | "blocked" | "overdue";
  priority: "low" | "medium" | "high";
  assigned_to: string | null;
  assigned_to_name: string | null;
  due_date: string | null;
  blocked_by_task_id: string | null;
  blocked_by_project_id: string | null;
  blocked_by_project_name?: string | null;
  blocked_by_task_title: string | null;
  dependency_note?: string | null;
};

export type Assignment = {
  id: string;
  user_id: string;
  project_id: string;
  task_id: string | null;
  role: string;
};

export type Budget = {
  id: string;
  project_id: string;
  amount: number;
  spent: number;
  category: string;
};

export type DependencyInfo = {
  id: string;
  name: string;
  status: string;
  is_completed: boolean;
};

export type ProjectOption = {
  id: string;
  name: string;
  status: ProjectStatus;
  is_completed: boolean;
};

export type UsersOptions = {
  managers: Array<{ id: string; name: string }>;
  employees: Array<{ id: string; name: string }>;
};

export type DashboardSummary = {
  role: UserRole;
  total_users?: number;
  total_project_managers?: number;
  total_employees?: number;
  total_projects?: number;
  completed_projects?: number;
  blocked_projects?: number;
  overdue_projects?: number;
  my_projects?: number;
  assigned_employees?: number;
  total_budget?: number;
  budget_spent?: number;
  my_tasks?: number;
  tasks_due_soon?: number;
  overdue_tasks?: number;
  completed_tasks?: number;
  project_deadlines?: Array<{ project_id: string; name: string; due_date: string | null }>;
};

export type DashboardCharts = {
  project_status: Array<{ name: ProjectStatus; value: number }>;
  budget: Array<{ name: string; value: number }>;
  workload: Array<{ name: string; tasks: number }>;
  project_progress: Array<{ name: string; progress: number }>;
};

export type TaskDependencyStatus = {
  task_name: string;
  task_project_name: string;
  blocked_by_task_name: string | null;
  blocked_by_project_name: string | null;
  blocker_status: string | null;
  is_blocked: boolean;
  message: string;
};

export type BlockedDependencyItem = {
  task_id: string;
  task_name: string;
  task_project_name: string;
  blocked_by_task_name: string;
  blocked_by_project_name: string;
  blocker_status: string;
  dependency_note?: string | null;
};

export type BlockedDependenciesWidget = {
  total_blocked_tasks: number;
  top_blocked_tasks: BlockedDependencyItem[];
  blocked_relationships: BlockedDependencyItem[];
};

export type RecentActivity = {
  type: string;
  label: string;
  timestamp: string;
};

export type UpcomingDeadlines = {
  projects: Array<{ id: string; name: string; due_date: string | null }>;
  tasks: Array<{ id: string; title: string; due_date: string | null; status: string }>;
};
