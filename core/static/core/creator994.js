(() => {
  const frame = document.querySelector('[data-creator-film]');
  if (!frame) return;
  const video = frame.querySelector('[data-film-src]');
  const button = frame.querySelector('[data-film-toggle]');
  if (!video || !button || typeof video.play !== 'function') return;
  const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const saveData = Boolean(navigator.connection && navigator.connection.saveData);
  video.muted = true;
  button.hidden = false;
  const start = async () => {
    if (!video.getAttribute('src')) video.src = video.dataset.filmSrc;
    if (video.ended) video.currentTime = 0;
    try { await video.play(); }
    catch (_) { button.textContent = 'Play intro'; }
  };
  video.addEventListener('playing', () => {
    frame.classList.add('is-film-visible');
    button.textContent = 'Pause intro';
  });
  video.addEventListener('pause', () => { button.textContent = video.ended ? 'Replay intro' : 'Play intro'; });
  video.addEventListener('ended', () => { button.textContent = 'Replay intro'; });
  video.addEventListener('error', () => {
    frame.classList.remove('is-film-visible');
    button.hidden = true;
  });
  button.addEventListener('click', () => {
    if (!video.paused && !video.ended) video.pause();
    else start();
  });
  document.addEventListener('visibilitychange', () => { if (document.hidden) video.pause(); });
  if (motion.addEventListener) motion.addEventListener('change', event => { if (event.matches) video.pause(); });
  if (!motion.matches && !saveData && !document.hidden) start();
})();
