export function PageSkeleton() {
  return (
    <div className="container grid gap-4 py-8" role="status" aria-label="Loading">
      <div className="skeleton" style={{ height: 36, width: "40%" }} />
      <div className="grid gap-4 sm:grid-cols-3">{[0, 1, 2].map((i) => <div key={i} className="skeleton" style={{ height: 120 }} />)}</div>
      <div className="skeleton" style={{ height: 260 }} />
    </div>
  );
}
