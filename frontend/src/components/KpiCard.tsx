import { ReactNode } from "react";

type KpiCardProps = {
  title: string;
  value: string | number;
  icon?: ReactNode;
};

export function KpiCard({ title, value, icon }: KpiCardProps) {
  return (
    <article className="card kpi-card">
      <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
        <p className="muted">{title}</p>
        {icon}
      </div>
      <p className="kpi-value">{value}</p>
    </article>
  );
}
