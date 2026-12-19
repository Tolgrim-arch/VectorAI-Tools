/**
 * VectorAI-Tools Optional Non-Destructive Pixel-Art FX Runtime (Canvas 2D, zero dependencies).
 *
 * Why Canvas 2D over WebGL/Three.js:
 * - Zero external dependencies, bit-exact deterministic Bayer dithering & outline passes
 * - Identical output across browsers and headless Chrome / HyperFrames frame-seeking
 * - Preserves original inline SVGs untouched and applies selectively via [data-vectorai-fx="pixel"]
 */
(function (global) {
  "use strict";

  const BAYER_2X2 = [
    [0 / 4, 2 / 4],
    [3 / 4, 1 / 4],
  ];

  const BAYER_4X4 = [
    [0 / 16, 8 / 16, 2 / 16, 10 / 16],
    [12 / 16, 4 / 16, 14 / 16, 6 / 16],
    [3 / 16, 11 / 16, 1 / 16, 9 / 16],
    [15 / 16, 7 / 16, 13 / 16, 5 / 16],
  ];

  function parseHex(hex) {
    const clean = String(hex).trim().replace(/^#/, "");
    const full = clean.length === 3 ? clean.split("").map((c) => c + c).join("") : clean;
    const r = parseInt(full.slice(0, 2), 16);
    const g = parseInt(full.slice(2, 4), 16);
    const b = parseInt(full.slice(4, 6), 16);
    const lum = 0.2126 * (r / 255) + 0.7152 * (g / 255) + 0.0722 * (b / 255);
    return { r, g, b, lum };
  }

  function nearestColor(r, g, b, palette) {
    let best = palette[0];
    let bestD = Infinity;
    for (let i = 0; i < palette.length; i++) {
      const p = palette[i];
      const dr = r - p.r;
      const dg = g - p.g;
      const db = b - p.b;
      const d = dr * dr + dg * dg + db * db;
      if (d < bestD) {
        bestD = d;
        best = p;
      }
    }
    return best;
  }

  function smartOutlineColor(nb, palette) {
    let best = null;
    let bestD = Infinity;
    for (let i = 0; i < palette.length; i++) {
      const p = palette[i];
      if (p.lum < nb.lum - 0.08) {
        const d = (p.r - nb.r) ** 2 + (p.g - nb.g) ** 2 + (p.b - nb.b) ** 2;
        if (d < bestD) {
          bestD = d;
          best = p;
        }
      }
    }
    if (best) return best;
    return palette.reduce((a, b) => (b.lum < a.lum ? b : a), palette[0]);
  }

  function processImageData(imageData, opts) {
    const cfg = Object.assign(
      {
        palette: ["#1e293b", "#3d405b", "#e07a5f", "#f4d35e", "#81b29a", "#fdf8f0"],
        bayerSize: 2,
        ditherStrength: 0.25,
        alphaThreshold: 128,
        outlineMode: "black", // "none" | "black" | "smart"
        outerOutline: true,
        innerOutline: true,
        outlineThickness: 1,
        gridAnchor: "object", // "object" | "composition"
        anchorOffset: [0, 0],
      },
      opts || {}
    );

    const w = imageData.width;
    const h = imageData.height;
    const src = imageData.data;
    const pal = cfg.palette.map(parseHex);
    const matrix = cfg.bayerSize === 4 ? BAYER_4X4 : BAYER_2X2;
    const msize = cfg.bayerSize === 4 ? 4 : 2;
    const amp = Math.max(0, Math.min(1, cfg.ditherStrength)) * 64;
    const ox = cfg.gridAnchor === "composition" ? cfg.anchorOffset[0] | 0 : 0;
    const oy = cfg.gridAnchor === "composition" ? cfg.anchorOffset[1] | 0 : 0;

    // 1. Alpha cleanup (halo prevention) + ordered Bayer dithering + palette quantization
    const quant = new Uint8ClampedArray(w * h * 4);
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const idx = (y * w + x) * 4;
        if (src[idx + 3] < cfg.alphaThreshold) {
          quant[idx + 3] = 0;
          continue;
        }
        const bayerVal = matrix[(((y + oy) % msize) + msize) % msize][(((x + ox) % msize) + msize) % msize] - 0.5;
        const bias = Math.round(bayerVal * amp);
        const r = Math.max(0, Math.min(255, src[idx] + bias));
        const g = Math.max(0, Math.min(255, src[idx + 1] + bias));
        const b = Math.max(0, Math.min(255, src[idx + 2] + bias));
        const q = nearestColor(r, g, b, pal);
        quant[idx] = q.r;
        quant[idx + 1] = q.g;
        quant[idx + 2] = q.b;
        quant[idx + 3] = 255;
      }
    }

    const out = new Uint8ClampedArray(quant);
    const thick = Math.max(1, cfg.outlineThickness | 0);

    // 2. Outer & optional inner outlines in virtual pixels
    if (cfg.outlineMode !== "none") {
      if (cfg.outerOutline) {
        for (let y = 0; y < h; y++) {
          for (let x = 0; x < w; x++) {
            const idx = (y * w + x) * 4;
            if (quant[idx + 3] > 0) continue;
            let nb = null;
            for (let dy = -thick; dy <= thick && !nb; dy++) {
              for (let dx = -thick; dx <= thick && !nb; dx++) {
                if ((dx === 0 && dy === 0) || Math.abs(dx) + Math.abs(dy) > thick) continue;
                const nx = x + dx;
                const ny = y + dy;
                if (nx >= 0 && nx < w && ny >= 0 && ny < h) {
                  const nidx = (ny * w + nx) * 4;
                  if (quant[nidx + 3] > 0) {
                    const r = quant[nidx];
                    const g = quant[nidx + 1];
                    const b = quant[nidx + 2];
                    nb = { r, g, b, lum: 0.2126 * (r / 255) + 0.7152 * (g / 255) + 0.0722 * (b / 255) };
                  }
                }
              }
            }
            if (nb) {
              const c = cfg.outlineMode === "black" ? { r: 0, g: 0, b: 0 } : smartOutlineColor(nb, pal);
              out[idx] = c.r;
              out[idx + 1] = c.g;
              out[idx + 2] = c.b;
              out[idx + 3] = 255;
            }
          }
        }
      }

      if (cfg.innerOutline) {
        for (let y = 0; y < h; y++) {
          for (let x = 0; x < w; x++) {
            const idx = (y * w + x) * 4;
            if (quant[idx + 3] === 0) continue;
            const r = quant[idx];
            const g = quant[idx + 1];
            const b = quant[idx + 2];
            const lum = 0.2126 * (r / 255) + 0.7152 * (g / 255) + 0.0722 * (b / 255);
            let isEdge = false;
            const dirs = [
              [1, 0],
              [-1, 0],
              [0, 1],
              [0, -1],
            ];
            for (let d = 0; d < dirs.length; d++) {
              const nx = x + dirs[d][0];
              const ny = y + dirs[d][1];
              if (nx >= 0 && nx < w && ny >= 0 && ny < h) {
                const nidx = (ny * w + nx) * 4;
                if (quant[nidx + 3] > 0) {
                  const nr = quant[nidx];
                  const ng = quant[nidx + 1];
                  const nb = quant[nidx + 2];
                  if (nr === r && ng === g && nb === b) continue;
                  const nlum = 0.2126 * (nr / 255) + 0.7152 * (ng / 255) + 0.0722 * (nb / 255);
                  const rgbDiff = Math.abs(r - nr) + Math.abs(g - ng) + Math.abs(b - nb);
                  if (nlum > lum + 0.08 && (rgbDiff >= 60 || Math.abs(nlum - lum) >= 0.14)) {
                    isEdge = true;
                    break;
                  }
                }
              }
            }
            if (isEdge) {
              const c = cfg.outlineMode === "black" ? { r: 0, g: 0, b: 0 } : smartOutlineColor({ r, g, b, lum }, pal);
              out[idx] = c.r;
              out[idx + 1] = c.g;
              out[idx + 2] = c.b;
              out[idx + 3] = 255;
            }
          }
        }
      }
    }

    imageData.data.set(out);
    return imageData;
  }

  function applyToElement(svgEl, opts) {
    // Non-destructive: keeps original SVG intact in DOM, renders to sibling pixelated canvas
    const cfg = Object.assign({ virtualWidth: 64, virtualHeight: 64 }, opts || {});
    let canvas = svgEl.parentElement && svgEl.parentElement.querySelector('canvas[data-vectorai-fx-canvas="' + (svgEl.id || "fx") + '"]');
    if (!canvas) {
      canvas = document.createElement("canvas");
      canvas.setAttribute("data-vectorai-fx-canvas", svgEl.id || "fx");
      canvas.style.imageRendering = "pixelated";
      canvas.style.width = svgEl.style.width || (svgEl.getAttribute("width") || "320") + "px";
      canvas.style.height = svgEl.style.height || (svgEl.getAttribute("height") || "320") + "px";
      svgEl.style.visibility = "hidden";
      svgEl.style.position = "absolute";
      svgEl.parentElement.insertBefore(canvas, svgEl.nextSibling);
    }
    canvas.width = cfg.virtualWidth;
    canvas.height = cfg.virtualHeight;
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    ctx.imageSmoothingEnabled = false;

    const xml = new XMLSerializer().serializeToString(svgEl);
    const img = new Image();
    return new Promise((resolve) => {
      img.onload = function () {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
        const data = ctx.getImageData(0, 0, canvas.width, canvas.height);
        processImageData(data, cfg);
        ctx.putImageData(data, 0, 0);
        resolve(canvas);
      };
      img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(xml);
    });
  }

  function applyToSelector(selector, opts) {
    // Applies ONLY to matching elements (leaves backgrounds, subtitles, UI, text untouched)
    const nodes = Array.from(document.querySelectorAll(selector || '[data-vectorai-fx="pixel"]'));
    return Promise.all(nodes.map((el) => applyToElement(el, opts)));
  }

  global.VectorAIPixelFX = {
    BAYER_2X2,
    BAYER_4X4,
    processImageData,
    applyToElement,
    applyToSelector,
  };
})(typeof window !== "undefined" ? window : globalThis);
