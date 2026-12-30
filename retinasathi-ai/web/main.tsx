import { Probe } from "./probe";
import { createRoot } from "react-dom/client";
import {
  useState,
  useEffect,
  useEffectEvent,
  useRef,
  useCallback,
} from "react";
import {
  LayoutDashboard,
  Users,
  UserPlus,
  ScanEye,
  Hospital,
  Send,
  ClipboardCheck,
  Bell,
  Settings,
  LogOut,
  Menu,
  Moon,
  Sun,
  RefreshCw,
  X,
  ArrowRight,
} from "lucide-react";
import { Brand, Landing } from "./public";
import { Button } from "./ui/button";
import {
  request,
  type Patient,
  type Session,
  type History,
  type Visit,
  type Hospital as Facility,
} from "./api";
import { Capture, RecordView, type Run } from "./clinical";
import { Locator, Operations } from "./dashboard";
import { pending, enqueue, flush, recent, type Summary } from "./outbox";
import "./style.css";

const navigation = [
  ["dashboard", LayoutDashboard, "Dashboard", "ಮುಖಪುಟ", "डैशबोर्ड"],
  ["patients", Users, "Patients", "ರೋಗಿಗಳು", "रोगी"],
  ["register", UserPlus, "Register patient", "ನೋಂದಣಿ", "पंजीकरण"],
  ["screen", ScanEye, "Screening", "ತಪಾಸಣೆ", "जाँच"],
  ["review", ClipboardCheck, "Doctor review", "ವೈದ್ಯರ ಪರಿಶೀಲನೆ", "डॉक्टर समीक्षा"],
  ["hospitals", Hospital, "Hospitals", "ಆಸ್ಪತ್ರೆಗಳು", "अस्पताल"],
  ["referrals", Send, "Referrals", "ರೆಫರಲ್", "रेफरल"],
  ["notifications", Bell, "Reminders", "ಜ್ಞಾಪನೆಗಳು", "अनुस्मारक"],
  ["settings", Settings, "Settings", "ಸೆಟ್ಟಿಂಗ್‌ಗಳು", "सेटिंग्स"],
] as const;

