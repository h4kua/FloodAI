const LEVELS = {
  id: {
    aman:    { label: "Rendah",  color: "var(--safe)", desc: "Peluang banjir rendah." },
    waspada: { label: "Sedang",  color: "var(--wsp)",  desc: "Peluang banjir sedang. Cukup dipantau." },
    siaga:   { label: "Tinggi",  color: "var(--s2)",   desc: "Peluang banjir tinggi. Mulai bersiap." },
    bahaya:  { label: "Sangat tinggi", color: "var(--s1)", desc: "Peluang banjir sangat tinggi. Ikuti arahan BPBD." },
    unknown: { label: "Belum diketahui", color: "var(--muted)", desc: "Data belum cukup untuk menilai risiko. Ikuti informasi resmi BPBD DKI Jakarta dan BMKG." },
  },
  en: {
    aman:    { label: "Safe",    color: "var(--safe)", desc: "No flood risk detected at this time." },
    waspada: { label: "Medium", color: "var(--wsp)",  desc: "Medium chance of flooding. Just keep watch." },
    siaga:   { label: "High",    color: "var(--s2)",   desc: "High chance of flooding. Start getting ready." },
    bahaya:  { label: "Very high", color: "var(--s1)", desc: "Very high chance of flooding. Follow BPBD." },
    unknown: { label: "Unknown", color: "var(--muted)", desc: "Not enough data to judge the risk. Follow official updates from BPBD DKI Jakarta and BMKG." },
  },
};

export function humanizeRiskLevel(level, lang = "id") {
  const map = LEVELS[lang] ?? LEVELS.id;
  return map[level] ?? map.waspada;
}

export function humanizeRainfall(mmPerHour, lang = "id") {
  if (!mmPerHour || mmPerHour === 0) return lang === "en" ? "No rain"          : "Tidak ada hujan";
  if (mmPerHour < 5)                 return lang === "en" ? "Drizzle"          : "Gerimis";
  if (mmPerHour < 20)                return lang === "en" ? "Moderate rain"    : "Hujan sedang";
  if (mmPerHour < 50)                return lang === "en" ? "Heavy rain"       : "Hujan lebat";
  if (mmPerHour < 100)               return lang === "en" ? "Very heavy rain"  : "Hujan sangat lebat";
  return lang === "en" ? "Extreme rain" : "Hujan ekstrem";
}
