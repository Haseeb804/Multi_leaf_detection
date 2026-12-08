import en from "../locales/en.json";
import hi from "../locales/hi.json";
import ur from "../locales/ur.json";
import type { Language } from "../api/types";

const dictionaries = { en, ur, hi };
export function translate(language: Language, key: keyof typeof en): string {
  return dictionaries[language][key] ?? en[key];
}