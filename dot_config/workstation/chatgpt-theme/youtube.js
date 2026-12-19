(() => {
  const theaterMode = () => {
    if (location.pathname !== "/watch") return;
    const flexy = document.querySelector("ytd-watch-flexy");
    if (!flexy || flexy.hasAttribute("theater") || flexy.dataset.wsTheaterTried) return;
    const button = document.querySelector(".ytp-size-button");
    if (!button || !/theater/i.test(button.getAttribute("aria-label") || button.title)) return;
    flexy.dataset.wsTheaterTried = "1";
    button.click();
  };

  const pictureInPictureButton = () => {
    if (location.pathname !== "/watch") return;
    const controls = document.querySelector(".ytp-right-controls");
    const video = document.querySelector("video.html5-main-video");
    if (!controls || !video || controls.querySelector("[data-ws-pip]")) return;

    const button = document.createElement("button");
    button.type = "button";
    button.className = "ytp-button";
    button.dataset.wsPip = "1";
    button.title = "Pop video out across workspaces (Alt+Shift+P)";
    button.setAttribute("aria-label", button.title);
    button.innerHTML = '<svg height="100%" viewBox="0 0 24 24" width="100%" aria-hidden="true"><path fill="currentColor" d="M19 7h-8v6h8V7zm2-4H3c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h18c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm0 16H3V5h18v14zM5 7h2v2H5zm0 4h2v6H5z"/></svg>';
    button.addEventListener("click", async () => {
      try {
        if (document.pictureInPictureElement) {
          await document.exitPictureInPicture();
        } else {
          await video.requestPictureInPicture();
        }
      } catch (_) {}
    });
    const fullscreen = controls.querySelector(".ytp-fullscreen-button");
    controls.insertBefore(button, fullscreen || null);
  };

  document.addEventListener("keydown", async (event) => {
    if (!(event.altKey && event.shiftKey && event.key.toLowerCase() === "p")) return;
    const video = document.querySelector("video.html5-main-video");
    if (!video) return;
    event.preventDefault();
    try {
      if (document.pictureInPictureElement) {
        await document.exitPictureInPicture();
      } else {
        await video.requestPictureInPicture();
      }
    } catch (_) {}
  });

  const update = () => {
    theaterMode();
    pictureInPictureButton();
  };
  let scheduled = false;
  const scheduleUpdate = () => {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(() => {
      scheduled = false;
      update();
    });
  };
  const observer = new MutationObserver(scheduleUpdate);
  observer.observe(document.documentElement, { childList: true, subtree: true });
  document.addEventListener("yt-navigate-finish", scheduleUpdate);
  update();
})();
