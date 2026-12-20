(() => {
  const root = getComputedStyle(document.documentElement);
  const palette = {
    accent: root.getPropertyValue("--link").trim(),
    background: root.getPropertyValue("--bg-primary").trim(),
    surface: root.getPropertyValue("--bg-secondary").trim(),
    ink: root.getPropertyValue("--text-primary").trim(),
  };
  if (!Object.values(palette).every((color) => /^#[\da-f]{6}$/i.test(color))) return;

  const hex = "#[\\da-f]{6}";
  const selectedThemeIds = new Set();

  // ChatGPT stores the active code theme ID alongside its theme records.
  // Read that ID so palette sync follows the selected theme instead of the
  // previous hard-coded Everforest theme.
  const collectSelectedThemeIds = (value) => {
    if (Array.isArray(value)) {
      value.forEach(collectSelectedThemeIds);
      return;
    }
    if (!value || typeof value !== "object") return;
    for (const [key, child] of Object.entries(value)) {
      if (
        /^appearance(Dark|Light)CodeThemeId$/i.test(key) &&
        typeof child === "string" && child.trim()
      ) {
        selectedThemeIds.add(child.toLowerCase().trim());
      }
      collectSelectedThemeIds(child);
    }
  };

  for (const key of Object.keys(localStorage)) {
    if (!key.includes("codex.browser.appThemes")) continue;
    try {
      collectSelectedThemeIds(JSON.parse(localStorage.getItem(key)));
    } catch (_) {}
  }
  const updateCss = (css) =>
    css
      .replace(new RegExp(`(--dex-base-accent\\s*:\\s*)${hex}`, "gi"), `$1${palette.accent}`)
      .replace(new RegExp(`(--dex-base-surface\\s*:\\s*)${hex}`, "gi"), `$1${palette.surface}`)
      .replace(new RegExp(`(--dex-base-ink\\s*:\\s*)${hex}`, "gi"), `$1${palette.ink}`);

  const updateTree = (value, selected = false) => {
    if (typeof value === "string") {
      const css = updateCss(value);
      if (css !== value) return css;
      if (!/^[\[{]/.test(value.trim())) return value;
      try {
        const parsed = JSON.parse(value);
        const updated = updateTree(parsed, selected);
        return updated === parsed ? value : JSON.stringify(updated);
      } catch (_) {
        return value;
      }
    }
    if (Array.isArray(value)) return value.map((item) => updateTree(item, selected));
    if (!value || typeof value !== "object") return value;

    const identifiesSelectedTheme = Object.entries(value).some(([key, child]) =>
      /^(id|themeid|codeThemeId|name)$/i.test(key) &&
      typeof child === "string" && selectedThemeIds.has(child.toLowerCase().trim())
    );
    // Theme records may be indexed by their ID instead of carrying it in an
    // `id` field, so also match object keys during recursion.
    const active = selected || identifiesSelectedTheme;
    let changed = false;
    const result = {};
    for (const [key, child] of Object.entries(value)) {
      let next = child;
      const normalized = key.toLowerCase();
      if (active && normalized === "accent") next = palette.accent;
      else if (active && normalized === "surface") next = palette.surface;
      else if (active && ["background", "backgroundcolor"].includes(normalized)) next = palette.background;
      else if (active && ["ink", "foreground", "foregroundcolor"].includes(normalized)) next = palette.ink;
      else if (typeof child === "string") next = updateCss(child);
      else next = updateTree(child, active || selectedThemeIds.has(key.toLowerCase()));
      if (next !== child) changed = true;
      result[key] = next;
    }
    return changed ? result : value;
  };

  for (const key of Object.keys(localStorage)) {
    if (!key.includes("codex.browser.appThemes")) continue;
    try {
      const raw = localStorage.getItem(key);
      const parsed = JSON.parse(raw);
      const updated = updateTree(parsed);
      if (updated !== parsed) localStorage.setItem(key, JSON.stringify(updated));
    } catch (_) {}
  }

  if (!indexedDB.databases) return;
  indexedDB.databases().then((databases) => {
    for (const info of databases) {
      if (!info.name) continue;
      const request = indexedDB.open(info.name);
      request.onsuccess = () => {
        const db = request.result;
        let remaining = db.objectStoreNames.length;
        if (!remaining) {
          db.close();
          return;
        }
        for (const storeName of db.objectStoreNames) {
          let transaction;
          let settled = false;
          const finish = () => {
            if (settled) return;
            settled = true;
            if (--remaining === 0) db.close();
          };
          try {
            transaction = db.transaction(storeName, "readwrite");
            transaction.oncomplete = finish;
            transaction.onerror = transaction.onabort = finish;
            const cursorRequest = transaction.objectStore(storeName).openCursor();
            cursorRequest.onsuccess = () => {
              const cursor = cursorRequest.result;
              if (!cursor) return;
              try {
                const updated = updateTree(cursor.value);
                if (updated !== cursor.value) cursor.update(updated);
              } catch (_) {}
              cursor.continue();
            };
          } catch (_) {
            finish();
          }
        }
      };
      request.onerror = () => {};
    }
  }).catch(() => {});
})();
