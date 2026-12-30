import { unlock } from "./model";
import { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import * as Dialog from "@radix-ui/react-dialog";
import {
  LayoutDashboard,
  Compass,
  Bookmark,
  Columns3,
  CalendarDays,
  Database,
  GraduationCap,
  Sun,
  Moon,
  Menu,
  Search,
  UserRound,
  ArrowUpRight,
  RefreshCw,
  ChevronRight,
  ArrowRight,
  Download,
  X,
  Check,
  SlidersHorizontal,
  BookOpen,
  Scale,
} from "lucide-react";
import {
  api,
  calendar,
  Data,
  Row,
  Track,
  Lead,
  demo,
  format,
  left,
  funded,
} from "./model";

const nav = [
  ["Overview", LayoutDashboard],
  ["Discover", Compass],
  ["Saved", Bookmark],
  ["Applications", Columns3],
  ["Calendar", CalendarDays],
  ["Sources", Database],
] as const;
const titles = [
  "Overview",
  "Discover programmes",
  "Saved programmes",
  "Applications",
  "Deadlines",
  "Source evidence",
];
const attrs = [
  "current award",
  "coverage",
  "application fee",
  "MOI",
  "admissions",
  "scholarship_deadline",
  "admission_deadline",
  "referee_deadline",
];
function links(urls: string[]) {
  return urls
    .filter((x) => x?.startsWith("https://"))
    .map((x) => (
      <a className="source" key={x} target="_blank" rel="noreferrer" href={x}>
        {x}
        <ArrowUpRight />
      </a>
    ));
}
function Facts({ fields }: { fields: Record<string, string> }) {
  return (
    <dl>
      {Object.entries(fields).map(([k, v]) => (
        <div key={k}>
          <dt>{k.replaceAll("_", " ")}</dt>
          <dd>{v}</dd>
        </div>
      ))}
    </dl>
  );
}
const steps = [
  [
    ["citizenship", "Citizenship"],
    ["study", "Country of study"],
    ["degree", "Previous degree"],
    ["institution", "University"],
  ],
  [
    ["year", "Graduation year"],
    ["gpa", "GPA"],
    ["scale", "GPA scale"],
    ["ielts", "IELTS · optional"],
    ["moi", "English-medium letter", ["Unavailable", "Available"]],
  ],
  [
    ["target", "Target degree", ["Both", "Master", "PhD"]],
    ["countries", "Preferred countries, separated by commas"],
    ["round", "Application round", ["Unknown", "EU", "Non-EU"]],
    ["max_usd", "Maximum fee in USD"],
    ["show_partial", "Funding", ["Full tuition", "Include partial awards"]],
  ],
];
function Wizard({ data, done }: { data: Data; done: () => void }) {
  const [step, set] = useState(0),
    [error, err] = useState(""),
    [busy, wait] = useState(false);
  const [p, change] = useState<Record<string, any>>({
    max_usd: 30,
    ...data.profile,
    countries: data.profile.countries?.join(", ") || "",
  });
  return (
    <form
      onSubmit={async (e) => {
        e.preventDefault();
        if (step === 1 && +p.gpa > +p.scale)
          return err("GPA cannot exceed its scale.");
        err("");
        if (step < 2) return set(step + 1);
        wait(true);
        try {
          await api("/profile", {
            ...p,
            countries: p.countries
              .split(",")
              .map((s: string) => s.trim())
              .filter(Boolean),
            ielts: p.ielts || null,
          });
          done();
        } catch (e) {
          err(String(e));
          wait(false);
        }
      }}
    >
      <div className="flex gap-2 my-5">
        {steps.map((_, i) => (
          <div className={"bar " + (i <= step ? "active" : "")} key={i} />
        ))}
      </div>
      <h2>
        {step + 1} of 3 ·{" "}
        {["Education", "Grades and English", "Search preferences"][step]}
      </h2>
      <p>Stored locally on this device.</p>
      {steps[step].map((field) => {
        let key = field[0] as string,
          options = field[2] as string[],
          bool = ["moi", "show_partial"].includes(key),
          num = ["year", "gpa", "scale", "ielts", "max_usd"].includes(key);
        return (
          <label key={key}>
            {field[1]}
            {options ? (
              <select
                name={key}
                value={bool ? String(!!p[key]) : p[key] || options[0]}
                onChange={(e) =>
                  change({
                    ...p,
                    [key]: bool ? e.target.value === "true" : e.target.value,
                  })
                }
              >
                {options.map((x, i) => (
                  <option value={bool ? String(!!i) : x} key={x}>
                    {x}
                  </option>
                ))}
              </select>
            ) : (
              <input
                required={!["ielts", "countries"].includes(key)}
                type={num ? "number" : "text"}
                step={key === "year" ? 1 : key === "ielts" ? 0.5 : "any"}
                min={key === "scale" ? 0.01 : 0}
                name={key}
                value={p[key] ?? ""}
                onChange={(e) => change({ ...p, [key]: e.target.value })}
              />
            )}
          </label>
        );
      })}
      <p role="alert">{error}</p>
      <div className="flex justify-between">
        {step > 0 && (
          <button type="button" onClick={() => set(step - 1)}>
            Back
          </button>
        )}
        <button className="primary ml-auto" disabled={busy}>
          {step === 2 ? "Save profile" : "Continue"}
          <ArrowRight />
        </button>
      </div>
    </form>
  );
}
function Details({
  r,
  t,
  d,
  save,
}: {
  r: Row;
  t: Track;
  d: Data;
  save: (r: Row, s: string, n: string) => void;
}) {
  const [note, write] = useState(t.note),
    [stage, set] = useState(t.stage);
  return (
    <>
      <p>
        {r.name} · {r.country}
      </p>
      <div className="decision">{r.fields.decision}</div>
      <p>{r.reason}</p>
      <label>
        Application stage
        <select value={stage} onChange={(e) => set(e.target.value)}>
          {d.stages.map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
      </label>
      <label>
        Private notes
        <textarea
          maxLength={3000}
          rows={3}
          value={note}
          onChange={(e) => write(e.target.value)}
        />
      </label>
      <button className="primary" onClick={() => save(r, stage, note)}>
        Save progress
      </button>
      <h2>Eligibility checklist</h2>
      <Facts fields={r.fields} />
      <details>
        <summary>Evidence score · {r.score}/100</summary>
        <p>
          Points reflect available information. Exclusions override the score.
        </p>
        <Facts
          fields={Object.fromEntries(
            Object.entries(r.points).map(([k, v]) => [k, String(v)]),
          )}
        />
      </details>
      <h2>Official sources</h2>
      {links(r.refs)}
      {!r.refs.length && <p>Fictional example</p>}
    </>
  );
}
function App() {
  const [data, update] = useState<Data>(),
    [page, set] = useState(0),
    [mobile, menu] = useState(false),
    [dark, theme] = useState(false),
    [query, search] = useState(""),
    [filter, filterBy] = useState("All"),
    [compare, pick] = useState<Row[]>([]),
    [modal, open] = useState<Row | Lead | "Profile" | "Compare" | null>(null),
    [scan, status] = useState(""),
    [error, err] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const go = (i: number) => {
    set(i);
    menu(false);
    search("");
    filterBy("All");
    if (i === 1)
      try {
        filterBy(localStorage.getItem("filter") || "All");
      } catch {}
  };
  async function load() {
    try {
      const d = await api("/data");
      update(d);
      pick((old) =>
        d.rows.filter((x: Row) => old.some((y) => x.key === y.key)),
      );
      if (!d.profile.citizenship) open("Profile");
    } catch (e) {
      err(String(e));
    }
  }
  async function poll() {
    try {
      let [running, msg] = await api("/status");
      status(running ? msg : "");
      if (running) setTimeout(poll, 2000);
      else {
        if (msg.startsWith("Failed")) err(msg);
        await load();
      }
    } catch (e) {
      status("");
      err(String(e));
    }
  }
  useEffect(() => {
    if (demo) load();
    if (!demo) {
      let timer: number;
      const reset = () => {
        clearTimeout(timer);
        timer = window.setTimeout(() => location.reload(), 15 * 60 * 1000);
      };
      for (const event of ["pointerdown", "keydown", "wheel", "touchstart"])
        window.addEventListener(event, reset);
      reset();
    }
    try {
      theme(localStorage.getItem("theme") === "dark");
    } catch {}
    const hot = (e: KeyboardEvent) => {
      if (
        e.key === "/" &&
        !document.querySelector("[role=dialog]") &&
        !["INPUT", "TEXTAREA"].includes(document.activeElement?.tagName || "")
      ) {
        e.preventDefault();
        input.current?.focus();
      }
    };
    window.addEventListener("keydown", hot);
    return () => window.removeEventListener("keydown", hot);
  }, []);
  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
  }, [dark]);
  if (!data)
    return demo ? (
      <p>Opening ScholarScout…</p>
    ) : (
      <form
        className="unlock"
        onSubmit={async (e) => {
          e.preventDefault();
          unlock(String(new FormData(e.currentTarget).get("key")));
          try {
            await api("/status");
            err("");
            await load();
            poll();
          } catch {
            unlock("");
            err("Cannot unlock. Check the current launch key and server.");
          }
        }}
      >
        <div className="brand">
          <BookOpen /> ScholarScout
        </div>
        <h1>Unlock your workspace</h1>
        <p>
          Copy the key from <b>private/access.txt</b> inside your project
          folder. It changes each time the server starts.
        </p>
        <label>
          Launch key
          <input
            name="key"
            type="password"
            autoComplete="off"
            required
            maxLength={64}
          />
        </label>
        <p role="alert">{error}</p>
        <button className="primary">Unlock</button>
        <details>
          <summary>Using Docker?</summary>
          <code>docker compose exec finder cat private/access.txt</code>
        </details>
      </form>
    );
  const d = data,
    stage = (r: Row) => d.tracking[r.key]?.stage || "Untracked";
  async function save(r: Row, s: string, n = d.tracking[r.key]?.note || "") {
    try {
      await api("/track", { key: r.key, stage: s, note: n });
      open(null);
      await load();
    } catch (e) {
      err(String(e));
    }
  }
  const match = (s: string) => s.toLowerCase().includes(query.toLowerCase());
  const active = d.rows.filter((r) => r.fields.decision !== "Excluded");
  const all = [
    ...d.rows,
    ...Object.keys(d.tracking)
      .filter((k) => !d.rows.some((r) => r.key === k))
      .map(
        (key) =>
          ({
            key,
            program: key.split(" | ").pop()!,
            name: "Previous intake",
            country: "",
            dates: [],
            fields: { decision: "Archived" },
            points: {},
            score: 0,
            reason: "Check current availability",
            refs: [],
          }) as Row,
      ),
  ];
  const rows = (page === 2 || page === 3 ? all : d.rows).filter(
    (r) =>
      match([r.program, r.name, r.country].join(" ")) &&
      (![2, 3].includes(page) || stage(r) !== "Untracked"),
  );
  const events = rows
    .filter((r) => r.fields.decision !== "Excluded")
    .flatMap((r) => r.dates.map((dt) => ({ r, d: dt })))
    .sort((a, b) => a.d.day.localeCompare(b.d.day));
  const upcoming = events.filter((x) => !x.d.past);
  const options = [
    "All",
    "Full funding",
    "No application fee",
    "MOI evidence",
    "Excluded",
  ];
  const filtered = rows.filter(
    (r) =>
      filter === "All" ||
      (filter === "Full funding" && funded(r)) ||
      (filter === "No application fee" &&
        r.fields["application fee"] === "no application fee") ||
      (filter === "MOI evidence" &&
        r.fields.MOI?.startsWith("English-medium study certificate allowed")) ||
      (filter === "Excluded" && r.fields.decision === "Excluded"),
  );
  const boards = d.stages.slice(1);
  const leadRows = d.leads.filter(
    (l) =>
      match([l.title, l.name, l.country].join(" ")) &&
      (filter === "All" || l.kind === filter),
  );
  function choose(r: Row) {
    pick(
      compare.some((x) => x.key === r.key)
        ? compare.filter((x) => x.key !== r.key)
        : [...compare, r],
    );
  }
  function listing(r: Row) {
    const saved = stage(r) !== "Untracked",
      selected = compare.some((x) => x.key === r.key);
    return (
      <div className="listing" key={r.key}>
        {page !== 0 && (
          <input
            type="checkbox"
            aria-label={"Compare " + r.program}
            checked={selected}
            disabled={!selected && compare.length >= 3}
            onChange={() => choose(r)}
          />
        )}
        <button className="identity" onClick={() => open(r)}>
          <span className="crest">
            {r.name
              .split(" ")
              .slice(0, 2)
              .map((w) => w[0])
              .join("")}
          </span>
          <span>
            {r.program}
            <small>
              {r.name} · {r.country}
            </small>
          </span>
        </button>
        <div className={"award " + (funded(r) ? "positive" : "")}>
          <span>
            {funded(r) ? <Check /> : null}
            {r.fields.decision.split(" ·")[0]}
          </span>
          <small>
            {r.fields.coverage?.startsWith("Full")
              ? r.fields.coverage.split(". ")[0]
              : "Application fee · " +
                (r.fields["application fee"] || "unknown")}
          </small>
        </div>
        <button
          aria-label={saved ? "Manage saved application" : "Save " + r.program}
          title={saved ? stage(r) : "Save"}
          onClick={() => (saved ? open(r) : save(r, "Saved"))}
        >
          <Bookmark
            fill={saved ? "currentColor" : "none"}
            className={saved ? "blue" : ""}
          />
        </button>
      </div>
    );
  }
  function dates(items: typeof events) {
    return items.map(({ r, d: dt }) => (
      <button key={r.key + dt.label} className="date" onClick={() => open(r)}>
        <time>{format(dt.day).slice(0, 6)}</time>
        <span>
          {r.program}
          <small className="capitalize">
            {dt.label} · {r.name}
          </small>
        </span>
        <em>{left(dt.day)}</em>
        <ChevronRight />
      </button>
    ));
  }
  const empty = (
    <p className="empty">
      {query || filter !== "All"
        ? "No results for these filters."
        : page === 2
          ? "Bookmark a programme to add it here."
          : "No records here yet. Refresh sources or review the source list."}
    </p>
  );
  const heading = (text: string, i: number) => (
    <div className="heading">
      <h2>{text}</h2>
      <button onClick={() => go(i)}>
        View all <ArrowRight />
      </button>
    </div>
  );
  const shownEvents =
    filter === "Past" ? events.filter((x) => x.d.past) : upcoming;
  return (
    <>
      <aside className={mobile ? "visible" : ""}>
        <div className="brand">
          <span>
            <BookOpen />
          </span>
          ScholarScout
        </div>
        <nav>
          {nav.map(([name, Icon], i) => (
            <button
              className={page === i ? "current" : ""}
              key={name}
              onClick={() => go(i)}
            >
              <Icon />
              {name}
              {i === 2 && (
                <small>
                  {all.filter((r) => stage(r) !== "Untracked").length}
                </small>
              )}
            </button>
          ))}
        </nav>
        <footer>
          {!demo && (
            <button onClick={() => location.reload()}>Lock workspace</button>
          )}
          <button
            onClick={() => {
              theme(!dark);
              try {
                localStorage.setItem("theme", dark ? "light" : "dark");
              } catch {}
            }}
          >
            {dark ? <Sun /> : <Moon />}
            {dark ? "Light" : "Dark"} mode
          </button>
          {!demo && (
            <button
              onClick={() => {
                menu(false);
                open("Profile");
              }}
            >
              <UserRound />
              My profile
            </button>
          )}
          <small>
            {demo
              ? "Fictional demo · resets on reload"
              : "Local workspace · USD " + d.cap + " cap"}
          </small>
        </footer>
      </aside>
      {mobile && (
        <button
          className="veil"
          aria-label="Close menu"
          onClick={() => menu(false)}
        />
      )}
      <main>
        <header>
          <button className="hamb" onClick={() => menu(true)} aria-label="Menu">
            <Menu />
          </button>
          <div className="search">
            <Search />
            <input
              ref={input}
              placeholder="Search this view"
              value={query}
              onChange={(e) => search(e.target.value)}
            />
            <kbd>/</kbd>
          </div>
          <small className="ml-auto">
            {demo
              ? "Demo data"
              : d.updated
                ? "Checked " + format(d.updated)
                : "Ready to scan"}
          </small>
          {!demo && (
            <button
              className="primary"
              disabled={!!scan || !d.profile.citizenship}
              onClick={async () => {
                try {
                  err("");
                  status("Starting");
                  await api("/refresh", {});
                  poll();
                } catch (e) {
                  err(String(e));
                  status("");
                }
              }}
            >
              <RefreshCw className={scan ? "animate-spin" : ""} />
              {scan || "Refresh sources"}
            </button>
          )}
        </header>
        <section>
          <div className="flex items-center justify-between flex-wrap gap-3">
            <h1>{titles[page]}</h1>
            {page === 4 && (
              <button
                disabled={!shownEvents.length}
                className="primary"
                onClick={() => calendar(shownEvents)}
              >
                <Download />
                Export calendar
              </button>
            )}
            {page === 1 && (
              <button
                className="primary"
                onClick={() => {
                  go(5);
                  filterBy("PhD");
                }}
              >
                <GraduationCap />
                PhD leads
              </button>
            )}
          </div>
          {error && <p role="alert">{error}</p>}
          {d.alerts.map((x) => (
            <p key={x}>{x}</p>
          ))}
          {page === 0 && (
            <>
              <p>
                {active.length
                  ? active.length +
                    " programmes to review · " +
                    active.filter(funded).length +
                    " with confirmed funding · " +
                    upcoming.length +
                    " upcoming deadlines"
                  : "Set up your profile and refresh sources to find programmes."}
              </p>
              {heading("Coming up", 4)}
              <div className="sheet">
                {dates(upcoming.slice(0, 3))}
                {!upcoming.length && empty}
              </div>
              {heading("Programmes to review", 1)}
              <div className="sheet">
                {rows
                  .filter((r) => r.fields.decision !== "Excluded")
                  .slice(0, 5)
                  .map(listing)}
                {!rows.some((r) => r.fields.decision !== "Excluded") && empty}
              </div>
            </>
          )}
          {[1, 2, 4, 5].includes(page) && (
            <div className="tools">
              <SlidersHorizontal />
              <select
                aria-label="Filter"
                value={filter}
                onChange={(e) => {
                  filterBy(e.target.value);
                  if (page <= 2)
                    try {
                      localStorage.setItem("filter", e.target.value);
                    } catch {}
                }}
              >
                {(page === 5
                  ? ["All", ...new Set(d.leads.map((l) => l.kind))]
                  : page === 4
                    ? ["All", "Past"]
                    : options
                ).map((v) => (
                  <option key={v} value={v}>
                    {v === "All" && page === 4 ? "Upcoming" : v}
                  </option>
                ))}
              </select>
              {page <= 2 && (
                <button
                  disabled={compare.length < 2}
                  onClick={() => open("Compare")}
                >
                  <Scale />
                  Compare {compare.length}/3
                </button>
              )}
            </div>
          )}
          {[1, 2].includes(page) && (
            <div className="sheet">
              {filtered.map(listing)}
              {!filtered.length && empty}
            </div>
          )}
          {page === 4 && (
            <div className="sheet">
              {dates(shownEvents)}
              {!shownEvents.length && empty}
            </div>
          )}
          {page === 3 && (
            <>
              <p>
                Drag a programme between stages or open it to update progress.
              </p>
              <div className="board">
                {boards.map((s) => (
                  <div
                    className="lane"
                    key={s}
                    onDragOver={(e) => e.preventDefault()}
                    onDrop={(e) => {
                      e.preventDefault();
                      const r = rows.find(
                        (x) => x.key === e.dataTransfer.getData("text/plain"),
                      );
                      if (r) save(r, s);
                    }}
                  >
                    <h3>{s}</h3>
                    {rows
                      .filter((r) => stage(r) === s)
                      .map((r) => (
                        <button
                          key={r.key}
                          draggable
                          onDragStart={(e) =>
                            e.dataTransfer.setData("text/plain", r.key)
                          }
                          onClick={() => open(r)}
                        >
                          {r.program}
                          <small>{r.name}</small>
                        </button>
                      ))}
                  </div>
                ))}
              </div>
            </>
          )}
          {page === 5 && (
            <>
              <p>
                These are unverified leads. Confirm admission, bachelor entry
                and funding on each official page.
              </p>
              <div className="sheet">
                {leadRows.map((l) => (
                  <button className="date" key={l.url} onClick={() => open(l)}>
                    <span>
                      {l.title || l.name}
                      <small>
                        {l.name} · {l.country} · {format(l.checked)}
                      </small>
                    </span>
                    <em>{l.error ? "Unavailable" : l.kind}</em>
                    <ChevronRight />
                  </button>
                ))}
                {!leadRows.length && empty}
              </div>
            </>
          )}
        </section>
      </main>
      <Dialog.Root
        open={!!modal}
        onOpenChange={(v) => {
          if (!v && d.profile.citizenship) open(null);
        }}
      >
        <Dialog.Portal>
          <Dialog.Overlay className="shade" />
          <Dialog.Content
            aria-describedby={undefined}
            className={"drawer " + (modal === "Compare" ? "wide" : "")}
          >
            {d.profile.citizenship && (
              <Dialog.Close aria-label="Close" className="float-right">
                <X />
              </Dialog.Close>
            )}
            <Dialog.Title>
              {modal === "Compare"
                ? "Compare programmes"
                : modal === "Profile"
                  ? "Your profile"
                  : modal &&
                    ("key" in modal
                      ? modal.program
                      : modal.title || modal.name)}
            </Dialog.Title>
            {modal === "Profile" ? (
              <Wizard
                data={d}
                done={() => {
                  open(null);
                  pick([]);
                  load();
                }}
              />
            ) : modal === "Compare" ? (
              <table>
                <thead>
                  <tr>
                    <th>Requirement</th>
                    {compare.map((r) => (
                      <th key={r.key}>
                        {r.program}
                        <small>{r.name}</small>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {attrs.map((k) => (
                    <tr key={k}>
                      <td>{k.replaceAll("_", " ")}</td>
                      {compare.map((r) => (
                        <td key={r.key}>{r.fields[k] || "Unknown"}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              modal &&
              ("key" in modal ? (
                <Details
                  r={modal}
                  t={d.tracking[modal.key] || { stage: "Untracked", note: "" }}
                  d={d}
                  save={save}
                />
              ) : (
                <>
                  <p>Unverified lead</p>
                  <Facts fields={modal.facts || {}} />
                  {links([modal.url])}
                </>
              ))
            )}
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
