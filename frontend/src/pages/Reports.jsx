import { useState, useEffect, useCallback } from "react";
import { useApp } from "../lib/appContext";
import ChatBot from "../components/ChatBot";
import ReportCard from "../components/ReportCard";
import { getDeviceId } from "../lib/device";

import { API_BASE } from "../lib/api";
const MAX_LEN = 500;

// Shrink a photo in the browser (max 1280 px, JPEG) before upload: quicker on
// mobile data; the server re-encodes it again and drops all metadata.
async function shrinkPhoto(file, maxSide = 1280) {
  const bmp = await createImageBitmap(file);
  const scale = Math.min(1, maxSide / Math.max(bmp.width, bmp.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(bmp.width * scale);
  canvas.height = Math.round(bmp.height * scale);
  canvas.getContext("2d").drawImage(bmp, 0, 0, canvas.width, canvas.height);
  bmp.close?.();
  return new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.8));
}

// Reports this device flagged stay hidden for it, even before others agree.
const HIDDEN_KEY = "deflood_hidden_reports";
function loadHidden() {
  try { return new Set(JSON.parse(localStorage.getItem(HIDDEN_KEY) || "[]")); } catch { return new Set(); }
}

/* ── Laporan warga ───────────────────────────────────────────────────────────
   First-hand observations from residents. Shown as unverified, only from the
   last 6 hours, and never used for the official status. Each card carries
   likes, comments and a share/report menu (components/ReportCard.jsx);
   ``focusReportId`` comes from a shared link (?report=<id>).
*/
export default function Reports({ riskLevel = "waspada", rainfall = 0, focusReportId = null }) {
  const { lang } = useApp();
  const isId = lang !== "en";

  const [onlyFlood, setOnlyFlood]   = useState(false);
  const [reports, setReports]       = useState([]);
  const [maxAge, setMaxAge]         = useState(6);
  const [loading, setLoading]       = useState(true);
  const [error, setError]           = useState("");

  const [showForm, setShowForm]     = useState(false);
  const [severity, setSeverity]     = useState("alert");
  const [message, setMessage]       = useState("");
  const [name, setName]             = useState("");
  const [coords, setCoords]         = useState(null);
  const [locating, setLocating]     = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError]   = useState("");
  const [sent, setSent]             = useState(false);
  const [photo, setPhoto]           = useState(null);   // { file, preview }
  const [deviceId]                  = useState(getDeviceId);
  const [hidden, setHidden]         = useState(loadHidden);

  const fetchReports = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams();
      if (onlyFlood) params.set("severity", "alert");
      if (deviceId) params.set("device_id", deviceId);
      if (coords) {
        params.set("near_lat", coords.lat);
        params.set("near_lon", coords.lon);
      }
      const res = await fetch(`${API_BASE}/reports?${params.toString()}`);
      if (!res.ok) throw new Error(String(res.status));
      const data = await res.json();
      setReports(data.reports || []);
      setMaxAge(data.max_age_hours || 6);
    } catch {
      setError(isId ? "Laporan belum bisa dimuat. Coba lagi sebentar." : "Reports could not be loaded. Try again shortly.");
    } finally {
      setLoading(false);
    }
  }, [onlyFlood, coords, isId, deviceId]);

  const updateReport = useCallback((next) => {
    setReports((list) => list.map((r) => (r.id === next.id ? next : r)));
  }, []);

  const hideReport = useCallback((id) => {
    setHidden((prev) => {
      const next = new Set(prev).add(id);
      try { localStorage.setItem(HIDDEN_KEY, JSON.stringify([...next].slice(-200))); } catch { /* storage blocked */ }
      return next;
    });
  }, []);

  const visible = reports.filter((r) => !hidden.has(r.id));
  const focusMissing = Boolean(focusReportId) && !loading && !error && !visible.some((r) => r.id === focusReportId);

  useEffect(() => { fetchReports(); }, [fetchReports]);

  const handleLocate = () => {
    if (!navigator.geolocation) {
      setFormError(isId ? "Browser tidak mendukung lokasi." : "Your browser does not support location.");
      return;
    }
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setCoords({ lat: pos.coords.latitude, lon: pos.coords.longitude });
        setLocating(false);
        setFormError("");
      },
      () => {
        setLocating(false);
        setFormError(isId ? "Lokasi tidak bisa diambil. Izinkan akses lokasi di browser." : "Could not get your location. Allow location access in the browser.");
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 }
    );
  };

  const choosePhoto = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (photo?.preview) URL.revokeObjectURL(photo.preview);
    setPhoto({ file, preview: URL.createObjectURL(file) });
  };

  const removePhoto = () => {
    if (photo?.preview) URL.revokeObjectURL(photo.preview);
    setPhoto(null);
  };

  // fetch that throws Error("network") when the server cannot be reached, so a
  // bug elsewhere (a TypeError) is not shown as a connection problem.
  const send = (url, options) => fetch(url, options).catch(() => { throw new Error("network"); });

  // Uploads the chosen photo; returns its URL, or throws an Error whose message
  // is the text to show.
  const uploadPhoto = async () => {
    const blob = await shrinkPhoto(photo.file).catch(() => null);
    if (!blob) throw new Error(isId ? "Foto tidak bisa dibaca. Pilih foto lain." : "The photo could not be read. Choose another one.");
    const form = new FormData();
    form.append("photo", blob, "laporan.jpg");
    const res = await send(`${API_BASE}/reports/photo`, { method: "POST", body: form });
    if (res.status === 429) throw new Error("rate");
    if (!res.ok) throw new Error(isId ? "Foto gagal diunggah. Hapus fotonya untuk mengirim tanpa foto." : "The photo could not be uploaded. Remove it to send without a photo.");
    return (await res.json()).photo_url;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!message.trim() || !coords) {
      setFormError(isId ? "Tulis apa yang Anda lihat dan bagikan lokasi Anda." : "Describe what you see and share your location.");
      return;
    }
    setSubmitting(true);
    setFormError("");
    try {
      const photoUrl = photo ? await uploadPhoto() : null;
      const res = await send(`${API_BASE}/reports`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          severity,
          message: message.trim(),
          lat: coords.lat,
          lon: coords.lon,
          reporter_name: name.trim() || null,
          device_id: deviceId,
          photo_url: photoUrl,
        }),
      });
      if (res.status === 429) throw new Error("rate");
      if (!res.ok) throw new Error(String(res.status));
      setMessage("");
      removePhoto();
      setShowForm(false);
      setSent(true);
      // The report is stored; a failed list reload must not say it was not sent.
      fetchReports().catch(() => {});
    } catch (err) {
      setFormError(err.message === "rate"
        ? (isId ? "Terlalu banyak laporan dari jaringan ini. Coba lagi beberapa menit lagi." : "Too many reports from this network. Try again in a few minutes.")
        : /^\d+$/.test(err.message)
        // The status code tells a 422 (rejected data) from a 503 (store down) in a screenshot.
        ? (isId ? `Laporan gagal dikirim (kode ${err.message}). Coba lagi.` : `The report could not be sent (code ${err.message}). Try again.`)
        : !err.message || err.message === "network"
        ? (isId ? "Laporan gagal dikirim: server tidak terjangkau. Periksa internet lalu coba lagi." : "The report could not be sent: the server could not be reached. Check your connection and try again.")
        : err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const sevLabel = (s) => (s === "alert"
    ? (isId ? "Air naik / banjir" : "Water rising / flooding")
    : (isId ? "Aman / surut" : "Clear / receding"));

  return (
    <>
      <div className="page-header fade-in">
        <div>
          <h1 className="page-title">{isId ? "Laporan warga" : "Community reports"}</h1>
        </div>
      </div>

      <p className="reports-note fade-in">
        {isId
          ? `Kabar langsung dari warga, belum diverifikasi, hanya ${maxAge} jam terakhir. Laporan tidak mengubah status banjir resmi.`
          : `First-hand news from residents, unverified, last ${maxAge} hours only. Reports do not change the official flood status.`}
      </p>

      <button className="evac-primary-cta fade-in" onClick={() => { setShowForm((v) => !v); setSent(false); }}>
        <span className="evac-primary-cta-icon" aria-hidden="true">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round"><path d="M12 20h9" /><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z" /></svg>
        </span>
        <span className="evac-primary-cta-text">
          <strong>{showForm ? (isId ? "Tutup formulir" : "Close the form") : (isId ? "Kirim laporan" : "Send a report")}</strong>
          {!showForm && <small>{isId ? "Ceritakan kondisi air di sekitar Anda" : "Tell others about the water around you"}</small>}
        </span>
      </button>

      {sent && <p className="reports-sent fade-in">{isId ? "Terima kasih, laporan Anda sudah tampil di bawah." : "Thank you, your report is now listed below."}</p>}

      {showForm && (
        <form className="panel panel-body reports-form fade-in" onSubmit={handleSubmit}>
          <div className="reports-severity" role="group" aria-label={isId ? "Kondisi" : "Condition"}>
            {["alert", "safe"].map((s) => (
              <button type="button" key={s} aria-pressed={severity === s}
                className={`risk-badge badge-${s === "alert" ? "s1" : "ok"}${severity === s ? " active" : ""}`}
                onClick={() => setSeverity(s)}>
                {sevLabel(s)}
              </button>
            ))}
          </div>
          <textarea
            className="route-input"
            rows={3}
            maxLength={MAX_LEN}
            placeholder={isId ? "Contoh: Air setinggi lutut di Jl. Kapuk Raya, mobil kecil tidak bisa lewat." : "e.g. Knee-deep water on Jl. Kapuk Raya, small cars cannot pass."}
            value={message}
            onChange={(e) => setMessage(e.target.value)}
          />
          <span className="reports-count">{message.length}/{MAX_LEN}</span>
          <input
            className="route-input"
            type="text"
            maxLength={80}
            placeholder={isId ? "Nama (opsional)" : "Name (optional)"}
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
          {photo ? (
            <div className="reports-photo-preview">
              <img src={photo.preview} alt={isId ? "Foto yang akan dikirim" : "Photo to send"} />
              <button type="button" className="route-link" onClick={removePhoto}>
                {isId ? "Hapus foto" : "Remove photo"}
              </button>
            </div>
          ) : (
            <label className="btn btn-ghost reports-photo-pick">
              {isId ? "Tambah foto (opsional)" : "Add a photo (optional)"}
              <input type="file" accept="image/*" capture="environment" onChange={choosePhoto} hidden />
            </label>
          )}
          <p className="reports-photo-hint">
            {isId
              ? "Foto tampil untuk semua orang. Jangan memotret wajah orang atau pelat nomor dari dekat."
              : "Photos are public. Avoid close-ups of faces or number plates."}
          </p>
          <div className="reports-actions">
            <button type="button" className="btn btn-ghost" onClick={handleLocate} disabled={locating}>
              {locating ? (isId ? "Mencari lokasi…" : "Locating…")
                : coords ? (isId ? "✓ Lokasi dibagikan" : "✓ Location shared")
                : (isId ? "Bagikan lokasi saya" : "Share my location")}
            </button>
            <button type="submit" className="btn" disabled={submitting}>
              {submitting ? (isId ? "Mengirim…" : "Sending…") : (isId ? "Kirim" : "Send")}
            </button>
          </div>
          {formError && <p className="reports-error">{formError}</p>}
        </form>
      )}

      <div className="reports-filter-row" role="group" aria-label={isId ? "Saring laporan" : "Filter reports"}>
        <button className={`btn${onlyFlood ? " btn-ghost" : ""}`} aria-pressed={!onlyFlood} onClick={() => setOnlyFlood(false)}>
          {isId ? "Semua" : "All"}
        </button>
        <button className={`btn${onlyFlood ? "" : " btn-ghost"}`} aria-pressed={onlyFlood} onClick={() => setOnlyFlood(true)}>
          {isId ? "Hanya banjir" : "Flooding only"}
        </button>
      </div>

      <div className="panel panel-body fade-in">
        {loading && <p className="report-meta">{isId ? "Memuat laporan…" : "Loading reports…"}</p>}
        {error && <p className="reports-error">{error}</p>}
        {focusMissing && (
          <p className="report-meta">
            {isId
              ? `Laporan yang dibagikan sudah lebih dari ${maxAge} jam atau sudah disembunyikan.`
              : `The shared report is older than ${maxAge} hours or has been hidden.`}
          </p>
        )}
        {!loading && !error && visible.length === 0 && (
          <div className="report-empty">
            <p className="report-empty-title">
              {isId ? `Belum ada laporan dalam ${maxAge} jam terakhir.` : `No reports in the last ${maxAge} hours.`}
            </p>
            <p>
              {isId
                ? "Biasanya ini berarti tidak ada genangan yang dilaporkan. Kalau air mulai naik di sekitar Anda, kabari warga lain di sini."
                : "Usually this means no waterlogging has been reported. If water starts rising near you, tell others here."}
            </p>
            <ul>
              {(isId
                ? ["Lokasi (ketuk peta atau pakai GPS)", "Perkiraan tinggi air: semata kaki, selutut, sepinggang", "Foto bila aman mengambilnya"]
                : ["Where (tap the map or use GPS)", "Rough water depth: ankle, knee, waist", "A photo if it is safe to take one"]
              ).map((x) => <li key={x}>{x}</li>)}
            </ul>
            {!showForm && (
              <button type="button" className="btn btn-ghost" onClick={() => { setShowForm(true); setSent(false); window.scrollTo({ top: 0, behavior: "smooth" }); }}>
                {isId ? "Kirim laporan" : "Send a report"}
              </button>
            )}
          </div>
        )}
        <ul className="report-list">
          {visible.map((r) => (
            <ReportCard key={r.id} report={r} isId={isId} deviceId={deviceId} sevLabel={sevLabel}
              focused={r.id === focusReportId} onChange={updateReport} onHide={hideReport} />
          ))}
        </ul>
      </div>

      <ChatBot riskContext={{ level: riskLevel, rainfall }} />
    </>
  );
}
