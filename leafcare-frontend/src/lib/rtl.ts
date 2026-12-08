import type { Language } from "../api/types";

export function directionFor(language: Language): "ltr" | "rtl" {
  return language === "ur" ? "rtl" : "ltr";
}