// ---------- toast ----------
function showToast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(() => el.classList.remove('show'), 1800);
}

// ---------- add-site mode switch (single / bulk) ----------
document.querySelectorAll('.mode-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.mode-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    const mode = btn.dataset.mode;
    document.getElementById('single-form').style.display = mode === 'single' ? 'block' : 'none';
    document.getElementById('bulk-form').style.display = mode === 'bulk' ? 'block' : 'none';
  });
});

// ---------- per-card email tab switching ----------
document.querySelectorAll('.site-card').forEach(card => {
  const tabBtns = card.querySelectorAll('.email-tab-btn');
  tabBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      tabBtns.forEach(b => b.classList.remove('active'));
      card.querySelectorAll('.email-pane').forEach(p => p.classList.remove('active'));
      btn.classList.add('active');
      const pane = card.querySelector('#' + btn.dataset.target);
      if (pane) pane.classList.add('active');
    });
  });
});

// ---------- copy buttons ----------
document.querySelectorAll('.copy-btn').forEach(btn => {
  btn.addEventListener('click', async () => {
    const targetEl = document.getElementById(btn.dataset.copyTarget);
    if (!targetEl) return;
    try {
      await navigator.clipboard.writeText(targetEl.value);
      showToast('Copied');
    } catch (e) {
      targetEl.select();
      document.execCommand('copy');
      showToast('Copied');
    }
  });
});

// ---------- gmail url builder (mirrors server-side logic) ----------
function buildGmailUrl(account, to, subject, body) {
  const base = `https://mail.google.com/mail/u/${account}/?view=cm&fs=1`;
  let params = `&su=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
  if (to) params = `&to=${encodeURIComponent(to)}` + params;
  return base + params;
}

// ---------- open in gmail (regular email) ----------
document.querySelectorAll('.open-gmail-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    const subject = document.getElementById(btn.dataset.subjectId).value;
    const body = document.getElementById(btn.dataset.bodyId).value;
    const account = document.getElementById(btn.dataset.accountId).value;
    const to = btn.dataset.to || '';
    window.open(buildGmailUrl(account, to, subject, body), '_blank');
  });
});

// ---------- open in gmail (follow-up) + mark as sent ----------
document.querySelectorAll('.open-gmail-followup-btn').forEach(btn => {
  btn.addEventListener('click', async () => {
    const subject = document.getElementById(btn.dataset.subjectId).value;
    const body = document.getElementById(btn.dataset.bodyId).value;
    const account = document.getElementById(btn.dataset.accountId).value;
    const to = btn.dataset.to || '';
    window.open(buildGmailUrl(account, to, subject, body), '_blank');

    const siteId = btn.dataset.siteId;
    try {
      const res = await fetch(`/followup/${siteId}/mark`, { method: 'POST' });
      const data = await res.json();
      if (data.ok) {
        showToast('Follow-up marked as sent');
        setTimeout(() => window.location.reload(), 600);
      }
    } catch (e) {
      console.error(e);
    }
  });
});

// ---------- status dropdown ----------
document.querySelectorAll('.status-select').forEach(sel => {
  sel.addEventListener('change', async () => {
    const siteId = sel.dataset.siteId;
    try {
      const res = await fetch(`/status/${siteId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: sel.value })
      });
      const data = await res.json();
      if (data.ok) {
        showToast('Status updated');
        setTimeout(() => window.location.reload(), 500);
      }
    } catch (e) {
      console.error(e);
    }
  });
});
