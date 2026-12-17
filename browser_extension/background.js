/**
 * Yassin Downloader — Browser Integration Service Worker (Manifest V3)
 * Author  : LOAI MOHAMED ALAMIN YASSIN
 * License : MIT License (Open Source & 100% Free)
 */

const BRIDGE_BASE = "http://127.0.0.1:47891";
const DEFAULT_SETTINGS = {
  enabled: true,
  minSizeKB: 0,
  lang: "ar"
};

const BG_I18N = {
  ar: {
    contextTitle: "⚡ تحميل بواسطة Yassin Downloader",
    offlineTitle: "Yassin Downloader غير مفتوح",
    offlineMessage: "يرجى تشغيل برنامج Yassin Downloader.exe أولاً لاستقبال التحميل."
  },
  en: {
    contextTitle: "⚡ Download with Yassin Downloader",
    offlineTitle: "Yassin Downloader is not running",
    offlineMessage: "Please launch Yassin Downloader.exe first to receive downloads."
  }
};

async function getSettings() {
  const stored = await chrome.storage.local.get(["enabled", "minSizeKB", "lang"]);
  return {
    enabled: stored.enabled !== undefined ? stored.enabled : DEFAULT_SETTINGS.enabled,
    minSizeKB: stored.minSizeKB !== undefined ? Number(stored.minSizeKB) : DEFAULT_SETTINGS.minSizeKB,
    lang: stored.lang === "en" ? "en" : "ar"
  };
}

async function pingDesktopApp(timeoutMs = 700) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(`${BRIDGE_BASE}/ping`, { signal: controller.signal });
    if (!res.ok) return false;
    const data = await res.json();
    return Boolean(data && data.ok);
  } catch (_err) {
    return false;
  } finally {
    clearTimeout(timer);
  }
}

async function getCookieHeader(url) {
  try {
    const cookies = await chrome.cookies.getAll({ url });
    if (!cookies || cookies.length === 0) return "";
    return cookies.map((c) => `${c.name}=${c.value}`).join("; ");
  } catch (_err) {
    return "";
  }
}

async function sendToYassinDownloader(payload) {
  const res = await fetch(`${BRIDGE_BASE}/add`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    throw new Error(`Bridge returned HTTP ${res.status}`);
  }
  return await res.json();
}

// 1. Auto-intercept browser downloads when Yassin Downloader is running
chrome.downloads.onCreated.addListener(async (item) => {
  try {
    const settings = await getSettings();
    if (!settings.enabled) return;

    // Prefer the permanent original URL (item.url) over short-lived redirected CDN URLs (item.finalUrl)
    // so Yassin Downloader can automatically refresh expiring AWS/HuggingFace signed links on HTTP 403.
    const rawOrig = item.url || "";
    const rawFinal = item.finalUrl || "";
    const targetUrl = (rawOrig.startsWith("http://") || rawOrig.startsWith("https://")) ? rawOrig : rawFinal;
    if (!targetUrl.startsWith("http://") && !targetUrl.startsWith("https://")) {
      return; // Ignore blob:, data:, file:, chrome-extension:
    }

    if (settings.minSizeKB > 0 && item.totalBytes > 0 && item.totalBytes < settings.minSizeKB * 1024) {
      return;
    }

    const alive = await pingDesktopApp(700);
    if (!alive) {
      return;
    }

    try {
      await chrome.downloads.cancel(item.id);
      await chrome.downloads.erase({ id: item.id });
    } catch (_e) {}

    const cookie = await getCookieHeader(targetUrl);
    await sendToYassinDownloader({
      url: targetUrl,
      filename: item.filename || "",
      referer: item.referrer || "",
      cookie: cookie,
      user_agent: navigator.userAgent || ""
    });
  } catch (err) {
    console.error("[Yassin Downloader] Intercept error:", err);
  }
});

// 2. Bilingual Right-Click Context Menu
async function createContextMenus() {
  const settings = await getSettings();
  const t = BG_I18N[settings.lang] || BG_I18N.ar;
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({
      id: "yassin-download-link",
      title: t.contextTitle,
      contexts: ["link", "video", "audio", "image"]
    });
  });
}

chrome.storage.onChanged.addListener((changes, area) => {
  if (area === "local" && changes.lang) {
    const nextLang = changes.lang.newValue === "en" ? "en" : "ar";
    const t = BG_I18N[nextLang];
    chrome.contextMenus.update("yassin-download-link", { title: t.contextTitle }, () => {
      if (chrome.runtime.lastError) {
        createContextMenus();
      }
    });
  }
});

chrome.runtime.onInstalled.addListener(() => {
  chrome.storage.local.get(["enabled", "minSizeKB", "lang"], (res) => {
    if (res.enabled === undefined) {
      chrome.storage.local.set(DEFAULT_SETTINGS);
    }
  });
  createContextMenus();
});

chrome.runtime.onStartup.addListener(createContextMenus);

chrome.contextMenus.onClicked.addListener(async (info, tab) => {
  if (info.menuItemId !== "yassin-download-link") return;
  const targetUrl = info.linkUrl || info.srcUrl || "";
  if (!targetUrl.startsWith("http://") && !targetUrl.startsWith("https://")) return;

  const settings = await getSettings();
  const t = BG_I18N[settings.lang] || BG_I18N.ar;

  const alive = await pingDesktopApp(700);
  if (!alive) {
    chrome.notifications.create({
      type: "basic",
      iconUrl: "icon128.png",
      title: t.offlineTitle,
      message: t.offlineMessage
    });
    return;
  }

  try {
    const cookie = await getCookieHeader(targetUrl);
    await sendToYassinDownloader({
      url: targetUrl,
      filename: "",
      referer: info.pageUrl || (tab ? tab.url : "") || "",
      cookie: cookie,
      user_agent: navigator.userAgent || ""
    });
  } catch (err) {
    console.error("[Yassin Downloader] Context menu send error:", err);
  }
});
