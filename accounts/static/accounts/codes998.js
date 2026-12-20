(() => {
  'use strict';
  const panel = document.querySelector('[data-private-codes998]');
  if (!panel) return;
  const button = panel.querySelector('[data-download-codes998]');
  if (!button || typeof URL.createObjectURL !== 'function') return;
  button.hidden = false;
  button.addEventListener('click', () => {
    const codes = Array.from(panel.querySelectorAll('[data-recovery-code998]'), node => node.textContent.trim());
    if (!codes.length) return;
    const text = 'CineStreak PRIVATE recovery codes\nKeep these secret. All codes expire after a successful reset or regeneration.\n\n' + codes.join('\n') + '\n';
    const url = URL.createObjectURL(new Blob([text], {type: 'text/plain;charset=utf-8'}));
    const link = document.createElement('a');
    link.href = url; link.download = 'CineStreak-private-recovery-codes.txt';
    document.body.appendChild(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
})();
