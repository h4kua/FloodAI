import { useMemo, useEffect, useRef, useState } from "react";
import { MapContainer, CircleMarker, Popup, useMap } from "react-leaflet";
import { useApp, useT } from "../lib/appContext";
import InvalidateMapSize from "./InvalidateMapSize";
import BaseTiles from "./BaseTiles";
import floodProneZones from "../data/floodProneZones.json";
import postRivers from "../data/postRivers.json";
import { ACTIVE_AREA_MIN_RANK, activeFloodPoints } from "../lib/floodRoads";
import { ActiveFloodAreas, AREA_COLOR, PopupKeeper, SET_ASIDE_COLOR, SetAsideMarkers, StationMarkers } from "./mapLayers";
import WeatherLayer, { WeatherPatterns, weatherKey } from "./WeatherLayer";
import { byWilayahKey } from "../lib/wilayahWeather";


// Single muted slate-blue for ALL historical BNPB flood-prone points so the
// overlay reads as a uniform "background context" layer rather than a second
// system of markers. River association is still surfaced in each point's
// popup — colour just isn't doing duplicate work anymore. This was the fix
// to the 10-hue overload that made the map feel cluttered.
const PRONE_COLOR = "#6b8aa3";

function proneAccentColor(rivers) {
  // Accent only used inside the popup (river name line) — not on the dot.
  return rivers?.length > 0 ? "#8aa8c4" : "#8f96a9";
}

function titleCase(s) {
  return (s || "").toLowerCase().split(" ").map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(" ");
}

const WEATHER_KEY = "deflood.homeMapWeather";

// Tight DKI Jakarta administrative boundary.
const JAKARTA_BOUNDS = [[-6.375, 106.695], [-6.095, 107.005]];
// Tall enough to show the whole city with its posts (was clamp(340px, 58vh, 600px), which cut off the coast).
const MAP_HEIGHT = "clamp(420px, min(74vh, 125vw), 860px)"; // phones: about 470 px, so the page still scrolls past it

// Geographic reference points for district labels — NOT data sources.
// Shown as faint background shapes only when real station data is unavailable.
const DISTRICT_REFS = [
  { id: "selatan", name: "Jakarta Selatan", lat: -6.261, lng: 106.810 },
  { id: "utara",   name: "Jakarta Utara",   lat: -6.121, lng: 106.900 },
  { id: "timur",   name: "Jakarta Timur",   lat: -6.217, lng: 106.952 },
  { id: "barat",   name: "Jakarta Barat",   lat: -6.182, lng: 106.751 },
  { id: "pusat",   name: "Jakarta Pusat",   lat: -6.186, lng: 106.834 },
];

// Posts further south than this (Pasir Jambu, Katulampa, Cibalok in Bogor) stay reachable by panning but
// do not shrink the first view: fitting them too would make Jakarta half the map. Depok and Pesanggrahan
// (about -6.40) are in.
const FIT_SOUTH_LIMIT = -6.45;

function boundsOf(points) {
  let [[s, w], [n, e]] = JAKARTA_BOUNDS;
  for (const [lat, lon] of points) {
    s = Math.min(s, lat); n = Math.max(n, lat); w = Math.min(w, lon); e = Math.max(e, lon);
  }
  return [[s, w], [n, e]];
}

