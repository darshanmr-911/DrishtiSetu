import type { Exam } from "./api";

function grade(exam: Exam, side: "LEFT" | "RIGHT") {
  const eye = exam.eyes.find((e) => e.eye === side);
  const value = eye?.aiResult?.predictedLevel;
  return eye?.status === "COMPLETED" &&
    typeof value === "number" &&
    Number.isInteger(value) &&
    value >= 0 &&
    value <= 4
    ? value
    : null;
}

export function inferenceState(exam: Exam) {
  if (exam.inference_status) return exam.inference_status;
  if (exam.eyes.some((e) => e.status === "UNGRADABLE")) return "RETAKE";
  if (exam.eyes.some((e) => e.status === "ERROR" || e.status === "FAILED"))
    return "FAILED";
  return grade(exam, "LEFT") !== null && grade(exam, "RIGHT") !== null
    ? "COMPLETED"
    : "MANUAL_REVIEW";
}

export function gradeSeries(exams: Exam[]) {
  return exams
    .filter((e) => inferenceState(e) === "COMPLETED")
    .map((e) => ({
      date: new Date(e.screened_at).toLocaleString(),
      Left: grade(e, "LEFT"),
      Right: grade(e, "RIGHT"),
    }))
    .filter((e) => e.Left !== null || e.Right !== null)
    .reverse();
}
