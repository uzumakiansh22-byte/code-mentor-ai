export function LoadingSkeleton() {
  return (
    <div className="space-y-4 rounded-3xl border border-white/10 bg-white/[0.05] p-6 backdrop-blur-2xl">
      <div className="h-4 w-36 animate-pulse rounded bg-moss-100/20" />
      <div className="h-20 animate-pulse rounded-2xl bg-white/10" />
      <div className="grid gap-3 md:grid-cols-3">
        <div className="h-24 animate-pulse rounded-2xl bg-white/10" />
        <div className="h-24 animate-pulse rounded-2xl bg-white/10" />
        <div className="h-24 animate-pulse rounded-2xl bg-white/10" />
      </div>
    </div>
  );
}
