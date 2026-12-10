import type { AuthResult, ChatAnswer, Language, Prediction, Recommendation } from "./types";
import { parseEventStream } from "./sse";

const BASE = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");
const TOKEN_KEY = "leafcare_access_token";
let token = localStorage.getItem(TOKEN_KEY);
export function setAccessToken(value: string | null) {
  token = value;
  if (value) localStorage.setItem(TOKEN_KEY, value);
  else localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(path: string, init: RequestInit = {}, retry = true): Promise<T> {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), 60_000);
  const headers = new Headers(init.headers);
  if (!(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  try {
    const response = await fetch(`${BASE}${path}`, { ...init, headers, signal: controller.signal, credentials: "include" });
    if (response.status === 401 && token && !path.includes("/auth/")) {
      const refreshed = await refreshSession();
      if (refreshed && retry) return request<T>(path, init, false);
    }
    if (!response.ok) throw new Error(friendlyError(response.status, path));
    const data = await response.json().catch(() => null);
    return data as T;
  } catch (error) {
    if (retry && error instanceof TypeError) return request<T>(path, init, false);
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new Error("This is taking longer than expected. Please try again.");
    }
    if (error instanceof TypeError) {
      throw new Error("We couldn’t connect right now. Check your connection and try again.");
    }
    throw error;
  } finally {
    window.clearTimeout(timeout);
  }
}

export async function refreshSession(): Promise<AuthResult | null> {
  try {
    const result = await request<AuthResult>("/api/auth/refresh", { method: "POST" }, false);
    setAccessToken(result.access_token);
    return result;
  } catch { setAccessToken(null); return null; }
}

export async function signup(payload: { full_name: string; email: string; password: string }) {
  const result = await request<AuthResult>("/api/auth/signup", { method: "POST", body: JSON.stringify(payload) });
  setAccessToken(result.access_token); return result;
}
export async function signin(payload: { email: string; password: string }) {
  const result = await request<AuthResult>("/api/auth/signin", { method: "POST", body: JSON.stringify(payload) });
  setAccessToken(result.access_token); return result;
}
export async function signout() {
  try { await request("/api/auth/signout", { method: "POST" }); } finally { setAccessToken(null); }
}
export async function getMe() {
  return request<{ status: string; user: AuthResult["user"] }>("/api/auth/me");
}
export async function predictImage(file: File): Promise<Prediction> {
  const form = new FormData(); form.append("image", file);
  return request<Prediction>("/api/predict", { method: "POST", body: form });
}
export async function recommend(crop: string, disease: string, language: Language, stream = true, onStage?: (stage: string) => void, predictionId?: string): Promise<Recommendation> {
  if (stream) {
    try {
      const response = await fetch(`${BASE}/api/recommend`, {
        method: "POST", credentials: "include",
        headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
        body: JSON.stringify({ crop, disease, language, stream: true, prediction_id: predictionId }),
        signal: AbortSignal.timeout(60_000),
      });
      if (!response.ok || !response.body) throw new Error("Streaming recommendation unavailable");
      let result: Recommendation | null = null;
      for await (const event of parseEventStream(response.body)) {
        const data = event.data as { stage?: string; error?: string };
        if (event.event === "status") onStage?.(data.stage ?? "");
        if (event.event === "result") result = event.data as Recommendation;
        if (event.event === "error") throw new Error(data.error || "Recommendation failed");
      }
      if (result) return result;
    } catch { onStage?.("fallback"); }
  }
  return request<Recommendation>("/api/recommend", { method: "POST", body: JSON.stringify({ crop, disease, language, stream: false, prediction_id: predictionId }) });
}
export async function askFollowup(crop: string, disease: string, question: string, language: Language, history: Array<{ role: "user" | "assistant"; content: string }>): Promise<ChatAnswer> {
  return request<ChatAnswer>("/api/recommend/chat", { method: "POST", body: JSON.stringify({ crop, disease, question, language, history: history.slice(-6) }) });
}
export async function getHistory() {
  return request<{ items: Prediction[] }>("/api/history");
}
export async function clearHistory() {
  return request<{ status: string }>("/api/history", { method: "DELETE" });
}
export async function deleteHistoryItem(id: string) {
  return request<{ status: string }>(`/api/history/${encodeURIComponent(id)}`, { method: "DELETE" });
}

function friendlyError(status: number, path: string): string {
  if (status === 413) return "That photo is too large. Choose an image under 10 MB.";
  if (status === 422 && path === "/api/predict") return "We couldn’t read that photo. Try a clear JPG, PNG, or WEBP image.";
  if (status === 422) return "Please check the information and try again.";
  if (status === 401 && path.includes("signin")) return "The email or password doesn’t match. Please try again.";
  if (status === 401) return "Please sign in again to continue.";
  if (status === 409) return "An account with that email already exists.";
  if (status === 429) return "There have been too many attempts. Please wait a moment and try again.";
  if ([502, 503, 504].includes(status)) return "This service is temporarily unavailable. Please try again shortly.";
  return "We couldn’t complete that request. Please try again.";
}
