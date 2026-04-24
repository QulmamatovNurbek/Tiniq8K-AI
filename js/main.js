/**
 * main.js — Tiniq8K AI core frontend logic
 * Handles: file drag-drop, upload, progress polling, animations
 */

'use strict';

/* ── DOM refs ─────────────────────────────────────────────── */
const dropZone      = document.getElementById('drop-zone');
const fileInput     = document.getElementById('file-input');
const chooseBtn     = document.getElementById('choose-file-btn');
const changeBtn     = document.getElementById('change-file-btn');
const submitBtn     = document.getElementById('submit-btn');
const uploadForm    = document.getElementById('upload-form');

const dzIdle        = document.getElementById('dz-idle');
const dzPreview     = document.getElementById('dz-preview');
const previewImg    = document.getElementById('preview-img');
const previewFname  = document.getElementById('preview-filename');
const previewFsize  = document.getElementById('preview-size');

const progressPanel = document.getElementById('progress-panel');
const progressMsg   = document.getElementById('progress-message');
const progressPct   = document.getElementById('progress-pct');
const progressBar   = document.getElementById('progress-bar');

const errorPanel    = document.getElementById('error-panel');
const errorMsg      = document.getElementById('error-panel-msg');
const retryBtn      = document.getElementById('retry-btn');

