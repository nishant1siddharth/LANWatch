/**
 * lanwatch.js – client-side helpers
 */

// ── Sidebar toggle (mobile) ───────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', function () {
  const toggleBtn = document.getElementById('sidebarToggle');
  const sidebar = document.getElementById('sidebar');
  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener('click', () => sidebar.classList.toggle('show'));
  }

  // ── Scan progress polling ───────────────────────────────────────────────
  const progressWrap = document.getElementById('scanProgressWrap');
  const progressMsg  = document.getElementById('scanProgressMsg');
  const scanNowBtn   = document.getElementById('scanNowBtn');

  function pollScanStatus() {
    fetch('/scanner/status')
      .then(r => r.json())
      .then(state => {
        if (state.running) {
          if (progressWrap) progressWrap.classList.remove('d-none');
          if (progressWrap) progressWrap.classList.add('d-flex');
          if (progressMsg) progressMsg.textContent = state.message || 'Scanning…';
          if (scanNowBtn) scanNowBtn.disabled = true;
          setTimeout(pollScanStatus, 1500);
        } else {
          if (progressWrap) progressWrap.classList.add('d-none');
          if (progressWrap) progressWrap.classList.remove('d-flex');
          if (scanNowBtn) scanNowBtn.disabled = false;
          if (progressMsg) progressMsg.textContent = '';
          // Reload if we were scanning and now complete (progress was shown)
          if (state.progress === 100 && !_wasIdle) {
            _wasIdle = true;
            location.reload();
          }
        }
      })
      .catch(() => {
        if (progressWrap) progressWrap.classList.add('d-none');
      });
  }

  let _wasIdle = true;

  // Start polling if currently on a page with the scan button
  if (scanNowBtn) {
    // Initial check
    fetch('/scanner/status')
      .then(r => r.json())
      .then(state => {
        if (state.running) {
          _wasIdle = false;
          pollScanStatus();
        }
      })
      .catch(() => {});
  }

  // After form submit for scan, start polling
  const scanForm = document.querySelector('form[action*="scan"]');
  if (scanForm) {
    scanForm.addEventListener('submit', function () {
      _wasIdle = false;
      setTimeout(pollScanStatus, 1000);
    });
  }

  // ── Auto-dismiss alerts after 6 seconds ────────────────────────────────
  document.querySelectorAll('.alert.alert-dismissible').forEach(el => {
    setTimeout(() => {
      const btn = el.querySelector('.btn-close');
      if (btn) btn.click();
    }, 6000);
  });

  // ── Toast for new unread alerts badge ──────────────────────────────────
  const badge = document.querySelector('.nav-link .badge.bg-danger');
  if (badge && parseInt(badge.textContent) > 0) {
    // Show a subtle Bootstrap toast if supported
    const toastEl = document.createElement('div');
    toastEl.className = 'toast align-items-center text-bg-warning border-0 position-fixed bottom-0 end-0 m-3';
    toastEl.setAttribute('role', 'alert');
    toastEl.style.zIndex = '9999';
    toastEl.innerHTML = `
      <div class="d-flex">
        <div class="toast-body">
          <i class="bi bi-bell-fill me-2"></i>
          You have <strong>${badge.textContent}</strong> unread alert(s).
        </div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
      </div>`;
    document.body.appendChild(toastEl);
    if (window.bootstrap) {
      const t = new bootstrap.Toast(toastEl, { delay: 5000 });
      t.show();
    }
  }
});
