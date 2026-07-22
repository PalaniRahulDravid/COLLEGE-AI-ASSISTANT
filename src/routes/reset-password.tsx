import { createFileRoute, useNavigate, Link } from "@tanstack/react-router";
import { useState } from "react";
import { Sparkles, Loader2, AlertCircle, Eye, EyeOff, CheckCircle2, KeyRound, ShieldCheck } from "lucide-react";
import { z } from "zod";
import { toast } from "sonner";
import { api } from "@/services/api";

const searchSchema = z.object({
  token: z.string().optional().catch(""),
  resetToken: z.string().optional().catch(""),
});

export const Route = createFileRoute("/reset-password")({
  validateSearch: (s) => searchSchema.parse(s),
  component: ResetPasswordPage,
  head: () => ({
    meta: [
      { title: "Reset Password — KIET AI Assistant" },
      { name: "description", content: "Set a new password for your account." },
      { name: "robots", content: "noindex" },
    ],
  }),
});

const RULES = [
  { label: "At least 8 characters", test: (p: string) => p.length >= 8 },
  { label: "One uppercase letter", test: (p: string) => /[A-Z]/.test(p) },
  { label: "One lowercase letter", test: (p: string) => /[a-z]/.test(p) },
  { label: "One number", test: (p: string) => /\d/.test(p) },
  { label: "One special character", test: (p: string) => /[^A-Za-z0-9]/.test(p) },
] as const;

interface PasswordFieldProps {
  id: string;
  label: string;
  value: string;
  onChange: (v: string) => void;
  autoFocus?: boolean;
  disabled?: boolean;
}

