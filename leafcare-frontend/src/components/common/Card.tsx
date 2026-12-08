import type { HTMLAttributes, ReactNode } from "react";

export default function Card({ children, ...props }: HTMLAttributes<HTMLElement> & { children: ReactNode }) {
  return <section {...props} className={`surface-card ${props.className ?? ""}`}>{children}</section>;
}