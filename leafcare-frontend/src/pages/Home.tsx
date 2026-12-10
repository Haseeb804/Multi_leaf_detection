import { motion } from "framer-motion";
import { ArrowDownRight, ArrowUpRight, Camera, Check, CircleHelp, ScanLine, Sprout } from "lucide-react";
import { Link } from "react-router-dom";

const crops = [
  { name: "Mango", key: "mango", image: "/crops/mango.svg", note: "A clearer look at your mango leaves" },
  { name: "Onion", key: "onion", image: "/crops/onion.svg", note: "Extra care when reviewing onion leaves" },
  { name: "Sugarcane", key: "sugarcane", image: "/crops/sugarcane.svg", note: "A closer look at sugarcane leaves" },
];

export default function Home() {
  return <>
    <section className="home-hero">
      <div className="hero-grid">
        <motion.div className="hero-copy" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.55 }}>
          <p className="eyebrow"><span className="eyebrow-dot" /> LEAFCARE FIELD GUIDE</p>
          <h1>Understand your leaf.<br /><em>Protect your harvest.</em></h1>
          <p className="hero-intro">Upload a clear leaf photo for an initial crop and disease assessment, with practical guidance you can review with a local expert.</p>
          <div className="hero-actions"><Link className="button button-primary" to="/analyze">Check a leaf <ArrowUpRight size={17} /></Link><Link className="text-link" to="/about">How it works <ArrowDownRight size={16} /></Link></div>
          <div className="hero-proof"><span><Check size={15} /> Simple photo check</span><span><CircleHelp size={15} /> Expert confirmation advised</span></div>
        </motion.div>
        <motion.div className="hero-visual" initial={{ opacity: 0, scale: 0.98 }} animate={{ opacity: 1, scale: 1 }} transition={{ duration: 0.65, delay: 0.12 }}>
          <img src="/crops/mango.svg" alt="Illustration of a healthy mango leaf" />
          <div className="visual-label"><span className="visual-mark"><ScanLine size={17} /></span><div><b>Leaf, in focus</b><small>Daylight and a clear view help</small></div><span className="live-dot" /></div>
          <div className="hero-stamp"><Sprout size={19} /><span>Field<br />notes</span></div>
        </motion.div>
      </div>
      <div className="hero-index"><span>01 — PHOTOGRAPH</span><span>02 — REVIEW</span><span>03 — ACT CAREFULLY</span></div>
    </section>

    <section className="section how-section" id="how-it-works">
      <div className="section-heading"><div><p className="eyebrow">A PRACTICAL FIRST CHECK</p><h2>Three steps to a clearer picture.</h2></div><p>A quick assessment is a starting point, not a substitute for local agricultural guidance.</p></div>
      <div className="steps-row">
        <article className="step-item"><span className="step-number">01</span><span className="step-icon"><Camera /></span><h3>Photograph</h3><p>Take a sharp, well-lit photo of one leaf with a plain background.</p></article>
        <article className="step-item"><span className="step-number">02</span><span className="step-icon"><ScanLine /></span><h3>Review</h3><p>See the likely crop and leaf condition, along with the confidence of the result.</p></article>
        <article className="step-item"><span className="step-number">03</span><span className="step-icon"><Sprout /></span><h3>Choose a next step</h3><p>Read plain-language care notes and consult a local expert before applying chemicals.</p></article>
      </div>
    </section>

    <section className="crop-section section">
      <div className="section-heading"><div><p className="eyebrow">SUPPORTED CROPS</p><h2>Mango, onion, and sugarcane.</h2></div><Link className="text-link" to="/about">View guidance <ArrowUpRight size={15} /></Link></div>
      <div className="crop-grid">{crops.map((crop) => <article className={`crop-tile crop-${crop.key}`} key={crop.key}>
        <div className="crop-photo"><img src={crop.image} alt={`${crop.name} leaf`} loading="lazy" /></div>
        <div className="crop-info"><div><h3>{crop.name}</h3><span>Leaf check available</span></div><span className="crop-arrow"><ArrowUpRight size={17} /></span></div>
        <p className={crop.key === "onion" ? "crop-caution" : "crop-note"}>{crop.key === "onion" && <CircleHelp size={14} />}{crop.note}</p>
      </article>)}</div>
      <div className="honesty-note"><span className="note-icon"><CircleHelp size={18} /></span><p><strong>Use it as a helpful clue.</strong> LeafCare supports only mango, onion, and sugarcane. Onion assessments may need extra confirmation, especially when symptoms are uncommon or the photo is unclear.</p><Link to="/about">Read guidance <ArrowUpRight size={15} /></Link></div>
    </section>
    <section className="closing-band"><div><p className="eyebrow">START WITH WHAT YOU CAN SEE</p><h2>Take a closer look at your leaf.</h2></div><Link className="button button-light" to="/analyze">Check a leaf <ArrowUpRight size={17} /></Link></section>
  </>;
}