import { FormEvent, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { ArrowUpRight, Eye, EyeOff, Leaf, LoaderCircle } from "lucide-react";
import { signin, signup } from "../api/client";
import type { User } from "../api/types";

export default function Auth({ mode, onAuthenticated }: { mode: "signin" | "signup"; onAuthenticated: (user: User) => void }) {
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const location = useLocation();
  const isSignup = mode === "signup";
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(""); setBusy(true);
    const form = new FormData(event.currentTarget);
    try {
      const result = isSignup
        ? await signup({ full_name: String(form.get("full_name")), email: String(form.get("email")), password: String(form.get("password")) })
        : await signin({ email: String(form.get("email")), password: String(form.get("password")) });
      onAuthenticated(result.user);
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Unable to sign in right now."); }
    finally { setBusy(false); }
  }
  return <div className="auth-page">
    <div className="auth-art"><img src="/crops/sugarcane.png" alt="Sugarcane leaf samples" /><div className="auth-art-caption"><span>FIELD NOTES / YOUR ACCOUNT</span><p>Keep a record<br />of what you notice.</p></div><div className="auth-mark"><Leaf size={24} /></div></div>
    <section className="auth-form-side"><div className="auth-form-wrap"><p className="eyebrow">LEAFCARE ACCOUNT</p><h1>{isSignup ? "Start your field notes." : "Welcome back."}</h1><p className="auth-subtitle">{isSignup ? "Save analyses and revisit your crop history." : "Sign in to pick up where you left off."}</p>
      <form className="auth-form" onSubmit={submit}>
        {isSignup && <label>Full name<input name="full_name" autoComplete="name" minLength={2} maxLength={120} required placeholder="Your name" /></label>}
        <label>Email address<input name="email" type="email" autoComplete="email" required placeholder="you@example.com" /></label>
        <label>Password<div className="password-field"><input name="password" type={showPassword ? "text" : "password"} autoComplete={isSignup ? "new-password" : "current-password"} minLength={isSignup ? 10 : 1} required placeholder={isSignup ? "At least 10 characters" : "Your password"} /><button type="button" className="password-toggle" aria-label={showPassword ? "Hide password" : "Show password"} onClick={() => setShowPassword(!showPassword)}>{showPassword ? <EyeOff size={17} /> : <Eye size={17} />}</button></div></label>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button className="button button-primary auth-submit" disabled={busy}>{busy ? <LoaderCircle className="spin" size={17} /> : null}{isSignup ? "Create account" : "Sign in"}<ArrowUpRight size={16} /></button>
      </form>
      <p className="auth-switch">{isSignup ? "Already have an account?" : "New to LeafCare?"} <Link to={isSignup ? "/signin" : "/signup"} state={location.state}>{isSignup ? "Sign in" : "Create an account"}</Link></p>
      <p className="auth-privacy">Photos are used only to analyze your leaf. Account history stores a small preview for later review.</p>
    </div></section>
  </div>;
}