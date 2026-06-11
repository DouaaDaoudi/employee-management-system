type Props = {
  blocked: boolean;
  count?: number;
};

export function DependencyWarning({ blocked, count = 0 }: Props) {
  if (!blocked) {
    return null;
  }

  return (
    <div className="warning">
      This project is blocked by {count} incomplete dependenc{count === 1 ? "y" : "ies"}.
    </div>
  );
}
