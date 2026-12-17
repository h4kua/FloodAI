import { useState, useEffect, lazy, Suspense } from "react";
import Home from "./pages/Home";
import LoadingSpinner from "./components/LoadingSpinner";
import TopBar from "./components/shell/TopBar";
import BottomNav from "./components/shell/BottomNav";
import OnboardingTour from "./components/OnboardingTour";
import { AppContext, useApp, useT } from "./lib/appContext";
import ErrorBoundary from "./components/ErrorBoundary";
import { startZhOverlay } from "./lib/zhOverlay";

// Beranda is the landing page and ships in the main bundle; the other pages
// load on first visit.
const Alert = lazy(() => import("./pages/Alert"));
const History = lazy(() => import("./pages/History"));
const Reports = lazy(() => import("./pages/Reports"));
const About = lazy(() => import("./pages/About"));

function AppShell() {
  const t = useT();
  const { lang } = useApp();
  // A shared report link (?report=<id>) opens the Laporan page on that report.
  const [focusReportId] = useState(() => new URLSearchParams(window.location.search).get("report"));
  const [page, setPage] = useState(() => (focusReportId ? "reports" : "home"));
  const [riskContext, setRiskContext] = useState({ level: "waspada", rainfall: 0 });

  return (
    <div className="shell">
      <TopBar page={page} onNavigate={setPage} />

      <main className="main">
        <ErrorBoundary key={page} lang={lang}>
          {page === "home"  && <Home setRiskContext={setRiskContext} riskLevel={riskContext.level} />}
          <Suspense fallback={<LoadingSpinner />}>
            {page === "alert" && <Alert riskLevel={riskContext.level} rainfall={riskContext.rainfall} />}
            {page === "history" && <History />}
            {page === "reports" && <Reports riskLevel={riskContext.level} rainfall={riskContext.rainfall} focusReportId={focusReportId} />}
            {page === "about" && <About riskContext={riskContext} onNavigate={setPage} />}
          </Suspense>
        </ErrorBoundary>
      </main>

      <footer className="footer">
        <span>deFlood.ai</span>
        <span>{t("footer.disclaimer")}</span>
      </footer>

      <BottomNav page={page} onNavigate={setPage} />
      <OnboardingTour />
    </div>
  );
}

export default function App() {
  const [lang,  setLang]  = useState(() => localStorage.getItem("deflood_lang")  || "id");
  const [theme, setTheme] = useState(() => localStorage.getItem("deflood_theme") || "light");

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("deflood_theme", theme);
  }, [theme]);

  useEffect(() => {
    localStorage.setItem("deflood_lang", lang);
    document.documentElement.lang = lang;  // screen readers and translation tools
  }, [lang]);

  // 中文 mode: the app runs in English and the overlay adds the Chinese.
  const zh = lang === "zh";
  useEffect(() => {
    if (!zh) return undefined;
    return startZhOverlay();
  }, [zh]);

  return (
    <AppContext.Provider value={{ lang: zh ? "en" : lang, uiLang: lang, setLang, theme, setTheme }}>
      <AppShell />
    </AppContext.Provider>
  );
}
