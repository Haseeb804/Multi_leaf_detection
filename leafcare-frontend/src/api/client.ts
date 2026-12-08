import type { AuthResult, ChatAnswer, Language, Meta, Prediction, Recommendation } from "./types";
import { mockError, mockHealthyPrediction, mockOnionPrediction, mockPrediction, mockRecommendation, mockUncertainPrediction } from "./mock";
import { parseEventStream } from "./sse";
import { clearLocalHistory, deleteLocalPrediction, readLocalHistory } from "../lib/historyStorage";

const BASE = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");
const MOCK = import.meta.env.VITE_USE_MOCK === "true";
const TOKEN_KEY = "leafcare_access_token";
let token = localStorage.getItem(TOKEN_KEY);
let lastMockPrediction = mockPrediction;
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
  if (import.meta.env.VITE_API_KEY) headers.set("X-API-Key", import.meta.env.VITE_API_KEY);
  try {
    const response = await fetch(`${BASE}${path}`, { ...init, headers, signal: controller.signal, credentials: "include" });
    if (response.status === 401 && token && !path.includes("/auth/")) {
      const refreshed = await refreshSession();
      if (refreshed && retry) return request<T>(path, init, false);
    }
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new Error(data?.error || `Request failed (${response.status})`);
    return data as T;
  } catch (error) {
    if (retry && error instanceof TypeError) return request<T>(path, init, false);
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
  if (MOCK) return mockAuth(payload.email, payload.full_name);
  const result = await request<AuthResult>("/api/auth/signup", { method: "POST", body: JSON.stringify(payload) });
  setAccessToken(result.access_token); return result;
}
export async function signin(payload: { email: string; password: string }) {
  if (MOCK) return mockAuth(payload.email, payload.email.split("@")[0] || "Farmer");
  const result = await request<AuthResult>("/api/auth/signin", { method: "POST", body: JSON.stringify(payload) });
  setAccessToken(result.access_token); return result;
}
export async function signout() {
  if (MOCK) { setAccessToken(null); return; }
  try { await request("/api/auth/signout", { method: "POST" }); } finally { setAccessToken(null); }
}
export async function getMe() {
  if (MOCK) {
    if (!token) throw new Error("You are not signed in.");
    return { status: "ok", user: mockUser };
  }
  return request<{ status: string; user: AuthResult["user"] }>("/api/auth/me");
}
export async function getMeta(): Promise<Meta> {
  if (MOCK) return mockMeta;
  return request<Meta>("/api/meta");
}
export async function predictImage(file: File): Promise<Prediction> {
  if (MOCK) {
    const example = new URLSearchParams(window.location.search).get("mock");
    const cases: Record<string, Prediction> = { mango: mockPrediction, onion: mockOnionPrediction, uncertain: mockUncertainPrediction, healthy: mockHealthyPrediction };
    if (example === "error") throw mockError;
    lastMockPrediction = cases[example ?? "mango"] ?? mockPrediction;
    return lastMockPrediction;
  }
  const form = new FormData(); form.append("image", file);
  return request<Prediction>("/api/predict", { method: "POST", body: form });
}
export async function recommend(crop: string, disease: string, language: Language, stream = true, onStage?: (stage: string) => void, predictionId?: string): Promise<Recommendation> {
  if (MOCK) {
    onStage?.("retrieving");
    onStage?.("generating");
    const selected = lastMockPrediction.disease === disease ? lastMockPrediction : { ...lastMockPrediction, crop, disease, disease_display: disease.replaceAll("_", " ") };
    return mockRecommendation(selected, language);
  }
  if (stream) {
    try {
      const response = await fetch(`${BASE}/api/recommend`, {
        method: "POST", credentials: "include",
        headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(import.meta.env.VITE_API_KEY ? { "X-API-Key": import.meta.env.VITE_API_KEY } : {}) },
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
  if (MOCK) return { status: "ok", answer: `For ${disease.replaceAll("_", " ")}, the mock response can only use its sample reference. Please check with a local extension officer before treatment [1].`, sources: mockRecommendation(lastMockPrediction, language).sources, grounded: true };
  return request<ChatAnswer>("/api/recommend/chat", { method: "POST", body: JSON.stringify({ crop, disease, question, language, history: history.slice(-6) }) });
}
export async function getHistory() {
  if (MOCK) return { items: readLocalHistory() };
  return request<{ items: Prediction[] }>("/api/history");
}
export async function clearHistory() {
  if (MOCK) { clearLocalHistory(); return { status: "ok" }; }
  return request<{ status: string }>("/api/history", { method: "DELETE" });
}
export async function deleteHistoryItem(id: string) {
  if (MOCK) { deleteLocalPrediction(id); return { status: "ok" }; }
  return request<{ status: string }>(`/api/history/${encodeURIComponent(id)}`, { method: "DELETE" });
}

const mockUser: AuthResult["user"] = {
  id: "mock-user", email: "farmer@example.test", full_name: "Demo Farmer", preferred_language: "en",
};
const mockMeta: Meta = {
  crops: [
    { key: "sugarcane", name: "Sugarcane", classes: [], model: { description: "HOG + GLCM + Color + Random Forest", test_accuracy: 0.9225, test_f1_macro: 0.893, n_test: 968, level: "high" } },
    { key: "onion", name: "Onion", classes: [], model: { description: "HOG + GLCM + Color + XGBoost", test_accuracy: 0.5948, test_f1_macro: 0.343, n_test: 116, level: "low" } },
    { key: "mango", name: "Mango", classes: [], model: { description: "GLCM + Color + SVM (RBF)", test_accuracy: 0.993, test_f1_macro: 0.993, n_test: 572, level: "high" } },
  ],
  crop_classifier: { test_accuracy: 0.9994, n_test: 1700 },
};

function mockAuth(email: string, fullName: string): AuthResult {
  setAccessToken("mock-access-token");
  return {
    status: "ok", access_token: "mock-access-token", token_type: "bearer", expires_in: 1200,
    user: { ...mockUser, email, full_name: fullName },
  };
}
