const alarmName = "refresh-workstation-webapp-theme";
const injectionMode = "supported-host-markers-gmail-frames-app-css-v3";
const nativeHostName = "org.workstation.theme";
const isWebPage = (url) => /^https?:\/\//i.test(url);
const appStyleFor = (url) => {
  try {
    const host = new URL(url).hostname.toLowerCase();
    if (host === "chatgpt.com" || host === "chat.openai.com") return "chatgpt";
    if (host === "youtube.com" || host === "www.youtube.com") return "youtube";
  } catch {
    // Ignore tabs with malformed or non-web URLs.
  }
  return "default";
};

let refreshQueue = Promise.resolve();
function refreshOpenTabs(force = false) {
  // Serialize refreshes. If multiple palette/font updates arrive while tabs
  // are being styled, each pass reads the latest generated files after the
  // previous pass finishes, so an older injection cannot be the final state.
  refreshQueue = refreshQueue.catch(() => {}).then(() => refreshOpenTabsNow(force));
  return refreshQueue;
}

async function refreshOpenTabsNow(force = false) {
  const stylesheets = await Promise.all(
    ["browser.css", "webapps.css", "theme.css", "youtube.css"].map(async (file) => {
      const response = await fetch(chrome.runtime.getURL(file), { cache: "no-store" });
      return [file, response.ok ? await response.text() : ""];
    }),
  );
  const files = Object.fromEntries(stylesheets);
  const baseCss = [files["browser.css"], files["webapps.css"]].filter(Boolean).join("\n");
  if (!baseCss) return;
  const cssByTarget = {
    default: baseCss,
    chatgpt: [baseCss, files["theme.css"]].filter(Boolean).join("\n"),
    youtube: [baseCss, files["youtube.css"]].filter(Boolean).join("\n"),
  };
  const {
    lastWorkstationThemeCss: previous,
    lastWorkstationThemeCssByTarget: previousByTarget,
    lastWorkstationThemeInjectionMode: previousMode,
  } = await chrome.storage.local.get([
    "lastWorkstationThemeCss",
    "lastWorkstationThemeCssByTarget",
    "lastWorkstationThemeInjectionMode",
  ]);
  if (
    !force &&
    previousMode === injectionMode &&
    previousByTarget &&
    Object.entries(cssByTarget).every(([target, css]) => css === previousByTarget[target])
  ) return;

  const tabs = await chrome.tabs.query({});
  await Promise.all(
    tabs
      .filter((tab) => tab.id && tab.url && isWebPage(tab.url))
      .map(async (tab) => {
        const isGmail = /^https:\/\/mail\.google\.com\//.test(tab.url);
        const styleTarget = appStyleFor(tab.url);
        const css = cssByTarget[styleTarget];
        const oldCss = previousByTarget?.[styleTarget] ?? previous;
        const target = { tabId: tab.id, ...(isGmail ? { allFrames: true } : {}) };
        try {
          await chrome.scripting.executeScript({
            target: { tabId: tab.id },
            files: ["site-marker.js"],
          });
        } catch {
          // Restricted pages, or a tab that navigated during the refresh.
        }
        if (oldCss) {
          try {
            await chrome.scripting.removeCSS({ target, css: oldCss, origin: "USER" });
          } catch {
            // First install or a tab that has not received a dynamic stylesheet.
          }
        }
        try {
          await chrome.scripting.insertCSS({ target, css, origin: "USER" });
        } catch {
          // Restricted child frames can reject an all-frames request.
          if (isGmail) {
            try {
              await chrome.scripting.insertCSS({
                target: { tabId: tab.id },
                css,
                origin: "USER",
              });
            } catch {
              // The tab may have navigated or lost host permission.
            }
          }
        }
        if (isGmail) {
          try {
            await chrome.scripting.executeScript({
              target: { tabId: tab.id, allFrames: true },
              files: ["gmail-theme.js"],
            });
          } catch {
            // Gmail may have navigated or a frame may have no matching permission.
          }
        }
      }),
  );
  await chrome.storage.local.set({
    lastWorkstationThemeCss: baseCss,
    lastWorkstationThemeCssByTarget: cssByTarget,
    lastWorkstationThemeInjectionMode: injectionMode,
  });
}

let nativePort;
function connectNativeThemeBridge() {
  if (nativePort) return;
  try {
    nativePort = chrome.runtime.connectNative(nativeHostName);
    nativePort.onMessage.addListener((message) => {
      if (message?.type === "theme-changed") refreshOpenTabs(true);
    });
    nativePort.onDisconnect.addListener(() => {
      nativePort = undefined;
      setTimeout(connectNativeThemeBridge, 1500);
    });
  } catch {
    nativePort = undefined;
    // Startup can race browser profile initialization. Retry quickly, while
    // the alarm below remains a durable fallback if the worker is suspended.
    setTimeout(connectNativeThemeBridge, 1500);
  }
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.alarms.create(alarmName, { periodInMinutes: 0.5 });
  connectNativeThemeBridge();
  refreshOpenTabs();
});
chrome.runtime.onStartup.addListener(() => {
  chrome.alarms.create(alarmName, { periodInMinutes: 0.5 });
  connectNativeThemeBridge();
  refreshOpenTabs();
});
chrome.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name === alarmName) {
    connectNativeThemeBridge();
    refreshOpenTabs();
  }
});
chrome.alarms.create(alarmName, { periodInMinutes: 0.5 });
connectNativeThemeBridge();
refreshOpenTabs();
