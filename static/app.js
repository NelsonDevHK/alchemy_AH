const strings = {
  en: {
    language: "Language", eyebrow: "AUCTION INTELLIGENCE / US", title: "The alchemy market",
    market: "Market", priceHistory: "PRICE HISTORY",
    selectItem: "Select an item", candles: "CANDLES", lowest: "Lowest / unit",
    listed: "Listed units", estimated: "Est. disappeared auctions / day", chartEmpty: "Select an item to see its price history.",
    noHistory: "No recorded history yet.", chartNote: "Daily candles use observed hourly minimum prices, not actual sales or intrahour highs and lows.",
    sellTools: "SELLING TOOLS", deposit: "Deposit calculator", depositDesc: "Estimated listing deposit for the selected item.",
    quantity: "Quantity", duration: "Duration", estimatedDeposit: "Estimated deposit",
    depositNote: "Alliance/Horde only. Rounding is unverified. Returned on sale; lost on expiry or cancellation.",
    overview: "MARKET OVERVIEW", heatmap: "Market heatmap",
    estimateNote: "HOT marks the top 10 by estimated disappeared auctions per day. Estimates include cancellations, not confirmed sales or item units.",
    credit: "Data by", disclaimer: "Not affiliated with Blizzard.", fontLicense: "Font license", search: "Search items or ID",
    all: "All", favorites: "Favorites", ingredients: "Ingredients", herb: "Herbs", potion: "Potions", elixir: "Elixirs", vial: "Vials", flask: "Flasks",
    sizeBy: "Size by", sizePrice: "Price", sizeActivity: "Estimated activity", sizeGainers: "Increase %", sizeLosers: "Decrease %", sizeEqual: "Equal",
    activity: "Est. disappeared auctions / day", hot: "HOT",
    addFavorite: "Add to favorites", removeFavorite: "Remove from favorites",
    storageError: "Favorites could not be saved in this browser", noFavorites: "No matching favorites. Right-click a tile or use its star to add one.",
    alchemy: "ALCHEMY", recipes: "Alchemy recipes", openRecipes: "Open recipes", closeRecipes: "Close recipes",
    recipeSearch: "Search recipes or ingredients", recipeLoading: "Loading recipes…", recipeEmpty: "No matching recipes.",
    recipePriceLoading: "Loading market prices…", recipePriceError: "Unable to load market prices",
    recipeFavoritesOnly: "Favorite recipes only", noFavoriteRecipes: "No matching favorite recipes. Use a recipe's star to add one.",
    recipeStorageError: "Recipe favorites could not be saved in this browser", recipeIdUnavailable: "Recipe ID unavailable",
    recipeError: "Unable to load recipes", recipeCount: "recipes", recipeYield: "Produces", recipeUpdated: "Price snapshot",
    recipeCost: "Ingredient cost", recipeSale: "Lowest listing value", recipeCut: "AH cut (5%)",
    recipeProfit: "Profit if sold", recipeDeposit2: "Deposit lost if unsold (2h)", recipeDeposit8: "Deposit lost if unsold (8h)",
    noResults: "No matching items.", noHouses: "No markets collected yet. Start the collector as described in the README.",
    loading: "Loading market...", lastUpdate: "Last item update", stale: "STALE", noCollectedPrice: "No collected price",
    runOk: "Last collection", runError: "Collection failed", sourceError: "Unable to load data",
    noDeposit: "Deposit unavailable for this market or item.", unknown: "Unknown", samples: "observations",
    snapshot: "Market snapshot", localTime: "local", pacificTime: "US Pacific",
  },
  "zh-Hant": {
    language: "語言", eyebrow: "拍賣市場情報 / 美服", title: "鍊金市場",
    market: "拍賣市場", priceHistory: "價格紀錄",
    selectItem: "選擇物品", candles: "日線蠟燭圖", lowest: "最低單價",
    listed: "上架數量", estimated: "每日估計消失拍賣數", chartEmpty: "選擇物品以查看價格紀錄。",
    noHistory: "尚無歷史紀錄。", chartNote: "日線根據每小時觀察到的最低價格計算，並非實際成交價或小時內最高及最低價。",
    sellTools: "出售工具", deposit: "押金計算機", depositDesc: "所選物品的預估上架押金。",
    quantity: "數量", duration: "上架時間", estimatedDeposit: "預估押金",
    depositNote: "僅適用聯盟／部落。捨入方式尚未驗證。售出退還；到期或取消則損失押金。",
    overview: "市場概覽", heatmap: "市場熱力圖",
    estimateNote: "熱門標記依每日估計消失拍賣數排名前十；估計包含取消的拍賣，並非確定成交或物品數量。",
    credit: "資料來源：", disclaimer: "本程式與 Blizzard 無關。", fontLicense: "字型授權", search: "搜尋物品或 ID",
    all: "全部", favorites: "最愛", ingredients: "材料", herb: "草藥", potion: "藥水", elixir: "藥劑", vial: "藥瓶", flask: "精煉藥劑",
    sizeBy: "大小依據", sizePrice: "價格", sizeActivity: "估計拍賣活躍度", sizeGainers: "上漲百分比", sizeLosers: "下跌百分比", sizeEqual: "相同大小",
    activity: "每日估計消失拍賣數", hot: "熱門",
    addFavorite: "加入最愛", removeFavorite: "移除最愛",
    storageError: "無法在此瀏覽器儲存最愛", noFavorites: "沒有符合的最愛。右鍵點擊物品或使用星號加入。",
    alchemy: "鍊金術", recipes: "鍊金術配方", openRecipes: "開啟配方", closeRecipes: "關閉配方",
    recipeSearch: "搜尋配方或材料", recipeLoading: "正在載入配方…", recipeEmpty: "沒有符合的配方。",
    recipePriceLoading: "正在載入市場價格…", recipePriceError: "無法載入市場價格",
    recipeFavoritesOnly: "只顯示最愛配方", noFavoriteRecipes: "沒有符合的最愛配方。使用配方的星號加入最愛。",
    recipeStorageError: "無法在此瀏覽器儲存最愛配方", recipeIdUnavailable: "配方 ID 不可用",
    recipeError: "無法載入配方", recipeCount: "個配方", recipeYield: "產量", recipeUpdated: "價格快照",
    recipeCost: "材料成本", recipeSale: "最低上架價值", recipeCut: "拍賣手續費（5%）",
    recipeProfit: "售出後利潤", recipeDeposit2: "未售出損失押金（2 小時）", recipeDeposit8: "未售出損失押金（8 小時）",
    noResults: "沒有符合的物品。", noHouses: "尚未收集市場資料，請依 README 啟動收集器。",
    loading: "正在載入市場...", lastUpdate: "物品最後更新", stale: "資料過期", noCollectedPrice: "尚無收集價格",
    runOk: "最後收集時間", runError: "收集失敗", sourceError: "無法載入資料",
    noDeposit: "此市場或物品無法計算押金。", unknown: "未知", samples: "筆觀察資料",
    snapshot: "市場快照", localTime: "本地時間", pacificTime: "美國太平洋時間",
  },
};
const $ = selector => document.querySelector(selector);
const language = new URLSearchParams(location.search).get("lang") === "zh-Hant" ? "zh-Hant" : "en";
const house = $("#house");
const search = $("#search");
const tiles = $("#tiles");
let houses = [];
let items = [];
let filter = "all";
let marketVersion = 0;
let recipeVersion = 0;
let recipes = [];
let recipeLoading = false;
let recipeError = "";
let recipePriceLoading = false;
let recipePriceError = "";
let recipeAsOf = null;
let recipeMarketPrices = new Map();
const recipeCache = new Map();
let lastRun = null;
let snapshotAt = null;
let statusError = "";
let loading = false;
let storageError = false;
let recipeStorageError = false;
let favorites = new Set();
let recipeFavorites = new Set();
try {
  const saved = JSON.parse(localStorage.getItem("forever-market-favorites") || "[]");
  if (!Array.isArray(saved) || !saved.every(Number.isSafeInteger)) throw new Error("Invalid favorites");
  favorites = new Set(saved);
} catch (error) {
  console.error("Unable to load favorites", error);
  storageError = true;
}
try {
  const saved = JSON.parse(localStorage.getItem("forever-market-recipe-favorites") || "[]");
  if (!Array.isArray(saved) || !saved.every(id => Number.isSafeInteger(id) && id > 0)) throw new Error("Invalid recipe favorites");
  recipeFavorites = new Set(saved);
} catch (error) {
  console.error("Unable to load recipe favorites", error);
  recipeStorageError = true;
}

