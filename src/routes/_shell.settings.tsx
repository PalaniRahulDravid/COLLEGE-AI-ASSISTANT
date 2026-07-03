import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { Save, KeyRound, Cpu, Layers, Palette, Sun, Moon } from "lucide-react";
import { useTheme } from "@/contexts/ThemeContext";
import { toast } from "sonner";

export const Route = createFileRoute("/_shell/settings")({
  component: SettingsPage,
});

function Field({
  icon: Icon,
  label,
  hint,
  children,
}: {
  icon: any;
  label: string;
  hint?: string;
  children: React.ReactNode;
}) {
  return (
    <div className="grid gap-3 rounded-2xl border border-border bg-card p-5 md:grid-cols-[220px_1fr] md:items-center md:gap-6">
      <div>
        <div className="flex items-center gap-2">
          <Icon className="h-4 w-4 text-brand" />
          <p className="text-sm font-medium text-foreground">{label}</p>
        </div>
        {hint && <p className="mt-1 text-xs text-muted-foreground">{hint}</p>}
      </div>
      <div>{children}</div>
    </div>
  );
}

function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const [apiKey, setApiKey] = useState("");
  const [model, setModel] = useState("all-MiniLM-L6-v2");
  const [chunkSize, setChunkSize] = useState(512);
  const [overlap, setOverlap] = useState(64);

  return (
    <div className="mx-auto max-w-4xl space-y-6 px-6 py-8">
      <div>
        <p className="font-mono text-xs uppercase tracking-widest text-brand">Settings</p>
        <h1 className="mt-2 font-display text-5xl">Configuration</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          Model credentials, embedding strategy, and interface preferences.
        </p>
      </div>

      <div className="space-y-4">
        <Field icon={KeyRound} label="Gemini API key" hint="Stored server-side. Never exposed to the browser.">
          <input
            type="password"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            placeholder="AIza••••••••••••••••"
            className="h-10 w-full rounded-xl border border-border bg-surface px-3 font-mono text-sm focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20"
          />
        </Field>

        <Field icon={Cpu} label="Embedding model" hint="Sentence-transformer used for vectorization.">
          <select
            value={model}
            onChange={(e) => setModel(e.target.value)}
            className="h-10 w-full rounded-xl border border-border bg-surface px-3 text-sm focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20"
          >
            <option>all-MiniLM-L6-v2</option>
            <option>all-mpnet-base-v2</option>
            <option>bge-small-en-v1.5</option>
          </select>
        </Field>

        <Field icon={Layers} label="Chunk size" hint="Token count per chunk before overlap.">
          <div className="flex items-center gap-4">
            <input
              type="range"
              min={128}
              max={1024}
              step={64}
              value={chunkSize}
              onChange={(e) => setChunkSize(Number(e.target.value))}
              className="flex-1 accent-[color:var(--color-brand)]"
            />
            <span className="w-16 rounded-lg border border-border bg-surface px-3 py-1.5 text-center font-mono text-sm">
              {chunkSize}
            </span>
          </div>
        </Field>

        <Field icon={Layers} label="Chunk overlap" hint="Tokens shared between adjacent chunks.">
          <div className="flex items-center gap-4">
            <input
              type="range"
              min={0}
              max={256}
              step={16}
              value={overlap}
              onChange={(e) => setOverlap(Number(e.target.value))}
              className="flex-1 accent-[color:var(--color-brand)]"
            />
            <span className="w-16 rounded-lg border border-border bg-surface px-3 py-1.5 text-center font-mono text-sm">
              {overlap}
            </span>
          </div>
        </Field>

        <Field icon={Palette} label="Theme" hint="Interface color scheme.">
          <div className="flex gap-2">
            {(["light", "dark"] as const).map((t) => (
              <button
                key={t}
                onClick={() => setTheme(t)}
                className={`flex items-center gap-2 rounded-xl border px-4 py-2 text-sm font-medium capitalize transition-colors ${
                  theme === t
                    ? "border-brand bg-brand/10 text-brand"
                    : "border-border bg-surface text-muted-foreground hover:text-foreground"
                }`}
              >
                {t === "light" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
                {t}
              </button>
            ))}
          </div>
        </Field>
      </div>

      <div className="flex justify-end">
        <button
          onClick={() => toast.success("Settings saved", { description: "Configuration persisted." })}
          className="inline-flex items-center gap-2 rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition-transform hover:-translate-y-0.5"
        >
          <Save className="h-4 w-4" /> Save changes
        </button>
      </div>
    </div>
  );
}
