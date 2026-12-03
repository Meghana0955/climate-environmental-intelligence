"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth";
import { Contours } from "./Contours";
import { GoogleButton } from "./GoogleButton";
import { Wordmark } from "./Wordmark";

const input =
  "mt-1.5 w-full rounded-md border border-line bg-surface px-3 py-2.5 text-ink placeholder:text-muted/70 focus:border-primary";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const { user, loading, login, register, loginWithGoogle } = useAuth();
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const isRegister = mode === "register";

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
    <div className="grid min-h-dvh lg:grid-cols-2">
      <div className="flex flex-col px-6 py-8 sm:px-12">
        <Wordmark />
        <div className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center py-10">
          <h1 className="text-[2.25rem]">{isRegister ? "Create your account" : "Welcome back"}</h1>
          <p className="mt-2 text-muted">
            {isRegister ? "Save your conversations and the cities you follow." : "Pick up your conversations and saved cities."}
          </p>

          <form
            className="mt-8"
            onSubmit={(e) => {
              e.preventDefault();
              void run(() => (isRegister ? register(name, email, password) : login(email, password)));
            }}
          >
            {isRegister && (
              <label className="mb-4 block text-sm font-medium">
                Name
                <input className={input} value={name} onChange={(e) => setName(e.target.value)}
                  required maxLength={120} autoComplete="name" />
              </label>
            )}
            <label className="mb-4 block text-sm font-medium">
              Email
              <input className={input} type="email" value={email} onChange={(e) => setEmail(e.target.value)}
                required autoComplete="email" />
            </label>
            <label className="block text-sm font-medium">
              Password
              <input className={input} type="password" value={password} onChange={(e) => setPassword(e.target.value)}
                required minLength={isRegister ? 8 : undefined} maxLength={128}
                autoComplete={isRegister ? "new-password" : "current-password"}
                aria-describedby={isRegister ? "pw-hint" : undefined} />
            </label>
            {isRegister && <p id="pw-hint" className="mt-1.5 text-sm text-muted">At least 8 characters.</p>}

            <p role="alert" className="mt-4 min-h-6 text-sm text-danger">{error}</p>

            <button type="submit" disabled={busy}
              className="mt-2 w-full rounded-md bg-primary px-4 py-3 font-medium text-on-primary hover:bg-primary-hover disabled:opacity-60">
              {busy ? "One moment…" : isRegister ? "Create account" : "Sign in"}
            </button>
          </form>

          <GoogleButton onCredential={(c) => void run(() => loginWithGoogle(c))} />

          <p className="mt-8 text-sm text-muted">
            {isRegister ? "Already registered? " : "New here? "}
            <Link href={isRegister ? "/login" : "/register"} className="font-medium text-primary underline underline-offset-2">
              {isRegister ? "Sign in" : "Create an account"}
            </Link>
          </p>
        </div>
      </div>
      <div className="hidden items-center justify-center bg-sand lg:flex">
        <Contours className="w-4/5 max-w-xl" />
      </div>
    </div>
  );
}
