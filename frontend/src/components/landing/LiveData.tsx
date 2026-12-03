import { Cloud, Locate, MapPin, Wind } from "lucide-react";
import { Reveal, TextReveal } from "@/components/motion";

const flow = [
  { icon: Locate, title: "Your browser asks permission", body: "When you open Live conditions, the browser asks if it may use your location. Say no and you can search any city instead." },
  { icon: MapPin, title: "Coordinates become a place name", body: "Our server asks a free reverse-geocoding service what is at those coordinates, sending only the numbers. Nothing is stored; the result is kept in your own browser." },
  { icon: Cloud, title: "Weather and air quality are fetched", body: "Current conditions, the next 24 hours and six pollutants come from Open-Meteo, a free open data service that needs no key. Your browser asks it directly, with our server as a backup." },
  { icon: Wind, title: "Readings are explained, not just shown", body: "PM2.5 and PM10 are placed on the WHO 2021 guideline bands, and plain-language guidance is shown for air, heat and UV." },
];

const shown = ["Temperature and feels-like", "Humidity, wind, pressure", "UV index", "PM2.5 and PM10", "Ozone, NO₂, SO₂, CO", "24-hour temperature and PM2.5 charts"];

export function LiveData() {
  return (
    <section id="live" className="relative isolate scroll-mt-20 overflow-hidden border-y border-line bg-tint/30 py-24">
      <div className="mx-auto max-w-6xl px-5 sm:px-8">
        <Reveal><p className="mb-3 text-sm font-medium uppercase tracking-[0.14em] text-accent-text">Live data</p></Reveal>
        <TextReveal as="h2" className="max-w-3xl text-[2.25rem] sm:text-5xl" text="Today’s weather where you are, fetched the moment you look." />

        <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {flow.map((f, i) => (
            <Reveal key={f.title} delay={i * 110} className="panel p-6">
              <span className="mb-4 flex size-10 items-center justify-center rounded-xl bg-primary/15 text-primary" aria-hidden="true"><f.icon size={19} /></span>
              <p className="num text-xs text-muted">{i + 1}</p>
              <h3 className="mt-1 text-xl">{f.title}</h3>
              <p className="mt-2 text-[0.95rem] text-muted">{f.body}</p>
            </Reveal>
          ))}
        </div>

        <Reveal className="mt-10 flex flex-wrap items-center gap-2.5">
          <span className="mr-1 text-sm font-medium">What you see:</span>
          {shown.map((s) => <span key={s} className="rounded-full border border-line bg-surface px-3.5 py-1.5 text-sm">{s}</span>)}
        </Reveal>
      </div>
    </section>
  );
}
