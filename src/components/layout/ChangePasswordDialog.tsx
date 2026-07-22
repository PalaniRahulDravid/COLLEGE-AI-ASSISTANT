/**
 * ChangePasswordDialog
 *
 * A fully self-contained, accessible modal for changing the current user's
 * password. Designed to be dropped into the Topbar user menu.
 *
 * Props:
 *   open       — controlled open state
 *   onOpenChange — setter for the open state (allows Radix to close on overlay click / Escape)
 */
import { useState, useId } from "react";
import { Eye, EyeOff, KeyRound, Loader2, AlertCircle, CheckCircle2 } from "lucide-react";
import { toast } from "sonner";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { api } from "@/services/api";

// ── Password strength rules (same set as the forced-change page) ──────────────
const RULES = [
  { label: "At least 8 characters",   test: (p: string) => p.length >= 8 },
  { label: "One uppercase letter",    test: (p: string) => /[A-Z]/.test(p) },
  { label: "One lowercase letter",    test: (p: string) => /[a-z]/.test(p) },
  { label: "One number",              test: (p: string) => /\d/.test(p) },
  { label: "One special character",   test: (p: string) => /[^A-Za-z0-9]/.test(p) },
] as const;

// ── PasswordField — input with show/hide toggle ───────────────────────────────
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
        className="block text-[11px] font-medium uppercase tracking-wider text-muted-foreground"
      >
        {label}
      </label>
      <div className="relative">
        <input
          id={id}
          type={show ? "text" : "password"}
          required
          autoFocus={autoFocus}
          autoComplete="current-password"
          value={value}
          disabled={disabled}
          onChange={(e) => onChange(e.target.value)}
          aria-label={label}
          className="h-11 w-full rounded-xl border border-border bg-background px-3.5 pr-11 text-sm text-foreground placeholder:text-muted-foreground transition-colors focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20 disabled:cursor-not-allowed disabled:opacity-60"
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

// ── Main dialog component ─────────────────────────────────────────────────────
interface ChangePasswordDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function ChangePasswordDialog({ open, onOpenChange }: ChangePasswordDialogProps) {
  const uid = useId();
  const [current,   setCurrent]   = useState("");
  const [next,      setNext]      = useState("");
  const [confirm,   setConfirm]   = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error,     setError]     = useState<string | null>(null);

  // Derived validation state
  const allRulesPass  = RULES.every((r) => r.test(next));
  const passwordsMatch = next === confirm;
  const canSubmit =
    current.trim() !== "" &&
    next.trim() !== "" &&
    confirm.trim() !== "" &&
    allRulesPass &&
    passwordsMatch &&
    !submitting;

  function resetForm() {
    setCurrent("");
    setNext("");
    setConfirm("");
    setError(null);
  }

  // Close + reset state when dialog is dismissed
  function handleOpenChange(value: boolean) {
    if (!value) resetForm();
    onOpenChange(value);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

    // Extra client-side guards
    if (!passwordsMatch) {
      setError("New password and confirmation do not match.");
      return;
    }
    if (!allRulesPass) {
      setError("New password does not meet the requirements below.");
      return;
    }

    setSubmitting(true);
    try {
      await api.changePassword(current, next, confirm);
      toast.success("Password updated successfully.");
      handleOpenChange(false); // close + reset
    } catch (err: unknown) {
      const msg =
        err instanceof Error
          ? err.message
          : "Couldn't update password. Please try again.";
      // Surface friendly messages for known backend responses
      if (msg.toLowerCase().includes("incorrect") || msg.toLowerCase().includes("current password")) {
        setError("Current password is incorrect.");
      } else {
        setError(msg || "Couldn't update password. Please try again.");
      }
      toast.error("Password update failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent
        className="w-full max-w-md rounded-2xl border border-border bg-card p-0 shadow-xl"
        aria-labelledby={`${uid}-title`}
        aria-describedby={`${uid}-desc`}
      >
        {/* ── Header ── */}
        <DialogHeader className="flex flex-row items-center gap-3 border-b border-border px-6 py-5">
          <div className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-brand/20 to-brand-glow/20 text-brand">
            <KeyRound className="h-5 w-5" />
          </div>
          <div className="min-w-0">
            <DialogTitle id={`${uid}-title`} className="text-base font-semibold text-foreground">
              Change Password
            </DialogTitle>
            <DialogDescription id={`${uid}-desc`} className="mt-0.5 text-xs text-muted-foreground">
              Use a strong password you don't reuse elsewhere.
            </DialogDescription>
          </div>
        </DialogHeader>

        {/* ── Form ── */}
        <form onSubmit={handleSubmit} className="space-y-5 px-6 py-5">
          <PasswordField
            id={`${uid}-current`}
            label="Current Password"
            value={current}
            onChange={setCurrent}
            autoFocus
            disabled={submitting}
          />
          <PasswordField
            id={`${uid}-new`}
            label="New Password"
            value={next}
            onChange={setNext}
            disabled={submitting}
          />
          <PasswordField
            id={`${uid}-confirm`}
            label="Confirm New Password"
            value={confirm}
            onChange={setConfirm}
            disabled={submitting}
          />

          {/* ── Strength checklist ── */}
          <ul className="grid grid-cols-1 gap-1 rounded-xl border border-border bg-surface px-4 py-3 text-xs sm:grid-cols-2">
            {RULES.map((rule) => {
              const ok = rule.test(next);
              return (
                <li
                  key={rule.label}
                  className={`flex items-center gap-2 transition-colors ${
                    ok ? "text-emerald-500" : "text-muted-foreground"
                  }`}
                >
                  <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
                  {rule.label}
                </li>
              );
            })}
            {/* Passwords match indicator */}
            <li
              className={`flex items-center gap-2 transition-colors ${
                confirm.length > 0 && passwordsMatch
                  ? "text-emerald-500"
                  : "text-muted-foreground"
              }`}
            >
              <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
              Passwords match
            </li>
          </ul>

          {/* ── Inline error ── */}
          {error && (
            <div
              role="alert"
              className="flex items-start gap-2.5 rounded-xl border border-destructive/30 bg-destructive/8 px-4 py-3 text-sm text-destructive"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* ── Actions ── */}
          <div className="flex items-center justify-end gap-2.5 pt-1">
            <button
              type="button"
              disabled={submitting}
              onClick={() => handleOpenChange(false)}
              className="h-10 rounded-xl border border-border bg-surface px-4 text-sm font-medium text-muted-foreground transition-colors hover:bg-accent hover:text-foreground disabled:pointer-events-none disabled:opacity-60"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={!canSubmit}
              className="inline-flex h-10 items-center gap-2 rounded-xl bg-primary px-5 text-sm font-medium text-primary-foreground transition-opacity disabled:cursor-not-allowed disabled:opacity-60"
            >
              {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
              {submitting ? "Updating…" : "Update Password"}
            </button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
