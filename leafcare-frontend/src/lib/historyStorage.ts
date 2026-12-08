import type { Prediction } from "../api/types";

const HISTORY_KEY = "leafcare_analysis_history";
const MAX_ITEMS = 50;

export function readLocalHistory(): Prediction[] {
  try {
    const stored: unknown = JSON.parse(localStorage.getItem(HISTORY_KEY) ?? "[]");
    return Array.isArray(stored) ? (stored as Prediction[]) : [];
  } catch {
    return [];
  }
}

export async function saveLocalPrediction(
  prediction: Prediction,
  image: File,
): Promise<Prediction> {
  const saved: Prediction = {
    ...prediction,
    id: prediction.id ?? `local-${crypto.randomUUID()}`,
    created_at: new Date().toISOString(),
    image_data_url: await makeThumbnail(image),
  };
  const entries = [saved, ...readLocalHistory().filter((item) => item.id !== saved.id)].slice(0, MAX_ITEMS);
  localStorage.setItem(HISTORY_KEY, JSON.stringify(entries));
  return saved;
}

export function deleteLocalPrediction(id: string): void {
  localStorage.setItem(
    HISTORY_KEY,
    JSON.stringify(readLocalHistory().filter((item) => item.id !== id)),
  );
}

export function clearLocalHistory(): void {
  localStorage.removeItem(HISTORY_KEY);
}

async function makeThumbnail(file: File): Promise<string | undefined> {
  try {
    const image = await createImageBitmap(file);
    try {
      const ratio = Math.min(1, 320 / Math.max(image.width, image.height));
      const canvas = document.createElement("canvas");
      canvas.width = Math.max(1, Math.round(image.width * ratio));
      canvas.height = Math.max(1, Math.round(image.height * ratio));
      const context = canvas.getContext("2d");
      if (!context) return undefined;
      context.drawImage(image, 0, 0, canvas.width, canvas.height);
      return canvas.toDataURL("image/jpeg", 0.72);
    } finally {
      image.close();
    }
  } catch {
    return undefined;
  }
}