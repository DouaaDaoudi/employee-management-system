type Props = {
  status: string;
};

export function StatusBadge({ status }: Props) {
  const label = status.replace("_", " ");
  return <span className={`badge badge-${status}`}>{label}</span>;
}
