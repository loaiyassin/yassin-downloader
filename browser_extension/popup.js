const BRIDGE_PING = "http://127.0.0.1:47891/ping";

const I18N = {
  ar: {
    dir: "rtl",
    langBtn: "🌐 EN",
    checking: "جارٍ الفحص...",
    connected: "متصل ✓",
    offline: "البرنامج مغلق ✕",
    autoIntercept: "إجبار التحميل تلقائياً عبر البرنامج",
    minSize: "الحد الأدنى لحجم الالتقاط (KB):",
    minSizeHint: "اتركه 0 لالتقاط جميع الملفات مهما كان حجمها.",
    devPrefix: "تطوير:",
    license: "مفتوح المصدر ومجاني تماماً (MIT License)"
  },
  en: {
    dir: "ltr",
    langBtn: "🌐 العربية",
    checking: "Checking...",
    connected: "Online ✓",
    offline: "App Closed ✕",
    autoIntercept: "Auto-intercept browser downloads",
    minSize: "Minimum file size to intercept (KB):",
    minSizeHint: "Leave at 0 to intercept all files regardless of size.",
    devPrefix: "Developed by:",
    license: "100% Free & Open Source (MIT License)"
  }
};

let currentLang = "ar";
let lastConnState = "checking"; // "checking" | "ok" | "err"

function renderStatusBadge() {
  const badge = document.getElementById("statusBadge");
  const t = I18N[currentLang] || I18N.ar;
  if (lastConnState === "ok") {
    badge.textContent = t.connected;
    badge.className = "badge badge-ok";
  } else if (lastConnState === "err") {
    badge.textContent = t.offline;
    badge.className = "badge badge-err";
  } else {
    badge.textContent = t.checking;
    badge.className = "badge badge-err";
  }
}

function applyLanguage(lang) {
  currentLang = lang === "en" ? "en" : "ar";
  const t = I18N[currentLang];
  document.documentElement.lang = currentLang;
  document.documentElement.dir = t.dir;
  document.getElementById("btnLang").textContent = t.langBtn;
  document.getElementById("lblAutoIntercept").textContent = t.autoIntercept;
  document.getElementById("lblMinSize").textContent = t.minSize;
  document.getElementById("lblMinSizeHint").textContent = t.minSizeHint;
  document.getElementById("lblDevPrefix").textContent = t.devPrefix;
  document.getElementById("lblLicense").textContent = t.license;
  renderStatusBadge();
}

async function checkConnection() {
  lastConnState = "checking";
  renderStatusBadge();
  try {
    const controller = new AbortController();
    setTimeout(() => controller.abort(), 800);
    const res = await fetch(BRIDGE_PING, { signal: controller.signal });
    const data = await res.json();
    if (res.ok && data.ok) {
      lastConnState = "ok";
      renderStatusBadge();
      return;
    }
  } catch (_err) {}
  lastConnState = "err";
  renderStatusBadge();
}

document.addEventListener("DOMContentLoaded", async () => {
  const chkEnabled = document.getElementById("chkEnabled");
  const numMinSize = document.getElementById("numMinSize");
  const btnLang = document.getElementById("btnLang");

  const stored = await chrome.storage.local.get(["enabled", "minSizeKB", "lang"]);
  chkEnabled.checked = stored.enabled !== undefined ? stored.enabled : true;
  numMinSize.value = stored.minSizeKB !== undefined ? stored.minSizeKB : 0;
  applyLanguage(stored.lang || "ar");

  btnLang.addEventListener("click", () => {
    const nextLang = currentLang === "ar" ? "en" : "ar";
    applyLanguage(nextLang);
    chrome.storage.local.set({ lang: nextLang });
  });

  chkEnabled.addEventListener("change", () => {
    chrome.storage.local.set({ enabled: chkEnabled.checked });
  });

  numMinSize.addEventListener("change", () => {
    const val = Math.max(0, parseInt(numMinSize.value || "0", 10) || 0);
    numMinSize.value = val;
    chrome.storage.local.set({ minSizeKB: val });
  });

  checkConnection();
});
