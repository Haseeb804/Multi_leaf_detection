import type { Language } from "../../api/types";

export default function LanguageSelect({ value, onChange }: { value: Language; onChange: (language: Language) => void }) {
  return <label className="language-control">Advice language<select value={value} onChange={(event) => onChange(event.target.value as Language)}><option value="en">English</option><option value="ur">اردو</option><option value="hi">हिन्दी</option></select></label>;
}