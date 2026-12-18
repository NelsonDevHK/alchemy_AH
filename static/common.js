const marketCommon = (() => {
  const pending = new Map();
  const active = new Map();
  const loaded = new Set();
  const failed = new Set();
  let running = false;
  function reportCacheError(error) {
    console.error("Local icon cache error", error);
    const status = document.getElementById("icon-cache-status");
    status.hidden = false;
    status.textContent = "Local icon cache unavailable; loading missing icons from Forever AH.";
  }
  const cachedIcons = fetch("/api/icons").then(async response => {
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const ids = await response.json();
    if (!Array.isArray(ids) || !ids.every(Number.isSafeInteger)) throw new Error("Invalid icon cache index");
    return new Set(ids);
  }).catch(error => {
    reportCacheError(error);
    return new Set();
  });
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      observer.unobserve(entry.target);
      const box = entry.target;
      const id = Number(box.dataset.itemId);
      cachedIcons.then(ids => {
        if (!box.isConnected) return;
        if (ids.has(id)) showCachedIcon(box, id);
        else queueIcon(box, id);
      });
    }
  }, {rootMargin: "200px"});

  function showCachedIcon(box, id) {
    const img = document.createElement("img");
    img.alt = "";
    img.onload = () => {
      if (box.isConnected) { box.replaceChildren(img); box.title = ""; }
    };
    img.onerror = () => {
      reportCacheError(new Error(`Cached icon ${id} could not be loaded`));
      if (box.isConnected) queueIcon(box, id);
    };
    img.src = `/api/icons/${id}`;
  }

  function showIcon(box, id) {
    const img = document.createElement("img");
    img.crossOrigin = "anonymous";
    img.alt = "";
    img.src = `https://forever-ah.com/v1/items/${id}/icon`;
    box.replaceChildren(img);
    box.title = "";
  }

  function queueIcon(box, id) {
    if (loaded.has(id)) { showIcon(box, id); return; }
    if (failed.has(id)) { box.title = "Item icon unavailable"; return; }
    if (active.has(id)) { active.get(id).add(box); return; }
    if (!pending.has(id)) pending.set(id, new Set());
    pending.get(id).add(box);
    if (!running) { running = true; setTimeout(loadNext, 1200); }
  }

  function loadNext() {
    const next = pending.entries().next();
    if (next.done) { running = false; return; }
    const [id, boxes] = next.value;
    pending.delete(id);
    if (![...boxes].some(box => box.isConnected)) { loadNext(); return; }
    active.set(id, boxes);
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => {
      loaded.add(id);
      active.delete(id);
      for (const box of boxes) if (box.isConnected) showIcon(box, id);
    };
    img.onerror = () => {
      failed.add(id);
      active.delete(id);
      for (const box of boxes) if (box.isConnected) box.title = "Item icon unavailable";
    };
    img.src = `https://forever-ah.com/v1/items/${id}/icon`;
    setTimeout(loadNext, 1200);
  }

  function icon(id) {
    const box = document.createElement("span");
    box.className = "item-icon";
    box.dataset.itemId = id;
    box.textContent = "✦";
    box.title = "Loading item icon";
    box.setAttribute("aria-hidden", "true");
    observer.observe(box);
    return box;
  }

  function moneyText(copper) {
    if (copper == null) return "—";
    const amount = Math.abs(copper);
    return `${copper < 0 ? "-" : ""}${Math.floor(amount / 10000)}g ${Math.floor(amount % 10000 / 100)}s ${amount % 100}c`;
  }

  function renderMoney(element, copper) {
    element.replaceChildren();
    element.removeAttribute("aria-label");
    if (copper == null) { element.textContent = "—"; return; }
    const accessible = document.createElement("span");
    accessible.className = "sr-only";
    accessible.textContent = moneyText(copper);
    element.appendChild(accessible);
    const value = Math.abs(copper);
    if (copper < 0) {
      const sign = document.createElement("span");
      sign.setAttribute("aria-hidden", "true");
      sign.textContent = "−";
      element.appendChild(sign);
    }
    for (const [amount, kind] of [[Math.floor(value / 10000), "gold"], [Math.floor(value % 10000 / 100), "silver"], [value % 100, "copper"]]) {
      const part = document.createElement("span");
      part.className = "coin-amount";
      part.setAttribute("aria-hidden", "true");
      const symbol = document.createElement("span");
      symbol.className = `coin ${kind}`;
      part.append(document.createTextNode(String(amount)), symbol);
      element.appendChild(part);
    }
  }

  return {icon, moneyText, renderMoney};
})();
