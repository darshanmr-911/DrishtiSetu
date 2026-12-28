import { openDB } from "idb";
import { request, type Session, type Patient } from "./api";
type Job = { id: string; patient: Patient; images?: string[] };
const db = openDB("drishtisetu", 1, {
  upgrade(d) {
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
      if (job.images) {
        const data = new FormData();
        for (const [i, img] of job.images.entries())
          data.set(
            i ? "right" : "left",
            await (await fetch(img)).blob(),
            "eye",
          );
        await request(
          s,
          "patients/" + job.patient.id + "/exams/" + job.id,
          "PUT",
          data,
        );
      }
      await d.delete("queue", id);
    } catch (e) {
      failure = e;
      if (!navigator.onLine) break;
    }
  }
  if (failure) throw failure;
}
