import { createFileRoute } from "@tanstack/react-router";
import { UploadCloud, FileText, Trash2, RefreshCw, Eye, FileSpreadsheet } from "lucide-react";
import { useCallback, useState } from "react";
import { toast } from "sonner";

export const Route = createFileRoute("/_shell/documents")({
  component: DocumentsPage,
});

interface Doc {
  id: string;
  name: string;
  type: "docx" | "xlsx" | "pdf";
  size: string;
  status: "indexed" | "processing" | "failed";
  chunks: number;
}

const seed: Doc[] = [
  { id: "1", name: "academic-handbook-2024.docx", type: "docx", size: "1.2 MB", status: "indexed", chunks: 214 },
  { id: "2", name: "exam-schedule-spring.xlsx", type: "xlsx", size: "84 KB", status: "indexed", chunks: 42 },
  { id: "3", name: "fee-structure-2024-25.docx", type: "docx", size: "620 KB", status: "indexed", chunks: 87 },
  { id: "4", name: "placement-policy.docx", type: "docx", size: "310 KB", status: "processing", chunks: 0 },
];

function DocumentsPage() {
  const [docs, setDocs] = useState<Doc[]>(seed);
  const [dragOver, setDragOver] = useState(false);

  const handleFiles = useCallback((files: FileList | null) => {
    if (!files) return;
    Array.from(files).forEach((f) => {
      const ext = f.name.split(".").pop()?.toLowerCase();
      if (!["docx", "xlsx", "pdf"].includes(ext ?? "")) {
        toast.error(`Unsupported file: ${f.name}`);
        return;
      }
      const d: Doc = {
        id: String(Date.now() + Math.random()),
        name: f.name,
        type: ext as Doc["type"],
        size: `${(f.size / 1024).toFixed(0)} KB`,
        status: "processing",
        chunks: 0,
      };
      setDocs((p) => [d, ...p]);
      toast.success(`Uploaded ${f.name}`, { description: "Queued for embedding." });
    });
  }, []);

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-6 py-8">
      <div>
        <p className="font-mono text-xs uppercase tracking-widest text-brand">Documents</p>
        <h1 className="mt-2 font-display text-5xl">Document manager</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          Upload, reindex, and manage every file feeding your knowledge base.
        </p>
      </div>

      {/* Upload area */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          handleFiles(e.dataTransfer.files);
        }}
        className={`relative rounded-3xl border-2 border-dashed p-12 text-center transition-colors ${
          dragOver ? "border-brand bg-brand/5" : "border-border bg-surface"
        }`}
      >
        <div className="mx-auto grid h-14 w-14 place-items-center rounded-2xl bg-brand/10 text-brand">
          <UploadCloud className="h-6 w-6" />
        </div>
        <h3 className="mt-5 font-display text-2xl">Drop files here</h3>
        <p className="mt-2 text-sm text-muted-foreground">
          or click to browse · DOCX, XLSX, PDF · up to 50 MB each
        </p>
        <label className="mt-6 inline-flex cursor-pointer items-center gap-2 rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition-transform hover:-translate-y-0.5">
          <UploadCloud className="h-4 w-4" />
          Choose files
          <input
            type="file"
            multiple
            accept=".docx,.xlsx,.pdf"
            className="hidden"
            onChange={(e) => handleFiles(e.target.files)}
          />
        </label>
        <div className="mt-6 flex flex-wrap items-center justify-center gap-2 font-mono text-[10px] uppercase tracking-widest text-muted-foreground">
          <span className="rounded-md border border-border px-2 py-1">.docx</span>
          <span className="rounded-md border border-border px-2 py-1">.xlsx</span>
          <span className="rounded-md border border-border px-2 py-1">.pdf</span>
        </div>
      </div>

      {/* Doc list */}
      <div className="overflow-hidden rounded-2xl border border-border bg-card">
        <div className="flex items-center justify-between border-b border-border px-5 py-4">
          <h2 className="font-display text-xl">Your documents</h2>
          <span className="font-mono text-xs text-muted-foreground">{docs.length} files</span>
        </div>
        <ul>
          {docs.map((d) => (
            <li
              key={d.id}
              className="flex flex-wrap items-center gap-4 border-b border-border px-5 py-4 last:border-0 hover:bg-surface/40"
            >
              <div className="grid h-10 w-10 place-items-center rounded-xl bg-brand/10 text-brand">
                {d.type === "xlsx" ? <FileSpreadsheet className="h-5 w-5" /> : <FileText className="h-5 w-5" />}
              </div>
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium text-foreground">{d.name}</p>
                <p className="mt-0.5 font-mono text-[10px] text-muted-foreground">
                  {d.size} · {d.chunks} chunks
                </p>
              </div>
              <span
                className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium capitalize ${
                  d.status === "indexed"
                    ? "bg-brand/10 text-brand"
                    : d.status === "processing"
                      ? "bg-chart-3/15 text-chart-3"
                      : "bg-destructive/10 text-destructive"
                }`}
              >
                {d.status}
              </span>
              <div className="flex items-center gap-1">
                <button
                  className="grid h-8 w-8 place-items-center rounded-lg text-muted-foreground hover:bg-accent hover:text-foreground"
                  onClick={() => toast.info(`Reindexing ${d.name}`)}
                  aria-label="Reindex"
                >
                  <RefreshCw className="h-4 w-4" />
                </button>
                <button
                  className="grid h-8 w-8 place-items-center rounded-lg text-muted-foreground hover:bg-accent hover:text-foreground"
                  aria-label="View"
                >
                  <Eye className="h-4 w-4" />
                </button>
                <button
                  className="grid h-8 w-8 place-items-center rounded-lg text-muted-foreground hover:bg-destructive/10 hover:text-destructive"
                  onClick={() => {
                    setDocs((p) => p.filter((x) => x.id !== d.id));
                    toast.success(`Deleted ${d.name}`);
                  }}
                  aria-label="Delete"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
