import { useEffect, useState } from "react";
import { Shield, Image as ImageIcon, AudioLines, LockKeyhole, UnlockKeyhole, Activity, FileSearch, Github } from "lucide-react";
import { api, uploadFile } from "./api";

type Stats = {
  total_operations: number;
  images_processed: number;
  audio_processed: number;
  successful_extractions: number;
  failed_extractions: number;
};

type Mode = "image" | "audio";
type Action = "hide" | "extract";

const emptyStats: Stats = {
  total_operations: 0, images_processed: 0, audio_processed: 0,
  successful_extractions: 0, failed_extractions: 0
};

export default function App() {
  const [stats, setStats] = useState<Stats>(emptyStats);
  const [mode, setMode] = useState<Mode>("image");
  const [action, setAction] = useState<Action>("hide");
  const [file, setFile] = useState<File | null>(null);
  const [message, setMessage] = useState("");
  const [password, setPassword] = useState("");
  const [algorithm, setAlgorithm] = useState("AES-256-GCM");
  const [result, setResult] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [apiOnline, setApiOnline] = useState(false);

  async function refreshStats() {
    try {
      const health = await api.get("/api/health");
      setApiOnline(health.data?.status === "online");
      const response = await api.get<Stats>("/api/dashboard");
      setStats(response.data);
    } catch {
      setApiOnline(false);
      setStats(emptyStats);
    }
  }

    useEffect(() => { void refreshStats(); }, []);

  async function submit() {
    setError("");
    setResult("");
    if (!file) { setError("Select a cover or stego file first."); return; }
    if (password.length < 12) { setError("Use a password of at least 12 characters."); return; }
    if (action === "hide" && !message.trim()) { setError("Enter a message to hide."); return; }

    const form = new FormData();
    form.append("file", file);
    form.append("password", password);

    setBusy(true);
    try {
      if (action === "hide") {
        form.append("message", message);
        form.append("algorithm", algorithm);
        const response = await api.post(`/api/hide/${mode}`, form, { responseType: "blob" });
        const blob = new Blob([response.data], { type: mode === "image" ? "image/png" : "audio/wav" });
        const url = URL.createObjectURL(blob);
        const anchor = document.createElement("a");
        anchor.href = url;
        anchor.download = mode === "image" ? "ghostmessage.png" : "ghostmessage.wav";
        anchor.click();
        window.setTimeout(() => URL.revokeObjectURL(url), 1500);
        setResult("Encrypted payload embedded. Your stego file download has started.");
      } else {
        const data = await uploadFile<{success: boolean; message: string; verified: boolean}>(`/api/extract/${mode}`, form);
        setResult(data.message);
      }
      await refreshStats();
    } catch (err: unknown) {
      if (typeof err === "object" && err !== null && "response" in err) {
        const response = (err as {response?: {data?: {detail?: string}}}).response;
        setError(response?.data?.detail || "The operation failed.");
      } else {
        setError("Cannot connect to the API. Start the backend on port 8000.");
      }
    } finally {
      setBusy(false);
    }
  }

  const cards = [
    ["Total operations", stats.total_operations, Activity],
    ["Images processed", stats.images_processed, ImageIcon],
    ["Audio processed", stats.audio_processed, AudioLines],
    ["Successful extractions", stats.successful_extractions, UnlockKeyhole],
    ["Failed extractions", stats.failed_extractions, FileSearch]
  ] as const;

  return (
    <main className="shell">
      <aside className="sidebar">
        <div className="brand"><span className="brand-icon"><Shield size={22}/></span><div><b>GHOSTMESSAGE</b><small>SECURE COMMUNICATION</small></div></div>
        <div className="nav-label">WORKSPACE</div>
        <button className="nav active"><Activity size={17}/> Dashboard</button>
        <button className="nav" onClick={() => {setAction("hide"); setMode("image");}}><ImageIcon size={17}/> Image Steganography</button>
        <button className="nav" onClick={() => {setAction("hide"); setMode("audio");}}><AudioLines size={17}/> Audio Steganography</button>
        <button className="nav" onClick={() => setAction("extract")}><UnlockKeyhole size={17}/> Extract Message</button>
        <div className="sidebar-bottom"><Shield size={16}/> Local development mode</div>
      </aside>

      <section className="content">
        <header className="topbar"><div><span className="eyebrow">SECURE WORKSPACE / OVERVIEW</span><h1>Security Dashboard</h1></div><span className={`status ${apiOnline ? "online" : "offline"}`}><i/> {apiOnline ? "API connected" : "Backend offline"}</span></header>

        <section className="hero">
          <div><span className="eyebrow">PRIVATE. ENCRYPTED. HIDDEN.</span><h2>Communication beyond<br/>the visible layer.</h2><p>Encrypt a message, embed it in a media file, and retrieve it with the correct password.</p></div>
          <div className="hero-mark"><Shield size={78} strokeWidth={1}/><span>END-TO-END<br/>AUTHENTICATED</span></div>
        </section>

        <section className="stats">
          {cards.map(([label, value, Icon]) => <article className="stat" key={label}><div className="stat-icon"><Icon size={18}/></div><strong>{value}</strong><span>{label}</span></article>)}
        </section>

        <section className="workspace">
          <div className="section-heading"><div><span className="eyebrow">OPERATIONS</span><h2>{action === "hide" ? "Hide a secure message" : "Extract a hidden message"}</h2></div><span className="tag">REAL CRYPTOGRAPHY</span></div>
          <div className="tabs">
            <button className={action === "hide" ? "selected" : ""} onClick={() => setAction("hide")}><LockKeyhole size={16}/> Hide message</button>
            <button className={action === "extract" ? "selected" : ""} onClick={() => setAction("extract")}><UnlockKeyhole size={16}/> Extract message</button>
          </div>
          <div className="field">
            <label>MEDIA TYPE</label>
            <div className="choice"><button className={mode === "image" ? "chosen" : ""} onClick={() => setMode("image")}><ImageIcon size={17}/> Image (PNG/BMP)</button><button className={mode === "audio" ? "chosen" : ""} onClick={() => setMode("audio")}><AudioLines size={17}/> Audio (PCM WAV)</button></div>
          </div>
          <div className="field"><label>{action === "hide" ? "COVER FILE" : "STEGO FILE"}</label><input type="file" accept={mode === "image" ? ".png,.bmp" : ".wav"} onChange={e => setFile(e.target.files?.[0] || null)}/></div>
          {action === "hide" && <div className="field"><label>SECRET MESSAGE</label><textarea value={message} onChange={e => setMessage(e.target.value)} placeholder="Write the message you want to encrypt and hide..."/></div>}
          <div className="field"><label>DECRYPTION PASSWORD</label><input type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="Minimum 12 characters"/></div>
          {action === "hide" && <div className="field"><label>ENCRYPTION ALGORITHM</label><select value={algorithm} onChange={e => setAlgorithm(e.target.value)}><option>AES-256-GCM</option><option>CHACHA20-POLY1305</option></select></div>}
          <button className="primary" disabled={busy} onClick={() => void submit()}>{busy ? "Processing..." : action === "hide" ? "Encrypt & hide message" : "Extract & decrypt message"}</button>
          {error && <div className="notice error">{error}</div>}
          {result && <div className="notice success"><b>{action === "hide" ? "Operation complete" : "Authenticated extraction"}</b><p>{result}</p></div>}
          <p className="disclaimer">Files are processed by your local backend. LSB data can be destroyed by resizing, recompression, or lossy conversion. Keep your password secure.</p>
        </section>
        <footer><span>GHOSTMESSAGE · VERSION 1.0.0</span><span><Github size={14}/> CYBERSECURITY PROJECT</span></footer>
      </section>
    </main>
  );
}