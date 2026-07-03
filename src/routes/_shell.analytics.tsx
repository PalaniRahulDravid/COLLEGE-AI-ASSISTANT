import { createFileRoute } from "@tanstack/react-router";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { TrendingUp, Search, Clock } from "lucide-react";

export const Route = createFileRoute("/_shell/analytics")({
  component: AnalyticsPage,
});

const traffic = [
  { d: "Mon", q: 82 },
  { d: "Tue", q: 141 },
  { d: "Wed", q: 118 },
  { d: "Thu", q: 173 },
  { d: "Fri", q: 226 },
  { d: "Sat", q: 74 },
  { d: "Sun", q: 63 },
];

const usage = [
  { doc: "handbook", uses: 421 },
  { doc: "exam-sched", uses: 312 },
  { doc: "fee-struct", uses: 268 },
  { doc: "placement", uses: 194 },
  { doc: "library", uses: 152 },
  { doc: "hostel", uses: 98 },
];

const topQs = [
  "What is the fee refund policy?",
  "When are semester exams scheduled?",
  "Who is eligible for the merit scholarship?",
  "What is the attendance requirement?",
  "How do I renew a library book?",
];

function AnalyticsPage() {
  return (
    <div className="mx-auto max-w-7xl space-y-6 px-6 py-8">
      <div>
        <p className="font-mono text-xs uppercase tracking-widest text-brand">Analytics</p>
        <h1 className="mt-2 font-display text-5xl">Usage & performance</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          Question volume, document coverage, and response-time trends across your assistant.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        {[
          { icon: Search, label: "Queries · 7d", value: "1,077", trend: "+23%" },
          { icon: Clock, label: "Median latency", value: "1.8 s", trend: "-12%" },
          { icon: TrendingUp, label: "Retrieval accuracy", value: "94.2%", trend: "+1.4%" },
        ].map((s) => (
          <div key={s.label} className="rounded-2xl border border-border bg-card p-6">
            <div className="flex items-center justify-between">
              <s.icon className="h-5 w-5 text-brand" />
              <span className="rounded-full bg-brand/10 px-2 py-0.5 font-mono text-[10px] text-brand">
                {s.trend}
              </span>
            </div>
            <p className="mt-6 font-mono text-[10px] uppercase tracking-widest text-muted-foreground">
              {s.label}
            </p>
            <p className="mt-1 font-display text-4xl">{s.value}</p>
          </div>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="rounded-2xl border border-border bg-card p-6 lg:col-span-2">
          <h2 className="font-display text-2xl">Query volume</h2>
          <p className="mt-1 text-xs text-muted-foreground">Last 7 days · all sessions</p>
          <div className="mt-6 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={traffic}>
                <defs>
                  <linearGradient id="brandGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="var(--color-brand)" stopOpacity={0.35} />
                    <stop offset="100%" stopColor="var(--color-brand)" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="var(--color-border)" vertical={false} />
                <XAxis dataKey="d" stroke="var(--color-muted-foreground)" fontSize={11} />
                <YAxis stroke="var(--color-muted-foreground)" fontSize={11} />
                <Tooltip
                  contentStyle={{
                    background: "var(--color-popover)",
                    border: "1px solid var(--color-border)",
                    borderRadius: 12,
                    fontSize: 12,
                  }}
                />
                <Area type="monotone" dataKey="q" stroke="var(--color-brand)" strokeWidth={2} fill="url(#brandGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-border bg-card p-6">
          <h2 className="font-display text-2xl">Top questions</h2>
          <p className="mt-1 text-xs text-muted-foreground">Most asked · 30d</p>
          <ol className="mt-5 space-y-3">
            {topQs.map((q, i) => (
              <li key={q} className="flex gap-3 rounded-xl bg-surface p-3">
                <span className="font-mono text-xs text-brand">0{i + 1}</span>
                <span className="text-sm text-foreground">{q}</span>
              </li>
            ))}
          </ol>
        </div>
      </div>

      <div className="rounded-2xl border border-border bg-card p-6">
        <h2 className="font-display text-2xl">Document usage</h2>
        <p className="mt-1 text-xs text-muted-foreground">Citations returned per document</p>
        <div className="mt-6 h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={usage}>
              <CartesianGrid stroke="var(--color-border)" vertical={false} />
              <XAxis dataKey="doc" stroke="var(--color-muted-foreground)" fontSize={11} />
              <YAxis stroke="var(--color-muted-foreground)" fontSize={11} />
              <Tooltip
                contentStyle={{
                  background: "var(--color-popover)",
                  border: "1px solid var(--color-border)",
                  borderRadius: 12,
                  fontSize: 12,
                }}
              />
              <Bar dataKey="uses" fill="var(--color-brand)" radius={[8, 8, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
