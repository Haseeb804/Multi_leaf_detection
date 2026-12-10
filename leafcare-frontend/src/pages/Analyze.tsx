import { ChangeEvent, DragEvent, FormEvent, useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";
import { AlertTriangle, ArrowUpRight, Check, ChevronRight, CircleAlert, Clipboard, CloudUpload, FileImage, Leaf, LoaderCircle, MessageCircle, Printer, RefreshCw, Share2, ShieldCheck, Sparkles, Trash2 } from "lucide-react";
import { Link, useLocation } from "react-router-dom";
import type { ChatAnswer, Language, Prediction, Recommendation, Source, User } from "../api/types";
import { askFollowup, predictImage, recommend } from "../api/client";
import { downscaleImage, validateImage } from "../lib/image";
import { saveLocalPrediction } from "../lib/historyStorage";

const DISCLAIMER = "AI-generated advice based on retrieved sources. Verify with a local agricultural extension officer before applying any chemical; follow the product label and local regulations.";
const TABS = ["Overview", "Immediate actions", "Organic", "Chemical", "Prevention"] as const;
type Tab = typeof TABS[number];

export default function Analyze({ user, ready }: { user: User | null; ready: boolean }) {
  const location = useLocation();
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [prediction, setPrediction] = useState<Prediction | null>(location.state?.prediction ?? null);
  const [recommendation, setRecommendation] = useState<Recommendation | null>(null);
  const [busy, setBusy] = useState(false);
  const [stage, setStage] = useState("");
  const [error, setError] = useState("");
  const [language, setLanguage] = useState<Language>("en");
  const [tab, setTab] = useState<Tab>("Overview");
  const [highlightedSource, setHighlightedSource] = useState<number | null>(null);
  const [question, setQuestion] = useState("");
  const [chatBusy, setChatBusy] = useState(false);
  const [chatError, setChatError] = useState("");
  const [chat, setChat] = useState<Array<{ role: "user" | "assistant"; content: string; sources?: Source[] }>>([]);
  const [notice, setNotice] = useState("");

  useEffect(() => {
    const saved = location.state?.prediction as Prediction | undefined;
    if (saved) {
      setPrediction(saved);
      setPreview(saved.image_data_url ?? "");
    }
  }, [location.state]);

  useEffect(() => {
    if (!prediction || prediction.status !== "ok" || !prediction.crop || !prediction.disease) return;
    let active = true;
    setRecommendation(null);
    setStage("retrieving");
    recommend(prediction.crop, prediction.disease, language, true, setStage, prediction.id)
      .then((result) => { if (active) setRecommendation(result); })
      .catch((reason) => { if (active) setError(reason instanceof Error ? reason.message : "Could not load advice."); })
      .finally(() => { if (active) setStage(""); });
    return () => { active = false; };
  }, [prediction, language]);

  function chooseFile(next: File | undefined) {
    if (!next) return;
    const validation = validateImage(next);
    if (validation) { setError(validation); return; }
    setError(""); setPrediction(null); setRecommendation(null); setFile(next);
    setPreview(URL.createObjectURL(next));
  }

  function handleDrop(event: DragEvent) {
    event.preventDefault();
    chooseFile(event.dataTransfer.files[0]);
  }

  async function analyze(event: FormEvent) {
    event.preventDefault();
    if (!file) return;
    setBusy(true); setError(""); setPrediction(null); setRecommendation(null); setStage("uploading");
    try {
      const prepared = await downscaleImage(file);
      setStage("detecting");
      const result = await saveLocalPrediction(await predictImage(prepared), prepared);
      setPrediction(result);
      setStage(result.status === "ok" ? "retrieving" : "");
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Analysis failed. Try another image."); }
    finally { setBusy(false); }
  }

  function reset() {
    if (preview.startsWith("blob:")) URL.revokeObjectURL(preview);
    setFile(null); setPreview(""); setPrediction(null); setRecommendation(null); setError(""); setStage(""); setChat([]);
    if (inputRef.current) inputRef.current.value = "";
  }

  async function submitQuestion(event: FormEvent) {
    event.preventDefault();
    if (!question.trim() || !prediction?.crop || !prediction.disease) return;
    const currentQuestion = question.trim(); setQuestion(""); setChatError(""); setChatBusy(true);
    const history = [...chat, { role: "user" as const, content: currentQuestion }];
    setChat(history);
    try {
      const answer: ChatAnswer = await askFollowup(prediction.crop, prediction.disease, currentQuestion, language, history.slice(-6));
      setChat((previous) => [...previous, { role: "assistant", content: answer.answer, sources: answer.sources }]);
    } catch (reason) { setChatError(reason instanceof Error ? reason.message : "Could not send your question."); }
    finally { setChatBusy(false); }
  }

  function jumpToSource(id: number) {
    setHighlightedSource(id);
    document.getElementById(`source-${id}`)?.scrollIntoView({ behavior: "smooth", block: "center" });
    window.setTimeout(() => setHighlightedSource(null), 1800);
  }

  async function copyAdvice() {
    const text = recommendation ? [recommendation.summary, ...recommendation.symptoms, ...recommendation.immediate_actions, ...recommendation.prevention].join("\n") : "";
    await navigator.clipboard.writeText(text); setNotice("Advice copied"); window.setTimeout(() => setNotice(""), 2200);
  }

  async function shareAdvice() {
    const shareData = { title: "LeafCare AI analysis", text: `${prediction?.disease_display ?? "Leaf analysis"}: ${recommendation?.summary ?? ""}`, url: window.location.href };
    if (navigator.share) await navigator.share(shareData);
    else { await navigator.clipboard.writeText(window.location.href); setNotice("Link copied"); window.setTimeout(() => setNotice(""), 2200); }
  }

  const currentPreview = preview || (file ? URL.createObjectURL(file) : "");
  return <div className="analyze-page page-wrap">
    <header className="analyze-heading"><div><p className="eyebrow">YOUR GARDEN, IN FOCUS</p><h1>One leaf. A little more clarity.</h1><p>Photo checks are available for mango, onion, and sugarcane.</p></div><Link className="text-link" to="/about">How it works <ArrowUpRight size={15} /></Link></header>
    <section className="analysis-workspace">
      <div className="upload-column">
        <form onSubmit={analyze}>
          {!preview ? <div className="dropzone" onDragOver={(event) => event.preventDefault()} onDrop={handleDrop} onClick={() => inputRef.current?.click()} role="button" tabIndex={0} onKeyDown={(event) => event.key === "Enter" && inputRef.current?.click()}>
            <input ref={inputRef} className="visually-hidden" type="file" accept="image/jpeg,image/png,image/webp" capture="environment" onChange={(event: ChangeEvent<HTMLInputElement>) => chooseFile(event.target.files?.[0])} />
            <span className="drop-icon"><CloudUpload size={23} /></span><strong>Drop a leaf photo here</strong><span>or choose from your device</span><button type="button" className="button button-outline" onClick={(event) => { event.stopPropagation(); inputRef.current?.click(); }}>Choose photo</button>
            <small>JPG, PNG, WEBP · Up to 10 MB · camera supported on mobile</small>
          </div> : <div className="preview-panel">
            <div className="preview-toolbar"><span><FileImage size={15} /> {file?.name ?? "Saved analysis"}</span><button type="button" className="icon-button" onClick={reset} aria-label="Remove image"><Trash2 size={17} /></button></div>
            <img className="image-preview" src={currentPreview} alt="Selected leaf for analysis" />
            <div className="preview-footer"><span><ShieldCheck size={15} /> Photo stays in your analysis session</span><button type="button" className="text-link" onClick={() => inputRef.current?.click()}>Replace photo</button></div>
            {file && <button className="button button-primary analyze-button" disabled={busy}>{busy ? <><LoaderCircle className="spin" size={17} /> {stage === "uploading" ? "Preparing photo" : "Analyzing leaf"}</> : <>Analyze this leaf <ArrowUpRight size={17} /></>}</button>}
          </div>}
        </form>
        {error && <div className="error-panel" role="alert"><CircleAlert size={18} /><div><b>We couldn’t complete that step.</b><p>{error}</p></div><button className="icon-button" onClick={() => setError("")} aria-label="Dismiss"><span aria-hidden="true">×</span></button></div>}
        {busy && <div className="stepper" aria-live="polite">{[["uploading", "Preparing photo"], ["detecting", "Detecting crop and disease"], ["retrieving", "Finding solutions"]].map(([key, title], index) => <div className={`stepper-item ${stage === key ? "current" : index < ["uploading", "detecting", "retrieving"].indexOf(stage) ? "complete" : ""}`} key={key}><span>{index < ["uploading", "detecting", "retrieving"].indexOf(stage) ? <Check size={14} /> : index + 1}</span>{title}</div>)}</div>}
        {!preview && <div className="photo-tips"><p className="eyebrow">A GOOD PHOTO HELPS</p><ul><li>One leaf, filling most of the frame</li><li>Daylight, even focus, plain background</li><li>Show both sides if symptoms are subtle</li></ul></div>}
        <div className="supported-line"><span className="live-dot" /> Supported crops <b>Mango</b><i /> <b>Onion</b><i /> <b>Sugarcane</b></div>
      </div>
      <div className="result-column" aria-live="polite">
        {prediction ? <ResultView prediction={prediction} onRetry={reset} /> : <div className="result-placeholder"><span className="placeholder-leaf"><Leaf size={29} /></span><span className="eyebrow">YOUR LEAF CHECK</span><p>Start with a clear leaf photo to see the likely crop and leaf condition.</p><div className="placeholder-lines"><i /><i /><i /></div></div>}
      </div>
    </section>

    <div className="mobile-analysis-action">
      {prediction ? <button className="button button-primary" onClick={reset}><RefreshCw size={16} /> Analyze another leaf</button> : <button className="button button-primary" onClick={() => inputRef.current?.click()}><CloudUpload size={16} /> Choose a leaf photo</button>}
    </div>

    {prediction?.status === "ok" && <section className="advice-section" dir={language === "ur" ? "rtl" : "ltr"}>
      <div className="advice-heading"><div><p className="eyebrow">SOURCE-LED GUIDANCE</p><h2>What to consider next</h2></div><label className="language-control">Advice language<select value={language} onChange={(event) => setLanguage(event.target.value as Language)}><option value="en">English</option><option value="ur">اردو</option><option value="hi">हिन्दी</option></select></label></div>
      <div className="disclaimer"><ShieldCheck size={18} /><span>{DISCLAIMER}</span></div>
      {!recommendation ? (error ? <div className="grounding-warning"><AlertTriangle size={17} /><span>{error}</span></div> : <div className="advice-loading"><LoaderCircle className="spin" /><div><b>{stage === "retrieving" ? "Finding relevant sources" : stage === "generating" ? "Preparing your advice" : "Loading recommendation"}</b><span>Searching trusted references for this crop and result.</span></div><span className="loading-rule" /></div>) : <>
        {!recommendation.grounded && <div className="grounding-warning"><AlertTriangle size={17} /><span>No reliable sources were found, so no specific treatment is shown. Please consult your local agricultural extension officer.</span></div>}
        <div className="advice-grid"><div className="advice-main">
          <div className="tabs" role="tablist" aria-label="Recommendation sections">{TABS.map((item) => <button key={item} role="tab" aria-selected={tab === item} className={tab === item ? "tab active" : "tab"} onClick={() => setTab(item)}>{item}</button>)}</div>
          <div className="advice-content" role="tabpanel">
            {tab === "Overview" && <><h3>Summary</h3><CitedText value={recommendation.summary} onSource={jumpToSource} /><h3>Symptoms to look for</h3><AdviceList items={recommendation.symptoms} onSource={jumpToSource} empty="No symptoms were found in the retrieved sources." /></>}
            {tab === "Immediate actions" && <AdviceList items={recommendation.immediate_actions} onSource={jumpToSource} empty="No immediate actions were found in the retrieved sources." />}
            {tab === "Organic" && <AdviceList items={recommendation.organic_options} onSource={jumpToSource} empty="No organic options were found in the retrieved sources." />}
            {tab === "Chemical" && <AdviceList items={recommendation.chemical_options} onSource={jumpToSource} empty="No chemical options were found in the retrieved sources. Never apply a product without local expert guidance and label directions." />}
            {tab === "Prevention" && <AdviceList items={recommendation.prevention} onSource={jumpToSource} empty="No prevention steps were found in the retrieved sources." />}
            <div className="expert-callout"><Sparkles size={18} /><div><b>When to consult an expert</b><CitedText value={recommendation.when_to_consult_expert} onSource={jumpToSource} /></div></div>
          </div>
          <div className="advice-actions"><button onClick={copyAdvice}><Clipboard size={16} /> Copy</button><button onClick={() => window.print()}><Printer size={16} /> Print / save PDF</button><button onClick={shareAdvice}><Share2 size={16} /> Share</button><button className="another-action" onClick={reset}><RefreshCw size={15} /> Analyze another leaf</button></div>
        </div><aside className="sources-column"><div className="sources-heading"><div><p className="eyebrow">REFERENCE DESK</p><h3>Sources <span>{recommendation.sources.length}</span></h3></div><span className="verified-mark"><ShieldCheck size={16} /> Retrieved</span></div>
          {recommendation.sources.length ? <div className="sources-list">{[...recommendation.sources].sort((a, b) => Number(b.cited) - Number(a.cited)).map((source) => <article id={`source-${source.id}`} className={`source-card ${highlightedSource === source.id ? "highlighted" : ""}`} key={source.id}><div className="source-meta"><span className="source-kind">Reference</span>{source.year && <span>{source.year}</span>}{source.cited && <span className="cited-label">Cited</span>}</div><h4>{source.title}</h4><p>{source.publisher}</p><small>{source.snippet}</small>{source.url.startsWith("http") && <a href={source.url} target="_blank" rel="noopener noreferrer">Open source <ArrowUpRight size={13} /></a>}</article>)}</div> : <p className="sources-empty">No supporting references were retrieved for this response.</p>}
        </aside></div>
        <FollowUp crop={prediction.crop ?? ""} disease={prediction.disease ?? ""} chat={chat} question={question} setQuestion={setQuestion} busy={chatBusy} error={chatError} onSubmit={submitQuestion} onSource={jumpToSource} />
      </>}
    </section>}
    {notice && <div className="toast" role="status">{notice}</div>}
    {!ready && user === null && <span className="visually-hidden">Checking account status</span>}
  </div>;
}

function ResultView({ prediction, onRetry }: { prediction: Prediction; onRetry: () => void }) {
  if (prediction.status === "uncertain_crop") return <div className="uncertain-card"><div className="uncertain-head"><span><AlertTriangle size={20} /></span><div><p className="eyebrow">LET’S TAKE ANOTHER LOOK</p><h2>We couldn’t identify this crop.</h2></div></div><p>Try again with one clear leaf filling most of the photo.</p><p className="supported-warning">Photo checks are available for mango, onion, and sugarcane.</p><button className="button button-outline" onClick={onRetry}><RefreshCw size={15} /> Choose another photo</button></div>;
  return <motion.div className="result-card" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}>
    <div className="result-topline"><p className="eyebrow">YOUR LEAF CHECK</p><span className="result-time">A helpful first clue</span></div>
    <div className="diagnosis-head"><div><span className="eyebrow">LIKELY CROP</span><h2>{prediction.crop}</h2><ScoreBar label="Crop match" value={prediction.crop_confidence} /></div><div className="crop-conf-mark"><Leaf size={18} /><span>{Math.round(prediction.crop_confidence * 100)}%</span></div></div>
    <div className="diagnosis-disease"><div className="disease-title"><span className="eyebrow">POSSIBLE LEAF CONDITION</span><ConfidencePill value={prediction.disease_confidence ?? 0} /></div><h3>{prediction.disease_display}</h3><ScoreBar label="Condition match" value={prediction.disease_confidence ?? 0} /><small className="score-note">These estimates are not a diagnosis. Please confirm concerns with a local expert.</small></div>
    {prediction.reliability && <div className="reliability-line"><span className={`reliability-badge ${prediction.reliability.level}`}>{prediction.reliability.level === "high" ? "More reliable" : prediction.reliability.level === "medium" ? "Use with care" : "Check with an expert"}</span><span>Consider this an initial clue, not a diagnosis.</span></div>}
    {prediction.crop?.toLowerCase() === "onion" && <div className="reliability-warning"><AlertTriangle size={17} /><p>Onion results can be less dependable. Treat this as a first clue and confirm it with an agricultural expert.</p></div>}
    {prediction.crop?.toLowerCase() !== "onion" && prediction.reliability?.level === "low" && <div className="reliability-warning"><AlertTriangle size={17} /><p>This result may be less dependable. Please confirm it with an agricultural expert.</p></div>}
    {prediction.is_healthy ? <div className="healthy-note"><span><Check size={17} /></span><div><b>Leaf looks healthy</b><p>Use the prevention notes below to keep monitoring new growth.</p></div></div> : null}
    <div className="top-three"><div className="subheading-row"><h4>Other possible matches</h4><span>TOP {prediction.top3_diseases?.length ?? 0}</span></div>{prediction.top3_diseases?.map((item, index) => <div className="top-row" key={item.disease}><span className="top-rank">0{index + 1}</span><span className="top-name">{formatDisease(item.disease)}</span><div className="bar-track"><i style={{ width: `${item.probability * 100}%` }} /></div><b>{Math.round(item.probability * 100)}%</b></div>)}</div>
    <div className="result-footnote"><ShieldCheck size={15} /> Use this result as an initial clue and confirm it with a local expert.</div>
  </motion.div>;
}

function ScoreBar({ label, value }: { label: string; value: number }) { return <div className="score-bar"><span>{label}</span><div className="bar-track"><i style={{ width: `${value * 100}%` }} /></div><b>{Math.round(value * 100)}%</b></div>; }
function ConfidencePill({ value }: { value: number }) { const level = value >= 0.8 ? "high" : value >= 0.5 ? "medium" : "low"; const label = level === "high" ? "Strong match" : level === "medium" ? "Possible match" : "Uncertain match"; return <span className={`confidence-pill ${level}`}>{label} · {Math.round(value * 100)}%</span>; }
function formatDisease(value: string) { return value.replaceAll("_", " ").replace("collectrichum", "Colletotrichum"); }
function AdviceList({ items, onSource, empty }: { items: string[]; onSource: (id: number) => void; empty: string }) { return items.length ? <ul className="advice-list">{items.map((item, index) => <li key={`${item}-${index}`}><span>{String(index + 1).padStart(2, "0")}</span><CitedText value={item} onSource={onSource} /></li>)}</ul> : <p className="empty-advice">{empty}</p>; }
function CitedText({ value, onSource }: { value: string; onSource: (id: number) => void }) { return <p className="cited-text">{value.split(/(\[\d+\])/g).map((part, index) => { const match = part.match(/^\[(\d+)\]$/); return match ? <button className="citation-chip" key={index} onClick={() => onSource(Number(match[1]))}>[{match[1]}]</button> : part; })}</p>; }

function FollowUp({ crop, disease, chat, question, setQuestion, busy, error, onSubmit, onSource }: {
  crop: string; disease: string; chat: Array<{ role: "user" | "assistant"; content: string; sources?: Source[] }>;
  question: string; setQuestion: (value: string) => void; busy: boolean; error: string; onSubmit: (event: FormEvent) => void; onSource: (id: number) => void;
}) {
  return <section className="followup-section"><div className="followup-title"><span><MessageCircle size={18} /></span><div><h3>Ask a follow-up</h3><p>Questions are answered from retrieved references.</p></div></div>
    {chat.length > 0 && <div className="chat-log" aria-live="polite">{chat.map((item, index) => <div className={`chat-message ${item.role}`} key={index}><b>{item.role === "user" ? "You" : "LeafCare"}</b><CitedText value={item.content} onSource={onSource} />{item.sources?.map((source) => <button className="citation-chip" key={source.id} onClick={() => onSource(source.id)}>Source [{source.id}]</button>)}</div>)}</div>}
    <form className="followup-form" onSubmit={onSubmit}><label className="visually-hidden" htmlFor="follow-up">Your question</label><input id="follow-up" value={question} onChange={(event) => setQuestion(event.target.value.slice(0, 400))} maxLength={400} placeholder="Ask about symptoms, prevention, or the sources…" /><span className="char-count">{question.length}/400</span><button className="button button-primary" disabled={busy || !question.trim()}>{busy ? <LoaderCircle className="spin" size={16} /> : <ChevronRight size={17} />}<span className="visually-hidden">Send question about {formatDisease(disease)} on {crop}</span></button></form>
    {error && <p className="form-error" role="alert">{error}</p>}
  </section>;
}