export type Due = { day: string; label: string; past: boolean };
export type Row = {
  key: string;
  program: string;
  name: string;
  country: string;
  reason: string;
  fields: Record<string, string>;
  dates: Due[];
  points: Record<string, number>;
  score: number;
  refs: string[];
};
export type Track = { stage: string; note: string };
export type Lead = {
  url: string;
  kind: string;
  country: string;
  name: string;
  title?: string;
  facts?: Record<string, string>;
  error?: string;
  checked: string;
};
export type Data = {
  profile: Record<string, any>;
  rows: Row[];
  tracking: Record<string, Track>;
  cap: number;
  updated: string;
  alerts: string[];
  leads: Lead[];
  stages: string[];
};
export const demo: Data | undefined = (window as any).sample;
let key = "";
export function unlock(value: string) {
  key = value.trim();
}
export async function api(path: string, body?: unknown) {
  if (demo) {
    if (path === "/track") {
      let tr = body as Track & { key: string };
      demo.tracking[tr.key] = tr;
    }
    return structuredClone(demo);
  }
  const res = await fetch(path, {
    method: body ? "POST" : "GET",
    cache: "no-store",
    redirect: "error",
    headers: {
      Authorization: "Bearer " + key,
      "Content-Type": "application/json",
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (res.status === 401 && document.querySelector("main")) location.reload();
  if (!res.ok)
    throw Error(
      res.status === 409
        ? "Wait for the scan to finish."
        : res.status === 422
          ? "Check your profile fields and GPA scale."
          : "Request failed. Try again.",
    );
  return res.json();
}
export const today = demo
  ? demo.updated.slice(0, 10)
  : new Date().toLocaleDateString("sv-SE", { timeZone: "Asia/Kolkata" });
export const format = (s: string) =>
  new Date(s.slice(0, 10) + "T12:00:00").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
export const left = (s: string) => {
  const n = Math.round((Date.parse(s) - Date.parse(today)) / 86400000);
  return n < 0
    ? "Past"
    : n === 0
      ? "Today"
      : n === 1
        ? "Tomorrow"
        : n + " days left";
};
export const funded = (r: Row) =>
  r.fields.decision.startsWith("Funding confirmed") ||
  r.fields.decision === "Eligible";
export function calendar(events: { r: Row; d: Due }[]) {
  const escape = (s: string) =>
    s
      .replaceAll("\\", "\\\\")
      .replace(/[\r\n]+/g, "\\n")
      .replace(/[,;]/g, "\\$&");
  const iso = (s: string) => s.replace(/[-:]/g, "").split(".")[0] + "Z";
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//ScholarScout//Deadlines//EN",
  ];
  events.forEach(({ r, d }, i) => {
    const raw = r.fields[d.label + "_deadline"] || d.day;
    const timed = /T.*(Z|[+-]\d\d:\d\d)$/.test(raw) && !isNaN(Date.parse(raw));
    lines.push(
      "BEGIN:VEVENT",
      "UID:" +
        d.day +
        "-" +
        i +
        "-" +
        encodeURIComponent(r.key) +
        "@scholarscout",
      "DTSTAMP:" + iso(new Date().toISOString()),
      timed
        ? "DTSTART:" + iso(new Date(raw).toISOString())
        : "DTSTART;VALUE=DATE:" + d.day.replaceAll("-", ""),
      "SUMMARY:" + escape(r.program + " · " + d.label),
      "END:VEVENT",
    );
  });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([[...lines, "END:VCALENDAR", ""].join("\r\n")], {
      type: "text/calendar",
    }),
  );
  link.download = "ScholarScout.ics";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