const t = key => strings[language][key];
const displayName = item => item.name_zh || item.name;
const time = value => value ? `${new Date(value).toLocaleString(language)} (${t("localTime")}) · ${new Date(value).toLocaleString(language, {timeZone:"America/Los_Angeles", timeZoneName:"short"})} (${t("pacificTime")})` : t("unknown");

async function get(path) {
  const response = await fetch(path);
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || data.error || `HTTP ${response.status}`);
  return data;
}

function message() {
  let status = "";
  if (statusError) status = `${t("sourceError")}: ${statusError}`;
  else if (loading) status = t("loading");
  else if (!houses.length) status = t("noHouses");
  else if (lastRun) status = `${lastRun.status === "ok" ? t("runOk") : t("runError")}: ${time(lastRun.at)}${lastRun.message ? ` — ${lastRun.message}` : ""}`;
  $("#status").textContent = [snapshotAt ? `${t("snapshot")}: ${time(snapshotAt)}` : "", status, storageError ? t("storageError") : "",
    recipeStorageError ? t("recipeStorageError") : ""].filter(Boolean).join(" · ");
}

function renderFilters() {
  const container = $("#filters");
  container.replaceChildren();
  for (const category of ["all", "favorites", "ingredients", "herb", "potion", "elixir", "vial", "flask"]) {
    const button = document.createElement("button");
    button.textContent = t(category);
    button.className = category === filter ? "active" : "";
    button.setAttribute("aria-pressed", String(category === filter));
    button.addEventListener("click", () => { filter = category; renderFilters(); renderTiles(); });
    container.appendChild(button);
  }
}

