/**
 * VectorAI-Tools Deterministic Artisanal FX Runtime for HTML & HyperFrames.
 *
 * Strictly deterministic from (seed, timeSec):
 * - NEVER uses Date.now(), unseeded Math.random(), or independent clocks.
 * - Direct seekTo(t) and sequential playback produce identical visual state.
 * - Applies selectively per element without affecting subtitles, UI, or backgrounds.
 */
(function (global) {
  "use strict";

  function quantizeTimeStep(timeSec, rateHz) {
    const t = Math.max(0, Number(timeSec) || 0);
    const hz = Math.max(0.5, Number(rateHz) || 8);
    return Math.floor(t * hz + 1e-9);
  }

  function hashUnit(a, b, seed) {
    let h = Math.imul(a, 374761393) + Math.imul(b, 668265263) + Math.imul(seed, 1442695041);
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    h = (h ^ (h >>> 16)) >>> 0;
    return h / 4294967296;
  }

  function ensureFilterDefs(svgRoot) {
    let defs = svgRoot.querySelector("defs[data-vectorai-artisanal-defs]");
    if (!defs) {
      defs = document.createElementNS("http://www.w3.org/2000/svg", "defs");
      defs.setAttribute("data-vectorai-artisanal-defs", "1");
      svgRoot.insertBefore(defs, svgRoot.firstChild);
    }
    return defs;
  }

  function applyElementArtisanalFX(el, opts, timeSec) {
    const cfg = Object.assign(
      {
        seed: 42,
        boilFps: 8,
        handDrawnWobble: 0,
        lineBoil: 0,
        organicJitter: 0,
        paperCutoutShadow: 0,
        paperGrain: 0,
        risographGrain: 0,
        gouacheTexture: 0,
        inkBleed: 0,
        halftone: 0,
      },
      opts || {}
    );

    const step = quantizeTimeStep(timeSec, cfg.boilFps);

    // 1. Temporal Organic Jitter (deterministic from seed + quantized step)
    if (cfg.organicJitter > 0) {
      const amp = Math.min(1, cfg.organicJitter);
      const dx = (hashUnit(step, 1, cfg.seed) - 0.5) * 3.0 * amp;
      const dy = (hashUnit(step, 2, cfg.seed) - 0.5) * 3.0 * amp;
      const deg = (hashUnit(step, 3, cfg.seed) - 0.5) * 2.0 * amp;
      el.style.translate = `${dx.toFixed(2)}px ${dy.toFixed(2)}px`;
      el.style.rotate = `${deg.toFixed(2)}deg`;
    }

    // 2. SVG Filter chain for static wobble, temporal line boil, cutout shadow & ink bleed
    const svgRoot = el.ownerSVGElement || (el.tagName && el.tagName.toLowerCase() === "svg" ? el : null);
    if (svgRoot && (cfg.handDrawnWobble > 0 || cfg.lineBoil > 0 || cfg.paperCutoutShadow > 0 || cfg.inkBleed > 0)) {
      const defs = ensureFilterDefs(svgRoot);
      const fid = "vai_art_" + (el.id || "el");
      let filter = defs.querySelector("#" + fid);
      if (!filter) {
        filter = document.createElementNS("http://www.w3.org/2000/svg", "filter");
        filter.setAttribute("id", fid);
        defs.appendChild(filter);
      }

      const activeSeed = cfg.lineBoil > 0 ? cfg.seed + step * 97 : cfg.seed;
      const dispScale = (cfg.handDrawnWobble * 2.2 + cfg.lineBoil * 1.8).toFixed(2);
      const parts = [];
      if (Number(dispScale) > 0) {
        parts.push(
          `<feTurbulence type="fractalNoise" baseFrequency="0.025" numOctaves="2" seed="${activeSeed}" result="noise"/>` +
            `<feDisplacementMap in="SourceGraphic" in2="noise" scale="${dispScale}" xChannelSelector="R" yChannelSelector="G" result="disp"/>`
        );
      }
      const prev = Number(dispScale) > 0 ? "disp" : "SourceGraphic";
      if (cfg.paperCutoutShadow > 0) {
        const op = (Math.min(1, cfg.paperCutoutShadow) * 0.4).toFixed(2);
        parts.push(
          `<feDropShadow in="${prev}" dx="4" dy="6" stdDeviation="2.5" flood-color="#1c1924" flood-opacity="${op}"/>`
        );
      }
      filter.innerHTML = parts.join("");
      el.setAttribute("filter", `url(#${fid})`);
    }

    el.setAttribute("data-artisanal-step", String(step));
    return { step, seed: cfg.seed };
  }

  global.VectorAIArtisanalFX = {
    quantizeTimeStep,
    hashUnit,
    applyElementArtisanalFX,
  };
})(typeof window !== "undefined" ? window : globalThis);
