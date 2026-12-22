// Run read-only in the rendered document. Never embed this check in the article.
(() => {
  function hasBackground(element) {
    const style = getComputedStyle(element);
    const color = style.backgroundColor;
    const transparent = color === "transparent" || /^rgba\(.*?,\s*0\)$/.test(color);
    return style.backgroundImage !== "none" || !transparent;
  }

  // Computed sRGB only. Don't assume an opaque white page under an unknown layer.
  function rgb(value) {
    const match = /^rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)$/.exec(value);
    if (!match) return null;
    const channels = match.slice(1, 4).map(Number);
    const alpha = match[4] === undefined ? 1 : Number(match[4]);
    if (!channels.every(c => c >= 0 && c <= 255) || !(alpha >= 0 && alpha <= 1)) return null;
    return { channels, alpha };
  }

  function luminance(channels) {
    const [r, g, b] = channels.map(c => {
      const s = c / 255;
      return s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  }

  function measure(el) {
    const style = getComputedStyle(el);
    if (style.visibility !== "visible") return null;
    const ink = rgb(style.webkitTextFillColor || style.color);
    if (!ink) return { reason: "foreground" };
    if (!ink.alpha) return null;
    let base;
    for (let at = el; at; at = at.parentElement) {
      const layer = getComputedStyle(at);
      if (layer.opacity === "0" || layer.display === "none" || layer.contentVisibility === "hidden") return null;
      if (layer.opacity !== "1" || layer.filter !== "none" || layer.mixBlendMode !== "normal") {
        return { reason: "compositing" };
      }
      if (base) continue;
      const bg = rgb(layer.backgroundColor);
      if (layer.backgroundImage !== "none" || !bg || (bg.alpha > 0 && bg.alpha < 1)) {
        return { reason: "background" };
      }
      if (bg.alpha === 1) base = bg.channels;
    }
    if (!base) return { reason: "background" };
    const a = luminance(ink.channels.map((c, i) => ink.alpha * c + (1 - ink.alpha) * base[i]));
    const b = luminance(base);
    return { ratio: (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05) };
  }

  function checkContrast(blocks) {
    const result = { checked: 0, minimum: null, failures: 0, unknown: 0, hidden: 0, examples: [] };
    const range = document.createRange();
    blocks.forEach((block, index) => {
      const walker = document.createTreeWalker(block, NodeFilter.SHOW_TEXT);
      for (let node = walker.nextNode(); node; node = walker.nextNode()) {
        if (!node.nodeValue.trim()) continue;
        range.selectNodeContents(node);
        const visible = [...range.getClientRects()].some(r => r.width > 0 && r.height > 0);
        const el = node.parentElement;
        const reading = visible && measure(el);
        if (!reading) {
          result.hidden++;
          continue;
        }
        if (reading.reason) {
          result.unknown++;
        } else {
          result.checked++;
          const { ratio } = reading;
          result.minimum = result.minimum === null ? ratio : Math.min(result.minimum, ratio);
          if (ratio >= 4.5) continue;
          result.failures++;
        }
        if (result.examples.length < 10) {
          const token = [...el.classList].find(c => /^(hljs-[\w-]+|bc-[\da-f]{6})$/i.test(c)) || "code";
          result.examples.push({ block: index + 1, token, ...reading });
        }
      }
    });
    return result;
  }

  const bodies = [...document.querySelectorAll(".bc-note .bc-text")];
  if (!bodies.length) throw new Error("Book Club 본문을 찾지 못했습니다.");
  return bodies.map(body => {
    const inline = [...body.querySelectorAll("code")].filter(el => !el.closest("pre"));
    const concepts = [...body.querySelectorAll(":scope > p > strong.bc-concept")];
    const keypoints = [...body.querySelectorAll(":scope > p.bc-keypoint")];
    const blocks = [...body.querySelectorAll("pre > code")];
    return {
      inline: inline.length,
      inlineWithBackground: inline.filter(hasBackground).length,
      concepts: concepts.length,
      conceptsWithoutBackground: concepts.filter(el => !hasBackground(el)).length,
      keypointsWithBackground: keypoints.filter(el =>
        hasBackground(el) || [...el.querySelectorAll(":scope > strong")].some(hasBackground)
      ).length,
      blocks: blocks.length,
      codeContrast: checkContrast(blocks)
    };
  });
})();
