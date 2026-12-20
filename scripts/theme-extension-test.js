import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { homedir } from "node:os";
import { join } from "node:path";
import vm from "node:vm";

const root = new URL("../dot_config/workstation/chatgpt-theme/", import.meta.url);
const worker = await readFile(new URL("theme-worker.js", root), "utf8");
const generatedDir = join(process.env.XDG_CONFIG_HOME || join(homedir(), ".config"), "workstation/chatgpt-theme");
const cssFiles = new Map(
  await Promise.all(
    ["browser.css", "webapps.css"].map(async (name) => [
      name,
      await readFile(join(generatedDir, name), "utf8"),
    ]),
  ),
);
const calls = { insert: [], remove: [], execute: [] };
let generation = "initial";
let onMessage;
const port = {
  onMessage: { addListener: (listener) => (onMessage = listener) },
  onDisconnect: { addListener() {} },
};
const tabs = [
  { id: 1, url: "https://example.test/" },
  { id: 2, url: "http://internal.test/app" },
  { id: 3, url: "https://mail.google.com/mail/u/0/#inbox" },
  { id: 4, url: "chrome://settings/" },
];
const context = {
  setTimeout,
  clearTimeout,
  fetch: async (url) => ({
    ok: true,
    text: async () => `${cssFiles.get(String(url).split("/").at(-1)) ?? ""}\n/* ${generation} */`,
  }),
  chrome: {
    runtime: {
      getURL: (name) => `chrome-extension://test/${name}`,
      connectNative: () => port,
      onInstalled: { addListener() {} },
      onStartup: { addListener() {} },
    },
    storage: {
      local: {
        get: async () => ({ lastWorkstationThemeCss: "old-css", lastWorkstationThemeInjectionMode: "old" }),
        set: async () => {},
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
await new Promise((resolve) => setTimeout(resolve, 30));
calls.insert.length = 0;
calls.remove.length = 0;
calls.execute.length = 0;
generation = "first-update";
onMessage({ type: "theme-changed" });
generation = "latest-update";
onMessage({ type: "theme-changed" });
await new Promise((resolve) => setTimeout(resolve, 30));

assert.equal(calls.insert.length, 6, "serialized updates must refresh every HTTP(S) tab per pass");
assert.ok(calls.insert.every((call) => call.css.includes("--workstation-background:")));
assert.ok(calls.insert.slice(-3).every((call) => call.css.includes("latest-update")), "the last pass must use the newest generated CSS");
assert.equal(calls.insert.some((call) => call.tabId === 4), false, "browser-internal pages must be skipped");
assert.ok(calls.insert.some((call) => call.target?.tabId === 3 && call.target.allFrames));
assert.ok(calls.execute.some((call) => call.target?.tabId === 1 && call.files?.includes("site-marker.js")));
assert.ok(calls.execute.some((call) => call.target?.tabId === 3 && call.target.allFrames));
console.log("Theme extension refresh updates arbitrary HTTP/HTTPS tabs and all Gmail frames");
