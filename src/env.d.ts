/// <reference types="vite/client" />

// Typed declarations for Vite environment variables.
// Set VITE_API_BASE_URL in .env.local (dev) or Vercel Environment Variables (prod).
interface ImportMetaEnv {
  readonly VITE_API_BASE_URL: string;
  readonly MODE: string;
  readonly BASE_URL: string;
  readonly PROD: boolean;
  readonly DEV: boolean;
  readonly SSR: boolean;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
