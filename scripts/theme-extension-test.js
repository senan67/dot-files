import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { homedir } from "node:os";
import { join } from "node:path";
import vm from "node:vm";

const root = new URL("../dot_config/workstation/chatgpt-theme/", import.meta.url);
const worker = await readFile(new URL("theme-worker.js", root), "utf8");
const generatedDir = join(process.env.XDG_CONFIG_HOME || join(homedir(), ".config"), "workstation/chatgpt-theme");
const marker = await readFile(join(generatedDir, "site-marker.js"), "utf8");
const cssFiles = new Map(
  await Promise.all(
    ["browser.css", "webapps.css", "theme.css", "youtube.css"].map(async (name) => [
      name,
      await readFile(join(generatedDir, name), "utf8"),
    ]),
  ),
);
for (const [host, expected] of [["google.com", "www.google.com"], ["www.google.com", "www.google.com"]]) {
  const attrs = new Map();
  vm.runInNewContext(marker, {
    location: { hostname: host },
    document: { documentElement: { setAttribute: (name, value) => attrs.set(name, value) } },
  });
  assert.equal(attrs.get("data-workstation-webapp"), expected, `${host} must resolve to the Google theme marker`);
}
{
  const attrs = new Map();
  vm.runInNewContext(marker, {
    location: { hostname: "unregistered.example" },
    document: { documentElement: { setAttribute: (name, value) => attrs.set(name, value) } },
  });
  assert.equal(attrs.has("data-workstation-webapp"), false, "unregistered sites must remain unmarked");
}
const calls = { insert: [], remove: [], execute: [] };
const stored = { lastWorkstationThemeCss: "old-css", lastWorkstationThemeInjectionMode: "old" };
let storageWrites = 0;
let generation = "initial";
let onMessage;
let holdFirstUpdate = false;
let heldFirstResponses = [];
const port = {
  onMessage: { addListener: (listener) => (onMessage = listener) },
  onDisconnect: { addListener() {} },
};
const tabs = [
  { id: 1, url: "https://example.test/" },
  { id: 2, url: "http://internal.test/app" },
  { id: 3, url: "https://mail.google.com/mail/u/0/#inbox" },
  { id: 4, url: "chrome://settings/" },
  { id: 5, url: "https://www.youtube.com/watch?v=test" },
  { id: 6, url: "https://chatgpt.com/" },
];
const context = {
  setTimeout,
  clearTimeout,
  URL,
  fetch: async (url) => {
    const requestedGeneration = generation;
    const response = () => ({
      ok: true,
      text: async () => `${cssFiles.get(String(url).split("/").at(-1)) ?? ""}\n/* ${requestedGeneration} */`,
    });
    if (holdFirstUpdate && requestedGeneration === "first-update") {
      return new Promise((resolve) => heldFirstResponses.push(() => resolve(response())));
    }
    return response();
  },
  chrome: {
    runtime: {
      getURL: (name) => `chrome-extension://test/${name}`,
      connectNative: () => port,
      onInstalled: { addListener() {} },
      onStartup: { addListener() {} },
    },
    storage: {
      local: {
        get: async (keys) => Object.fromEntries(keys.filter((key) => key in stored).map((key) => [key, stored[key]])),
        set: async (updates) => { Object.assign(stored, updates); storageWrites += 1; },
      },
    },
    tabs: { query: async () => tabs },
    scripting: {
      removeCSS: async (call) => calls.remove.push(call),
      insertCSS: async (call) => calls.insert.push(call),
      executeScript: async (call) => calls.execute.push(call),
    },
    alarms: {
      create() {},
      onAlarm: { addListener() {} },
    },
  },
};

vm.runInNewContext(worker, context, { filename: "theme-worker.js" });
assert.equal(typeof onMessage, "function", "native theme listener was not registered");
for (let attempt = 0; storageWrites < 1 && attempt < 100; attempt += 1) {
  await new Promise((resolve) => setTimeout(resolve, 0));
}
assert.equal(storageWrites, 1, "startup refresh must finish before update ordering is tested");
assert.ok(stored.lastWorkstationThemeCssByTarget?.chatgpt?.includes("--main-surface-primary:"), "startup must persist the ChatGPT stylesheet bundle");
assert.ok(stored.lastWorkstationThemeCssByTarget?.youtube?.includes("--yt-spec-base-background:"), "startup must persist the YouTube stylesheet bundle");
calls.insert.length = 0;
calls.remove.length = 0;
calls.execute.length = 0;
holdFirstUpdate = true;
generation = "first-update";
onMessage({ type: "theme-changed" });
for (let attempt = 0; heldFirstResponses.length < 4 && attempt < 30; attempt += 1) {
  await new Promise((resolve) => setTimeout(resolve, 0));
}
assert.equal(heldFirstResponses.length, 4, "the first update must start all stylesheet reads");
generation = "latest-update";
onMessage({ type: "theme-changed" });
for (const release of heldFirstResponses) release();
holdFirstUpdate = false;
await new Promise((resolve) => setTimeout(resolve, 30));

assert.equal(calls.insert.length, 10, "serialized updates must refresh every HTTP(S) tab per pass");
assert.ok(calls.insert.every((call) => call.css.includes("--workstation-background:")));
assert.ok(calls.insert.slice(0, 5).every((call) => call.css.includes("first-update")), "the delayed first pass must use its captured stylesheet generation");
assert.ok(calls.insert.slice(-5).every((call) => call.css.includes("latest-update")), "the last pass must use the newest generated CSS");
assert.equal(calls.insert.some((call) => call.tabId === 4), false, "browser-internal pages must be skipped");
assert.ok(calls.insert.some((call) => call.target?.tabId === 3 && call.target.allFrames));
assert.ok(calls.insert.filter((call) => call.tabId === 5).every((call) => call.css.includes("--yt-spec-base-background:")), "open YouTube tabs must receive YouTube's palette stylesheet");
assert.ok(calls.insert.filter((call) => call.tabId === 6).every((call) => call.css.includes("--main-surface-primary:")), "open ChatGPT tabs must receive ChatGPT's palette stylesheet");
assert.ok(calls.remove.some((call) => call.target?.tabId === 5 && call.css.includes("--yt-spec-base-background:")), "previous YouTube palette CSS must be removed before replacement");
assert.ok(calls.remove.some((call) => call.target?.tabId === 6 && call.css.includes("--main-surface-primary:")), "previous ChatGPT palette CSS must be removed before replacement");
assert.ok(calls.execute.some((call) => call.target?.tabId === 1 && call.files?.includes("site-marker.js")));
assert.ok(calls.execute.some((call) => call.target?.tabId === 3 && call.target.allFrames));
console.log("Theme extension refresh updates arbitrary HTTP/HTTPS tabs and all Gmail frames");
