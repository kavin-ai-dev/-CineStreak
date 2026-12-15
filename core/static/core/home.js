"use strict";
const log = document.querySelector("#log-demo");
const reset = document.querySelector("#reset-demo");
const count = document.querySelector("#streak-count");
const best = document.querySelector("#best");
const message = document.querySelector("#streak-message");
const status = document.querySelector("#streak-status");
const today = document.querySelector("#today-cell");
const panel = document.querySelector("#streak");

function updateDemo(completed) {
  count.textContent = completed ? "29" : "28";
  best.textContent = completed ? "29 days" : "28 days";
  message.textContent = completed ? "Sample activity logged. Nice work!" : "One small cinema moment today.";
  status.textContent = completed ? "Today complete" : "Today is open";
  today.textContent = completed ? "✓" : "✦";
  today.setAttribute("aria-label", completed ? "Saturday complete" : "Saturday open");
  today.classList.toggle("done", completed);
  today.classList.toggle("today", !completed);
  log.disabled = completed;
  log.textContent = completed ? "✓ Sample activity logged" : "Log a sample activity +";
  reset.hidden = !completed;
  panel.classList.toggle("pulse", completed);
}
log.addEventListener("click", () => updateDemo(true));
reset.addEventListener("click", () => { updateDemo(false); log.focus(); });
