import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowUpRight, CalendarDays, CircleAlert, Leaf, LoaderCircle, Trash2 } from "lucide-react";
import { clearHistory, deleteHistoryItem, getHistory } from "../api/client";
import type { Prediction, User } from "../api/types";
import { clearLocalHistory, deleteLocalPrediction, readLocalHistory } from "../lib/historyStorage";

export default function History({ user, ready }: { user: User | null; ready: boolean }) {
  const [items, setItems] = useState<Prediction[]>(() => readLocalHistory());
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const navigate = useNavigate();
  useEffect(() => {
    if (!ready) return;
    const localItems = readLocalHistory();
    setItems(localItems);
    if (!user) { setLoading(false); return; }
    getHistory().then((result) => {
      const merged = new Map<string, Prediction>();
      [...localItems, ...result.items].forEach((item) => {
        if (item.id) merged.set(item.id, { ...merged.get(item.id), ...item });
      });
      const values = [...merged.values()].sort((a, b) => Date.parse(b.created_at ?? "") - Date.parse(a.created_at ?? ""));
      setItems(values);
      localStorage.setItem("leafcare_analysis_history", JSON.stringify(values.slice(0, 50)));
    }).catch((reason) => setError(reason instanceof Error ? reason.message : "Could not load history.")).finally(() => setLoading(false));
  }, [user, ready]);
  async function remove(id: string) { try { if (user && !id.startsWith("local-")) await deleteHistoryItem(id); deleteLocalPrediction(id); setItems((current) => current.filter((item) => item.id !== id)); } catch (reason) { setError(reason instanceof Error ? reason.message : "Could not delete this analysis."); } }
  async function clear() { if (!window.confirm("Clear all saved analyses? This cannot be undone.")) return; try { if (user) await clearHistory(); clearLocalHistory(); setItems([]); } catch (reason) { setError(reason instanceof Error ? reason.message : "Could not clear history."); } }
  return <div className="page-wrap history-page"><header className="page-heading history-heading"><div><p className="eyebrow">FIELD NOTES / 02</p><h1>Your analysis history.</h1><p>Saved results from your signed-in sessions.</p></div>{user && items.length > 0 && <button className="button button-outline danger-outline" onClick={clear}><Trash2 size={15} /> Clear all</button>}</header>
    {!user && ready ? <div className="history-auth"><span className="history-icon"><Leaf size={21} /></span><div><h2>Sign in to keep your notes.</h2><p>Your analyses are saved to your account, with a small image preview for reference.</p><Link className="button button-primary" to="/signin">Sign in <ArrowUpRight size={16} /></Link></div></div> : loading ? <div className="history-loading"><LoaderCircle className="spin" /> Loading your history</div> : error ? <div className="error-panel"><CircleAlert /><p>{error}</p></div> : items.length === 0 ? <div className="history-empty"><span><Leaf size={27} /></span><h2>No saved analyses yet.</h2><p>Once signed in, your next leaf check will appear here.</p><Link className="button button-primary" to="/analyze">Analyze a leaf <ArrowUpRight size={16} /></Link></div> : <div className="history-list">{items.map((item) => <article className="history-item" key={item.id}><button className="history-thumb" onClick={() => navigate("/analyze", { state: { prediction: item } })} aria-label={`Reopen ${item.disease_display ?? "leaf analysis"}`}>{item.image_data_url ? <img src={item.image_data_url} alt="Saved leaf thumbnail" /> : <Leaf />}</button><div className="history-details"><div className="history-date"><CalendarDays size={14} /> {item.created_at ? new Date(item.created_at).toLocaleString() : "Saved analysis"}</div><h3>{item.disease_display ?? (item.status === "uncertain_crop" ? "Crop uncertain" : "Analysis")}</h3><p>{item.crop ?? item.crop_prediction} · {item.disease_confidence != null ? `${Math.round(item.disease_confidence * 100)}% model score` : `${Math.round(item.crop_confidence * 100)}% crop score`}</p></div><div className="history-actions"><button className="icon-button" title="Reopen analysis" onClick={() => navigate("/analyze", { state: { prediction: item } })}><ArrowUpRight size={17} /></button><button className="icon-button delete-icon" title="Delete analysis" onClick={() => item.id && remove(item.id)}><Trash2 size={16} /></button></div></article>)}</div>}
  </div>;
}