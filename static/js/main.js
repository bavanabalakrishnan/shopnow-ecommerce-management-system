/* js/main.js */

// ── Flash message auto-dismiss ────────────────────────────────
document.querySelectorAll('.alert').forEach(alert => {
  alert.addEventListener('click', () => alert.remove());
  setTimeout(() => alert.style.animation = 'slideIn .3s ease-out reverse', 3500);
  setTimeout(() => alert.remove(), 3800);
});

// ── Payment method selection ──────────────────────────────────
document.querySelectorAll('.method-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.method-btn').forEach(b => b.classList.remove('selected'));
    btn.classList.add('selected');
    const radio = btn.querySelector('input[type=radio]');
    if (radio) radio.checked = true;
  });
});

// ── Quantity controls (cart) ──────────────────────────────────
document.querySelectorAll('.qty-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    const form = btn.closest('.qty-form');
    const input = form.querySelector('.qty-input');
    const display = btn.closest('.qty-control').querySelector('span');
    let current = parseInt(input.value, 10) || 1;
    if (btn.dataset.action === 'inc') current++;
    else if (btn.dataset.action === 'dec' && current > 1) current--;
    input.value = current;
    if (display) display.textContent = current;
    if (form) form.submit();
  });
});

// ── Mobile sidebar toggle ─────────────────────────────────────
const menuToggle = document.getElementById('menu-toggle');
const sidebar    = document.querySelector('.sidebar');
if (menuToggle && sidebar) {
  menuToggle.addEventListener('click', () => sidebar.classList.toggle('open'));
  document.addEventListener('click', e => {
    if (!sidebar.contains(e.target) && !menuToggle.contains(e.target)) {
      sidebar.classList.remove('open');
    }
  });
}

// ── Search form keyboard shortcuts ────────────────────────────
document.addEventListener('keydown', e => {
  if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
    e.preventDefault();
    const searchInput = document.querySelector('.search-bar input');
    if (searchInput) searchInput.focus();
  }
});

// ── Confirm dialogs for destructive actions ───────────────────
document.querySelectorAll('[data-confirm]').forEach(el => {
  el.addEventListener('click', e => {
    if (!confirm(el.dataset.confirm || 'Are you sure?')) {
      e.preventDefault();
    }
  });
});