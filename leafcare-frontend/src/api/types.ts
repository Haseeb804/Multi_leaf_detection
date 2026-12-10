export type Language = "en" | "ur" | "hi";
export type ReliabilityLevel = "high" | "medium" | "low";

export interface CropCandidate { crop: string; probability: number }
export interface DiseaseCandidate { disease: string; probability: number }
export interface Reliability {
  level: ReliabilityLevel;
  warnings: string[];
}
export interface Prediction {
  status: "ok" | "uncertain_crop";
  crop_prediction: string;
  crop_confidence: number;
  crop_candidates: CropCandidate[];
  crop?: string;
  disease: string | null;
  disease_display?: string;
  is_healthy?: boolean;
  disease_confidence?: number;
  top3_diseases?: DiseaseCandidate[];
  reliability?: Reliability;
  message?: string;
  id?: string;
  image_data_url?: string;
  created_at?: string;
}
export interface Source {
  id: number;
  title: string;
  publisher: string;
  url: string;
  snippet: string;
  kind: "local" | "europepmc" | "openalex" | "wikipedia";
  year: number | null;
  cited: boolean;
}
export interface Recommendation {
  status: "ok";
  grounded: boolean;
  crop: string;
  disease: string;
  disease_display: string;
  language: Language;
  summary: string;
  symptoms: string[];
  immediate_actions: string[];
  organic_options: string[];
  chemical_options: string[];
  prevention: string[];
  when_to_consult_expert: string;
  sources: Source[];
  disclaimer: string;
  message?: string;
}
export interface ChatAnswer { status: "ok"; answer: string; sources: Source[]; grounded: boolean }
export interface User { id: string; email: string; full_name: string; preferred_language: Language }
export interface AuthResult { status: "ok"; access_token: string; token_type: "bearer"; expires_in: number; user: User }
export interface ApiError { status: "error"; error: string }
export interface StreamEvent { event: string; data: unknown }
