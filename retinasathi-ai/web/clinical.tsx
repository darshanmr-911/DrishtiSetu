import { useEffect, useRef, useState } from "react";
import { Button } from "./ui/button";
import {
  download,
  request,
  type Exam,
  type Session,
  type Patient,
  type History,
  type Hospital,
  type Visit,
} from "./api";
import { GradCAMViewer } from "../src/components/screening/GradCAMViewer";
import {
  LineChart,
  CartesianGrid,
  Line,
  Tooltip,
  XAxis,
  YAxis,
  ResponsiveContainer,
  Legend,
} from "recharts";

import { inferenceState, gradeSeries } from "./grades";
import { localQuality } from "./quality";
export type Run = (fn: () => Promise<void>) => Promise<void>;
export function Capture({
  patient,
  save,
  s,
  run,
}: {
  patient: Patient;
  save: (p: Patient, files: File[]) => void;
  s: Session;
  run: Run;
}) {
  const [files, setFiles] = useState<(File | null)[]>([null, null]);
  const [feedback, setFeedback] = useState<string[]>(["", ""]);
  return (
    <form
      className="stack"
      onSubmit={(e) => {
        e.preventDefault();
        save(patient, files as File[]);
      }}
    >
      <div className="card stack">
        <h2>{patient.alias}</h2>
        <p>
          Use one retinal image per eye from a fundus camera (12 MiB maximum
          each). Photos of eyelids or the front of the eye are unsuitable.
          Technical checks cannot confirm that the retina is visible.
        </p>
        <div className="grid2">
          {["Left eye", "Right eye"].map((side, i) => (
            <div className="card stack" key={side}>
              <label>
                {side}
                <input
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  required
                  onChange={(e) => {
                    const f = e.target.files?.[0] || null;
                    setFiles((prev) => prev.map((v, j) => (i === j ? f : v)));
                    setFeedback((prev) =>
                      prev.map((v, j) => (i === j ? "" : v)),
                    );
                  }}
                />
              </label>
              {files[i] && <Preview file={files[i]} />}
              <Button
                type="button"
                variant="outline"
                disabled={!files[i]}
                onClick={() =>
                  run(async () => {
                    if (!navigator.onLine) {
                      const note = await localQuality(files[i]!);
                      setFeedback((old) =>
                        old.map((v, j) => (i === j ? note : v)),
                      );
                      return;
                    }
                    const data = new FormData();
                    data.set("image", files[i]!);
                    const res = await request<{ message: string }>(
                      s,
                      "quality",
                      "POST",
                      data,
                    );
                    setFeedback((old) =>
                      old.map((v, j) => (i === j ? res.message : v)),
                    );
                  })
                }
              >
                Check quality
              </Button>
              <p aria-live="polite">{feedback[i]}</p>
            </div>
          ))}
        </div>
        <label className="row">
          <input type="checkbox" required />I confirm consent, left/right order
          and that both images are fundus exports.
        </label>
        <Button disabled={files.some((x) => !x || x.size > 12582912)}>
          {navigator.onLine
            ? "Submit both eyes for analysis"
            : "Save encrypted upload"}
        </Button>
        <small>
          Offline submissions wait for sync. When AI is disabled, submitted
          images go to manual review without a model grade.
        </small>
      </div>
    </form>
  );
}
function Preview({ file }: { file: File }) {
  const preview = useRef<HTMLImageElement>(null);
  useEffect(() => {
    const u = URL.createObjectURL(file);
    if (preview.current) preview.current.src = u;
    return () => URL.revokeObjectURL(u);
  }, [file]);
  return (
    <img
      ref={preview}
      className="h-52 w-full rounded-xl bg-black object-contain"
      alt="Selected fundus image"
    />
  );
}
function Original({
  s,
  exam,
  index,
}: {
  s: Session;
  exam: Exam;
  index: number;
}) {
  const eye = exam.eyes[index];
  const [url, set] = useState(""),
    [error, fail] = useState(false);
  useEffect(() => {
    let alive = true,
      u = "";
    request<Blob>(s, "exams/" + exam.id + "/images/" + eye.eye)
      .then((blob) => {
        if (alive) {
          u = URL.createObjectURL(blob);
          set(u);
        }
      })
      .catch(() => fail(true));
    return () => {
      alive = false;
      if (u) URL.revokeObjectURL(u);
    };
  }, [s, exam.id, eye.eye]);
  return error ? (
    <p role="alert">Image unavailable</p>
  ) : url ? (
    <GradCAMViewer
      originalUrl={url}
      enhancedUrl={eye.processedImage}
      wasEnhanced={eye.quality.action === "ENHANCE" && !!eye.processedImage}
      gradCAMUrl={
        eye.status === "COMPLETED" &&
        eye.aiResult &&
        eye.explainability?.type === "GRAD_CAM"
          ? eye.explainability.image
          : undefined
      }
      attentionBaseUrl={
        exam.model_version.startsWith("B0-") ? eye.processedImage : undefined
      }
    />
  ) : (
    <div className="h-48 animate-pulse rounded-xl bg-slate-200" />
  );
}
export function RecordView({
  s,
  history,
  examId,
  visit,
  hospitals,
  run,
  refresh,
}: {
  s: Session;
  history: History;
  examId?: string;
  visit?: Visit;
  hospitals: Hospital[];
  run: Run;
  refresh: () => Promise<void>;
}) {
  const [action, set] = useState("RECAPTURE");
  const exam = examId
    ? history.exams.find((e) => e.id === examId)
    : history.exams[0];
  const series = gradeSeries(history.exams);
  const state = exam && inferenceState(exam);
  const [retrying, setRetrying] = useState(false);
  useEffect(() => {
    if (state !== "PROCESSING") return;
    const timer = setTimeout(() => void run(refresh), 3000);
    return () => clearTimeout(timer);
  }, [state, run, refresh]);
  return (
    <>
      <section className="card stack">
        <div className="row justify-between">
          <h2>{history.patient.alias}</h2>
          <Button asChild>
            <a href={"#screen/" + history.patient.id}>New screening</a>
          </Button>
        </div>
        <h3>Screening history</h3>
        {history.exams.length === 0 && <p>No exams yet.</p>}
        {history.exams.map((e) => (
          <a
            className="row justify-between border-b border-slate-400/25 pb-3"
            key={e.id}
            href={"#record/" + history.patient.id + "/" + e.id}
          >
            {new Date(e.screened_at).toLocaleString()}
            <span className="row">
              <span className="tag">
                {inferenceState(e).replaceAll("_", " ")}
              </span>
              <small>Review · {e.review_status}</small>
            </span>
          </a>
        ))}
        {!!history.exams.length && !series.length && (
          <small>
            No completed AI grades yet. A trend will appear after a graded
            screening.
          </small>
        )}
        {series.length > 0 && (
          <>
            <h3>Model grade over time</h3>
            <ResponsiveContainer width="100%" height={205}>
              <LineChart data={series}>
                <CartesianGrid strokeDasharray="4 4" />
                <XAxis dataKey="date" />
                <YAxis domain={[0, 4]} allowDecimals={false} />
                <Legend />
                <Tooltip
                  contentStyle={{
                    background: "var(--paper)",
                    color: "var(--ink)",
                  }}
                />
                <Line dataKey="Left" stroke="var(--accent)" dot={{ r: 5 }} />
                <Line
                  dataKey="Right"
                  stroke="var(--chart-right)"
                  dot={{ r: 3 }}
                />
              </LineChart>
            </ResponsiveContainer>
            <small>
              Only completed screenings are plotted. Check model versions before
              comparing grades.
            </small>
          </>
        )}
      </section>
      {exam && (
        <>
          <div className="row justify-between">
            <h2>Results · {new Date(exam.screened_at).toLocaleString()}</h2>
            <Button
              variant="outline"
              onClick={() =>
                run(() =>
                  download(
                    s,
                    "exams/" + exam.id + "/report.pdf",
                    "screening.pdf",
                  ),
                )
              }
            >
              Download PDF
            </Button>
          </div>
          <section className="card stack" aria-label="Screening status">
            <div className="row justify-between">
              <strong>
                AI screening ·{" "}
                {retrying ? "PROCESSING" : state?.replaceAll("_", " ")}
              </strong>
              <span className="tag">
                Specialist review · {exam.review_status}
              </span>
            </div>
            <small>Model · {exam.model_version}</small>
            {state === "MANUAL_REVIEW" && (
              <p>
                AI grading was unavailable. A specialist must assess the images.
              </p>
            )}
            {state === "RETAKE" && (
              <p>
                Start a new screening with suitable fundus camera images. Check
                the instructions under each eye.
              </p>
            )}
            {state === "FAILED" && (
              <p>
                Processing failed. Retry with the stored images or request
                specialist review.
              </p>
            )}
            {exam.inference_status &&
              exam.review_status === "PENDING" &&
              (state === "FAILED" || state === "MANUAL_REVIEW") && (
                <Button
                  variant="outline"
                  disabled={retrying}
                  onClick={() =>
                    run(async () => {
                      setRetrying(true);
                      try {
                        await request(s, "exams/" + exam.id + "/retry", "POST");
                        await refresh();
                      } finally {
                        setRetrying(false);
                      }
                    })
                  }
                >
                  {retrying ? "Processing…" : "Retry screening"}
                </Button>
              )}
            <small>
              Research use only. AI grades and attention maps require specialist
              interpretation and do not confirm a diagnosis.
            </small>
          </section>
          <div className="grid2">
            {exam.eyes.map((eye, i) => (
              <article className="card stack" key={exam.id + eye.eye}>
                <div className="row justify-between">
                  <h2>{eye.eye} eye</h2>
                  <span className="tag">
                    {eye.quality.status === "UNVERIFIED"
                      ? eye.status?.replaceAll("_", " ") || "Unverified"
                      : eye.quality.status}
                  </span>
                </div>
                <Original s={s} exam={exam} index={i} />
                {eye.status === "COMPLETED" && eye.aiResult ? (
                  <>
                    <h3>
                      Grade {eye.aiResult.predictedLevel} ·{" "}
                      {eye.aiResult.predictedClass}
                    </h3>
                    <label>
                      Model confidence{" "}
                      {(100 * eye.aiResult.confidence).toFixed(1)}%
                      <progress
                        className="w-full accent-teal-700"
                        value={eye.aiResult.confidence}
                        max={1}
                      />
                    </label>
                  </>
                ) : (
                  <strong>No AI grade available</strong>
                )}
                <p>{eye.quality.message}</p>
              </article>
            ))}
          </div>
          {visit?.decisions.map((d, i) => (
            <div className="card stack" key={i}>
              <h3>{d.action}</h3>
              <p>{d.notes}</p>
              <p>
                Left {d.left_grade ?? "—"} · Right {d.right_grade ?? "—"} ·
                Follow-up {d.follow_up || "—"}
              </p>
              {d.hospital_id && (
                <p>
                  {hospitals.find((h) => h.id === d.hospital_id)?.name ||
                    d.hospital_id}
                </p>
              )}
            </div>
          ))}
          {state !== "PROCESSING" &&
            s.role === "ophthalmologist" &&
            ["PENDING", "REFER"].includes(exam.review_status) && (
              <form
                className="card stack"
                onSubmit={(e) => {
                  e.preventDefault();
                  const f = new FormData(e.currentTarget);
                  const data = Object.fromEntries(
                    [...f].filter(([, v]) => v !== ""),
                  );
                  run(async () => {
                    await request(
                      s,
                      "exams/" + exam.id + "/decision",
                      "POST",
                      data,
                    );
                    await refresh();
                  });
                }}
              >
                <h2>Clinician verification</h2>
                <label>
                  Decision
                  <select
                    name="action"
                    value={exam.review_status === "REFER" ? "VISITED" : action}
                    onChange={(e) => set(e.target.value)}
                  >
                    {exam.review_status === "REFER" ? (
                      <option value="VISITED">Confirm completed visit</option>
                    ) : (
                      <>
                        <option value="RECAPTURE">Request better images</option>
                        <option value="CLOSE">Complete review</option>
                        <option value="REFER">Refer</option>
                      </>
                    )}
                  </select>
                </label>
                {action === "REFER" && exam.review_status === "PENDING" && (
                  <>
                    <label>
                      Verified hospital
                      <select required name="hospital_id">
                        <option value="">Choose hospital</option>
                        {hospitals.map((h) => (
                          <option key={h.id} value={h.id}>
                            {h.name}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label className="row">
                      <input name="urgent" type="checkbox" value="true" />
                      Urgent
                    </label>
                  </>
                )}
                <div className="grid2">
                  {["left", "right"].map((side) => (
                    <label key={side}>
                      Clinician grade · {side}
                      <select name={side + "_grade"}>
                        <option value="">No grade entered</option>
                        {[0, 1, 2, 3, 4].map((n) => (
                          <option key={n}>{n}</option>
                        ))}
                      </select>
                    </label>
                  ))}
                </div>
                <label>
                  Clinical notes
                  <textarea name="notes" required maxLength={3000} />
                </label>
                <label>
                  Follow-up date
                  <input type="date" name="follow_up" />
                </label>
                <Button>Save signed-in clinician decision</Button>
              </form>
            )}
        </>
      )}
    </>
  );
}
