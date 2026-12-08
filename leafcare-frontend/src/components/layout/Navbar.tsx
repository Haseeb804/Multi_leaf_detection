import { useState } from "react";
import { Link, NavLink } from "react-router-dom";
import { Leaf, LogOut, Menu, X } from "lucide-react";
import type { User } from "../../api/types";

export default function Navbar({ user, onLogout }: { user: User | null; onLogout: () => void }) {
  const [open, setOpen] = useState(false);
  const links = [["Analyze", "/analyze"], ["History", "/history"], ["About", "/about"]];
  return (
    <header className="site-header">
      <div className="nav-wrap">
        <Link className="brand" to="/" onClick={() => setOpen(false)} aria-label="LeafCare AI home">
          <span className="brand-icon"><Leaf size={19} /></span><span>leafcare<span className="brand-ai">.ai</span></span>
        </Link>
        <button className="icon-button menu-button" aria-label={open ? "Close navigation" : "Open navigation"} onClick={() => setOpen(!open)}>{open ? <X /> : <Menu />}</button>
        <nav className={`nav-links ${open ? "is-open" : ""}`} aria-label="Main navigation">
          {links.map(([label, path]) => <NavLink key={path} to={path} onClick={() => setOpen(false)} className={({ isActive }) => isActive ? "nav-link active" : "nav-link"}>{label}</NavLink>)}
          {user ? <><span className="nav-user">{user.full_name.split(" ")[0]}</span><button className="nav-signin" onClick={onLogout}><LogOut size={15} /> Sign out</button></> : <Link className="nav-signin" to="/signin" onClick={() => setOpen(false)}>Sign in</Link>}
          <Link className="nav-cta" to="/analyze" onClick={() => setOpen(false)}>Analyze a leaf <span aria-hidden="true">↗</span></Link>
        </nav>
      </div>
    </header>
  );
}