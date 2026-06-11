type ProgressBarProps = {
  value: number;
};

export function ProgressBar({ value }: ProgressBarProps) {
  const safe = Math.min(100, Math.max(0, value));
  return (
    <div className="progress-wrap" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={safe}>
      <div className="progress-fill" style={{ width: `${safe}%` }} />
    </div>
  );
}
