import { Cta } from "@/components/landing/Cta";
import { Evidence } from "@/components/landing/Evidence";
import { Hero } from "@/components/landing/Hero";
import { Limits } from "@/components/landing/Limits";
import { LiveData } from "@/components/landing/LiveData";
import { Nav } from "@/components/landing/Nav";
import { Pipeline } from "@/components/landing/Pipeline";
import { Security } from "@/components/landing/Security";
import { Stack } from "@/components/landing/Stack";
import { Stats } from "@/components/landing/Stats";

export default function Landing() {
  return (
    <>
      <Nav />
      <main>
        <Hero />
        <Stats />
        <Pipeline />
        <LiveData />
        <Evidence />
        <Security />
        <Stack />
        <Limits />
        <Cta />
      </main>
      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-5 py-6 text-sm text-muted sm:px-8">
          <span>Climate Almanac, a retrieval-augmented generation project.</span>
          <span>Weather and air quality from Open-Meteo.</span>
        </div>
      </footer>
    </>
  );
}
