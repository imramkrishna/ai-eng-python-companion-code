// Register the Atlas service worker and offer a reload when an update waits.
if ("serviceWorker" in navigator) {
  // Reload only when an *update* takes over. On the very first visit
  // clients.claim() also fires controllerchange; reloading then would
  // throw away whatever the user was doing (such as a login form).
  const hadController = Boolean(navigator.serviceWorker.controller);
  window.addEventListener("load", async () => {
    try {
      const reg = await navigator.serviceWorker.register("/sw.js", { scope: "/" });
      const offer = (worker) => {
        const toast = document.getElementById("update-toast");
        if (!toast) return;
        toast.hidden = false;
        document.getElementById("update-reload").onclick = () =>
          worker.postMessage("SKIP_WAITING");
      };
      if (reg.waiting && navigator.serviceWorker.controller) offer(reg.waiting);
      reg.addEventListener("updatefound", () => {
        const worker = reg.installing;
        worker.addEventListener("statechange", () => {
          if (worker.state === "installed" && navigator.serviceWorker.controller) {
            offer(worker);
          }
        });
      });
      let reloading = false;
      navigator.serviceWorker.addEventListener("controllerchange", () => {
        if (hadController && !reloading) { reloading = true; location.reload(); }
      });
    } catch (err) {
      console.warn("Service worker registration failed", err);
    }
  });
}

const netStatus = () => {
  const el = document.getElementById("net-status");
  if (el) el.textContent = navigator.onLine ? "" : "Offline: answers paused";
};
window.addEventListener("online", netStatus);
window.addEventListener("offline", netStatus);
