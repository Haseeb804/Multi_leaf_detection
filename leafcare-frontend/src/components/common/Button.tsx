import type { ButtonHTMLAttributes, ReactNode } from "react";

export default function Button({ children, variant = "primary", ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "outline"; children: ReactNode }) {
  return <button className={`button button-${variant}`} {...props}>{children}</button>;
}