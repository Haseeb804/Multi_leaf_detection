import { Check } from "lucide-react";

export default function Stepper({ steps, active }: { steps: string[]; active: number }) {
  return <ol className="shared-stepper">{steps.map((step, index) => <li className={index === active ? "active" : index < active ? "complete" : ""} key={step}><span>{index < active ? <Check size={13} /> : index + 1}</span>{step}</li>)}</ol>;
}