function PasswordField({ id, label, value, onChange, autoFocus, disabled }: PasswordFieldProps) {
  const [show, setShow] = useState(false);
  return (
    <div className="space-y-1.5">
      <label
        htmlFor={id}
        className="block text-xs font-medium uppercase tracking-wide text-muted-foreground"
      >
        {label}
      </label>
      <div className="relative">
        <input
          id={id}
          type={show ? "text" : "password"}
          required
          autoFocus={autoFocus}
          value={value}
          disabled={disabled}
          onChange={(e) => onChange(e.target.value)}
          className="h-11 w-full rounded-xl border border-border bg-background px-3.5 pr-11 text-sm text-foreground placeholder:text-muted-foreground transition-colors focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20 disabled:cursor-not-allowed disabled:opacity-60"
          placeholder="••••••••"
        />
        <button
          type="button"
          tabIndex={-1}
          aria-label={show ? "Hide password" : "Show password"}
          onClick={() => setShow((s) => !s)}
          disabled={disabled}
          className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground transition-colors hover:text-foreground disabled:pointer-events-none"
        >
          {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
        </button>
      </div>
    </div>
  );
}

function ResetPasswordPage() {
  const { token, resetToken: searchResetToken } = Route.useSearch();
  const activeToken = searchResetToken || token || "";
  const navigate = useNavigate();

  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  const allRulesPass = RULES.every((r) => r.test(next));
  const passwordsMatch = next === confirm && next.trim() !== "";
  const canSubmit = next.trim() !== "" && confirm.trim() !== "" && allRulesPass && passwordsMatch && !submitting;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

    if (!activeToken) {
      setError("Reset session token is missing. Please use OTP recovery.");
      return;
    }
    if (!passwordsMatch) {
      setError("Passwords do not match.");
      return;
    }
    if (!allRulesPass) {
      setError("Password does not meet complexity requirements.");
      return;
    }

    setSubmitting(true);
    try {
      await api.resetPasswordWithToken(activeToken, next, confirm);
      toast.success("Password updated successfully.");
      setSuccess(true);
      setTimeout(() => {
        navigate({ to: "/login", replace: true });
      }, 1500);
    } catch (err: any) {
      const msg = err?.message || "Failed to reset password. The session may have expired or is invalid.";
      setError(msg);
      toast.error("Failed to reset password.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="grid min-h-screen w-full place-items-center bg-background px-4 py-10 text-foreground">
      <div className="w-full max-w-md">
        <Link to="/" className="mb-8 flex items-center justify-center gap-2.5">
          <div className="grid h-10 w-10 place-items-center rounded-xl bg-gradient-to-br from-brand to-brand-glow text-brand-foreground shadow-lg shadow-brand/20">
            <Sparkles className="h-5 w-5" strokeWidth={2.5} />
          </div>
          <span className="font-display text-2xl">KIET AI</span>
        </Link>

        <div className="rounded-2xl border border-border bg-surface p-8 shadow-xl">
          {success ? (
            <div className="text-center py-4">
              <div className="mx-auto grid h-12 w-12 place-items-center rounded-2xl bg-emerald-500/10 text-emerald-500 mb-4">
                <ShieldCheck className="h-6 w-6" />
              </div>
              <h1 className="font-display text-2xl text-foreground">Password Reset Complete</h1>
              <p className="mt-2 text-sm text-muted-foreground leading-relaxed">
                Your password was updated successfully. Redirecting to sign in...
              </p>
              <div className="mt-8">
                <Link
                  to="/login"
                  className="inline-flex h-11 w-full items-center justify-center rounded-xl bg-primary text-sm font-medium text-primary-foreground transition-transform hover:-translate-y-0.5"
                >
                  Return to sign in
                </Link>
              </div>
            </div>
          ) : !activeToken ? (
            <div className="space-y-5 text-center py-2">
              <div className="mx-auto grid h-12 w-12 place-items-center rounded-2xl bg-amber-500/10 text-amber-500">
                <AlertCircle className="h-6 w-6" />
              </div>
              <div>
                <h1 className="font-display text-2xl text-foreground">OTP Recovery Required</h1>
                <p className="mt-2 text-sm text-muted-foreground leading-relaxed">
                  No active password reset session was found. Please use the 6-digit OTP recovery wizard to reset your password securely.
                </p>
              </div>
              <div className="pt-2">
                <Link
                  to="/forgot-password"
                  className="inline-flex h-11 w-full items-center justify-center rounded-xl bg-primary text-sm font-medium text-primary-foreground transition-transform hover:-translate-y-0.5"
                >
                  Start OTP Recovery
                </Link>
              </div>
            </div>
          ) : (
            <>
              <div className="mb-6 flex items-center gap-3">
                <div className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-brand/20 to-brand-glow/20 text-brand">
                  <KeyRound className="h-5 w-5" />
                </div>
                <div>
                  <h1 className="font-display text-2xl text-foreground">Reset Password</h1>
                  <p className="mt-0.5 text-xs text-muted-foreground">
                    Set a new strong password for your account.
                  </p>
                </div>
              </div>

              <form onSubmit={submit} className="space-y-4">
                <PasswordField
                  id="new-password"
                  label="New Password"
                  value={next}
                  onChange={setNext}
                  disabled={submitting}
                  autoFocus
                />
                <PasswordField
                  id="confirm-password"
                  label="Confirm New Password"
                  value={confirm}
                  onChange={setConfirm}
                  disabled={submitting}
                />

                <ul className="grid grid-cols-1 gap-1.5 rounded-xl border border-border bg-background p-3 text-xs sm:grid-cols-2">
                  {RULES.map((r) => {
                    const ok = r.test(next);
                    return (
                      <li
                        key={r.label}
                        className={`flex items-center gap-2 transition-colors ${
                          ok ? "text-emerald-500" : "text-muted-foreground"
                        }`}
                      >
                        <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
                        {r.label}
                      </li>
                    );
                  })}
                  <li
                    className={`flex items-center gap-2 transition-colors ${
                      passwordsMatch ? "text-emerald-500" : "text-muted-foreground"
                    }`}
                  >
                    <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
                    Passwords match
                  </li>
                </ul>

                {error && (
                  <div className="flex items-start gap-2 rounded-lg border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive">
                    <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                    <span>{error}</span>
                  </div>
                )}

                <button
                  type="submit"
                  disabled={!canSubmit}
                  className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-xl bg-primary text-sm font-medium text-primary-foreground transition-transform hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
                  {submitting ? "Resetting Password…" : "Reset Password"}
                </button>
              </form>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
