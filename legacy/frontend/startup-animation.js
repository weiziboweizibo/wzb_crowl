/* Crowl startup animation: Crow + owl -> Crowl -> magic circle -> 3D character */
(function () {
  'use strict';

  const overlay = document.getElementById('startup-overlay');
  const canvasContainer = document.getElementById('canvas-container');
  if (!overlay || !canvasContainer) return;

  const crowEl = overlay.querySelector('.sa-crow');
  const owlEl = overlay.querySelector('.sa-owl');
  const magicCircle = overlay.querySelector('.sa-magic-circle');
  const magicInner = overlay.querySelector('.sa-magic-circle-inner');
  const magicOuter = overlay.querySelector('.sa-magic-circle-outer');
  const magicRunes = overlay.querySelector('.sa-magic-circle-runes');
  const magicCore = overlay.querySelector('.sa-magic-circle-core');
  const vortexEl = overlay.querySelector('.sa-vortex');
  const lightRays = overlay.querySelector('.sa-light-rays');
  const finalGlow = overlay.querySelector('.sa-final-glow');
  const ambientLight = overlay.querySelector('.sa-ambient-light');
  const particleBox = overlay.querySelector('.sa-particles');
  const ambientBox = overlay.querySelector('.sa-ambient-particles');

  // Hide 3D canvas until animation completes (keep overlay visible)
  canvasContainer.classList.add('startup-active');

  // Measure letter width using the same rendering style
  const measure = document.createElement('div');
  measure.className = 'sa-letter-group';
  measure.style.visibility = 'hidden';
  measure.style.position = 'fixed';
  measure.style.left = '-9999px';
  measure.innerHTML = '<span class="sa-letter">C</span><span class="sa-letter">r</span><span class="sa-letter">o</span><span class="sa-letter">w</span><span class="sa-letter">l</span>';
  document.body.appendChild(measure);
  const letterWidth = measure.querySelector('.sa-letter').offsetWidth;
  const totalWidth = letterWidth * 5;
  const stageWidth = overlay.offsetWidth || 400;
  const stageHeight = overlay.offsetHeight || 500;
  const startLeft = Math.round((stageWidth - totalWidth) / 2);
  document.body.removeChild(measure);

  // Final positions for Crow and owl so that "ow" overlaps to form "Crowl"
  const crowFinal = startLeft;
  const owlFinal = startLeft + letterWidth * 2;
  const centerX = stageWidth / 2;
  const centerY = stageHeight / 2;

  // Easing functions
  function easeOutCubic(t) { return 1 - Math.pow(1 - t, 3); }
  function easeOutQuart(t) { return 1 - Math.pow(1 - t, 4); }
  function easeOutQuint(t) { return 1 - Math.pow(1 - t, 5); }
  function easeInOutQuad(t) { return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; }
  function easeInOutCubic(t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
  function easeInOutQuart(t) { return t < 0.5 ? 8 * t * t * t * t : 1 - Math.pow(-2 * t + 2, 4) / 2; }
  function easeOutBack(t) {
    const c1 = 1.70158;
    const c3 = c1 + 1;
    return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
  }

  function animateValue(opts) {
    const start = performance.now();
    function tick(now) {
      const elapsed = now - start;
      const t = Math.min(elapsed / opts.duration, 1);
      const e = opts.ease || easeOutCubic;
      opts.onUpdate(e(t));
      if (t < 1) requestAnimationFrame(tick);
      else if (opts.onComplete) opts.onComplete();
    }
    requestAnimationFrame(tick);
  }

  let characterReady = false;
  let animationFinished = false;

  function maybeReveal() {
    if (animationFinished && characterReady) {
      revealCharacter();
    }
  }

  function revealCharacter() {
    if (!overlay) return;
    overlay.classList.add('removing');
    canvasContainer.classList.remove('startup-active');
    setTimeout(function () {
      overlay.style.display = 'none';
    }, 1100);
  }

  // Exposed to renderer.js
  window.onCharacterReady = function () {
    characterReady = true;
    maybeReveal();
  };

  // Create a single particle element
  function makeParticle(className) {
    const p = document.createElement('div');
    p.className = className || 'sa-particle';
    return p;
  }

  // Burst particles from center
  function spawnParticles(count, radiusMin, radiusMax, opts) {
    opts = opts || {};
    if (!particleBox) return;
    for (let i = 0; i < count; i++) {
      const p = makeParticle(opts.className || (opts.slow ? 'sa-particle slow' : opts.bright ? 'sa-particle bright' : 'sa-particle'));
      const angle = (Math.PI * 2 * i) / count + (Math.random() - 0.5) * 0.35;
      const r = radiusMin + Math.random() * (radiusMax - radiusMin);
      const tx = Math.cos(angle) * r + 'px';
      const ty = Math.sin(angle) * r + 'px';
      p.style.left = centerX + 'px';
      p.style.top = centerY + 'px';
      p.style.setProperty('--tx', tx);
      p.style.setProperty('--ty', ty);
      const duration = (opts.duration || (0.9 + Math.random() * 0.7)) + 's';
      p.style.animation = 'saParticleBurst ' + duration + ' ' + (opts.ease || 'ease-out') + ' forwards';
      particleBox.appendChild(p);
      setTimeout(function () { if (p.parentNode) p.parentNode.removeChild(p); }, 2500);
    }
  }

  // Ambient dots orbiting the magic circle
  function spawnAmbientDots(count) {
    if (!ambientBox) return;
    for (let i = 0; i < count; i++) {
      const d = document.createElement('div');
      d.className = 'sa-ambient-dot';
      const orbit = 220 + Math.random() * 220;
      const sx = centerX + 'px';
      const sy = centerY + 'px';
      d.style.left = centerX + 'px';
      d.style.top = centerY + 'px';
      d.style.setProperty('--sx', sx);
      d.style.setProperty('--sy', sy);
      d.style.setProperty('--orbit', orbit + 'px');
      d.style.animation = 'saFloatOrbit ' + (3.5 + Math.random() * 4) + 's linear infinite';
      d.style.animationDelay = -(Math.random() * 5) + 's';
      ambientBox.appendChild(d);
    }
  }

  // Sparkles that fly from each letter toward the magic circle center
  function spawnLetterSparkles(sourceEl, count, duration) {
    const rect = sourceEl.getBoundingClientRect();
    const containerRect = overlay.getBoundingClientRect();
    for (let i = 0; i < count; i++) {
      const s = document.createElement('div');
      s.className = 'sa-sparkle';
      const sx = rect.left - containerRect.left + Math.random() * rect.width;
      const sy = rect.top - containerRect.top + Math.random() * rect.height;
      const dx = centerX - sx;
      const dy = centerY - sy;
      s.style.left = sx + 'px';
      s.style.top = sy + 'px';
      s.style.setProperty('--dx', (dx * 0.42) + 'px');
      s.style.setProperty('--dy', (dy * 0.42) + 'px');
      s.style.animation = 'saSpiralIn ' + (duration * (0.55 + Math.random() * 0.55)) + 's ease-in forwards';
      s.style.animationDelay = (Math.random() * 0.35) + 's';
      particleBox.appendChild(s);
      setTimeout(function () { if (s.parentNode) s.parentNode.removeChild(s); }, 2500);
    }
  }

  // Letter fragments that break off and spiral into center
  function spawnLetterFragments(sourceEl, count, duration) {
    const rect = sourceEl.getBoundingClientRect();
    const containerRect = overlay.getBoundingClientRect();
    for (let i = 0; i < count; i++) {
      const f = document.createElement('div');
      f.className = 'sa-letter-fragment';
      const sx = rect.left - containerRect.left + Math.random() * rect.width;
      const sy = rect.top - containerRect.top + Math.random() * rect.height;
      const dx = centerX - sx;
      const dy = centerY - sy;
      f.style.left = sx + 'px';
      f.style.top = sy + 'px';
      f.style.setProperty('--dx', (dx * 0.48) + 'px');
      f.style.setProperty('--dy', (dy * 0.48) + 'px');
      const animDuration = duration * (0.65 + Math.random() * 0.55);
      f.style.animation = 'saFragmentSpiral ' + animDuration + 's cubic-bezier(0.45, 0, 0.55, 1) forwards';
      f.style.animationDelay = (Math.random() * 0.5) + 's';
      particleBox.appendChild(f);
      setTimeout(function () { if (f.parentNode) f.parentNode.removeChild(f); }, 2500);
    }
  }

  // Continuous energy streams from text area to center
  function spawnEnergyStreams(count, duration) {
    if (!particleBox) return;
    for (let i = 0; i < count; i++) {
      const s = document.createElement('div');
      s.className = 'sa-stream-particle';
      const angle = Math.PI * 2 * Math.random();
      const r = 60 + Math.random() * 90;
      const sx = centerX + Math.cos(angle) * r;
      const sy = centerY + Math.sin(angle) * r;
      const dx = -Math.cos(angle) * r * 0.9;
      const dy = -Math.sin(angle) * r * 0.9;
      s.style.left = sx + 'px';
      s.style.top = sy + 'px';
      s.style.setProperty('--dx', dx + 'px');
      s.style.setProperty('--dy', dy + 'px');
      s.style.animation = 'saStreamToCenter ' + (duration * (0.5 + Math.random() * 0.4)) + 's ease-in forwards';
      s.style.animationDelay = (Math.random() * 0.6) + 's';
      particleBox.appendChild(s);
      setTimeout(function () { if (s.parentNode) s.parentNode.removeChild(s); }, 2500);
    }
  }

  // Show a magic circle layer with elastic scale and 3D tilt
  function showMagicLayer(el, delay, duration) {
    if (!el) return;
    setTimeout(function () {
      el.style.transition = 'transform ' + duration + 'ms cubic-bezier(0.22, 1, 0.36, 1), opacity ' + (duration * 0.8) + 'ms ease';
      el.style.transform = 'translate(-50%, -50%) perspective(1000px) rotateX(8deg) rotateZ(0deg) scale(1)';
      el.style.opacity = '1';
      setTimeout(function () {
        el.classList.add('revealed');
      }, duration);
    }, delay);
  }

  // Step 1: Crow flies in from left, owl flies in from right
  animateValue({
    duration: 1600,
    ease: easeOutQuart,
    onUpdate: function (t) {
      const crowX = crowFinal - (stageWidth + crowFinal) * (1 - t);
      const owlX = owlFinal + (stageWidth - owlFinal) * (1 - t);
      crowEl.style.transform = 'translate(' + crowX + 'px, -50%)';
      owlEl.style.transform = 'translate(' + owlX + 'px, -50%)';
    },
    onComplete: function () {
      // Highlight overlapping "ow"
      const crowLetters = crowEl.querySelectorAll('.sa-letter');
      const owlLetters = owlEl.querySelectorAll('.sa-letter');
      if (crowLetters[2]) crowLetters[2].classList.add('glow');
      if (crowLetters[3]) crowLetters[3].classList.add('glow');
      if (owlLetters[0]) owlLetters[0].classList.add('glow');
      if (owlLetters[1]) owlLetters[1].classList.add('glow');

      // Hold 1 second before magic circle
      setTimeout(startMagicSequence, 1000);
    }
  });

  function startMagicSequence() {
    // Ambient background light fades in
    if (ambientLight) ambientLight.classList.add('active');

    // Spawn ambient orbiting dots
    spawnAmbientDots(26);

    // Light rays fade in behind
    if (lightRays) lightRays.classList.add('active');

    // Expand center glow
    if (finalGlow) finalGlow.classList.add('active');

    // Initial small particle burst around the merged text
    spawnParticles(32, 50, 120, { slow: true });

    // Vortex appears
    if (vortexEl) vortexEl.classList.add('active');

    // Staggered magic circle appearance from outside to inside
    showMagicLayer(magicRunes, 0, 1500);
    showMagicLayer(magicOuter, 200, 1400);
    showMagicLayer(magicCircle, 420, 1300);
    showMagicLayer(magicInner, 640, 1200);
    showMagicLayer(magicCore, 860, 1100);

    // Text dissolves into the circle with sparkles, fragments and streams
    const allLetters = [
      crowEl.querySelectorAll('.sa-letter')[0],
      crowEl.querySelectorAll('.sa-letter')[1],
      crowEl.querySelectorAll('.sa-letter')[2],
      crowEl.querySelectorAll('.sa-letter')[3],
      owlEl.querySelectorAll('.sa-letter')[1],
      owlEl.querySelectorAll('.sa-letter')[2]
    ];
    allLetters.forEach(function (letter) {
      if (letter) letter.classList.add('dissolve');
    });

    // Sparkles and fragments from text to center
    spawnLetterSparkles(crowEl, 24, 1.6);
    spawnLetterSparkles(owlEl, 18, 1.6);
    spawnLetterFragments(crowEl, 16, 1.7);
    spawnLetterFragments(owlEl, 12, 1.7);

    // Smooth text absorption: scale down + blur + fade + spiral pull
    animateValue({
      duration: 1800,
      ease: easeInOutQuart,
      onUpdate: function (t) {
        const scale = 1 - t * 0.5;
        const opacity = 1 - Math.pow(t, 0.75);
        const blur = t * 7;
        const pull = t * 10;
        const rotation = t * 8;

        crowEl.style.transform = 'translate(' + (crowFinal + pull) + 'px, -50%) scale(' + scale + ') rotate(' + (-rotation) + 'deg)';
        crowEl.style.opacity = opacity;
        crowEl.style.filter = 'blur(' + blur + 'px)';

        owlEl.style.transform = 'translate(' + (owlFinal - pull) + 'px, -50%) scale(' + scale + ') rotate(' + rotation + 'deg)';
        owlEl.style.opacity = opacity;
        owlEl.style.filter = 'blur(' + blur + 'px)';

        // Per-letter fade: outer letters disappear first, center letters linger
        allLetters.forEach(function (letter, index) {
          if (!letter) return;
          const distFromCenter = Math.abs(index - 2.5);
          const threshold = distFromCenter * 0.16;
          const letterT = Math.max(0, Math.min(1, (t - threshold) / (1 - threshold)));
          const letterOpacity = 1 - Math.pow(letterT, 0.6);
          letter.style.opacity = letterOpacity;
          // Center letters glow brighter as they fade
          if (distFromCenter < 1) {
            const glowIntensity = Math.sin(letterT * Math.PI);
            letter.style.textShadow = '0 0 ' + (20 + glowIntensity * 40) + 'px rgba(191,219,254,' + (0.6 + glowIntensity * 0.4) + '), 0 0 ' + (50 + glowIntensity * 80) + 'px rgba(59,130,246,' + (0.4 + glowIntensity * 0.4) + ')';
          }
        });
      },
      onComplete: function () {
        crowEl.style.display = 'none';
        owlEl.style.display = 'none';

        // Energy streams converging on center
        spawnEnergyStreams(36, 1.2);

        // Big bright particle burst as the text fully merges
        spawnParticles(56, 100, 210, { bright: true });

        // Secondary ring burst
        setTimeout(function () {
          spawnParticles(40, 80, 170, { slow: true });
        }, 300);

        // Wait a moment then reveal the 3D character
        setTimeout(function () {
          animationFinished = true;
          maybeReveal();
        }, 1100);
      }
    });
  }
})();
