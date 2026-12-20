const alarmName = "refresh-workstation-webapp-theme";
const injectionMode = "supported-host-markers-gmail-frames-v2";
const nativeHostName = "org.workstation.theme";
const isWebPage = (url) => /^https?:\/\//i.test(url);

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
    ["browser.css", "webapps.css"].map(async (file) => {
      const response = await fetch(chrome.runtime.getURL(file), { cache: "no-store" });
      return response.ok ? response.text() : "";
    }),
  );
  const css = stylesheets.filter(Boolean).join("\n");
  if (!css) return;
  const {
    lastWorkstationThemeCss: previous,
    lastWorkstationThemeInjectionMode: previousMode,
  } = await chrome.storage.local.get([
    "lastWorkstationThemeCss",
    "lastWorkstationThemeInjectionMode",
  ]);
  if (!force && css === previous && previousMode === injectionMode) return;

  const tabs = await chrome.tabs.query({});
  await Promise.all(
    tabs
      .filter((tab) => tab.id && tab.url && isWebPage(tab.url))
      .map(async (tab) => {
        const isGmail = /^https:\/\/mail\.google\.com\//.test(tab.url);
        const target = { tabId: tab.id, ...(isGmail ? { allFrames: true } : {}) };
        try {
          await chrome.scripting.executeScript({
            target: { tabId: tab.id },
            files: ["site-marker.js"],
          });
        } catch {
          // Restricted pages, or a tab that navigated during the refresh.
        }
        if (previous) {
          try {
            await chrome.scripting.removeCSS({ target, css: previous, origin: "USER" });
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
    lastWorkstationThemeCss: css,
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
