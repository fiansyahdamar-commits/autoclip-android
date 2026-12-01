import { useEffect, useState } from "react";
import { Scissors, Youtube, Sparkles, Download, LoaderCircle, Play, Link2, AlertCircle, Captions, Crop, Volume2, WandSparkles } from "lucide-react";

const API = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
const defaultEdit = { subtitles: true, smart_crop: true, remove_silence: true, transitions: true, background_music: false, smart_zoom: true, audio_normalize: true };

export default function App() {
  const [url, setUrl] = useState("");
  const [count, setCount] = useState("5");
  const [format, setFormat] = useState("9:16");
  const [preset, setPreset] = useState("viral");
  const [edit, setEdit] = useState(defaultEdit);
  const [busy, setBusy] = useState(false);
  const [job, setJob] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    if (!job?.id || !API) return;
    if (["completed", "failed", "error"].includes(String(job.status).toLowerCase())) return;
    const timer = setInterval(async () => {
      try {
        const response = await fetch(`${API}/api/jobs/${encodeURIComponent(job.id)}`);
        if (!response.ok) throw new Error("Gagal memeriksa status proses.");
        setJob(await response.json());
      } catch (e) { setError(e.message || "Koneksi ke server terputus."); }
    }, 4000);
    return () => clearInterval(timer);
  }, [job, job?.id, job?.status]);

  function toggleEdit(key) { setEdit(current => ({ ...current, [key]: !current[key] })); }

  async function start() {
    setError(""); setNotice(""); setJob(null);
    if (!/^https?:\/\/(www\.)?(youtube\.com|youtu\.be)\//i.test(url.trim())) {
      setError("Masukkan link video YouTube yang valid."); return;
    }
    if (!API) {
      setNotice("Tampilan AutoClip dan pengaturan editor sudah tersedia. Server pemrosesan belum dipasang, jadi pembuatan klip dan rendering belum aktif."); return;
    }
    setBusy(true);
    try {
      const response = await fetch(`${API}/api/jobs`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: url.trim(), clip_count: Number(count), aspect_ratio: format, language: "id", editor: { preset, ...edit } })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || data.message || "Server gagal menerima video.");
      setJob(data);
    } catch (e) { setError(e.message || "Tidak bisa menghubungi server."); }
    finally { setBusy(false); }
  }

  const status = String(job?.status || "").toLowerCase();
  const done = ["completed", "done", "success"].includes(status);
  const clips = job?.clips || job?.results || [];
  const editOptions = [
    ["subtitles", "Subtitle otomatis", "Teks ucapan tersinkron", Captions],
    ["smart_crop", "Smart crop", "Fokus ke wajah / objek utama", Crop],
    ["remove_silence", "Hapus jeda kosong", "Potong bagian hening", Scissors],
    ["transitions", "Transisi halus", "Perpindahan klip lebih rapi", WandSparkles],
    ["background_music", "Musik latar", "Tambahkan musik pendukung", Volume2],
    ["smart_zoom", "Smart zoom", "Zoom pada momen penting", Sparkles],
    ["audio_normalize", "Ratakan volume audio", "Suara lebih konsisten", Volume2]
  ];

  return <main className="shell">
    <header className="topbar"><div className="brand"><div className="brand-icon"><Scissors size={21}/></div><span>AUTO<span className="accent">CLIP</span></span></div><span className="version">ANDROID BETA</span></header>
    <section className="hero"><div className="eyebrow"><Sparkles size={14}/> AI VIDEO HIGHLIGHTS + PRO EDITOR</div><h1>Video panjang.<br/><span className="gradient">Klip terbaik otomatis.</span></h1><p>Tempel link YouTube. AI mencari momen menarik lalu menyiapkan edit video pendek sesuai gaya pilihan lu.</p></section>
    <section className="panel">
      <label className="field-label"><Youtube size={16}/> LINK VIDEO YOUTUBE</label>
      <div className="urlbox"><Link2 size={18}/><input value={url} onChange={e=>setUrl(e.target.value)} placeholder="https://youtube.com/watch?v=..." autoCapitalize="none" autoCorrect="off"/></div>
      <div className="options">
        <div><label className="field-label">JUMLAH KLIP</label><select value={count} onChange={e=>setCount(e.target.value)}><option value="3">3 klip</option><option value="5">5 klip</option><option value="10">10 klip</option></select></div>
        <div><label className="field-label">FORMAT VIDEO</label><select value={format} onChange={e=>setFormat(e.target.value)}><option value="9:16">Vertikal 9:16</option><option value="1:1">Kotak 1:1</option><option value="16:9">Landscape 16:9</option></select></div>
      </div>
      <div className="editor-head"><div><div className="field-label"><WandSparkles size={15}/> AUTO EDITOR PROFESIONAL</div><p>Pilih sentuhan edit otomatis untuk setiap klip.</p></div><span className="pro-tag">PRO</span></div>
      <label className="field-label">GAYA EDIT</label>
      <select className="preset-select" value={preset} onChange={e=>setPreset(e.target.value)}><option value="viral">Viral Shorts</option><option value="podcast">Podcast Clean</option><option value="gaming">Gaming Highlights</option><option value="cinematic">Cinematic</option></select>
      <div className="edit-grid">{editOptions.map(([key,title,desc,Icon])=><button type="button" className={`edit-option ${edit[key] ? "selected" : ""}`} key={key} onClick={()=>toggleEdit(key)}><span className="edit-icon"><Icon size={17}/></span><span className="edit-copy"><b>{title}</b><small>{desc}</small></span><span className="toggle-dot">{edit[key] ? "✓" : ""}</span></button>)}</div>
      <button className="primary" onClick={start} disabled={busy}>{busy ? <LoaderCircle className="spin" size={19}/> : <Sparkles size={18}/>} {busy ? "Mengirim..." : "Mulai Auto Clip + Edit"}</button>
      {error && <div className="message error"><AlertCircle size={17}/>{error}</div>}
      {notice && <div className="message info">{notice}</div>}
    </section>
    {job && <section className="result"><div className="result-head"><div><div className="field-label">STATUS PROSES</div><h2>{done ? "Klip selesai dibuat" : status === "failed" ? "Proses gagal" : "Sedang memproses video..."}</h2></div><span className={done ? "status done" : "status"}>{job.status || "queued"}</span></div>
      {!done && <div className="progress"><div style={{width:`${Math.max(4,Math.min(100,Number(job.progress||0)))}%`}}/></div>}{job.message && <p className="subtext">{job.message}</p>}{job.editor_message && <p className="subtext">{job.editor_message}</p>}
      {clips.map((clip,i)=><article className="clip" key={clip.id||i}><div className="clip-icon"><Play size={18}/></div><div className="clip-info"><strong>{clip.title||`Klip ${i+1}`}</strong><span>{clip.start_time||clip.start||""} – {clip.end_time||clip.end||""}</span></div>{(clip.download_url||clip.url)&&<a className="download" href={clip.download_url||clip.url} target="_blank" rel="noreferrer"><Download size={17}/> Unduh</a>}</article>)}
    </section>}
    <section className="steps"><div className="step"><span>01</span><div><b>Tempel link</b><small>Masukkan URL video yang boleh lu gunakan</small></div></div><div className="step"><span>02</span><div><b>AI pilih momen</b><small>Temukan bagian paling menarik</small></div></div><div className="step"><span>03</span><div><b>Auto editor merapikan</b><small>Subtitle, crop, audio, dan efek edit</small></div></div><div className="step"><span>04</span><div><b>Unduh klip</b><small>Simpan hasil ke HP</small></div></div></section>
    <footer>AutoClip Mobile <span>•</span> Gunakan video milik lu atau yang punya izin penggunaan.</footer>
  </main>;
}
