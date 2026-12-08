const ACCEPTED = new Set(["image/jpeg", "image/png", "image/webp"]);
const MAX_BYTES = 10 * 1024 * 1024;

export function validateImage(file: File): string | null {
  if (!ACCEPTED.has(file.type)) return "Choose a JPG, PNG, or WEBP image.";
  if (file.size > MAX_BYTES) return "This image is over 10 MB. Choose a smaller file.";
  return null;
}

export async function downscaleImage(file: File, maxEdge = 1800): Promise<File> {
  const image = await createImageBitmap(file);
  try {
    if (Math.max(image.width, image.height) <= maxEdge) return file;
    const ratio = maxEdge / Math.max(image.width, image.height);
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(image.width * ratio);
    canvas.height = Math.round(image.height * ratio);
    const context = canvas.getContext("2d");
    if (!context) return file;
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.88));
    if (!blob) return file;
    return new File([blob], file.name.replace(/\.[^.]+$/, ".jpg"), { type: "image/jpeg", lastModified: Date.now() });
  } finally { image.close(); }
}