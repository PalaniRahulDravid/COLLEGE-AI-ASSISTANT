import { createFileRoute } from "@tanstack/react-router";
import {
  FileStack,
  Database,
  Layers,
  Cpu,
  HardDrive,
  MessagesSquare,
  Activity,
  CheckCircle2,
  ArrowUpRight,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";

export const Route = createFileRoute("/_shell/dashboard")({
  component: DashboardPage,
});

function StatCard({
  icon: Icon,
  label,
  value,
  hint,
  trend,
}: {
  icon: LucideIcon;
  label: string;
  value: string;
  hint: string;
  trend?: string;
}) {
  return (
    <div className="group relative overflow-hidden rounded-2xl border border-border bg-card p-6 transition-colors hover:border-brand/40">
      <div className="flex items-start justify-between">
        <div className="grid h-10 w-10 place-items-center rounded-xl bg-brand/10 text-brand">
          <Icon className="h-5 w-5" strokeWidth={2} />
        </div>
        {trend && (
          <span className="inline-flex items-center gap-0.5 rounded-full bg-brand/10 px-2 py-0.5 font-mono text-[10px] text-brand">
            <ArrowUpRight className="h-3 w-3" /> {trend}
          </span>
        )}
      </div>
      <p className="mt-6 font-mono text-[10px] uppercase tracking-widest text-muted-foreground">
        {label}
      </p>
      <p className="mt-1.5 font-display text-4xl leading-none text-foreground">{value}</p>
      <p className="mt-2 text-xs text-muted-foreground">{hint}</p>
    </div>
  );
}

function InfoCard({
  label,
  value,
  status,
}: {
  label: string;
  value: string;
  status: "healthy" | "info";
}) {
  return (
    <div className="flex items-center justify-between rounded-xl border border-border bg-surface px-4 py-3.5">
      <div>
        <p className="font-mono text-[10px] uppercase tracking-widest text-muted-foreground">
          {label}
        </p>
        <p className="mt-1 text-sm font-medium text-foreground">{value}</p>
      </div>
      <span
        className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[10px] font-medium ${
          status === "healthy"
            ? "bg-brand/10 text-brand"
            : "bg-secondary text-secondary-foreground"
        }`}
      >
        {status === "healthy" && <CheckCircle2 className="h-3 w-3" />}
        {status === "healthy" ? "Online" : "Configured"}
      </span>
    </div>
  );
}

function DashboardPage() {
  const activity = [
    { t: "2 min ago", event: "Uploaded academic-handbook-2024.docx (42 chunks)", type: "upload" },
    { t: "18 min ago", event: "Chat: 'What is the fee refund policy?'", type: "chat" },
    { t: "1 hr ago", event: "Reindexed exam-schedule-spring.xlsx", type: "index" },
    { t: "3 hr ago", event: "New chat session started by faculty@college.edu", type: "chat" },
    { t: "yesterday", event: "Embedding model updated to all-MiniLM-L6-v2", type: "system" },
  ];

  return (
    <div className="mx-auto max-w-7xl space-y-8 px-6 py-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-xs uppercase tracking-widest text-brand">Overview</p>
          <h1 className="mt-2 font-display text-5xl">Dashboard</h1>
          <p className="mt-2 text-sm text-muted-foreground">
            Health, indexing status, and recent activity across your knowledge base.
          </p>
        </div>
        <div className="rounded-xl border border-border bg-surface px-4 py-2.5 font-mono text-xs text-muted-foreground">
          Last sync · <span className="text-foreground">2 min ago</span>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard icon={FileStack} label="Uploaded documents" value="128" hint="+12 this week" trend="+9%" />
        <StatCard icon={Database} label="Indexed documents" value="126" hint="2 pending reindex" />
        <StatCard icon={Layers} label="Knowledge chunks" value="14,392" hint="avg. 112 per doc" trend="+2.4%" />
        <StatCard icon={MessagesSquare} label="Chat sessions" value="847" hint="today · 34 active" trend="+18%" />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="rounded-2xl border border-border bg-card p-6 lg:col-span-2">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-2xl">System configuration</h2>
            <span className="font-mono text-xs text-muted-foreground">Read-only</span>
          </div>
          <div className="mt-5 grid gap-3 sm:grid-cols-2">
            <InfoCard label="Embedding model" value="all-MiniLM-L6-v2" status="healthy" />
            <InfoCard label="Vector database" value="ChromaDB · persistent" status="healthy" />
            <InfoCard label="LLM provider" value="Gemini 1.5 Flash" status="healthy" />
            <InfoCard label="API status" value="FastAPI · :8000" status="healthy" />
            <InfoCard label="Chunk size" value="512 tokens · 64 overlap" status="info" />
            <InfoCard label="Retrieval" value="top-k = 5 · MMR" status="info" />
          </div>
        </div>

        <div className="rounded-2xl border border-border bg-card p-6">
          <div className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-brand" />
            <h2 className="font-display text-2xl">Recent activity</h2>
          </div>
          <ul className="mt-5 space-y-4">
            {activity.map((a, i) => (
              <li key={i} className="flex gap-3">
                <div className="mt-1 flex flex-col items-center">
                  <span className="h-2 w-2 rounded-full bg-brand" />
                  {i < activity.length - 1 && <span className="mt-1 h-full w-px bg-border" />}
                </div>
                <div className="flex-1 pb-1">
                  <p className="text-sm text-foreground">{a.event}</p>
                  <p className="mt-0.5 font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
                    {a.t}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-2xl border border-border bg-card p-5">
          <Cpu className="h-5 w-5 text-brand" />
          <p className="mt-3 font-display text-2xl">98 ms</p>
          <p className="mt-1 text-xs text-muted-foreground">Avg. embedding time</p>
        </div>
        <div className="rounded-2xl border border-border bg-card p-5">
          <HardDrive className="h-5 w-5 text-brand" />
          <p className="mt-3 font-display text-2xl">1.2 GB</p>
          <p className="mt-1 text-xs text-muted-foreground">Vector storage used</p>
        </div>
        <div className="rounded-2xl border border-border bg-card p-5">
          <Activity className="h-5 w-5 text-brand" />
          <p className="mt-3 font-display text-2xl">1.8 s</p>
          <p className="mt-1 text-xs text-muted-foreground">Median chat latency</p>
        </div>
      </div>
    </div>
  );
}
