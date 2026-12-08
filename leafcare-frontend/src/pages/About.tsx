import { useEffect, useState } from "react";
import { ArrowUpRight, CircleAlert, FlaskConical, Leaf, LockKeyhole } from "lucide-react";
import { getMeta } from "../api/client";
import type { Meta } from "../api/types";

export default function About() {
  const [meta, setMeta] = useState<Meta | null>(null);
  useEffect(() => { getMeta().then(setMeta).catch(() => setMeta(null)); }, []);
  return <div className="page-wrap about-page">
    <header className="page-heading"><p className="eyebrow">ABOUT LEAFCARE / 03</p><h1>Useful context for<br /><em>what the model sees.</em></h1><p>Traditional machine-learning models analyze hand-crafted visual features. Retrieved references shape the advice; local expertise still matters.</p></header>
    <section className="about-process"><div className="about-process-title"><span>THE PIPELINE</span><h2>From pixels to a next step.</h2></div><div className="pipeline-row"><article><span>01</span><Leaf /><h3>Crop estimate</h3><p>A crop classifier scores mango, onion, and sugarcane. Low crop confidence stops the disease stage.</p></article><article><span>02</span><FlaskConical /><h3>Disease estimate</h3><p>A crop-specific model ranks known classes. The score is a model output, not a guaranteed probability.</p></article><article><span>03</span><ArrowUpRight /><h3>Source-led advice</h3><p>LeafCare retrieves references, filters them for relevance, then asks an LLM to summarize with citations.</p></article></div></section>
    <section className="model-section"><div className="section-heading"><div><p className="eyebrow">TEST SET SNAPSHOT</p><h2>Model performance by crop</h2></div><span className="data-source">Evaluation metrics supplied with the models</span></div>
      <div className="model-table-wrap"><table className="model-table"><thead><tr><th>Crop</th><th>Classifier</th><th>Test accuracy</th><th>Macro F1</th><th>Test images</th><th>Assessment</th></tr></thead><tbody>{(meta?.crops ?? [
        { key: "mango", name: "Mango", model: { description: "GLCM + Color + SVM (RBF)", test_accuracy: 0.993, test_f1_macro: 0.993, n_test: 572, level: "high" } },
        { key: "onion", name: "Onion", model: { description: "HOG + GLCM + Color + XGBoost", test_accuracy: 0.595, test_f1_macro: 0.343, n_test: 116, level: "low" } },
        { key: "sugarcane", name: "Sugarcane", model: { description: "HOG + GLCM + Color + Random Forest", test_accuracy: 0.923, test_f1_macro: 0.893, n_test: 968, level: "high" } },
      ] as Meta["crops"]).map((crop) => <tr key={crop.key}><td className="table-crop">{crop.name}</td><td>{crop.model.description}</td><td>{(crop.model.test_accuracy * 100).toFixed(1)}%</td><td>{(crop.model.test_f1_macro * 100).toFixed(1)}%</td><td>{crop.model.n_test}</td><td><span className={`level-pill ${crop.model.level}`}>{crop.model.level}</span></td></tr>)}</tbody></table></div>
      <div className="onion-detail"><CircleAlert size={19} /><p><strong>Onion results deserve extra caution.</strong> The model’s test macro-F1 is 0.343. Purple blotch had only 2 test examples and F1 of 0.00; Stemphylium/Colletotrichum leaf blight had F1 of 0.12.</p></div>
    </section>
    <section className="limits-grid"><article><span className="limit-icon"><CircleAlert /></span><h3>Known limitations</h3><ul><li>Only mango, onion, and sugarcane are supported.</li><li>Images outside the training domain may still be assigned to one of those crops.</li><li>Advice quality depends on retrieved references and is not a diagnosis.</li><li>In-memory rate limits and caches are per server process.</li></ul></article><article><span className="limit-icon"><LockKeyhole /></span><h3>Photo privacy</h3><p>Photos are used to analyze the leaf. Signed-in analysis thumbnails are stored in your account history so you can review past results. You can clear your history from the History page.</p><a href="https://openrouter.ai/" target="_blank" rel="noreferrer">LLM provider information <ArrowUpRight size={14} /></a></article></section>
  </div>;
}