function toggleFavorite(item, restoreFocus = false) {
  const next = new Set(favorites);
  if (next.has(item.id)) next.delete(item.id);
  else next.add(item.id);
  try {
    localStorage.setItem("forever-market-favorites", JSON.stringify([...next]));
    favorites = next;
    storageError = false;
  } catch (error) {
    console.error("Unable to save favorites", error);
    storageError = true;
  }
  message();
  renderTiles();
  if (restoreFocus) {
    const star = tiles.querySelector(`[data-item-id="${item.id}"] .favorite`);
    if (star) star.focus();
    else $("#filters button.active")?.focus();
  }
}

function sizeScore(item, mode) {
  if (mode === "price") return item.min_unit == null ? null : item.min_unit;
  if (mode === "activity") return activityScore(item);
  if (item.change_pct == null) return null;
  if (mode === "gainers") return item.change_pct > 0 ? item.change_pct : null;
  if (mode === "losers") return item.change_pct < 0 ? -item.change_pct : null;
  return null;
}

function activityScore(item) {
  return !item.unavailable && Number.isFinite(item.sold_per_day) && item.sold_per_day > 0 ? item.sold_per_day : null;
}

function renderTiles() {
  tiles.replaceChildren();
  const term = search.value.trim().toLocaleLowerCase();
  const matching = items.filter(item => (filter === "all" || (filter === "favorites" ? favorites.has(item.id) :
    filter === "ingredients" ? item.is_ingredient : item.category === filter)) &&
    (!term || item.name.toLocaleLowerCase().includes(term) || (item.name_zh || "").includes(term) || String(item.id) === term));
  const mode = $("#size-by").value;
  const hotRanks = new Map(items.filter(item => activityScore(item) != null)
    .sort((a, b) => activityScore(b) - activityScore(a) || a.id - b.id)
    .slice(0, 10).map((item, index) => [item.id, index + 1]));
  const scores = matching.map(item => sizeScore(item, mode)).filter(score => score != null && Number.isFinite(score) && score > 0).sort((a, b) => b - a);
  const varied = scores.length > 1 && scores[0] !== scores[scores.length - 1];
  if (mode !== "equal") matching.sort((a, b) => (sizeScore(b, mode) ?? -Infinity) - (sizeScore(a, mode) ?? -Infinity));
  $("#market-empty").textContent = matching.length ? "" : t(filter === "favorites" ? "noFavorites" : "noResults");
  for (const item of matching) {
    const card = document.createElement("div");
    card.dataset.itemId = item.id;
    const score = sizeScore(item, mode);
    const size = varied && score != null && score > 0 ? (score >= scores[Math.floor((scores.length - 1) * 0.1)] ? 3 : score >= scores[Math.floor((scores.length - 1) * 0.3)] ? 2 : 1) : 1;
    card.className = `tile-card size-${size}`;
    const button = document.createElement("button");
    button.type = "button";
    button.className = `tile ${item.change_pct == null ? "" : item.change_pct >= 0 ? "up" : "down"}`;
    const identity = document.createElement("span");
    identity.className = "tile-identity";
    const labels = document.createElement("span");
    labels.className = "item-labels";
    const name = document.createElement("span");
    name.className = "item-name";
    name.textContent = displayName(item);
    const english = document.createElement("span");
    english.className = "item-english";
    english.textContent = item.name_zh ? item.name : "";
    const price = document.createElement("strong");
    if (item.unavailable) price.textContent = t("noCollectedPrice");
    else marketCommon.renderMoney(price, item.min_unit);
    const change = document.createElement("small");
    change.textContent = item.change_pct == null ? "—" : `${item.change_pct > 0 ? "+" : ""}${item.change_pct.toFixed(1)}%`;
    labels.append(name, english);
    identity.append(marketCommon.icon(item.id), labels);
    button.append(identity, price, change);
    if (activityScore(item) != null) {
      const activity = document.createElement("small");
      activity.textContent = `${t("activity")}: ${item.sold_per_day.toLocaleString(language, {maximumFractionDigits:1})}`;
      button.appendChild(activity);
    }
    if (hotRanks.has(item.id)) {
      const hot = document.createElement("span");
      hot.className = "hot-tag";
      hot.textContent = `${t("hot")} #${hotRanks.get(item.id)}`;
      hot.title = t("estimateNote");
      button.appendChild(hot);
    }
    button.addEventListener("click", () => {
      location.href = `/history?${new URLSearchParams({house:house.value, item:item.id, lang:language})}`;
    });
    const star = document.createElement("button");
    star.type = "button";
    star.className = "favorite";
    star.textContent = favorites.has(item.id) ? "★" : "☆";
    star.setAttribute("aria-label", `${t(favorites.has(item.id) ? "removeFavorite" : "addFavorite")}: ${displayName(item)}`);
    star.setAttribute("aria-pressed", String(favorites.has(item.id)));
    star.addEventListener("click", () => toggleFavorite(item, true));
    card.addEventListener("contextmenu", event => { event.preventDefault(); toggleFavorite(item); });
    card.append(button, star);
    tiles.appendChild(card);
  }
}