function App() {
  const [s, login] = useState<Session | null>(null);
  const [route, routeTo] = useState(location.hash.slice(1));
  const [lang, setLang] = useState(Number(localStorage.language) || 0);
  const [dark, theme] = useState(localStorage.theme === "dark");
  useEffect(() => {
    localStorage.language = String(lang);
    document.documentElement.lang = ["en", "kn", "hi"][lang];
  }, [lang]);
  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.theme = dark ? "dark" : "light";
  }, [dark]);
  useEffect(() => {
    const change = () => routeTo(location.hash.slice(1));
    addEventListener("hashchange", change);
    return () => removeEventListener("hashchange", change);
  }, []);
  useEffect(() => {
    if (!s) return;
    const timer = setTimeout(
      () => {
        location.hash = "login";
        login(null);
      },
      15 * 60 * 1000,
    );
    return () => clearTimeout(timer);
  }, [s]);
  if (!s)
    return (
      <Landing
        login={route === "login"}
        lang={lang}
        choose={setLang}
        onLogin={(session) => {
          location.hash = "dashboard";
          login(session);
        }}
      />
    );
  return (
    <Workspace
      s={s}
      route={route}
      lang={lang}
      choose={setLang}
      dark={dark}
      toggle={() => theme(!dark)}
      logout={() => {
        location.hash = "login";
        login(null);
      }}
    />
  );
}
function Workspace({
  s,
  route,
  lang,
  choose,
  dark,
  toggle,
  logout,
}: {
  s: Session;
  route: string;
  lang: number;
  choose: (n: number) => void;
  dark: boolean;
  toggle: () => void;
  logout: () => void;
}) {
  const [raw, id, examId] = route.split("/");
  const [open, menu] = useState(innerWidth > 850);
  const [patients, setPatients] = useState<Patient[]>([]),
    [queue, setQueue] = useState<Visit[]>([]),
    [facilities, setFacilities] = useState<Facility[]>([]);
  const [summaries, setSummaries] = useState<Summary[]>([]);
  const [history, setHistory] = useState<History>();
  const [busy, load] = useState(false),
    [error, fail] = useState(""),
    [query, search] = useState(""),
    [count, counter] = useState(0);
  const [online, connect] = useState(navigator.onLine);
  const clinical = ["worker", "ophthalmologist"].includes(s.role);
  const items = navigation.filter(
    ([key]) =>
      ["settings", "dashboard"].includes(key) ||
      (clinical && (key !== "review" || s.role === "ophthalmologist")),
  );
  const page =
    (raw === "record" && clinical) || items.some(([key]) => key === raw)
      ? raw
      : "dashboard";
  const title =
    page === "record"
      ? "Patient record"
      : String(items.find(([key]) => key === page)?.[2 + lang]);
  const patient = patients.find((p) => p.id === id);
  const visit = queue.find(
    (v) => v.id === (examId || history?.exams[0]?.id) && v.patient === id,
  );
  const running = useRef(false);
  const run: Run = useCallback(async (fn) => {
    load(true);
    fail("");
    try {
      await fn();
    } catch (e) {
      fail(
        navigator.onLine
          ? String(e)
          : "Offline. Check pending uploads before retrying.",
      );
    } finally {
      load(false);
    }
  }, []);
  async function refresh() {
    const [p, v, h] = await Promise.all([
      request<Patient[]>(s, "patients"),
      request<Visit[]>(s, "queue"),
      request<Facility[]>(s, "hospitals"),
    ]);
    setPatients(p);
    setQueue(v);
    setFacilities(h);
  }
  async function sync() {
    if (running.current) return;
    running.current = true;
    try {
      counter((await pending(s)).length);
      if (!navigator.onLine) return;
      try {
        await flush(s);
      } finally {
        counter((await pending(s)).length);
        setSummaries(await recent(s));
        await refresh();
      }
    } finally {
      running.current = false;
    }
  }
  const synchronize = useEffectEvent(() => run(sync));
  useEffect(() => {
    if (!clinical) return;
    const resume = () => {
      connect(navigator.onLine);
      if (navigator.onLine) void synchronize();
    };
    const timer = setInterval(() => {
      if (navigator.onLine && !running.current)
        pending(s).then((arr) => {
          if (arr.length) void synchronize();
        });
    }, 60000);
    addEventListener("online", resume);
    addEventListener("offline", resume);
    const initial = setTimeout(synchronize, 0);
    return () => {
      clearTimeout(initial);
      clearInterval(timer);
      removeEventListener("online", resume);
      removeEventListener("offline", resume);
    };
  }, [s, clinical]);
  const [lastRoute, remember] = useState(route);
  if (lastRoute !== route) {
    remember(route);
    if (innerWidth <= 850) menu(false);
    search("");
    fail("");
    setHistory(undefined);
  }
  useEffect(() => {
    let live = true;
    if (page === "record" && id) {
      const timer = setTimeout(
        () =>
          void run(async () => {
            const h = await request<History>(s, "patients/" + id);
            if (live) setHistory(h);
          }),
        0,
      );
      return () => {
        clearTimeout(timer);
        live = false;
      };
    }
  }, [route, id, page, s, run]);
  function save(p: Patient, files?: File[]) {
    void run(async () => {
      if (files) {
        for (const file of files) {
          if (!["image/jpeg", "image/png", "image/webp"].includes(file.type))
            throw Error("Select a JPEG, PNG or WebP fundus export.");
          const bitmap = await createImageBitmap(file).catch(() => {
            throw Error(
              "Corrupted image. Choose a readable fundus camera export.",
            );
          });
          const oversized = bitmap.width * bitmap.height > 20000000;
          bitmap.close();
          if (oversized) throw Error("Use a fundus image up to 20 megapixels.");
          if (navigator.onLine) {
            const data = new FormData();
            data.set("image", file);
            const quality = await request<{ retake: string | null }>(
              s,
              "quality",
              "POST",
              data,
            );
            if (quality.retake?.startsWith("Retinal field"))
              throw Error(quality.retake);
          }
        }
        if (files[0].size === files[1].size) {
          const [a, b] = await Promise.all(
            files.map(async (f) => new Uint8Array(await f.arrayBuffer())),
          );
          if (a.every((v, i) => v === b[i]))
            throw Error("Select different left and right eye images.");
        }
      }
      const job = await enqueue(s, p, files);
      setPatients((prev) =>
        prev.some((r) => r.id === p.id) ? prev : [p, ...prev],
      );
      location.hash = "patients";
      await sync();
      if (navigator.onLine)
        location.hash = "record/" + p.id + (files ? "/" + job : "");
    });
  }
  const matching = patients.filter((p) =>
    p.alias.toLowerCase().includes(query.trim().toLowerCase()),
  );
  const visible = queue.filter((v) =>
    page === "referrals"
      ? ["REFER", "VISITED"].includes(v.state)
      : page === "notifications"
        ? v.state === "RECAPTURE" || v.decisions.some((d) => d.follow_up)
        : page === "review"
          ? v.state === "PENDING"
          : true,
  );
  const pendingReviews = queue.filter((v) => v.state === "PENDING").length;
  return (
    <div className="flex min-h-dvh">
      {open && (
        <aside className="rail">
          <div className="row justify-between px-2 pb-7">
            <Brand />
            <button aria-label="Close menu" onClick={() => menu(false)}>
              <X size={17} />
            </button>
          </div>
          <nav className="stack" style={{ gap: 4 }}>
            {items.map(([key, Icon, ...labels]) => (
              <a
                key={key}
                className={key === page ? "active" : ""}
                href={"#" + key}
                onClick={() => {
                  if (innerWidth <= 850) menu(false);
                }}
              >
                <Icon size={20} />
                {labels[lang]}
              </a>
            ))}
          </nav>
          <Button variant="ghost" className="mt-6" onClick={logout}>
            <LogOut size={18} />
            Sign out
          </Button>
        </aside>
      )}
      <div className="min-w-0 flex-1">
        <header className="bar row justify-between">
          <div className="row">
            <Button
              aria-label="Toggle menu"
              variant="ghost"
              onClick={() => menu(!open)}
            >
              <Menu size={21} />
            </Button>
            <strong>{s.facility}</strong>
            <span className="tag">{s.role}</span>
          </div>
          <div className="row">
            <small>{online ? "Online" : "Offline"}</small>
            {clinical && (
              <Button
                variant="outline"
                onClick={() => run(sync)}
                disabled={busy}
              >
                <RefreshCw size={16} />
                {count} pending
              </Button>
            )}
            <Button variant="ghost" aria-label="Toggle theme" onClick={toggle}>
              {dark ? <Sun /> : <Moon />}
            </Button>
          </div>
        </header>
        <main className="page stack">
          <span className="kicker">DrishtiSetu · Research prototype</span>
          <div className="row justify-between">
            <h1>
              {!clinical && page === "dashboard"
                ? s.role === "district"
                  ? "District analytics"
                  : "Administration"
                : title}
            </h1>
            {clinical && page === "dashboard" && (
              <Button asChild>
                <a href="#register">
                  <UserPlus size={19} />
                  Register patient
                </a>
              </Button>
            )}
          </div>
          {busy && (
            <div
              role="status"
              className="h-2 animate-pulse rounded bg-teal-500"
              aria-label="Loading"
            />
          )}
          {error && (
            <div role="alert" className="card border-amber-500">
              {error}
              <Button variant="ghost" onClick={() => fail("")}>
                Dismiss
              </Button>
            </div>
          )}
          {count > 0 && (
            <div className="card">
              Encrypted submissions pending · {count}. No results until
              synchronization succeeds.
            </div>
          )}
          {page === "settings" && (
            <section className="card stack">
              <label>
                Language
                <select value={lang} onChange={(e) => choose(+e.target.value)}>
                  {["English", "ಕನ್ನಡ", "हिन्दी"].map((l, i) => (
                    <option key={l} value={i}>
                      {l}
                    </option>
                  ))}
                </select>
              </label>
              <Button onClick={toggle} variant="outline">
                {dark ? "Light" : "Dark"} mode
              </Button>
              <p>
                Use synthetic records only. Offline AI and offline attention
                maps are unavailable. Pending data remains on this browser after
                sign out.
              </p>
              <Button onClick={logout}>Sign out</Button>
            </section>
          )}
          {s.role === "admin" && page === "settings" && <Probe />}
          {!clinical && page === "dashboard" && <Operations s={s} run={run} />}
          {clinical && page === "dashboard" && (
            <div className="tiles">
              {[
                ["Patients", patients.length, "patients"],
                ["Screenings", queue.length, "patients"],
                [
                  "Awaiting review",
                  pendingReviews,
                  s.role === "ophthalmologist" ? "review" : "patients",
                ],
                [
                  "Open referrals",
                  queue.filter((v) => v.state === "REFER").length,
                  "referrals",
                ],
              ].map(([label, value, key]) => (
                <a href={"#" + key} key={label} className="card stack">
                  <small>{label}</small>
                  <div className="row justify-between">
                    <strong className="text-4xl">{value}</strong>
                    <ArrowRight size={18} />
                  </div>
                </a>
              ))}
            </div>
          )}
          {clinical && page === "dashboard" && summaries.length > 0 && (
            <section className="card stack">
              <h2>Recent synced summaries</h2>
              <small>
                Saved on this browser. Open the online record for current
                clinician decisions.
              </small>
              {summaries.map((item, i) => (
                <details key={item.date + i}>
                  <summary>
                    {item.alias} · {new Date(item.date).toLocaleString()}
                  </summary>
                  <p>{item.result}</p>
                </details>
              ))}
            </section>
          )}
          {page === "register" && (
            <form
              className="card stack max-w-2xl"
              onSubmit={(e) => {
                e.preventDefault();
                const alias = String(
                  new FormData(e.currentTarget).get("alias"),
                ).trim();
                if (alias)
                  save({ id: crypto.randomUUID(), alias, consent: true });
              }}
            >
              <label>
                Patient alias
                <input
                  required
                  name="alias"
                  maxLength={80}
                  pattern=".*\S.*"
                  placeholder="Synthetic code only"
                />
              </label>
              <label className="row">
                <input type="checkbox" required />
                Consent recorded for screening and storage
              </label>
              <Button disabled={busy}>Save patient</Button>
            </form>
          )}
          {(page === "patients" || (page === "screen" && !patient)) && (
            <section className="card stack">
              <label>
                Find a patient
                <input
                  type="search"
                  value={query}
                  onChange={(e) => search(e.target.value)}
                />
              </label>
              {!matching.length && (
                <p>
                  No matching patients.{" "}
                  <a className="underline" href="#register">
                    Register a patient
                  </a>
                </p>
              )}
              {matching.map((p) => (
                <div
                  key={p.id}
                  className="row justify-between border-b border-slate-400/25 pb-3"
                >
                  <a
                    href={"#record/" + p.id}
                    className="font-semibold underline"
                  >
                    {p.alias}
                  </a>
                  <Button asChild variant="outline">
                    <a href={"#screen/" + p.id}>
                      <ScanEye size={18} />
                      Screen
                    </a>
                  </Button>
                </div>
              ))}
            </section>
          )}
          {page === "screen" && patient && (
            <fieldset disabled={busy}>
              <Capture key={id} patient={patient} s={s} save={save} run={run} />
            </fieldset>
          )}
          {page === "record" && history?.patient.id === id && history && (
            <RecordView
              key={route}
              s={s}
              history={history}
              examId={examId}
              visit={visit}
              hospitals={facilities}
              run={run}
              refresh={async () => {
                await refresh();
                setHistory(await request(s, "patients/" + id));
              }}
            />
          )}
          {page === "hospitals" && (
            <Locator s={s} hospitals={facilities} run={run} />
          )}
          {clinical &&
            ["dashboard", "referrals", "notifications", "review"].includes(
              page,
            ) && (
              <section className="card stack">
                <h2>{page === "dashboard" ? "Recent screenings" : "Cases"}</h2>
                {!visible.length && <p>No cases to display.</p>}
                {visible
                  .slice(0, page === "dashboard" ? 8 : undefined)
                  .map((v) => (
                    <a
                      key={v.id}
                      href={"#record/" + v.patient + "/" + v.id}
                      className="row justify-between border-b border-slate-400/30 pb-4"
                    >
                      <div>
                        <strong>{v.alias}</strong>
                        <p>
                          {new Date(v.created).toLocaleDateString()}{" "}
                          {v.decisions
                            .filter((d) => d.follow_up)
                            .map((d) => " · Follow-up " + d.follow_up)}
                        </p>
                      </div>
                      <span className="tag">
                        {v.state}
                        <ArrowRight size={15} />
                      </span>
                    </a>
                  ))}
              </section>
            )}
        </main>
      </div>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
