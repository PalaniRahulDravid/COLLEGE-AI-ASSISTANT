/**
 * API service layer.
 *
 * All calls to the FastAPI backend flow through this module.
 * Configure the base URL via VITE_API_BASE_URL (defaults to http://localhost:8000).
 */

const BASE_URL =
  (typeof import.meta !== "undefined" && (import.meta as any).env?.VITE_API_BASE_URL) ||
  "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!res.ok) {
    const detail = await res.text().catch(() => "");
    throw new Error(`API ${res.status}: ${detail || res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export interface Citation {
  document_name: string;
  sheet_name?: string | null;
  paragraph_number?: number | null;
  score: number;
}

export interface ChatResponse {
  reply: string;
  citations: Citation[];
  retrieval_ms: number;
  generation_ms: number;
  query: string;
}

export interface UploadResult {
  filename: string;
  status: string;
  chunks?: number | null;
  error?: string | null;
}

export const api = {
  health: () => request<{ status: string; version: string }>("/health"),
  status: () => request<any>("/status"),
  dashboard: () => request<any>("/dashboard"),
  documents: () => request<{ documents: { name: string; chunks: number }[] }>("/documents"),
  deleteDocument: (name: string) =>
    request<{ deleted: string; chunks_removed: number }>(`/documents/${encodeURIComponent(name)}`, {
      method: "DELETE",
    }),
  upload: (files: File[]) => {
    const form = new FormData();
    files.forEach((f) => form.append("files", f));
    return fetch(`${BASE_URL}/upload`, { method: "POST", body: form }).then(async (r) => {
      if (!r.ok) throw new Error(`Upload failed: ${r.status}`);
      return (await r.json()) as { uploaded: UploadResult[] };
    });
  },
  reindex: () =>
    request<{ indexed: UploadResult[]; total_chunks: number }>("/index", { method: "POST" }),
  chat: (message: string) =>
    request<ChatResponse>("/chat", {
      method: "POST",
      body: JSON.stringify({ message }),
    }),
  settings: () => request<any>("/settings"),
};
