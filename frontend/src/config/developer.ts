/** Edit this file to change the Developer page. Empty links/email are hidden. */
export type Developer = { name: string; initials: string; role: string; blurb: string; links: Array<{ label: string; href: string }>; email: string };

export const DEVELOPERS: Developer[] = [
  {
    name: "Bibek Bista", initials: "BB", role: "Developer",
    blurb: "Helped design and build Capital Bridge, from the first sketch to the last screen.",
    links: [], // e.g. { label: "GitHub", href: "https://github.com/you" }
    email: "",
  },
  {
    name: "Tuphan Shahi", initials: "TS", role: "Developer",
    blurb: "Helped design and build Capital Bridge, so projects in Nepal have a place to grow.",
    links: [],
    email: "",
  },
];
