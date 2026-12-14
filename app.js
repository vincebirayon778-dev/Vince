// Small helpers used on every page
document.querySelectorAll('select.auto').forEach(s => s.addEventListener('change', () => s.form.submit()));
document.querySelectorAll('input.auto-submit').forEach(i => i.addEventListener('change', () => i.form.submit()));
document.querySelectorAll('form[data-confirm]').forEach(f =>
  f.addEventListener('submit', e => { if (!confirm(f.dataset.confirm)) e.preventDefault(); }));

const clock = document.getElementById('clock');
if (clock) {
  const tick = () => clock.textContent = new Date().toLocaleTimeString([], {hour: '2-digit', minute: '2-digit', second: '2-digit'});
  tick(); setInterval(tick, 1000);
}
