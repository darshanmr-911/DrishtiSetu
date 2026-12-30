export type Session = {
  access_token: string;
  account: string;
  facility: string;
  role: "worker" | "ophthalmologist" | "district" | "admin";
};
export type Patient = { id: string; alias: string; consent: true };
export type Decision = {
  action: string;
  notes: string;
  follow_up?: string;
  hospital_id?: string;
  left_grade?: number;
  right_grade?: number;
};
export type Visit = {
  id: string;
  patient: string;
  alias: string;
  state: string;
  created: string;
  decisions: Decision[];
};
export type Hospital = {
  id: string;
  name: string;
  phone: string;
  hours: string;
  latitude: number;
  longitude: number;
  urgent_eye_care: boolean;
  schemes: string[];
  source: string;
  verified_on: string;
};
export type EyeResult = {
  status?: string;
  eye: "LEFT" | "RIGHT";
  quality: { status: string; message: string; action: string };
  aiResult?: {
    predictedLevel: number;
    confidence: number;
    predictedClass: string;
  };
  explainability?: { image: string; type: string };
  processedImage?: string;
};
export type Exam = {
  id: string;
  screened_at: string;
  eyes: EyeResult[];
  model_version: string;
  review_status: string;
  inference_status?: string;
};
export type History = { patient: Patient; exams: Exam[] };

export async function request<T>(
  s: Session | null,
  path: string,
  method = "GET",
  data?: unknown,
): Promise<T> {
  const form = data instanceof FormData;
  const r = await fetch("/api/v1/" + path, {
    method,
    credentials: "omit",
    redirect: "error",
    cache: "no-store",
    signal: AbortSignal.timeout(120000),
    headers: {
      ...(s ? { Authorization: "Bearer " + s.access_token } : {}),
      ...(!form && data ? { "Content-Type": "application/json" } : {}),
    },
    body: form ? data : JSON.stringify(data),
  });
  if (!r.ok) {
    const detail = await r.json().catch(() => ({}));
    throw new Error(
      r.status === 401 && s
        ? "Session expired. Sign in again."
        : typeof detail.detail === "string"
          ? detail.detail
          : "Request failed (" + r.status + ")",
    );
  }
  return r.headers.get("content-type")?.includes("application/json")
    ? r.json()
    : (r.blob() as Promise<T>);
}
export async function download(s: Session, path: string, name: string) {
  const href = URL.createObjectURL(await request<Blob>(s, path));
  const a = document.createElement("a");
  a.href = href;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(href), 3000);
}
