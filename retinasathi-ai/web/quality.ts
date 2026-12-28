/** Offline technical preflight. The server repeats its independent checks. */
export async function localQuality(file: File) {
  if (file.size > 12582912) return "Use a file up to 12 MiB.";
  const image = await createImageBitmap(file);
  try {
    if (
      Math.min(image.width, image.height) < 224 ||
      image.width * image.height > 20000000
    )
      return "Check image dimensions. Select a full-resolution fundus image within 20 megapixels.";
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = 128;
    const ctx = canvas.getContext("2d")!;
    ctx.drawImage(
      image,
      image.width / 4,
      image.height / 4,
      image.width / 2,
      image.height / 2,
      0,
      0,
      128,
      128,
    );
    const pixels = ctx.getImageData(0, 0, 128, 128).data;
    const gray = new Float32Array(128 * 128);
    let dark = 0,
      bright = 0,
      energy = 0;
    for (let i = 0; i < gray.length; i++) {
      const j = 4 * i;
      gray[i] =
        0.299 * pixels[j] + 0.587 * pixels[j + 1] + 0.114 * pixels[j + 2];
      if (gray[i] < 12) dark++;
      if (gray[i] > 245) bright++;
    }
    if (dark > 0.45 * gray.length)
      return "Central field dark or obstructed. Check lighting and alignment.";
    if (bright > 0.8 * gray.length) return "Overexposed. Reduce illumination.";
    for (let y = 1; y < 127; y++)
      for (let x = 1; x < 127; x++) {
        const i = y * 128 + x;
        energy +=
          (4 * gray[i] -
            gray[i - 1] -
            gray[i + 1] -
            gray[i - 128] -
            gray[i + 128]) **
          2;
      }
    return energy / (126 * 126) < 3
      ? "Low detail. Refocus the fundus camera."
      : "Basic offline checks passed. Retinal suitability unverified.";
  } finally {
    image.close();
  }
}
