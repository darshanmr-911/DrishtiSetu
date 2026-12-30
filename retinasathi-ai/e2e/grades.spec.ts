import { test, expect } from "@playwright/test";
import { gradeSeries } from "../web/grades";
import type { Exam } from "../web/api";

test("history keeps zero, maps by eye and omits unsuccessful visits", () => {
  // Numeric boundaries for plotting only. No predictions or scores are generated.
  const completed = {
    screened_at: "2026-01-01T00:00:00Z",
    inference_status: "COMPLETED",
    eyes: [
      { eye: "RIGHT", status: "COMPLETED", aiResult: { predictedLevel: 4 } },
      { eye: "LEFT", status: "COMPLETED", aiResult: { predictedLevel: 0 } },
    ],
  } as Exam;
  const series = gradeSeries([
    { ...completed, screened_at: "2026-01-02T00:00:00Z" },
    { ...completed, inference_status: "FAILED" },
    { ...completed, inference_status: "MANUAL_REVIEW" },
    { ...completed, eyes: [] },
    completed,
  ]);
  expect(series).toHaveLength(2);
  expect(series[0]).toMatchObject({
    Left: 0,
    Right: 4,
    date: new Date(completed.screened_at).toLocaleString(),
  });
});
