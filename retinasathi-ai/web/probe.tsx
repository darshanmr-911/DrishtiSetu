import { useState } from "react";
import { Button } from "./ui/button";
export function Probe() {
  const [message, set] = useState("");
  const [busy, load] = useState(false);
  return (
    <form
      className="card stack"
      onSubmit={async (e) => {
        e.preventDefault();
        const f = new FormData(e.currentTarget);
        load(true);
        set("Checking the local export…");
        try {
          const model = await (f.get("weights") as File).arrayBuffer();
          const { reference, sha256 } = JSON.parse(
            await (f.get("probe") as File).text(),
          );
          const digest = Array.from(
            new Uint8Array(await crypto.subtle.digest("SHA-256", model)),
            (x) => x.toString(16).padStart(2, "0"),
          ).join("");
          if (
            digest !== sha256 ||
            !Array.isArray(reference) ||
            reference.length !== 5 ||
            !reference.every(Number.isFinite)
          )
            throw Error();
          const ort = await import("onnxruntime-web/wasm");
          ort.env.wasm.numThreads = 1;
          const session = await ort.InferenceSession.create(model, {
            executionProviders: ["wasm"],
          });
          try {
            const input = Float32Array.from(
              { length: 3 * 224 * 224 },
              (_, i) => (i % 256) / 128 - 1,
            );
            const start = performance.now();
            const { logits } = await session.run({
              image: new ort.Tensor("float32", input, [1, 3, 224, 224]),
            });
            if (
              logits.type !== "float32" ||
              logits.data.length !== 5 ||
              !reference.every(
                (v, i) =>
                  Math.abs(Number(logits.data[i]) - v) <=
                  1e-4 * (1 + Math.abs(v)),
              )
            )
              throw Error();
            set(
              "Numerical probe passed in " +
                (performance.now() - start).toFixed(1) +
                " ms. This does not validate clinical performance.",
            );
          } finally {
            await session.release();
          }
        } catch {
          set(
            "Could not verify this model and probe. Check the files and browser runtime.",
          );
        } finally {
          load(false);
        }
      }}
    >
      <h2>ONNX Runtime Web verification</h2>
      <p>
        Use a trusted local research export and its matching numerical probe.
        This runs a test tensor in this browser without uploading the model or
        processing patient images.
      </p>
      <label>
        classifier.onnx
        <input required name="weights" type="file" accept=".onnx" />
      </label>
      <label>
        probe.json
        <input required name="probe" type="file" accept=".json" />
      </label>
      <Button disabled={busy}>Verify export</Button>
      <p role="status">{message}</p>
    </form>
  );
}
