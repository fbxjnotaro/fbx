import { distanceKm, offsetByKm } from "./location";
import type { DiscoveryEvent, LatLng } from "./types";

type DemoSeed = Omit<
  DiscoveryEvent,
  | "pageId"
  | "position"
  | "distanceKm"
  | "startsAt"
  | "endsAt"
  | "timeZone"
  | "isAllDay"
  | "offerHidden"
  | "isDemo"
  | "ticket"
> & {
  northKm: number;
  eastKm: number;
  dayOffset: number;
  startHour: number;
  durationMinutes: number;
};

/** Offsets in km from the searched center, so demo events follow whatever area is explored. */
const DEMO_SEEDS: DemoSeed[] = [
  {
    id: "demo-lakeside-run",
    kind: "sport",
    title: "Lakeside Run Club",
    description: "A social 5 km run along the waterfront. Meet at the harbour.",
    venue: "Harbour promenade",
    northKm: 0.5,
    eastKm: -0.6,
    dayOffset: 1,
    startHour: 9,
    durationMinutes: 60,
    price: { kind: "free" },
    perks: ["freeDrinks"],
    offer: "Water is included for every runner.",
    source: { kind: "functionalbox", host: "Lakeside Runners" },
  },
  {
    id: "demo-slow-flow",
    kind: "wellness",
    title: "Slow Flow by the Lake",
    description: "An outdoor yoga session with space for beginners. Bring a mat.",
    venue: "Lakeside meadow",
    northKm: 1.6,
    eastKm: 1.7,
    dayOffset: 1,
    startHour: 10.5,
    durationMinutes: 75,
    price: { kind: "paid", amount: 18, currency: "CHF" },
    perks: [],
    offer: null,
    source: { kind: "functionalbox", host: "Studio Flow" },
  },
  {
    id: "demo-winter-market",
    kind: "community",
    title: "Winter Market & Tasting",
    description: "Visit local stalls and sample food from regional producers.",
    venue: "Old town square",
    northKm: -3.9,
    eastKm: -2.6,
    dayOffset: 1,
    startHour: 12,
    durationMinutes: 240,
    price: { kind: "free" },
    perks: ["freeFood"],
    offer: "Tastings are included while supplies last.",
    source: {
      kind: "imported",
      name: "Community listing",
      organizerUrl: "https://example.com/winter-market",
    },
  },
  {
    id: "demo-trail-session",
    kind: "sport",
    title: "Trail Session",
    description: "A guided group run on mixed terrain.",
    venue: "Forest trailhead",
    northKm: 0.8,
    eastKm: 8.1,
    dayOffset: 2,
    startHour: 9.5,
    durationMinutes: 90,
    price: { kind: "free" },
    perks: [],
    offer: null,
    source: { kind: "functionalbox", host: "Trail Crew" },
  },
  {
    id: "demo-breathwork",
    kind: "wellness",
    title: "Breathwork & Tea",
    description: "A guided breathwork session with tea afterwards.",
    venue: "Riverside studio",
    northKm: 4.2,
    eastKm: -7.7,
    dayOffset: 2,
    startHour: 11,
    durationMinutes: 60,
    price: { kind: "paid", amount: 22, currency: "CHF" },
    perks: ["freeDrinks"],
    offer: "Tea is served after the session.",
    source: { kind: "functionalbox", host: "Breathe Collective" },
  },
  {
    id: "demo-open-gym",
    kind: "fitness",
    title: "Open Gym Morning",
    description: "Meet the local coaches and try an introductory strength circuit.",
    venue: "Community sports hall",
    northKm: -5.6,
    eastKm: 7.6,
    dayOffset: 2,
    startHour: 10,
    durationMinutes: 90,
    price: { kind: "free" },
    perks: ["freeFood"],
    offer: "A snack is included after the circuit.",
    source: { kind: "functionalbox", host: "Open Gym" },
  },
];

function atLocalTime(now: Date, dayOffset: number, hour: number): Date {
  const date = new Date(now);
  date.setDate(date.getDate() + dayOffset);
  date.setHours(Math.floor(hour), Math.round((hour % 1) * 60), 0, 0);
  return date;
}

export function demoEventsAround(center: LatLng, radiusKm: number, now: Date): DiscoveryEvent[] {
  return DEMO_SEEDS.map(({ northKm, eastKm, dayOffset, startHour, durationMinutes, ...seed }) => {
    const position = offsetByKm(center, northKm, eastKm);
    const startsAt = atLocalTime(now, dayOffset, startHour);
    return {
      ...seed,
      pageId: null,
      timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      isAllDay: false,
      position,
      distanceKm: distanceKm(center, position),
      startsAt,
      endsAt: new Date(startsAt.getTime() + durationMinutes * 60_000),
      offerHidden: false,
      isDemo: true,
      ticket: null,
    };
  }).filter((event) => event.distanceKm <= radiusKm);
}