// Fits all of Jakarta and the nearby river posts (Depok, Pesanggrahan, Pasir Jambu) once posts arrive,
// and lets the view pan as far as every post, upstream ones included.
function FitPosts({ stations }) {
  const map = useMap();
  const fitted = useRef(false);
  const userMoved = useRef(false);
  useEffect(() => {
    const pts = stations.map((s) => [s.lat, s.lon]);
    const all = boundsOf(pts);
    // Room around the posts (0.15 deg, ~16 km) so the legend padding below is not undone by the bounds.
    map.setMaxBounds([[all[0][0] - 0.15, all[0][1] - 0.15], [all[1][0] + 0.15, all[1][1] + 0.15]]);
    let ours = false;
    const fit = () => {
      // Where the legend floats over the map's left edge (not on phones, where it sits under the map),
      // keep the posts out from under it: measured, since its width follows the font and the weather key.
      const legend = map.getContainer().parentElement?.querySelector(".map-legend");
      const floating = legend && getComputedStyle(legend).position === "absolute";
      const left = floating ? legend.offsetLeft + legend.offsetWidth + 16 : 14;
      ours = true;
      map.fitBounds(boundsOf(pts.filter(([lat]) => lat >= FIT_SOUTH_LIMIT)), {
        paddingTopLeft: [left, 14], paddingBottomRight: [14, 14], animate: false,
      });
      ours = false;
    };
    const onMove = () => { if (!ours) userMoved.current = true; };
    // The map settles its size after mount (InvalidateMapSize): fit again until the user moves it.
    const onResize = () => { if (!userMoved.current) fit(); };
    map.on("zoomstart dragstart", onMove);
    map.on("resize", onResize);
    if (!fitted.current || !pts.length) {
      fit();
      if (pts.length) fitted.current = true;
    }
    return () => { map.off("zoomstart dragstart", onMove); map.off("resize", onResize); };
  }, [map, stations]);
  return null;
}

