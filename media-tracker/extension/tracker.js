(() => {
  const sentKeys = new Set();
  const watchStats = new WeakMap();

  function showToast(text) {
    const el = document.createElement('div');
    el.textContent = text;
    Object.assign(el.style, {
      position: 'fixed', bottom: '20px', right: '20px', zIndex: '2147483647',
      background: 'linear-gradient(135deg, #7c4dff, #00e5ff)', color: '#fff',
      padding: '10px 16px', borderRadius: '10px', fontFamily: 'sans-serif',
      fontSize: '13px', fontWeight: '700', boxShadow: '0 8px 24px rgba(0,0,0,0.45)'
    });
    document.body.appendChild(el);
    setTimeout(() => el.remove(), 4500);
  }

  async function reportWatch(durationMin) {
    const key = `${location.href}|${document.title}`;
    if (sentKeys.has(key)) return;
    sentKeys.add(key);

  chrome.storage.local.get(['mt_token', 'mt_api_base'], async (res) => {
    if (!res.mt_token) return;
    const apiBase = (res.mt_api_base || 'http://localhost:8000').replace(/\/+$/, '');
    try {
    const resp = await fetch(`${apiBase}/api/watch`, {
      if (!res.mt_token) return;
      try {
        const resp = await fetch(`${apiBase}/api/watch`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'X-Api-Token': res.mt_token },
          body: JSON.stringify({
            raw_title: document.title,
            duration_min: Math.max(1, Math.round(durationMin))
          })
        });
        if (resp.ok) {
          const data = await resp.json();
          if (data.recorded) {
            showToast(`⚡ MediaTracker: +XP за «${data.media.title_ru}» (С${data.season}Э${data.episode})`);
          }
        }
      } catch (e) {}
    });
  }

  setInterval(() => {
    document.querySelectorAll('video').forEach((v) => {
      if (!Number.isFinite(v.duration) || v.duration < 180) return;

      let st = watchStats.get(v);
      if (!st) {
        st = { lastTime: v.currentTime, watchedSec: 0 };
        watchStats.set(v, st);
        return;
      }

      const delta = v.currentTime - st.lastTime;
      // Засчитываем только живое воспроизведение без резких перемоток вперёд (шаг 0.5..10 сек)
      if (!v.paused && !v.ended && v.playbackRate <= 2.5 && delta > 0.5 && delta <= 10) {
        st.watchedSec += delta / v.playbackRate;
      }
      st.lastTime = v.currentTime;

      // Требуем честно просмотреть минимум 75% серии и дойти до 80% таймкода
      if (st.watchedSec >= v.duration * 0.75 && (v.currentTime / v.duration) >= 0.8) {
        reportWatch(v.duration / 60);
      }
    });
  }, 2000);
})();
