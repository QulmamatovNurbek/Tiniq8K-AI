/**
 * slider.js — Before / After comparison slider
 * Used only on result.html
 */

'use strict';

(function () {
  const slider   = document.getElementById('comparison-slider');
  const before   = document.getElementById('cs-before-panel');
  const handle   = document.getElementById('cs-handle');

  if (!slider || !before || !handle) return;

  let isDragging = false;
  let position   = 50; // %

  function setPosition(pct) {
    position = Math.max(0, Math.min(100, pct));
    before.style.clipPath = `inset(0 ${100 - position}% 0 0)`;
    handle.style.left     = `${position}%`;
    slider.setAttribute('aria-valuenow', Math.round(position));
  }

  function getPercent(clientX) {
    const rect = slider.getBoundingClientRect();
    return ((clientX - rect.left) / rect.width) * 100;
  }

  // Mouse
  slider.addEventListener('mousedown', (e) => {
    isDragging = true;
    setPosition(getPercent(e.clientX));
    document.body.style.cursor = 'col-resize';
    e.preventDefault();
  });
  document.addEventListener('mousemove', (e) => {
    if (isDragging) setPosition(getPercent(e.clientX));
  });
  document.addEventListener('mouseup', () => {
    isDragging = false;
    document.body.style.cursor = '';
  });

  // Touch
  slider.addEventListener('touchstart', (e) => {
    isDragging = true;
    setPosition(getPercent(e.touches[0].clientX));
    e.preventDefault();
  }, { passive: false });
  document.addEventListener('touchmove', (e) => {
    if (isDragging) setPosition(getPercent(e.touches[0].clientX));
  }, { passive: true });
  document.addEventListener('touchend', () => { isDragging = false; });

  // Keyboard
  slider.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowLeft')  setPosition(position - 5);
    if (e.key === 'ArrowRight') setPosition(position + 5);
    if (e.key === 'Home')       setPosition(0);
    if (e.key === 'End')        setPosition(100);
  });

  // Init at 50%
  setPosition(50);

  // Animate handle on load
  handle.style.transition = 'left 0.4s cubic-bezier(0.34,1.56,0.64,1)';
  setTimeout(() => {
    setPosition(48);
    setTimeout(() => {
      setPosition(52);
      setTimeout(() => {
        setPosition(50);
        handle.style.transition = '';
      }, 250);
    }, 250);
  }, 600);
})();
