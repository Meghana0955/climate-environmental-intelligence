"use client";

import { Bookmark, CloudSun, Eye, EyeOff, Loader2, Lock, Mail, MessageSquareText, User } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth";
import { Aurora } from "./Aurora";
import { Contours } from "./Contours";
import { GoogleButton } from "./GoogleButton";
import { Wordmark } from "./Wordmark";

const field =
  "w-full rounded-xl border border-white/50 bg-white/45 py-3 pl-11 pr-4 text-ink placeholder:text-muted/70 shadow-inner shadow-white/30 backdrop-blur-sm transition focus:border-primary focus:bg-white/70 dark:border-white/10 dark:bg-white/5 dark:shadow-none dark:focus:bg-white/10";

const perks = [
  { icon: MessageSquareText, title: "Answers with receipts", body: "Every reply lists the passages it was built from." },
  { icon: CloudSun, title: "Weather for where you are", body: "Live conditions and air quality, explained." },
  { icon: Bookmark, title: "Your conversations, kept", body: "Pick up any chat later, with its sources." },
];

/** 0-3: length and variety. A rough guide only; the server enforces the real minimum (8). */
function strength(pw: string): number {
  if (pw.length < 8) return 0;
  const variety = [/[a-z]/, /[A-Z]/, /\d/, /[^A-Za-z0-9]/].filter((r) => r.test(pw)).length;
  if (pw.length >= 12 && variety >= 3) return 3;
  return variety >= 3 || pw.length >= 12 ? 2 : 1;
}
const STRENGTH_LABEL = ["Too short", "Okay", "Good", "Strong"];

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const { user, loading, login, register, loginWithGoogle } = useAuth();
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const isRegister = mode === "register";
  const score = strength(password);

  useEffect(() => {
    if (!loading && user) router.replace("/chat");
  }, [loading, user, router]);

  async function run(action: () => Promise<void>) {
    setError(null);
    setBusy(true);
    try {
      await action();
      router.replace("/chat");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong.");
      setBusy(false);
    }
  }

  return (
    <div className="relative isolate flex min-h-dvh flex-col overflow-hidden">
      <Aurora />
      <Contours className="contours-spin pointer-events-none absolute -left-40 top-1/4 -z-10 w-[44rem] opacity-40" />

      <header className="mx-auto flex w-full max-w-6xl items-center justify-between px-5 py-5 sm:px-8">
        <Wordmark />
        <Link href="/" className="text-sm text-muted hover:text-ink">Back to home</Link>
      </header>

      <div className="mx-auto grid w-full max-w-6xl flex-1 items-center gap-12 px-5 pb-12 sm:px-8 lg:grid-cols-[1fr_28rem]">
        <div className="hidden lg:block">
          <h1 className="rise max-w-lg text-[3.25rem] leading-[1.05]">
            {isRegister ? <>Start asking <em className="gradient-text">better</em> questions.</> : <>Good to <em className="gradient-text">see you</em> again.</>}
          </h1>
          <p className="rise mt-5 max-w-md text-lg text-muted" style={{ ["--d" as string]: "120ms" }}>
            {isRegister ? "Free, private, and built so you can check every answer." : "Your conversations and saved places are right where you left them."}
          </p>
          <ul className="mt-10 space-y-5">
            {perks.map((p, i) => (
              <li key={p.title} className="rise flex gap-4" style={{ ["--d" as string]: `${260 + i * 130}ms` }}>
                <span className="glass flex size-11 shrink-0 items-center justify-center !rounded-xl text-primary" aria-hidden="true"><p.icon size={19} /></span>
                <div><p className="font-semibold">{p.title}</p><p className="text-muted">{p.body}</p></div>
              </li>
            ))}
          </ul>
        </div>

        <div className="rise glass glass-sheen mx-auto w-full max-w-md p-7 sm:p-9" style={{ ["--d" as string]: "100ms" }}>
          <h2 className="text-[1.9rem] lg:hidden">{isRegister ? "Create your account" : "Welcome back"}</h2>
          <h2 className="hidden text-[1.9rem] lg:block">{isRegister ? "Create your account" : "Sign in"}</h2>
          <p className="mt-1.5 text-muted">
            {isRegister ? "It takes about ten seconds." : "Use the email you registered with."}
          </p>

          <form
            className="mt-7 space-y-4"
            onSubmit={(e) => {
              e.preventDefault();
              void run(() => (isRegister ? register(name, email, password) : login(email, password)));
            }}
          >
            {isRegister && (
              <label className="block text-sm font-medium">
                Name
                <span className="relative mt-1.5 block">
                  <User size={17} aria-hidden className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-muted" />
                  <input className={field} value={name} onChange={(e) => setName(e.target.value)} required maxLength={120} autoComplete="name" placeholder="Your name" />
                </span>
              </label>
            )}
            <label className="block text-sm font-medium">
              Email
              <span className="relative mt-1.5 block">
                <Mail size={17} aria-hidden className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-muted" />
                <input className={field} type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" placeholder="you@example.com" />
              </span>
            </label>
            <label className="block text-sm font-medium">
              Password
              <span className="relative mt-1.5 block">
                <Lock size={17} aria-hidden className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-muted" />
                <input className={`${field} pr-12`} type={show ? "text" : "password"} value={password} onChange={(e) => setPassword(e.target.value)}
                  required minLength={isRegister ? 8 : undefined} maxLength={128}
                  autoComplete={isRegister ? "new-password" : "current-password"} aria-describedby={isRegister ? "pw-hint" : undefined}
                  placeholder={isRegister ? "At least 8 characters" : "Your password"} />
                <button type="button" onClick={() => setShow((s) => !s)} aria-label={show ? "Hide password" : "Show password"} aria-pressed={show}
                  className="absolute right-2 top-1/2 flex size-9 -translate-y-1/2 items-center justify-center rounded-lg text-muted hover:text-ink">
                  {show ? <EyeOff size={17} aria-hidden /> : <Eye size={17} aria-hidden />}
                </button>
              </span>
            </label>

            {isRegister && (
              <div id="pw-hint" aria-live="polite">
                <div className="flex gap-1.5" aria-hidden="true">
                  {[1, 2, 3].map((n) => (
                    <span key={n} className="h-1.5 flex-1 rounded-full bg-line transition-colors duration-300"
                      style={score >= n ? { background: score === 3 ? "var(--primary)" : "var(--accent)" } : undefined} />
                  ))}
                </div>
                <p className="mt-1.5 text-sm text-muted">{password ? STRENGTH_LABEL[score] : "Use 12+ characters with a mix of letters and numbers for Strong."}</p>
              </div>
            )}

            <p role="alert" className="min-h-5 text-sm text-danger">{error}</p>

            <button type="submit" disabled={busy} className="btn btn-primary w-full py-3.5">
              {busy ? <><Loader2 size={17} className="animate-spin" aria-hidden /> One moment…</> : isRegister ? "Create account" : "Sign in"}
            </button>
          </form>

          <GoogleButton onCredential={(c) => void run(() => loginWithGoogle(c))} />

          <p className="mt-7 text-center text-sm text-muted">
            {isRegister ? "Already registered? " : "New here? "}
            <Link href={isRegister ? "/login" : "/register"} className="font-semibold text-primary underline underline-offset-2">
              {isRegister ? "Sign in" : "Create an account"}
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