function recipePrices(recipe) {
  const valid = value => Number.isSafeInteger(value) && value >= 0;
  const quantity = recipe.crafted_quantity;
  const cost = recipe.reagents.length && recipe.reagents.every(reagent =>
    valid(reagent.quantity) && reagent.quantity > 0 && valid(recipeMarketPrices.get(reagent.item_id)))
    ? recipe.reagents.reduce((sum, reagent) => sum + reagent.quantity * recipeMarketPrices.get(reagent.item_id), 0) : null;
  const unitPrice = recipe.item.auctionable === false ? null : recipeMarketPrices.get(recipe.item.item_id);
  const gross = valid(quantity) && quantity > 0 && valid(unitPrice) ? quantity * unitPrice : null;
  const selectedHouse = houses.find(entry => String(entry.key) === house.value);
  const supportedHouse = selectedHouse && ["Alliance", "Horde"].includes(selectedHouse.faction);
  const vendor = supportedHouse && recipe.item.auctionable !== false && valid(quantity) && quantity > 0 && valid(recipe.item.sell_price)
    ? quantity * recipe.item.sell_price : null;
  const safeCost = valid(cost) ? cost : null;
  const safeGross = valid(gross) ? gross : null;
  const safeVendor = valid(vendor) ? vendor : null;
  const cut = safeGross == null ? null : Math.floor(safeGross / 20);
  return {
    cost: safeCost, sale: safeGross, cut,
    profit: safeGross == null || safeCost == null ? null : safeGross - cut - safeCost,
    deposit2: safeVendor == null ? null : Math.max(1, Math.floor(safeVendor / 20)),
    deposit8: safeVendor == null ? null : Math.max(1, Math.floor(safeVendor / 5)),
  };
}

