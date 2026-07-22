import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useState, useEffect, useRef } from "react";
import {
  Sparkles,
  Loader2,
  AlertCircle,
  ArrowLeft,
  KeyRound,
  Eye,
  EyeOff,
  CheckCircle2,
  ShieldCheck,
  RefreshCw,
  Clock,
} from "lucide-react";
import { toast } from "sonner";
import { api } from "@/services/api";

export const Route = createFileRoute("/forgot-password")({
  component: ForgotPasswordPage,
  head: () => ({
    meta: [
      { title: "Password Recovery — KIET AI Assistant" },
      { name: "description", content: "Recover your KIET AI Assistant workspace account using a 6-digit OTP." },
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

function ForgotPasswordPage() {
  const navigate = useNavigate();

  // Wizard state: 1 = Email, 2 = OTP, 3 = New Password, 4 = Success
  const [step, setStep] = useState<1 | 2 | 3 | 4>(1);

  // Form state
  const [email, setEmail] = useState("");
  const [otpDigits, setOtpDigits] = useState<string[]>(Array(6).fill(""));
  const [resetToken, setResetToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  // Loading & error state
  const [submitting, setSubmitting] = useState(false);
  const [resending, setResending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Timers: 60s resend cooldown & 5-minute OTP expiry
  const [cooldown, setCooldown] = useState(0);
  const [otpExpiry, setOtpExpiry] = useState(300); // 300s = 5m

  const inputRefs = useRef<(HTMLInputElement | null)[]>([]);

  // 60-second resend cooldown interval
  useEffect(() => {
    if (cooldown <= 0) return;
    const timer = setInterval(() => {
      setCooldown((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [cooldown]);

  // 5-minute OTP expiry timer interval (active during Step 2)
  useEffect(() => {
    if (step !== 2 || otpExpiry <= 0) return;
    const timer = setInterval(() => {
      setOtpExpiry((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [step, otpExpiry]);

  // Format expiry seconds into mm:ss
  const formatTime = (secs: number) => {
    const m = Math.floor(secs / 60);
    const s = secs % 60;
    return `${m}:${s < 10 ? "0" : ""}${s}`;
  };

  // ── Step 1: Submit Email ──────────────────────────────────────────────────
  async function handleEmailSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    const trimmed = email.trim();
    if (!trimmed) {
      setError("Please enter your email address.");
      return;
    }

    setSubmitting(true);
    try {
      await api.forgotPassword(trimmed);
      setStep(2);
      setCooldown(60);
      setOtpExpiry(300);
      setOtpDigits(Array(6).fill(""));
      setTimeout(() => inputRefs.current[0]?.focus(), 100);
    } catch (err: any) {
      setError(err?.message || "Failed to request OTP. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  // ── Step 2: OTP Input Handlers ────────────────────────────────────────────
  function handleOtpDigitChange(index: number, value: string) {
    const digit = value.replace(/\D/g, "").slice(-1);
    const newOtp = [...otpDigits];
    newOtp[index] = digit;
    setOtpDigits(newOtp);
    setError(null);

    if (digit && index < 5) {
      inputRefs.current[index + 1]?.focus();
    }
  }

  function handleOtpKeyDown(index: number, e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === "Backspace" && !otpDigits[index] && index > 0) {
      inputRefs.current[index - 1]?.focus();
    } else if (e.key === "ArrowLeft" && index > 0) {
      inputRefs.current[index - 1]?.focus();
    } else if (e.key === "ArrowRight" && index < 5) {
      inputRefs.current[index + 1]?.focus();
    }
  }

  function handleOtpPaste(e: React.ClipboardEvent) {
    e.preventDefault();
    const pasted = e.clipboardData.getData("text").replace(/\D/g, "").slice(0, 6);
    if (!pasted) return;

    const newOtp = Array(6).fill("");
    for (let i = 0; i < pasted.length; i++) {
      newOtp[i] = pasted[i];
    }
    setOtpDigits(newOtp);
    setError(null);

    const targetIdx = Math.min(pasted.length, 5);
    inputRefs.current[targetIdx]?.focus();
  }

  async function handleVerifyOtp(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

    const fullOtp = otpDigits.join("");
    if (fullOtp.length !== 6) {
      setError("Please enter the complete 6-digit OTP code.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await api.verifyOtp(email.trim(), fullOtp);
      setResetToken(res.resetToken);
      toast.success("OTP verified successfully.");
      setStep(3);
    } catch (err: any) {
      setError(err?.message || "Invalid or expired OTP. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleResendOtp() {
    if (cooldown > 0 || resending) return;
    setError(null);
    setResending(true);
    try {
      await api.resendOtp(email.trim());
      setCooldown(60);
      setOtpExpiry(300);
      setOtpDigits(Array(6).fill(""));
      toast.success("A new 6-digit OTP code has been sent to your email.");
      setTimeout(() => inputRefs.current[0]?.focus(), 100);
    } catch (err: any) {
      setError(err?.message || "Failed to resend OTP. Please try again.");
    } finally {
      setResending(false);
    }
  }

  // ── Step 3: Password Reset Handlers ──────────────────────────────────────
  const allRulesPass = RULES.every((r) => r.test(newPassword));
  const passwordsMatch = newPassword === confirmPassword && newPassword.trim() !== "";
  const canReset =
    newPassword.trim() !== "" &&
    confirmPassword.trim() !== "" &&
    allRulesPass &&
    passwordsMatch &&
    !submitting;

  async function handleResetPassword(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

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
      await api.resetPasswordWithToken(resetToken, newPassword, confirmPassword);
      toast.success("Password reset successful.");
      setStep(4);
      setTimeout(() => {
        navigate({ to: "/login", replace: true });
      }, 1500);
    } catch (err: any) {
      setError(err?.message || "Failed to reset password. Session may have expired.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="grid min-h-screen w-full place-items-center bg-background px-4 py-10 text-foreground">
      <div className="w-full max-w-md">
        {/* Brand Header */}
        <Link to="/" className="mb-8 flex items-center justify-center gap-2.5">
          <div className="grid h-10 w-10 place-items-center rounded-xl bg-gradient-to-br from-brand to-brand-glow text-brand-foreground shadow-lg shadow-brand/20">
            <Sparkles className="h-5 w-5" strokeWidth={2.5} />
          </div>
          <span className="font-display text-2xl">KIET AI</span>
        </Link>

        {/* Wizard Card Container */}
        <div className="rounded-2xl border border-border bg-surface p-8 shadow-xl">
          {/* Progress Indicator */}
          {step < 4 && (
            <div className="mb-6 flex items-center justify-between border-b border-border/60 pb-4">
              {[
                { s: 1, label: "Email" },
                { s: 2, label: "Verify OTP" },
                { s: 3, label: "New Password" },
              ].map((st, i) => (
                <div key={st.s} className="flex items-center gap-2">
                  <div
                    className={`grid h-6 w-6 place-items-center rounded-full text-xs font-semibold ${
                      step === st.s
                        ? "bg-brand text-brand-foreground shadow-md shadow-brand/20"
                        : step > st.s
                        ? "bg-emerald-500/20 text-emerald-500"
                        : "bg-surface-elevated text-muted-foreground"
                    }`}
                  >
                    {step > st.s ? "✓" : st.s}
                  </div>
                  <span
                    className={`text-xs font-medium ${
                      step === st.s
                        ? "text-foreground"
                        : step > st.s
                        ? "text-emerald-500"
                        : "text-muted-foreground"
                    }`}
                  >
                    {st.label}
                  </span>
                  {i < 2 && <div className="h-px w-4 bg-border/60" />}
                </div>
              ))}
            </div>
          )}

          {/* ── STEP 1: EMAIL ENTRY ───────────────────────────────────────── */}
          {step === 1 && (
            <>
              <div className="mb-6">
                <Link
                  to="/login"
                  className="inline-flex items-center gap-1.5 text-xs text-muted-foreground hover:text-foreground transition-colors mb-4"
                >
                  <ArrowLeft className="h-3.5 w-3.5" /> Back to login
                </Link>
                <h1 className="font-display text-2xl text-foreground">Password Recovery</h1>
                <p className="mt-1 text-sm text-muted-foreground">
                  Enter your registered college email address. We'll send you a 6-digit OTP code.
                </p>
              </div>

              <form onSubmit={handleEmailSubmit} className="space-y-4">
                <div>
                  <label
                    htmlFor="email"
                    className="mb-1.5 block text-xs font-medium uppercase tracking-wide text-muted-foreground"
                  >
                    Registered Email
                  </label>
                  <input
                    id="email"
                    type="email"
                    autoComplete="email"
                    required
                    autoFocus
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="h-11 w-full rounded-xl border border-border bg-background px-3.5 text-sm text-foreground placeholder:text-muted-foreground focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20"
                    placeholder="you@college.edu"
                  />
                </div>

                {error && (
                  <div className="flex items-start gap-2 rounded-lg border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive">
                    <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                    <span>{error}</span>
                  </div>
                )}

                <button
                  type="submit"
                  disabled={submitting || !email.trim()}
                  className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-xl bg-primary text-sm font-medium text-primary-foreground transition-transform hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
                  {submitting ? "Sending OTP Code…" : "Send OTP Code"}
                </button>
              </form>
            </>
          )}

          {/* ── STEP 2: OTP VERIFICATION ──────────────────────────────────── */}
          {step === 2 && (
            <>
              <div className="mb-6">
                <button
                  onClick={() => {
                    setStep(1);
                    setError(null);
                  }}
                  className="inline-flex items-center gap-1.5 text-xs text-muted-foreground hover:text-foreground transition-colors mb-4"
                >
                  <ArrowLeft className="h-3.5 w-3.5" /> Change email
                </button>
                <h1 className="font-display text-2xl text-foreground">Enter Verification Code</h1>
                <p className="mt-1 text-sm text-muted-foreground">
                  We sent a 6-digit OTP code to <strong className="text-foreground">{email}</strong>.
                </p>
              </div>

              <form onSubmit={handleVerifyOtp} className="space-y-5">
                {/* 6 Segmented OTP Boxes */}
                <div className="flex justify-between gap-2" onPaste={handleOtpPaste}>
                  {otpDigits.map((digit, idx) => (
                    <input
                      key={idx}
                      ref={(el) => {
                        inputRefs.current[idx] = el;
                      }}
                      type="text"
                      inputMode="numeric"
                      maxLength={1}
                      value={digit}
                      onChange={(e) => handleOtpDigitChange(idx, e.target.value)}
                      onKeyDown={(e) => handleOtpKeyDown(idx, e)}
                      className="h-12 w-11 rounded-xl border border-border bg-background text-center font-mono text-xl font-bold text-foreground transition-all focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20"
                    />
                  ))}
                </div>

                {/* Expiry & Resend Control */}
                <div className="flex items-center justify-between text-xs text-muted-foreground pt-1">
                  <div className="flex items-center gap-1.5">
                    <Clock className="h-3.5 w-3.5 text-muted-foreground" />
                    <span>
                      Expires in:{" "}
                      <strong className={otpExpiry < 60 ? "text-destructive font-mono" : "text-foreground font-mono"}>
                        {formatTime(otpExpiry)}
                      </strong>
                    </span>
                  </div>

                  <button
                    type="button"
                    disabled={cooldown > 0 || resending}
                    onClick={handleResendOtp}
                    className="inline-flex items-center gap-1.5 font-medium text-brand hover:underline disabled:no-underline disabled:text-muted-foreground disabled:cursor-not-allowed transition-colors"
                  >
                    {resending ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <RefreshCw className="h-3.5 w-3.5" />
                    )}
                    {cooldown > 0 ? `Resend in ${cooldown}s` : "Resend OTP"}
                  </button>
                </div>

                {error && (
                  <div className="flex items-start gap-2 rounded-lg border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive">
                    <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                    <span>{error}</span>
                  </div>
                )}

                <button
                  type="submit"
                  disabled={submitting || otpDigits.join("").length !== 6}
                  className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-xl bg-primary text-sm font-medium text-primary-foreground transition-transform hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
                  {submitting ? "Verifying OTP…" : "Verify OTP Code"}
                </button>
              </form>
            </>
          )}

          {/* ── STEP 3: CREATE NEW PASSWORD ───────────────────────────────── */}
          {step === 3 && (
            <>
              <div className="mb-6 flex items-center gap-3">
                <div className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-brand/20 to-brand-glow/20 text-brand">
                  <KeyRound className="h-5 w-5" />
                </div>
                <div>
                  <h1 className="font-display text-2xl text-foreground">Set New Password</h1>
                  <p className="mt-0.5 text-xs text-muted-foreground">
                    Create a strong, unique password for your account.
                  </p>
                </div>
              </div>

              <form onSubmit={handleResetPassword} className="space-y-4">
                <PasswordField
                  id="new-password"
                  label="New Password"
                  value={newPassword}
                  onChange={setNewPassword}
                  disabled={submitting}
                  autoFocus
                />

                <PasswordField
                  id="confirm-password"
                  label="Confirm Password"
                  value={confirmPassword}
                  onChange={setConfirmPassword}
                  disabled={submitting}
                />

                {/* Password Strength Rules Checklist */}
                <ul className="grid grid-cols-1 gap-1.5 rounded-xl border border-border bg-background p-3 text-xs sm:grid-cols-2">
                  {RULES.map((r) => {
                    const ok = r.test(newPassword);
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
                  disabled={!canReset}
                  className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-xl bg-primary text-sm font-medium text-primary-foreground transition-transform hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
                  {submitting ? "Resetting Password…" : "Reset Password"}
                </button>
              </form>
            </>
          )}

          {/* ── STEP 4: SUCCESS ───────────────────────────────────────────── */}
          {step === 4 && (
            <div className="text-center py-4">
              <div className="mx-auto grid h-12 w-12 place-items-center rounded-2xl bg-emerald-500/10 text-emerald-500 mb-4">
                <ShieldCheck className="h-6 w-6" />
              </div>
              <h1 className="font-display text-2xl text-foreground">Password Reset Complete</h1>
              <p className="mt-2 text-sm text-muted-foreground leading-relaxed">
                Your account password was updated successfully. Redirecting to sign in...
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
          )}
        </div>
      </div>
    </div>
  );
}
