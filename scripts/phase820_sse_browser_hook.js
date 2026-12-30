// Injected in Customer Web after login — tap SSE frames for Phase 8.20 evidence.
window.__phase820 = window.__phase820 || { events: [], started: null, reconnects: 0 };
if (!window.__phase820._tap) {
  window.__phase820._tap = true;
  import("/app/js/core.js").then((m) => {
    const push = (type, data) => {
      window.__phase820.events.push({
        t: new Date().toISOString(),
        type,
        data: typeof data === "object" ? JSON.parse(JSON.stringify(data)) : data,
      });
    };
    window.__phase820.stopTap = m.live(push);
    window.__phase820.started = new Date().toISOString();
    window.__phase820.reconnect = () => {
      if (window.__phase820.stopTap) window.__phase820.stopTap();
      window.__phase820.reconnects += 1;
      window.__phase820.stopTap = m.live(push);
      window.__phase820.lastReconnect = new Date().toISOString();
    };
  });
}