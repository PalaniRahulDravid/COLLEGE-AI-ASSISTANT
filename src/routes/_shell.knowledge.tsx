import { createFileRoute } from "@tanstack/react-router";
import { CheckCircle2, Clock, FileText, Search } from "lucide-react";
import { useState } from "react";

export const Route = createFileRoute("/_shell/knowledge")({
  component: KnowledgePage,
});

const rows = [
  { name: "academic-handbook-2024.docx", chunks: 214, status: "indexed", updated: "2 min ago", embedding: "MiniLM-L6-v2" },
  { name: "exam-schedule-spring.xlsx", chunks: 42, status: "indexed", updated: "1 hr ago", embedding: "MiniLM-L6-v2" },
  { name: "fee-structure-2024-25.docx", chunks: 87, status: "indexed", updated: "3 hr ago", embedding: "MiniLM-L6-v2" },
  { name: "placement-policy.docx", chunks: 56, status: "reindexing", updated: "6 hr ago", embedding: "MiniLM-L6-v2" },
  { name: "library-rules.docx", chunks: 34, status: "indexed", updated: "yesterday", embedding: "MiniLM-L6-v2" },
  { name: "hostel-guidelines-v3.docx", chunks: 121, status: "indexed", updated: "2 days ago", embedding: "MiniLM-L6-v2" },
  { name: "scholarship-criteria.xlsx", chunks: 28, status: "pending", updated: "3 days ago", embedding: "—" },
];

function StatusPill({ s }: { s: string }) {
  const map: Record<string, { cls: string; icon: any }> = {
    indexed: { cls: "bg-brand/10 text-brand", icon: CheckCircle2 },
    reindexing: { cls: "bg-chart-3/15 text-chart-3", icon: Clock },
    pending: { cls: "bg-muted text-muted-foreground", icon: Clock },
  };
  const { cls, icon: Icon } = map[s];
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-medium capitalize ${cls}`}>
      <Icon className="h-3 w-3" /> {s}
    </span>
  );
}

function KnowledgePage() {
  const [q, setQ] = useState("");
  const filtered = rows.filter((r) => r.name.toLowerCase().includes(q.toLowerCase()));

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-6 py-8">
      <div>
        <p className="font-mono text-xs uppercase tracking-widest text-brand">Knowledge</p>
        <h1 className="mt-2 font-display text-5xl">Knowledge base</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          Every document currently indexed in the vector store, with embedding status and chunk counts.
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 max-w-sm">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Filter documents…"
            className="h-10 w-full rounded-xl border border-border bg-surface pl-9 pr-3 text-sm focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20"
          />
        </div>
        <div className="ml-auto flex items-center gap-2 font-mono text-xs text-muted-foreground">
          Total chunks · <span className="text-foreground">14,392</span>
        </div>
      </div>

      <div className="overflow-hidden rounded-2xl border border-border bg-card">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-border bg-surface text-left font-mono text-[10px] uppercase tracking-widest text-muted-foreground">
              <th className="px-5 py-3 font-normal">Document</th>
              <th className="px-5 py-3 font-normal">Chunks</th>
              <th className="px-5 py-3 font-normal">Status</th>
              <th className="px-5 py-3 font-normal">Embedding</th>
              <th className="px-5 py-3 font-normal">Last updated</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((r) => (
              <tr key={r.name} className="border-b border-border last:border-0 hover:bg-surface/60">
                <td className="px-5 py-4">
                  <div className="flex items-center gap-3">
                    <div className="grid h-9 w-9 place-items-center rounded-lg bg-brand/10 text-brand">
                      <FileText className="h-4 w-4" />
                    </div>
                    <span className="font-medium text-foreground">{r.name}</span>
                  </div>
                </td>
                <td className="px-5 py-4 font-mono text-muted-foreground">{r.chunks}</td>
                <td className="px-5 py-4"><StatusPill s={r.status} /></td>
                <td className="px-5 py-4 font-mono text-xs text-muted-foreground">{r.embedding}</td>
                <td className="px-5 py-4 text-muted-foreground">{r.updated}</td>
              </tr>
            ))}
            {filtered.length === 0 && (
              <tr>
                <td colSpan={5} className="px-5 py-12 text-center text-muted-foreground">
                  No documents match “{q}”.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
