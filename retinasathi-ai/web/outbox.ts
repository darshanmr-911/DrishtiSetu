import { openDB } from "idb";
import { request, type Session, type Exam, type Patient } from "./api";
type Job = { id: string; patient: Patient; images?: string[] };
const db = openDB("drishtisetu", 2, {
  upgrade(d, previous) {
    d.createObjectStore("summaries");
    if (previous >= 1) return;
    d.createObjectStore("queue");
    d.createObjectStore("keys");
  },
});
export const owner = (s: Session) =>
  JSON.stringify([s.facility, s.account]) + ":";
async function key(s: Session) {
  const d = await db;
  const fresh = await crypto.subtle.generateKey(
    { name: "AES-GCM", length: 256 },
    false,
    ["encrypt", "decrypt"],
  );
  const tx = d.transaction("keys", "readwrite");
  const existing = await tx.store.get(owner(s));
  if (!existing) await tx.store.put(fresh, owner(s));
  await tx.done;
  return existing || fresh;
}
function encode(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(Error("Unreadable file"));
    reader.onload = () => resolve(String(reader.result));
    reader.readAsDataURL(file);
  });
}
export async function enqueue(s: Session, patient: Patient, files?: File[]) {
  const job: Job = {
    id: crypto.randomUUID(),
    patient,
    images: files ? await Promise.all(files.map(encode)) : undefined,
  };
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const body = await crypto.subtle.encrypt(
    { name: "AES-GCM", iv },
    await key(s),
    new TextEncoder().encode(JSON.stringify(job)),
  );
  await (await db).put("queue", { iv, body }, owner(s) + job.id);
  return job.id;
}
export async function pending(s: Session) {
  return (await (await db).getAllKeys("queue")).filter((k) =>
    String(k).startsWith(owner(s)),
  );
}
export type Summary = { alias: string; date: string; result: string };
function range(s: Session) {
  return IDBKeyRange.bound(owner(s), owner(s) + "\uffff");
}
export async function recent(s: Session): Promise<Summary[]> {
  const rows = await (await db).getAll("summaries", range(s));
  if (!rows.length) return [];
  const secret = await key(s);
  return Promise.all(
    rows.reverse().map(async ({ iv, body }) => {
      const data = await crypto.subtle.decrypt(
        { name: "AES-GCM", iv },
        secret,
        body,
      );
      return JSON.parse(new TextDecoder().decode(data));
    }),
  );
}
async function complete(s: Session, id: IDBValidKey, job: Job, exam?: Exam) {
  const d = await db;
  const date = exam?.screened_at ?? new Date().toISOString();
  const result =
    exam?.eyes
      .map(({ eye, aiResult, quality }) => {
        const value = aiResult
          ? "Grade " +
            aiResult.predictedLevel +
            " · " +
            (100 * aiResult.confidence).toFixed(1) +
            "%"
          : quality.message;
        return eye + " · " + value;
      })
      .join(" / ") ?? "Registered";
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const body = await crypto.subtle.encrypt(
    { name: "AES-GCM", iv },
    await key(s),
    new TextEncoder().encode(
      JSON.stringify({ alias: job.patient.alias, date, result }),
    ),
  );
  const tx = d.transaction(["queue", "summaries"], "readwrite");
  const queue = tx.objectStore("queue"),
    summaries = tx.objectStore("summaries");
  if (await queue.count(id)) {
    await summaries.put({ iv, body }, owner(s) + date + job.id);
    const keys = await summaries.getAllKeys(range(s));
    for (const old of keys.slice(0, -50)) await summaries.delete(old);
    await queue.delete(id);
  }
  await tx.done;
}
export async function flush(s: Session) {
  const d = await db;
  let failure: unknown;
  for (const id of await pending(s)) {
    const item = await d.get("queue", id);
    if (!item) continue;
    try {
      const bytes = await crypto.subtle.decrypt(
        { name: "AES-GCM", iv: item.iv },
        await key(s),
        item.body,
      );
      const job: Job = JSON.parse(new TextDecoder().decode(bytes));
      await request(s, "patients", "POST", job.patient);
      let exam: Exam | undefined;
      if (job.images) {
        const data = new FormData();
        for (const [i, img] of job.images.entries())
          data.set(
            i ? "right" : "left",
            await (await fetch(img)).blob(),
            "eye",
          );
        exam = await request<Exam>(
          s,
          "patients/" + job.patient.id + "/exams/" + job.id,
          "PUT",
          data,
        );
      }
      await complete(s, id, job, exam);
    } catch (e) {
      failure = e;
      if (!navigator.onLine) break;
    }
  }
  if (failure) throw failure;
}