function toggleRecipeFavorite(recipe, restoreFocus = false) {
  const next = new Set(recipeFavorites);
  if (next.has(recipe.recipe_id)) next.delete(recipe.recipe_id);
  else next.add(recipe.recipe_id);
  try {
    localStorage.setItem("forever-market-recipe-favorites", JSON.stringify([...next]));
    recipeFavorites = next;
    recipeStorageError = false;
  } catch (error) {
    console.error("Unable to save recipe favorites", error);
    recipeStorageError = true;
  }
  message();
  renderRecipes();
  if (restoreFocus) {
    const star = $("#recipes").querySelector(`[data-recipe-id="${recipe.recipe_id}"] .recipe-favorite`);
    if (star) star.focus();
    else $("#recipe-favorites-only").focus();
  }
}

function recipeDisplayName(recipe, product) {
  const name = recipe.item.name_zh || product?.name_zh;
  if (name && /^transmute:/i.test(recipe.recipe_name)) {
    const input = /^transmute: .+ to .+$/i.test(recipe.recipe_name) && recipe.reagents.length === 1
      ? recipe.reagents[0].name_zh : null;
    return `轉化：${input ? `${input} → ` : ""}${name}`;
  }
  return name || recipe.item.name;
}

function renderRecipes() {
  const container = $("#recipes");
  container.replaceChildren();
  if (recipeLoading || recipeError) {
    $("#recipe-status").textContent = recipeLoading ? t("recipeLoading") : `${t("recipeError")}: ${recipeError}`;
    return;
  }
  const term = $("#recipe-search").value.trim().toLocaleLowerCase();
  const favoritesOnly = $("#recipe-favorites-only").checked;
  const names = new Map(items.map(item => [item.id, item]));
  const matching = recipes.filter(recipe => {
    const product = names.get(recipe.item.item_id);
    const searchable = [recipe.recipe_name, recipeDisplayName(recipe, product), recipe.item.name, recipe.item.name_zh, product?.name_zh,
      ...recipe.reagents.flatMap(reagent => [reagent.name, reagent.name_zh, names.get(reagent.item_id)?.name_zh])]
      .filter(Boolean).join(" ").toLocaleLowerCase();
    return (!favoritesOnly || recipeFavorites.has(recipe.recipe_id)) && (!term || searchable.includes(term));
  });
  const priceStatus = recipePriceLoading ? t("recipePriceLoading") :
    recipePriceError ? `${t("recipePriceError")}: ${recipePriceError}` :
    recipeAsOf ? `${t("recipeUpdated")}: ${time(recipeAsOf)}` : "";
  $("#recipe-status").textContent = [matching.length ? `${matching.length} ${t("recipeCount")}` :
    t(favoritesOnly ? "noFavoriteRecipes" : "recipeEmpty"), priceStatus].filter(Boolean).join(" · ");
  for (const recipe of matching) {
    const row = document.createElement("article");
    row.className = "recipe";
    const validId = Number.isSafeInteger(recipe.recipe_id) && recipe.recipe_id > 0;
    if (validId) row.dataset.recipeId = recipe.recipe_id;
    const product = names.get(recipe.item.item_id);
    const productZh = recipe.item.name_zh || product?.name_zh;
    const display = recipeDisplayName(recipe, product);
    const english = /^transmute:/i.test(recipe.recipe_name) ? recipe.recipe_name : recipe.item.name;
    const heading = document.createElement("div");
    heading.className = "recipe-product";
    heading.appendChild(marketCommon.icon(recipe.item.item_id));
    const labels = document.createElement("div");
    const title = document.createElement(product ? "a" : "strong");
    title.textContent = display;
    if (product) title.href = `/history?${new URLSearchParams({house:house.value, item:product.id, lang:language})}`;
    labels.appendChild(title);
    if (productZh) {
      const englishLabel = document.createElement("div");
      englishLabel.className = "item-english";
      englishLabel.textContent = english;
      labels.appendChild(englishLabel);
    }
    const yieldText = document.createElement("span");
    yieldText.className = "muted";
    yieldText.textContent = `${t("recipeYield")}: ${recipe.crafted_quantity}`;
    labels.appendChild(yieldText);
    heading.appendChild(labels);
    const ingredients = document.createElement("div");
    ingredients.className = "recipe-ingredients";
    for (const reagent of recipe.reagents) {
      const ingredient = document.createElement("span");
      const translated = reagent.name_zh || names.get(reagent.item_id)?.name_zh;
      const label = document.createElement("span");
      label.textContent = `${reagent.quantity} × ${translated || reagent.name}`;
      ingredient.append(marketCommon.icon(reagent.item_id), label);
      if (translated) ingredient.title = reagent.name;
      ingredients.appendChild(ingredient);
    }
    const prices = recipePrices(recipe);
    if (prices.profit != null && prices.profit < 0) row.classList.add("loss");
    const pricing = document.createElement("dl");
    pricing.className = "recipe-pricing";
    for (const [label, value] of [
      ["recipeCost", prices.cost], ["recipeSale", prices.sale], ["recipeCut", prices.cut],
      ["recipeProfit", prices.profit], ["recipeDeposit2", prices.deposit2], ["recipeDeposit8", prices.deposit8],
    ]) {
      const line = document.createElement("div");
      const term = document.createElement("dt");
      term.textContent = t(label);
      const amount = document.createElement("dd");
      if (label === "recipeProfit" && value != null && value < 0) amount.className = "negative-profit";
      marketCommon.renderMoney(amount, value);
      line.append(term, amount);
      pricing.appendChild(line);
    }
    const star = document.createElement("button");
    star.type = "button";
    star.className = "favorite recipe-favorite";
    star.disabled = !validId;
    star.textContent = recipeFavorites.has(recipe.recipe_id) ? "★" : "☆";
    star.setAttribute("aria-label", validId ? `${t(recipeFavorites.has(recipe.recipe_id) ? "removeFavorite" : "addFavorite")}: ${display}` : t("recipeIdUnavailable"));
    star.setAttribute("aria-pressed", String(recipeFavorites.has(recipe.recipe_id)));
    if (validId) {
      star.addEventListener("click", () => toggleRecipeFavorite(recipe, true));
      row.addEventListener("contextmenu", event => { event.preventDefault(); toggleRecipeFavorite(recipe); });
    } else {
      star.title = t("recipeIdUnavailable");
    }
    row.append(heading, star, ingredients, pricing);
    container.appendChild(row);
  }
}

