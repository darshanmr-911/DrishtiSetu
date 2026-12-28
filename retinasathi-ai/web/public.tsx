import { lazy, Suspense, useState } from "react";
import {
  Eye,
  ArrowRight,
  ScanEye,
  ClipboardCheck,
  LockKeyhole,
  Languages,
} from "lucide-react";
import { Button } from "./ui/button";
import { request, type Session } from "./api";
const Canvas = lazy(() => import("../src/components/three/EyeHeroCanvas"));
export function Brand() {
  return (
    <span className="brand">
      <span className="mark">
        <Eye size={25} />
      </span>
      DrishtiSetu
    </span>
  );
}
export function Landing({
  login,
  onLogin,
  lang,
  choose,
}: {
  login: boolean;
  onLogin: (s: Session) => void;
  lang: number;
  choose: (i: number) => void;
}) {
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const [webgl] = useState(
    () =>
      !!document.createElement("canvas").getContext("webgl2") &&
      !matchMedia("(prefers-reduced-motion: reduce)").matches,
  );
  const sign = ["Sign in", "ಲಾಗಿನ್", "साइन इन"][lang];
  return (
    <>
      <div className="hero">
        <div className="wrap">
          <header className="row justify-between py-6">
            <a href="#home">
              <Brand />
            </a>
            <div className="row">
              <Languages size={19} />
              <select
                aria-label="Language"
                style={{ width: "auto" }}
                value={lang}
                onChange={(e) => choose(+e.target.value)}
              >
                {["English", "ಕನ್ನಡ", "हिन्दी"].map((l, i) => (
                  <option key={l} value={i}>
                    {l}
                  </option>
                ))}
              </select>
              {!login && (
                <Button asChild variant="outline">
                  <a href="#login">
                    {sign}
                    <ArrowRight size={16} />
                  </a>
                </Button>
              )}
            </div>
          </header>
          <main className="grid items-center gap-5 py-12 lg:grid-cols-[1.15fr_1fr] lg:py-20">
            <div className="stack items-start">
              <span className="kicker">
                Rural eye care &nbsp; / &nbsp; India
              </span>
              <h1>
                {["A clearer view of", "ದೃಷ್ಟಿಯ ಆರೈಕೆ", "आँखों की देखभाल"][lang]}
                <br />
                <span className="text-[#80e5ca]">
                  {
                    ["retinal health.", "ಗ್ರಾಮೀಣ ಭಾರತಕ್ಕೆ", "ग्रामीण भारत के लिए"][
                      lang
                    ]
                  }
                </span>
              </h1>
              <p className="max-w-lg text-lg">
                {
                  [
                    "Explainable AI for diabetic retinopathy screening in rural India. Bring both eyes, the screening history and specialist review together in one workspace.",
                    "ಮಧುಮೇಹ ರೆಟಿನೋಪತಿ ತಪಾಸಣೆ ಮತ್ತು ತಜ್ಞರ ಪರಿಶೀಲನೆಗಾಗಿ ಒಂದೇ ವೇದಿಕೆ.",
                    "मधुमेह से जुड़ी रेटिना की जाँच और विशेषज्ञ समीक्षा एक ही जगह पर।",
                  ][lang]
                }
              </p>
              {!login && (
                <Button
                  asChild
                  className="mt-3 min-h-14 bg-[#80e5ca] px-6 text-base text-[#052a30] hover:bg-white"
                >
                  <a href="#login">
                    {["Open workspace", "ಕಾರ್ಯಕ್ಷೇತ್ರ ತೆರೆಯಿರಿ", "कार्यस्थल खोलें"][lang]}
                    <ArrowRight size={20} />
                  </a>
                </Button>
              )}
              <p className="text-sm">
                Research prototype · Synthetic records only
              </p>
            </div>
            {login ? (
              <form
                className="card stack text-[var(--ink)]"
                onSubmit={async (e) => {
                  e.preventDefault();
                  setBusy(true);
                  setError("");
                  const f = new FormData(e.currentTarget);
                  try {
                    onLogin(
                      await request(
                        null,
                        "login",
                        "POST",
                        Object.fromEntries(f),
                      ),
                    );
                  } catch (e) {
                    setError(String(e));
                  } finally {
                    setBusy(false);
                  }
                }}
              >
                <h2>{sign}</h2>
                <label>
                  {["Username", "ಬಳಕೆದಾರ", "उपयोगकर्ता"][lang]}
                  <input name="username" autoComplete="username" required />
                </label>
                <label>
                  {["Password", "ಗುಪ್ತಪದ", "पासवर्ड"][lang]}
                  <input
                    type="password"
                    name="password"
                    autoComplete="current-password"
                    required
                  />
                </label>
                {error && <div role="alert">{error}</div>}
                <Button disabled={busy}>{busy ? "…" : sign}</Button>
                <small>Use the account issued by your facility.</small>
              </form>
            ) : (
              <div className="orbit">
                {webgl ? (
                  <Suspense fallback={<Eye size={128} />}>
                    <Canvas scrollProgress={0} />
                  </Suspense>
                ) : (
                  <ScanEye size={180} strokeWidth={1} color="#80e5ca" />
                )}
              </div>
            )}
          </main>
        </div>
      </div>
      <section className="wrap grid gap-5 py-10 md:grid-cols-3">
        {[
          [
            ScanEye,
            "Capture both eyes",
            "Check focus and exposure before screening with exported fundus images.",
          ],
          [
            ClipboardCheck,
            "Review the evidence",
            "Compare the original image and available model attention maps.",
          ],
          [
            LockKeyhole,
            "Coordinate follow-up",
            "Track clinician decisions and referrals within your facility.",
          ],
        ].map(([Icon, title, text]) => (
          <article className="card stack" key={String(title)}>
            <Icon className="text-[var(--accent)]" size={28} />
            <h2>{String(title)}</h2>
            <p>{String(text)}</p>
          </article>
        ))}
      </section>
    </>
  );
}
