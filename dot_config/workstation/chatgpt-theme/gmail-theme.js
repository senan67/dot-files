(() => {
  if (!new Set(["mail.google.com", "mail.googleusercontent.com"]).has(location.hostname)) return;
  if (window.__workstationGmailThemeLoaded) return;
  window.__workstationGmailThemeLoaded = true;
  document.documentElement?.setAttribute("data-workstation-gmail", "");
  const isMessageFrame = window.top !== window;
  let timer = 0;

  function scan() {
    const roots = isMessageFrame
      ? (document.body ? [document.body] : [])
      : [...document.querySelectorAll(".a3s")];
    document.documentElement?.setAttribute("data-workstation-gmail", "");
    if (isMessageFrame && document.body) {
      document.body.setAttribute("data-workstation-gmail-message", "");
    }

    for (const root of roots) root.setAttribute("data-workstation-gmail-message", "");
    for (const image of document.querySelectorAll("[data-workstation-gmail-message] img")) {
      const width = image.naturalWidth || image.width;
      const height = image.naturalHeight || image.height;
      if (width >= 200 && height > 0 && height <= 180 && width / height >= 2.5) {
        image.setAttribute("data-workstation-email-banner", "");
      } else {
        image.removeAttribute("data-workstation-email-banner");
      }
    }
  }

  function scheduleScan() {
    clearTimeout(timer);
    timer = setTimeout(scan, 120);
  }

  document.addEventListener("load", scheduleScan, true);
  const observer = new MutationObserver(scheduleScan);
  function start() {
    if (!document.documentElement) {
      setTimeout(start, 0);
      return;
    }
    scan();
    observer.observe(document.documentElement, {
      childList: true,
      subtree: true,
      characterData: true,
      attributes: true,
      attributeFilter: ["class", "style", "bgcolor", "hidden"],
    });
  }
  start();
})();
