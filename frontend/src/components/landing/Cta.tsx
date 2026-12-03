import Link from "next/link";
import { Aurora } from "@/components/Aurora";
import { Reveal, TextReveal } from "@/components/motion";

export function Cta() {
  return (
    <section className="relative isolate overflow-hidden px-5 py-24 sm:px-8">
      <Aurora />
      <Reveal from="scale" className="glass glass-sheen mx-auto max-w-3xl px-6 py-14 text-center sm:px-12">
        <TextReveal as="h2" className="text-[2.25rem] sm:text-5xl" text="Ask something you’ve always wondered about the air." />
        <p className="mx-auto mt-4 max-w-xl text-muted">Create a free account to keep your conversations and follow the places you care about.</p>
        <div className="mt-8 flex flex-wrap justify-center gap-3">
          <Link href="/register" className="btn btn-primary px-7 py-3.5">Create your account</Link>
          <Link href="/login" className="btn btn-ghost px-7 py-3.5">Sign in</Link>
        </div>
      </Reveal>
    </section>
  );
}