async function loadRecipes() {
  const key = house.value;
  if (!key) return;
  const version = ++recipeVersion;
  const cached = recipeCache.get(key);
  if (cached && Date.now() - cached.at < 3600000) {
    recipes = cached.rows; recipeAsOf = cached.asOf; recipeMarketPrices = cached.prices;
    recipeLoading = false; recipeError = ""; recipePriceLoading = false; recipePriceError = ""; renderRecipes(); return;
  }
  recipes = []; recipeAsOf = null; recipeMarketPrices = new Map(); recipeLoading = true; recipeError = "";
  recipePriceLoading = false; recipePriceError = ""; renderRecipes();
  try {
    const data = await get("/api/recipes");
    if (version !== recipeVersion) return;
    if (!Array.isArray(data.rows) || !data.rows.every(row => row.item && Array.isArray(row.reagents))) {
      throw new Error("Invalid local recipe catalog");
    }
    const relevant = data.rows;
    recipes = relevant;
    recipeLoading = false;
    recipePriceLoading = true;
    renderRecipes();
    const ids = [...new Set(relevant.flatMap(row => [row.item.item_id, ...row.reagents.map(reagent => reagent.item_id)])
      .filter(id => Number.isSafeInteger(id) && id > 0))];
    const prices = new Map();
    let priceAsOf = null;
    let requested = false;
    for (let start = 0; start < ids.length; start += 100) {
      const batch = ids.slice(start, start + 100);
      let marketOffset = 0;
      let marketTotal;
      do {
        if (requested) await new Promise(resolve => setTimeout(resolve, 1200));
        if (version !== recipeVersion) return;
        const query = new URLSearchParams({ids:batch.join(","), limit:200, offset:marketOffset});
        const market = await get(`https://forever-ah.com/v1/houses/${encodeURIComponent(key)}/market?${query}`);
        requested = true;
        if (version !== recipeVersion) return;
        if (!Array.isArray(market.rows) || !Number.isInteger(market.total) || market.total < 0 ||
            marketOffset + market.rows.length > market.total || !market.as_of ||
            market.house?.house_key !== Number(key) || !Number.isFinite(Date.parse(market.as_of)) ||
            (priceAsOf && Date.parse(priceAsOf) !== Date.parse(market.as_of)) ||
            (!market.rows.length && marketOffset < market.total)) {
          throw new Error("Incomplete or inconsistent market price data");
        }
        priceAsOf = market.as_of;
        marketTotal = market.total;
        for (const entry of market.rows) {
          const current = entry.current;
          if (batch.includes(entry.item?.item_id) && current &&
              Date.parse(current.ts) === Date.parse(priceAsOf) &&
              Number.isSafeInteger(current.min_unit) && current.min_unit >= 0) {
            prices.set(entry.item.item_id, current.min_unit);
          }
        }
        marketOffset += market.rows.length;
      } while (marketOffset < marketTotal);
    }
    recipes = relevant;
    recipeAsOf = priceAsOf;
    recipeMarketPrices = prices;
    recipeCache.set(key, {at:Date.now(), asOf:priceAsOf, rows:recipes, prices});
  } catch (error) {
    if (version === recipeVersion) {
      if (recipeLoading) recipeError = error.message;
      else recipePriceError = error.message;
    }
  } finally {
    if (version === recipeVersion) { recipeLoading = false; recipePriceLoading = false; renderRecipes(); }
  }
}

