(() => {
  'use strict';
  const form = document.querySelector('[data-read993]');
  const list = document.querySelector('[data-chat-list]');
  if (!form || !list || !window.fetch) return;
  let busy = false, timer, last = '';
  async function mark() {
    clearTimeout(timer);
    if (busy || document.hidden) return;
    const ids = Array.from(list.querySelectorAll('[data-message-id]'), node => node.dataset.messageId);
    const key = ids.join(',');
    if (!key || key === last) return;
    busy = true;
    const body = new FormData(); body.append('csrfmiddlewaretoken', form.querySelector('[name=csrfmiddlewaretoken]').value); body.append('live','1');
    for (const id of ids) body.append('ids',id);
    const controller = new AbortController(); const timeout = setTimeout(() => controller.abort(), 12000);
    try {
      const response = await fetch(form.action,{method:'POST',body,credentials:'same-origin',cache:'no-store',signal:controller.signal});
      if (response.ok && !response.redirected) last = key;
    } catch (_) { /* Explicit mark-as-read form remains available. */ }
    finally { clearTimeout(timeout); busy = false; if (Array.from(list.querySelectorAll('[data-message-id]'), n => n.dataset.messageId).join(',') !== key) schedule(); }
  }
  const schedule = () => { clearTimeout(timer); if (!document.hidden) timer = setTimeout(mark, 300); };
  if (window.MutationObserver) new MutationObserver(schedule).observe(list,{childList:true});
  document.addEventListener('visibilitychange',schedule);
  // Keep the fallback form usable after the live window changes.
  form.addEventListener('submit', () => {
    form.querySelectorAll('[name=ids]').forEach(node => node.remove());
    for (const node of list.querySelectorAll('[data-message-id]')) {
      const input = document.createElement('input'); input.type='hidden'; input.name='ids'; input.value=node.dataset.messageId; form.append(input);
    }
  });
  schedule();
})();