// stations: real DSDADKI readings from /predict/realtime-native response.
// riskScore: passed through only for the fallback district tint when no
// station coords are available — NOT used when real stations are shown.
// weatherWilayah: the backend's OpenWeather reading per kota (riskData.openweatherWilayah),
// the same data as the "Weather now by area" cards; onWeatherPick(kota) opens those cards.
export default function FloodMap({ riskScore = 45, stations = [], setAside = [], rainfall = 0, weatherWilayah = {}, onWeatherPick, pickedWilayah = null }) {
  const t = useT();
  const { theme, lang } = useApp();
  const isId = lang === "id";
  const [showProne, setShowProne] = useState(false); // off by default — it buries the post markers
  // Weather per wilayah: on by default, the choice is remembered.
  const [showWeather, setShowWeather] = useState(() => {
    try { return localStorage.getItem(WEATHER_KEY) !== "0"; } catch { return true; }
  });
  const toggleWeather = () => setShowWeather((on) => {
    try { localStorage.setItem(WEATHER_KEY, on ? "0" : "1"); } catch { /* private mode */ }
    return !on;
  });
  const weather = useMemo(() => byWilayahKey(weatherWilayah), [weatherWilayah]);
  // Desktop: the legend floats on the map and can be folded. Phones: CSS puts
  // it under the map, always open, so it neither covers the map nor hides.
  const [legendOpen, setLegendOpen] = useState(true);

  // Only plot stations that have validated Jakarta coordinates.
  const mappedStations = useMemo(
    () => stations.filter(s => s.lat != null && s.lon != null),
    [stations],
  );
  const hasRealStations = mappedStations.length > 0;
  const pronePoints = floodProneZones.points ?? [];
  // Red circles only where a flood is likely: points along the river stretch of a post at Siaga 2 or
  // Siaga 1 (about 1 in 4 such days had a recorded flood in 2016-2021, vs 1 in 8 at Siaga 3 and 1 in 60
  // on normal days; scripts/active_area_chance.py), or all points in heavy rain. The evacuation map
  // uses the same rule (ACTIVE_AREA_MIN_RANK).
  const floodPoints = useMemo(
    () => activeFloodPoints(pronePoints, stations, rainfall, postRivers, { minRank: ACTIVE_AREA_MIN_RANK }),
    [pronePoints, stations, rainfall],
  );

  return (
    <div className="flood-map-wrap" style={{ position: "relative", flex: 1, minHeight: MAP_HEIGHT }}>
      {showWeather && <WeatherPatterns weather={weather} />}
      <MapContainer
        center={[-6.23, 106.85]}
        zoom={11}
        minZoom={10}
        maxZoom={16}
        zoomSnap={0.25}
        maxBounds={JAKARTA_BOUNDS}
        maxBoundsViscosity={1.0}
        zoomControl={true}
        scrollWheelZoom={true}
        style={{ height: "100%", width: "100%", minHeight: MAP_HEIGHT }}
      >
        {/* Grey basemap only: the weather colours each kota, a street map underneath was too busy. */}
        <BaseTiles theme={theme} variant="canvas" />
        <FitPosts stations={mappedStations} />
        <InvalidateMapSize />

        {showWeather && <WeatherLayer weather={weather} lang={lang} theme={theme} onPick={onWeatherPick} picked={pickedWilayah} />}

        {/* District reference circles — shown faintly as geographic labels only.
            When real sensor stations are on the map these are barely visible.
            Popup tells the user this is NOT measured per-district data. */}
        {DISTRICT_REFS.map((d) => (
          <CircleMarker
            key={d.id}
            center={[d.lat, d.lng]}
            radius={hasRealStations ? 18 : 28}
            pathOptions={{
              fillColor: "#8f96a9",
              fillOpacity: hasRealStations ? 0.04 : 0.14,
              color: "var(--muted)",
              weight: 1,
              opacity: hasRealStations ? 0.15 : 0.40,
              dashArray: "4 4",
            }}
          >
            <Popup autoPan autoPanPaddingTopLeft={[8, 64]} autoPanPaddingBottomRight={[8, 8]}>
              <div style={{ minWidth: 180 }}>
                <p style={{ fontWeight: 700, marginBottom: 4, fontSize: 14 }}>{d.name}</p>
                <p style={{ fontSize: 11, color: "var(--muted)", margin: 0 }}>
                  {t("map.popupEstNote")}
                </p>
              </div>
            </Popup>
          </CircleMarker>
        ))}

        {/* BNPB historical flood-prone points — bundled reference data.
            154 points joined with river_flood_zones.json (130/154 carry a
            river association) so the layer doubles as a soft "river spine"
            overlay even though no polylines are drawn. Rendered BEFORE
            sensor markers so the live readings sit on top. */}
        {showProne && pronePoints.map((p, i) => (
          <CircleMarker
            key={`p-${i}`}
            center={[p.lat, p.lon]}
            radius={2}
            pathOptions={{
              fillColor: PRONE_COLOR,
              fillOpacity: 0.42,
              weight: 0,        // no border — sensor markers have a white stroke, BNPB dots don't
              opacity: 0,
            }}
          >
            <Popup autoPan autoPanPaddingTopLeft={[8, 64]} autoPanPaddingBottomRight={[8, 8]}>
              <div style={{ minWidth: 180 }}>
                <p style={{ fontWeight: 700, marginBottom: 4, fontSize: 13 }}>
                  {titleCase(p.kelurahan)}
                </p>
                <p style={{ fontSize: 11, color: "var(--muted)", marginBottom: 4 }}>
                  {titleCase(p.kecamatan)} · {titleCase((p.wilayah || "").replace("KOTA ADM. ", ""))}
                </p>
                {p.rivers?.length > 0 ? (
                  <p style={{ fontSize: 11, color: proneAccentColor(p.rivers), fontWeight: 600, marginBottom: 4 }}>
                    {isId ? "Sungai" : "River"}: {p.rivers.map(titleCase).join(", ")}
                  </p>
                ) : (
                  <p style={{ fontSize: 10, color: "var(--muted)", fontStyle: "italic", marginBottom: 4 }}>
                    {isId ? "Tidak terkait sungai utama" : "Not tied to a major river"}
                  </p>
                )}
                <p style={{ fontSize: 10, color: "var(--muted-2)", margin: 0, marginTop: 4 }}>
                  ● {isId ? "Titik rawan historis (BNPB)" : "Historical flood-prone point (BNPB)"}
                </p>
              </div>
            </Popup>
          </CircleMarker>
        ))}

        {/* Active flood-prone areas, then the posts on top (shared with the evacuation map) */}
        <ActiveFloodAreas points={floodPoints} />
        <SetAsideMarkers posts={setAside} />
        <StationMarkers stations={mappedStations} floodPoints={floodPoints} withTrend />
        <PopupKeeper />
      </MapContainer>

      <div className={`map-legend${legendOpen ? "" : " is-collapsed"}`}>
        <button
          type="button"
          className="map-legend-toggle"
          aria-expanded={legendOpen}
          onClick={() => setLegendOpen((open) => !open)}
        >
          <span>{t("legend.title")}</span>
          <span aria-hidden="true" className="map-legend-chevron">▾</span>
        </button>
        {legendOpen && <>
        {[
          ["legend.danger",  "#c8102e"],
          ["legend.alert",   "#c2410c"],
          ["legend.warning", "#e0a400"],
          ["legend.safe",    "#15803d"],
        ].map(([key, color]) => (
          <div className="legend-row" key={key}>
            <span className="legend-dot" style={{ background: color }} />
            {t(key)}
          </div>
        ))}
        {setAside.some((p) => p.lat != null && p.lon != null) && (
          <div className="legend-row">
            <span className="legend-dot" style={{ background: SET_ASIDE_COLOR, opacity: 0.7 }} />
            {isId ? "Pos tanpa data baru (tidak dipakai)" : "Post without new data (not used)"}
          </div>
        )}
        <div className="legend-row">
          <span className="legend-dot" style={{ background: "rgba(200, 16, 46, 0.12)", border: `1.5px solid ${AREA_COLOR}` }} />
          {floodPoints.length > 0
            ? (isId ? `Kemungkinan banjir: pos Siaga 2/1 (${floodPoints.length})` : `Flood likely: post at Siaga 2/1 (${floodPoints.length})`)
            : (isId ? "Tidak ada area kemungkinan banjir" : "No area where a flood is likely")}
        </div>
        {/* Flood-prone overlay toggle — single compact line, no second color key */}
        <div style={{ marginTop: 5, borderTop: "1px solid var(--line)", paddingTop: 5 }}>
          <button
            type="button"
            onClick={() => setShowProne(v => !v)}
            style={{
              display: "flex", alignItems: "center", gap: 6, width: "100%", minHeight: 44,
              background: "transparent", border: "none", padding: "4px 0", cursor: "pointer",
              color: "var(--muted)", fontSize: "0.78rem",
            }}
            title={isId
              ? "Tampilkan/sembunyikan daerah yang pernah banjir (data BNPB)"
              : "Show/hide areas that have flooded before (BNPB data)"}
          >
            <span style={{
              width: 9, height: 9, borderRadius: 2,
              border: `1.5px solid ${showProne ? PRONE_COLOR : "var(--line-2)"}`,
              background: showProne ? PRONE_COLOR : "transparent",
              flexShrink: 0,
            }} />
            <span style={{ flex: 1, textAlign: "left" }}>
              {isId ? "Daerah pernah banjir" : "Previously flooded areas"}
            </span>
          </button>
          <button
            type="button"
            onClick={toggleWeather}
            aria-pressed={showWeather}
            style={{
              display: "flex", alignItems: "center", gap: 6, width: "100%", minHeight: 44,
              background: "transparent", border: "none", padding: "4px 0", cursor: "pointer",
              color: "var(--muted)", fontSize: "0.78rem",
            }}
            title={isId
              ? "Awan dan hujan saat ini per wilayah (OpenWeather, satu titik per kota). Ketuk kartu wilayah untuk detail di bawah peta."
              : "Current cloud and rain per area (OpenWeather, one point per city). Tap an area's card for details under the map."}
          >
            <span style={{
              width: 9, height: 9, borderRadius: 2,
              border: `1.5px solid ${showWeather ? "#64748b" : "var(--line-2)"}`,
              background: showWeather ? "#64748b" : "transparent",
              flexShrink: 0,
            }} />
            <span style={{ flex: 1, textAlign: "left" }}>
              {isId ? "Cuaca per wilayah" : "Weather per area"}
            </span>
          </button>
          {showWeather && (
            <div className="wx-key">
              {/* Only the states on the map now; tap a kota's card for its details */}
              {weatherKey(weather, lang, theme === "dark").map(({ id, name, color }) => (
                <span key={id}><i style={{ background: color }} />{name}</span>
              ))}
            </div>
          )}
        </div>
        </>}
      </div>
    </div>
  );
}
