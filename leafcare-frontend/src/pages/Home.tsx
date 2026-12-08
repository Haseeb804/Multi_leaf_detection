import { motion } from "framer-motion";
import { ArrowDownRight, ArrowUpRight, Camera, Check, CircleHelp, ScanLine, Sprout } from "lucide-react";
import { Link } from "react-router-dom";

const crops = [
  { name: "Mango", key: "mango", image: "/crops/mango.png", label: "8 leaf classes", note: "Strong test performance" },
  { name: "Onion", key: "onion", image: "/crops/onion.png", label: "4 leaf classes", note: "Lower model reliability" },
  { name: "Sugarcane", key: "sugarcane", image: "/crops/sugarcane.png", label: "11 leaf classes", note: "11 disease categories" },
];

export default function Home() {
  return <>
    <section className="home-hero">
      <div className="hero-grid">
        <motion.div className="hero-copy" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.55 }}>
          <p className="eyebrow"><span className="eyebrow-dot" /> FIELD GUIDE / 01</p>
          <h1>Detect leaf disease<br /><em>before it spreads.</em></h1>
          <p className="hero-intro">A leaf photo can be a useful first clue. Get a crop-specific model result, then explore practical advice grounded in retrieved sources.</p>
          <div className="hero-actions"><Link className="button button-primary" to="/analyze">Start an analysis <ArrowUpRight size={17} /></Link><Link className="text-link" to="/about">How LeafCare works <ArrowDownRight size={16} /></Link></div>
          <div className="hero-proof"><span><Check size={15} /> Three supported crops</span><span><CircleHelp size={15} /> Confidence is not certainty</span></div>
        </motion.div>
        <motion.div className="hero-visual" initial={{ opacity: 0, scale: 0.98 }} animate={{ opacity: 1, scale: 1 }} transition={{ duration: 0.65, delay: 0.12 }}>
          <img src="/crops/mango.png" alt="Examples of mango leaves from the supplied model dataset" />
          <div className="visual-label"><span className="visual-mark"><ScanLine size={17} /></span><div><b>Leaf, in focus</b><small>One clear photo is a good start</small></div><span className="live-dot" /></div>
          <div className="hero-stamp"><Sprout size={19} /><span>Field<br />notes</span></div>
        </motion.div>
      </div>
      <div className="hero-index"><span>01 — IDENTIFY</span><span>02 — REVIEW</span><span>03 — RESPOND</span></div>
    </section>

    <section className="section how-section" id="how-it-works">
      <div className="section-heading"><div><p className="eyebrow">A PRACTICAL FIRST CHECK</p><h2>Three steps, one clearer picture.</h2></div><p>LeafCare offers a starting point for observation, not a substitute for local expertise.</p></div>
      <div className="steps-row">
        <article className="step-item"><span className="step-number">01</span><span className="step-icon"><Camera /></span><h3>Photograph</h3><p>Upload a sharp, well-lit image of one leaf from mango, onion, or sugarcane.</p></article>
        <article className="step-item"><span className="step-number">02</span><span className="step-icon"><ScanLine /></span><h3>Review the result</h3><p>See the model’s crop and disease scores, top alternatives, and reliability notes.</p></article>
        <article className="step-item"><span className="step-number">03</span><span className="step-icon"><Sprout /></span><h3>Explore advice</h3><p>Read recommendations with source links. Confirm treatment decisions with an expert.</p></article>
      </div>
    </section>

    <section className="crop-section section">
      <div className="section-heading"><div><p className="eyebrow">SUPPORTED BY THE MODEL</p><h2>Three crops. Keep the limits in view.</h2></div><Link className="text-link" to="/about">See model notes <ArrowUpRight size={15} /></Link></div>
      <div className="crop-grid">{crops.map((crop) => <article className={`crop-tile crop-${crop.key}`} key={crop.key}>
        <div className="crop-photo"><img src={crop.image} alt={`${crop.name} leaf samples`} loading="lazy" /></div>
        <div className="crop-info"><div><h3>{crop.name}</h3><span>{crop.label}</span></div><span className="crop-arrow"><ArrowUpRight size={17} /></span></div>
        <p className={crop.key === "onion" ? "crop-caution" : "crop-note"}>{crop.key === "onion" && <CircleHelp size={14} />}{crop.note}</p>
      </article>)}</div>
      <div className="honesty-note"><span className="note-icon"><CircleHelp size={18} /></span><p><strong>A useful hint, not a verdict.</strong> The crop classifier only recognizes these three crops. Onion disease results have lower reliability than mango and sugarcane. Image conditions and unfamiliar plants can affect predictions.</p><Link to="/about">Read limitations <ArrowUpRight size={15} /></Link></div>
    </section>
    <section className="closing-band"><div><p className="eyebrow">START WITH WHAT YOU CAN SEE</p><h2>Take a closer look at your leaf.</h2></div><Link className="button button-light" to="/analyze">Analyze a leaf <ArrowUpRight size={17} /></Link></section>
  </>;
}