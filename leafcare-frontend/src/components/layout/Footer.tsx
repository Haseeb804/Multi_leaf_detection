import { Link } from "react-router-dom";
import { Leaf } from "lucide-react";

export default function Footer() {
  return <footer className="site-footer"><div className="footer-inner"><Link to="/" className="brand footer-brand"><span className="brand-icon"><Leaf size={17} /></span><span>leafcare<span className="brand-ai">.ai</span></span></Link><p>Clearer signals for healthier crops.</p><div className="footer-links"><Link to="/about">About</Link><Link to="/analyze">Check a leaf</Link></div><small>© 2026 LeafCare AI. A photo check is a helpful starting point, not a diagnosis.</small></div></footer>;
}