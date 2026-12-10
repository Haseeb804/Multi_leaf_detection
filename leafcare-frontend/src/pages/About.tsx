import { ArrowUpRight, CircleAlert, Leaf, LockKeyhole } from "lucide-react";

export default function About() {
  return <div className="page-wrap about-page">
    <header className="page-heading"><p className="eyebrow">ABOUT LEAFCARE</p><h1>Know what you see.<br /><em>Know what to confirm.</em></h1><p>LeafCare turns a clear photo into an initial crop and leaf-condition clue, then connects it with practical, source-linked guidance.</p></header>

    <section className="about-process"><div className="about-process-title"><span>HOW IT HELPS</span><h2>From one photo to a thoughtful next step.</h2></div><div className="pipeline-row"><article><span>01</span><Leaf /><h3>Identify the crop</h3><p>See whether the photo is most likely from mango, onion, or sugarcane.</p></article><article><span>02</span><CircleAlert /><h3>Review the leaf condition</h3><p>Compare the suggested condition and alternatives before deciding what to do.</p></article><article><span>03</span><ArrowUpRight /><h3>Explore care options</h3><p>Read clear guidance, follow source links, and confirm treatment with a local expert.</p></article></div></section>

    <section className="crop-support-section"><div className="section-heading"><div><p className="eyebrow">SUPPORTED CROPS</p><h2>Built around three common crops</h2></div></div>
      <div className="crop-support-grid"><article><h3>Mango</h3><p>Useful for checking a range of leaf symptoms and healthy leaves.</p></article><article><h3>Onion</h3><p>Onion assessments need extra care; confirm unusual or severe symptoms locally.</p></article><article><h3>Sugarcane</h3><p>Useful for reviewing visible changes across supported sugarcane leaf conditions.</p></article></div>
      <div className="onion-detail"><CircleAlert size={19} /><p><strong>Onion results deserve extra caution.</strong> Results may be less consistent than mango or sugarcane, so use the assessment as a hint and confirm it with an agricultural expert.</p></div>
    </section>

    <section className="limits-grid"><article><span className="limit-icon"><CircleAlert /></span><h3>What to keep in mind</h3><ul><li>Use only mango, onion, or sugarcane photos.</li><li>Unclear photos and unfamiliar plants may produce uncertain results.</li><li>Guidance is information, not a diagnosis or a prescription.</li><li>Follow local regulations and product labels when applying any treatment.</li></ul></article><article><span className="limit-icon"><LockKeyhole /></span><h3>Photo privacy</h3><p>Your photo is used to prepare the leaf check. Signed-in users can review saved previews and clear their history at any time.</p></article></section>
  </div>;
}