import { Eye, Gauge, KeyRound, Lock, ShieldCheck, UserRound } from "lucide-react";
import { Reveal, TextReveal } from "@/components/motion";

const items = [
  { icon: KeyRound, title: "Passwords are never stored", body: "Only an argon2id hash is saved. Logging in with an unknown email takes the same time and shows the same message as a wrong password." },
  { icon: Lock, title: "Sessions JavaScript can’t read", body: "Sign-in uses httpOnly cookies: a 30-minute access token and a 14-day refresh token that is only sent to the refresh endpoint." },
  { icon: ShieldCheck, title: "Google sign-in checked server-side", body: "Google’s token is verified for signature, audience and expiry, and the email must be verified before an account is created or linked." },
  { icon: Gauge, title: "Throttled against abuse", body: "Eight wrong passwords a minute locks an account briefly; chat is capped per user so one person can’t use up the AI quota." },
  { icon: UserRound, title: "Your chats are yours", body: "Every conversation and saved place belongs to one account. Asking for someone else’s returns “not found”, not “forbidden”." },
  { icon: Eye, title: "No ads, no trackers", body: "The only things that leave our server: your question and the retrieved passages go to Gemini, and coordinates go to Open-Meteo and a reverse-geocoding service." },
];

export function Security() {
  return (
    <section id="security" className="mx-auto max-w-6xl scroll-mt-20 px-5 py-24 sm:px-8">
      <Reveal><p className="mb-3 text-sm font-medium uppercase tracking-[0.14em] text-accent-text">Security and privacy</p></Reveal>
      <TextReveal as="h2" className="max-w-3xl text-[2.25rem] sm:text-5xl" text="Built so you can see what happens to your data." />
      <div className="mt-12 grid gap-x-10 gap-y-9 sm:grid-cols-2 lg:grid-cols-3">
        {items.map((it, i) => (
          <Reveal key={it.title} delay={(i % 3) * 100} className="flex gap-4">
            <span className="mt-1 flex size-10 shrink-0 items-center justify-center rounded-xl border border-line bg-surface/70 text-primary" aria-hidden="true"><it.icon size={19} /></span>
            <div>
              <h3 className="text-xl">{it.title}</h3>
              <p className="mt-1.5 text-[0.95rem] text-muted">{it.body}</p>
            </div>
          </Reveal>
        ))}
      </div>
    </section>
  );
}