if (!dropZone) {
  // Not on the index page — exit early
  console.info('Tiniq8K AI: index.js not needed on this page.');
} else {
  /* ── State ─────────────────────────────────────────────── */
  let currentFile = null;
  let pollTimer   = null;

  /* ── Init ──────────────────────────────────────────────── */
  function init() {
    bindDragAndDrop();
    bindFileInput();
    bindForm();
    bindRetry();
    animateHeroOnLoad();
  }

  /* ── Hero entrance animation ──────────────────────────── */
  function animateHeroOnLoad() {
    const elements = document.querySelectorAll(
      '.hero-badge, .hero-title, .hero-subtitle, .hero-stats, .stat-card'
    );
    elements.forEach((el, i) => {
      el.style.opacity = '0';
      el.style.transform = 'translateY(28px)';
      el.style.transition = `opacity 0.7s cubic-bezier(0.16,1,0.3,1) ${i * 80}ms,
                             transform 0.7s cubic-bezier(0.16,1,0.3,1) ${i * 80}ms`;
      requestAnimationFrame(() => {
        requestAnimationFrame(() => {
          el.style.opacity = '1';
          el.style.transform = 'none';
        });
      });
    });
  }

  /* ── Drag & Drop ───────────────────────────────────────── */
  function bindDragAndDrop() {
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(evt =>
      dropZone.addEventListener(evt, preventDefaults, false)
    );
    document.body.addEventListener('dragover', preventDefaults);
    document.body.addEventListener('drop', preventDefaults);

    dropZone.addEventListener('dragenter', () => dropZone.classList.add('drag-active'));
    dropZone.addEventListener('dragover',  () => dropZone.classList.add('drag-active'));
    dropZone.addEventListener('dragleave', (e) => {
      if (!dropZone.contains(e.relatedTarget)) dropZone.classList.remove('drag-active');
    });
    dropZone.addEventListener('drop', (e) => {
      dropZone.classList.remove('drag-active');
      const file = e.dataTransfer?.files?.[0];
      if (file) handleFile(file);
    });

    dropZone.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        fileInput.click();
      }
    });
  }

  function preventDefaults(e) { e.preventDefault(); e.stopPropagation(); }

  /* ── File Input ────────────────────────────────────────── */
  function bindFileInput() {
    chooseBtn?.addEventListener('click', (e) => { e.stopPropagation(); fileInput.click(); });
    changeBtn?.addEventListener('click', (e) => { e.stopPropagation(); fileInput.click(); });
    fileInput.addEventListener('change', () => {
      if (fileInput.files[0]) handleFile(fileInput.files[0]);
    });
  }

  /* ── Handle selected file ──────────────────────────────── */
  function handleFile(file) {
    const allowed = ['image/png','image/jpeg','image/webp','image/bmp','image/tiff','image/gif'];
    if (!allowed.includes(file.type)) {
      showError('Noto\'g\'ri fayl turi. PNG, JPG, WEBP, BMP ruxsat etilgan.');
      return;
    }
    const maxMB = 50;
    if (file.size > maxMB * 1024 * 1024) {
      showError(`Fayl hajmi juda katta. Maksimal: ${maxMB} MB. Sizning: ${(file.size/1024/1024).toFixed(1)} MB`);
      return;
    }
    currentFile = file;
    hideError();

    // Show preview
    const reader = new FileReader();
    reader.onload = (e) => {
      previewImg.src = e.target.result;
      previewImg.alt = `Tanlangan rasm: ${file.name}`;
    };
    reader.readAsDataURL(file);

    previewFname.textContent = truncate(file.name, 40);
    previewFsize.textContent = formatSize(file.size);

    dzIdle.classList.add('hidden');
    dzPreview.classList.remove('hidden');
  }

  /* ── Form submit ───────────────────────────────────────── */
  function bindForm() {
    uploadForm?.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (!currentFile) {
        showError('Iltimos, avval rasm tanlang.');
        return;
      }
      await startUpload();
    });
  }

  async function startUpload() {
    const formData = new FormData();
    formData.append('image', currentFile);

    // Disable UI
    submitBtn.disabled = true;
    submitBtn.innerHTML = `<span class="btn-text">Yuklanmoqda…</span>`;

    // Show progress panel
    showProgress();
    updateProgress(5, 'Yuklash tayyorlanmoqda…');

    try {
      const response = await fetch('/upload', {
        method: 'POST',
        body: formData,
      });

      const data = await response.json();
      if (!response.ok || data.error) {
        throw new Error(data.error || 'Server xatosi yuz berdi.');
      }

      pollJob(data.job_id);
    } catch (err) {
      hideProgress();
      showError(err.message || 'Yuklab bo\'lmadi. Iltimos, qaytadan urinib ko\'ring.');
      resetSubmitBtn();
    }
  }

  /* ── Polling ───────────────────────────────────────────── */
  function pollJob(jobId) {
    let attempts = 0;
    const MAX_ATTEMPTS = 600; // 10 min @ 1s

    function poll() {
      fetch(`/status/${jobId}`)
        .then(r => r.json())
        .then(data => {
          attempts++;
          if (attempts > MAX_ATTEMPTS) {
            hideProgress();
            showError('Vaqt tugadi. Server hali ham javob bermayapti. Qayta urinib ko\'ring.');
            return;
          }

          const pct  = data.progress || 0;
          const msg  = data.message  || '';
          const stat = data.status   || 'processing';

          updateProgress(pct, msg);
          updateSteps(pct);

          if (stat === 'done') {
            updateProgress(100, '8K masterpiece tayyor! 🎉 Yo\'naltirilmoqda…');
            updateSteps(100);
            clearTimeout(pollTimer);
            setTimeout(() => { window.location.href = `/result/${jobId}`; }, 1200);
          } else if (stat === 'error') {
            hideProgress();
            showError(data.message || 'Qayta ishlashda xatolik yuz berdi.');
            resetSubmitBtn();
          } else {
            pollTimer = setTimeout(poll, 1000);
          }
        })
        .catch(() => {
          pollTimer = setTimeout(poll, 2000);
        });
    }
    poll();
  }

  /* ── Progress helpers ──────────────────────────────────── */
  function showProgress() {
    progressPanel?.classList.remove('hidden');
    errorPanel?.classList.add('hidden');
    dzPreview?.classList.add('hidden');
    dzIdle?.classList.add('hidden');
  }
  function hideProgress() {
    progressPanel?.classList.add('hidden');
  }

  function updateProgress(pct, msg) {
    if (progressBar)  progressBar.style.width = `${pct}%`;
    if (progressPct)  progressPct.textContent = `${pct}%`;
    if (progressMsg)  progressMsg.textContent = msg;
    progressPanel?.setAttribute('aria-label', `Ishlash holati: ${pct}% — ${msg}`);
  }

  function updateSteps(pct) {
    const steps = [
      { id: 'ps-1', threshold: 10 },
      { id: 'ps-2', threshold: 35 },
      { id: 'ps-3', threshold: 65 },
      { id: 'ps-4', threshold: 95 },
    ];
    steps.forEach(({ id, threshold }) => {
      const el = document.getElementById(id);
      if (!el) return;
      el.classList.remove('active', 'done');
      if (pct >= threshold + 20) el.classList.add('done');
      else if (pct >= threshold)  el.classList.add('active');
    });
  }

  /* ── Error helpers ─────────────────────────────────────── */
  function showError(msg) {
    if (!errorPanel) return;
    errorMsg.textContent = msg;
    errorPanel.classList.remove('hidden');
  }
  function hideError() {
    errorPanel?.classList.add('hidden');
  }

  /* ── Retry ─────────────────────────────────────────────── */
  function bindRetry() {
    retryBtn?.addEventListener('click', () => {
      hideError();
      hideProgress();
      resetSubmitBtn();
      dzIdle.classList.remove('hidden');
      dzPreview.classList.add('hidden');
      currentFile = null;
      fileInput.value = '';
    });
  }

  /* ── Utils ─────────────────────────────────────────────── */
  function resetSubmitBtn() {
    if (!submitBtn) return;
    submitBtn.disabled = false;
    submitBtn.innerHTML = `
      <span class="btn-text">8K ga Aylantirish</span>
      <span class="btn-icon" aria-hidden="true">
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
          <path d="M10 2 L10 14 M6 10 L10 14 L14 10" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M3 17 L17 17" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        </svg>
      </span>
    `;
  }

  function formatSize(bytes) {
    if (bytes < 1024)        return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }

  function truncate(str, maxLen) {
    return str.length <= maxLen ? str : `${str.slice(0, maxLen - 3)}…`;
  }

  /* ── Smooth scroll for nav anchors ────────────────────── */
  document.querySelectorAll('a[href^="#"]').forEach(link => {
    link.addEventListener('click', (e) => {
      const target = document.querySelector(link.getAttribute('href'));
      if (target) {
        e.preventDefault();
        target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    });
  });

  /* ── Intersection Observer — animate cards on scroll ─── */
  const observerOpts = { threshold: 0.1, rootMargin: '0px 0px -60px 0px' };
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.style.opacity = '1';
        entry.target.style.transform = 'none';
        observer.unobserve(entry.target);
      }
    });
  }, observerOpts);

  document.querySelectorAll('.step-card, .feature-card, .stat-card').forEach(el => {
    el.style.opacity    = '0';
    el.style.transform  = 'translateY(32px)';
    el.style.transition = 'opacity 0.6s cubic-bezier(0.16,1,0.3,1), transform 0.6s cubic-bezier(0.16,1,0.3,1)';
    observer.observe(el);
  });

  /* ── Boot ──────────────────────────────────────────────── */
  init();
}
