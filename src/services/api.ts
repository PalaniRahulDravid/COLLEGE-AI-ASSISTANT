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
  if (!res.ok) throw new Error(`API ${res.status}: ${res.statusText}`);
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<{ status: string; version: string }>("/health"),
  dashboard: () => request<any>("/dashboard"),
  documents: () => request<any>("/documents"),
  upload: (formData: FormData) =>
    fetch(`${BASE_URL}/upload`, { method: "POST", body: formData }).then((r) => r.json()),
  chat: (message: string) =>
    request<{ reply: string }>("/chat", {
      method: "POST",
      body: JSON.stringify({ message }),
    }),
  settings: () => request<any>("/settings"),
};