async function loadMarket() {
  if (!house.value) return;
  const version = ++marketVersion;
  loading = true; statusError = ""; message();
  try {
    const data = await get(`/api/market?house=${encodeURIComponent(house.value)}`);
    if (version !== marketVersion) return;
    items = data.items;
    snapshotAt = data.snapshot_at;
    lastRun = data.last_run;
    renderTiles();
    loadRecipes();
  } catch (error) {
    if (version === marketVersion) { statusError = error.message; items = []; renderTiles(); renderRecipes(); }
  } finally {
    if (version === marketVersion) { loading = false; message(); }
  }
}

async function loadHouses() {
  try {
    const previousHouse = house.value || new URLSearchParams(location.search).get("house");
    houses = await get("/api/houses");
    house.replaceChildren();
    for (const item of houses) {
      const option = document.createElement("option");
      option.value = item.key;
      house.appendChild(option);
    }
    if (houses.some(item => String(item.key) === previousHouse)) house.value = previousHouse;
    renderHouseLabels();
    if (houses.length) await loadMarket();
    else message();
  } catch (error) { statusError = error.message; message(); }
}

function renderHouseLabels() {
  const zhNames = {"Normal": "普通", "Hardcore (unconfirmed)": "硬派（未確認）", "RP": "角色扮演",
    "RP-PvP": "角色扮演 PvP", "Alliance": "聯盟", "Horde": "部落", "Blackwater": "黑水"};
  for (const option of house.options) {
    const item = houses.find(entry => String(entry.key) === option.value);
    if (!item) continue;
    const ruleset = language === "zh-Hant" ? zhNames[item.ruleset] || item.ruleset : item.ruleset;
    const faction = language === "zh-Hant" ? zhNames[item.faction] || item.faction : item.faction;
    option.textContent = `${ruleset} · ${faction} (ID ${item.house_id})`;
  }
}

function setRecipeDrawer(open) {
  const drawer = $("#recipe-drawer");
  drawer.inert = !open;
  drawer.setAttribute("aria-hidden", String(!open));
  drawer.classList.toggle("open", open);
  const toggle = $("#recipe-toggle");
  toggle.setAttribute("aria-expanded", String(open));
  toggle.classList.toggle("drawer-open", open);
  updateRecipeToggle();
  if (open) $("#recipe-search").focus({preventScroll:true});
  else $("#recipe-toggle").focus({preventScroll:true});
}

function updateRecipeToggle() {
  const toggle = $("#recipe-toggle");
  const open = !$("#recipe-drawer").inert;
  const label = t(open ? "closeRecipes" : "openRecipes");
  toggle.textContent = open ? "›" : "‹";
  toggle.setAttribute("aria-label", label);
  toggle.title = label;
}

function setLanguage() {
  document.documentElement.lang = language;
  document.querySelectorAll("[data-i18n]").forEach(element => { element.textContent = t(element.dataset.i18n); });
  search.placeholder = t("search");
  search.setAttribute("aria-label", t("search"));
  $("#recipe-search").placeholder = t("recipeSearch");
  $("#recipe-search").setAttribute("aria-label", t("recipeSearch"));
  updateRecipeToggle(); renderHouseLabels(); message(); renderFilters(); renderTiles(); renderRecipes();
}

$("#recipe-toggle").addEventListener("click", () => setRecipeDrawer($("#recipe-drawer").inert));
$("#recipe-close").addEventListener("click", () => setRecipeDrawer(false));
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && !$("#recipe-drawer").inert) setRecipeDrawer(false);
});
house.addEventListener("change", () => {
  items = []; recipes = []; recipeAsOf = null; recipeMarketPrices = new Map(); lastRun = null; snapshotAt = null; recipeError = "";
  recipeLoading = false; recipePriceLoading = false; recipePriceError = "";
  ++recipeVersion;
  renderTiles(); renderRecipes();
  loadMarket();
});
search.addEventListener("input", renderTiles);
$("#size-by").addEventListener("change", renderTiles);
$("#recipe-search").addEventListener("input", renderRecipes);
$("#recipe-favorites-only").addEventListener("change", renderRecipes);
setLanguage();
loadHouses();
setInterval(loadHouses, 5 * 60 * 1000);
