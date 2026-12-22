const strings = {
  en: {
    language: "Language", eyebrow: "AUCTION INTELLIGENCE / US", title: "The alchemy market",
    marketName: "US PvP Alliance · ID 110", priceHistory: "PRICE HISTORY",
    selectItem: "Select an item", candles: "CANDLES", lowest: "Lowest / unit",
    listed: "Listed units", estimated: "Est. disappeared auctions / day", chartEmpty: "Select an item to see its price history.",
    noHistory: "No recorded history yet.", chartNote: "Daily candles use observed hourly minimum prices, not actual sales or intrahour highs and lows.",
    sellTools: "SELLING TOOLS", deposit: "Deposit calculator", depositDesc: "Estimated listing deposit for the selected item.",
    quantity: "Quantity", duration: "Duration", estimatedDeposit: "Estimated deposit",
    depositNote: "Alliance/Horde only. Rounding is unverified. Returned on sale; lost on expiry or cancellation.",
    overview: "MARKET OVERVIEW", heatmap: "Market heatmap",
    changeNote: "Daily change compares the lowest listing with yesterday's last recorded price, or today's first if unavailable (US Pacific). Green rises; red falls; neutral is unchanged or unavailable.",
    estimateNote: "HOT marks the top 10 by estimated disappeared auctions per day. Estimates include cancellations, not confirmed sales or item units.",
    credit: "Data by", disclaimer: "Not affiliated with Blizzard.", fontLicense: "Font license", search: "Search items or ID",
    all: "All", favorites: "Favorites", ingredients: "Ingredients", herb: "Herbs", potion: "Potions", elixir: "Elixirs", vial: "Vials", flask: "Flasks",
    sizeBy: "Size by", sizePrice: "Price", sizeActivity: "Estimated activity", sizeGainers: "Increase %", sizeLosers: "Decrease %", sizeEqual: "Equal",
    activity: "Est. disappeared auctions / day", hot: "HOT",
    addFavorite: "Add to favorites", removeFavorite: "Remove from favorites",
    storageError: "Favorites could not be saved in this browser", backupError: "Favorites backup unavailable in this browser", noFavorites: "No matching favorites. Right-click a tile or use its star to add one.",
    alchemy: "ALCHEMY", recipes: "Alchemy recipes", openRecipes: "Open recipes", closeRecipes: "Close recipes",
    recipeSearch: "Search recipes or ingredients", recipeLoading: "Loading recipes…", recipeEmpty: "No matching recipes.",
    recipeFavoritesOnly: "Favorite recipes only", noFavoriteRecipes: "No matching favorite recipes. Use a recipe's star to add one.",
    recipeStorageError: "Recipe favorites could not be saved in this browser", recipeIdUnavailable: "Recipe ID unavailable",
    recipeError: "Unable to load recipes", recipeCount: "recipes", recipeYield: "Produces", recipeUpdated: "Price snapshot",
    recipeCost: "Ingredient cost", recipeSale: "Lowest listing value", recipeCut: "AH cut (5%)",
    recipeProfit: "Profit if sold", recipeDeposit2: "Deposit lost if unsold (2h)", recipeDeposit8: "Deposit lost if unsold (8h)",
    noResults: "No matching items.", noHouses: "US PvP Alliance (ID 110) has not been collected. Start the collector as described in the README.",
    loading: "Loading market...", lastUpdate: "Last item update", stale: "STALE", noCollectedPrice: "No collected price",
    marketValue: "14-day market value", currentAverage: "Current average / unit", age: "Age", minutes: "min", hours: "h", days: "d", dailyChange: "Daily change",
    marketValueNote: "Current average is quantity-weighted without removing outliers. Forever AH's 14-day market value uses daily 10th-percentile prices and is unavailable from Blizzard; neither is Booty Bay Broker's filtered value.",
    runOk: "Last collection", runError: "Collection failed", sourceError: "Unable to load data",
    noDeposit: "Deposit unavailable for this market or item.", unknown: "Unknown", samples: "observations",
    snapshot: "Market snapshot", localTime: "local", pacificTime: "US Pacific",
    refresh: "Refresh market", refreshOffline: "Collector offline. Start the collector to refresh.",
    refreshRunning: "Refreshing market…", refreshQueued: "Refresh queued…", refreshWait: "Next refresh in",
    refreshReady: "Automatic checks follow the provider's hourly snapshot with a 3-minute buffer; late or failed checks retry every 5 minutes. Manual refresh: once every 2 minutes.",
    refreshError: "Refresh failed",
  },
  "zh-Hant": {
    language: "語言", eyebrow: "拍賣市場情報 / 美服", title: "鍊金市場",
    marketName: "美服 PvP 聯盟 · ID 110", priceHistory: "價格紀錄",
    selectItem: "選擇物品", candles: "日線蠟燭圖", lowest: "最低單價",
    listed: "上架數量", estimated: "每日估計消失拍賣數", chartEmpty: "選擇物品以查看價格紀錄。",
    noHistory: "尚無歷史紀錄。", chartNote: "日線根據每小時觀察到的最低價格計算，並非實際成交價或小時內最高及最低價。",
    sellTools: "出售工具", deposit: "押金計算機", depositDesc: "所選物品的預估上架押金。",
    quantity: "數量", duration: "上架時間", estimatedDeposit: "預估押金",
    depositNote: "僅適用聯盟／部落。捨入方式尚未驗證。售出退還；到期或取消則損失押金。",
    overview: "市場概覽", heatmap: "市場熱力圖",
    changeNote: "每日變動比較最低上架價與昨日最後紀錄，若無則比較今日第一筆紀錄（美國太平洋時間）。綠色為上漲，紅色為下跌，中性色為持平或無資料。",
    estimateNote: "熱門標記依每日估計消失拍賣數排名前十；估計包含取消的拍賣，並非確定成交或物品數量。",
    credit: "資料來源：", disclaimer: "本程式與 Blizzard 無關。", fontLicense: "字型授權", search: "搜尋物品或 ID",
    all: "全部", favorites: "最愛", ingredients: "材料", herb: "草藥", potion: "藥水", elixir: "藥劑", vial: "藥瓶", flask: "精煉藥劑",
    sizeBy: "大小依據", sizePrice: "價格", sizeActivity: "估計拍賣活躍度", sizeGainers: "上漲百分比", sizeLosers: "下跌百分比", sizeEqual: "相同大小",
    activity: "每日估計消失拍賣數", hot: "熱門",
    addFavorite: "加入最愛", removeFavorite: "移除最愛",
    storageError: "無法在此瀏覽器儲存最愛", backupError: "此瀏覽器無法備份最愛", noFavorites: "沒有符合的最愛。右鍵點擊物品或使用星號加入。",
    alchemy: "鍊金術", recipes: "鍊金術配方", openRecipes: "開啟配方", closeRecipes: "關閉配方",
    recipeSearch: "搜尋配方或材料", recipeLoading: "正在載入配方…", recipeEmpty: "沒有符合的配方。",
    recipeFavoritesOnly: "只顯示最愛配方", noFavoriteRecipes: "沒有符合的最愛配方。使用配方的星號加入最愛。",
    recipeStorageError: "無法在此瀏覽器儲存最愛配方", recipeIdUnavailable: "配方 ID 不可用",
    recipeError: "無法載入配方", recipeCount: "個配方", recipeYield: "產量", recipeUpdated: "價格快照",
    recipeCost: "材料成本", recipeSale: "最低上架價值", recipeCut: "拍賣手續費（5%）",
    recipeProfit: "售出後利潤", recipeDeposit2: "未售出損失押金（2 小時）", recipeDeposit8: "未售出損失押金（8 小時）",
    noResults: "沒有符合的物品。", noHouses: "尚未收集美服 PvP 聯盟（ID 110）的市場資料，請依 README 啟動收集器。",
    loading: "正在載入市場...", lastUpdate: "物品最後更新", stale: "資料過期", noCollectedPrice: "尚無收集價格",
    marketValue: "14 日市場價值", currentAverage: "目前平均單價", age: "資料時間", minutes: "分", hours: "小時", days: "日", dailyChange: "每日變動",
    marketValueNote: "目前平均單價按數量加權，不排除離群值。Forever AH 的 14 日市場價值使用每日第 10 百分位價格；Blizzard 未提供。兩者都不同於 Booty Bay Broker 的過濾價值。",
    runOk: "最後收集時間", runError: "收集失敗", sourceError: "無法載入資料",
    noDeposit: "此市場或物品無法計算押金。", unknown: "未知", samples: "筆觀察資料",
    snapshot: "市場快照", localTime: "本地時間", pacificTime: "美國太平洋時間",
    refresh: "更新市場", refreshOffline: "收集器離線，請啟動收集器以更新。",
    refreshRunning: "正在更新市場…", refreshQueued: "更新已排隊…", refreshWait: "下次可更新時間",
    refreshReady: "自動檢查會依供應商每小時快照延後 3 分鐘；延遲或失敗時每 5 分鐘重試。手動更新最少相隔 2 分鐘。",
    refreshError: "更新失敗",
  },
};
const $ = selector => document.querySelector(selector);
const language = new URLSearchParams(location.search).get("lang") === "zh-Hant" ? "zh-Hant" : "en";
const search = $("#search");
const tiles = $("#tiles");
let houses = [];
let houseKey = "";
let items = [];
let filter = "all";
let marketVersion = 0;
let recipeVersion = 0;
let recipes = [];
let recipeLoading = false;
let recipeError = "";
let recipeMarketPrices = new Map();
let recipeCatalog = null;
let lastRun = null;
let snapshotAt = null;
let statusError = "";
let loading = false;
let storageError = false;
let recipeStorageError = false;
let refreshRequesting = false;
let refreshPollVersion = 0;
const refreshFinished = new Map();
const itemFavoritesKey = "forever-market-favorites";
const recipeFavoritesKey = "forever-market-recipe-favorites";
const favoriteBackupErrors = new Set();
const validItemFavorite = Number.isSafeInteger;
const validRecipeFavorite = id => Number.isSafeInteger(id) && id > 0;

function parseFavorites(raw, valid) {
  const saved = JSON.parse(raw);
  if (!Array.isArray(saved) || !saved.every(valid)) throw new Error("Invalid favorites");
  return new Set(saved);
}

function favoriteBackupName(key) {
  return `${key}-backup-${location.protocol === "https:" ? "https" : "http"}-${location.port || "default"}`;
}

function favoriteBackup(key) {
  const name = `${favoriteBackupName(key)}=`;
  const entry = document.cookie.split(/;\s*/).find(part => part.startsWith(name));
  return entry ? decodeURIComponent(entry.slice(name.length)) : null;
}

function saveFavoriteBackup(key, value) {
  try {
    const name = favoriteBackupName(key);
    const encoded = encodeURIComponent(value);
    const secure = location.protocol === "https:" ? "; Secure" : "";
    if (`${name}=${encoded}`.length > 3800) {
      document.cookie = `${name}=; Max-Age=0; Path=/; SameSite=Strict${secure}`;
      throw new Error("Favorites backup exceeds cookie size limit");
    }
    document.cookie = `${name}=${encoded}; Max-Age=86400; Path=/; SameSite=Strict${secure}`;
    if (favoriteBackup(key) !== value) throw new Error("Favorites backup cookie was not saved");
    favoriteBackupErrors.delete(key);
  } catch (error) {
    console.error("Unable to save favorites backup", error);
    favoriteBackupErrors.add(key);
  }
}

function loadFavorites(key, valid) {
  const stored = localStorage.getItem(key);
  const backup = stored === null ? favoriteBackup(key) : null;
  const value = stored ?? backup ?? "[]";
  const result = parseFavorites(value, valid);
  if (stored === null && backup !== null) localStorage.setItem(key, value);
  if (stored !== null || backup !== null) saveFavoriteBackup(key, value);
  return result;
}

let favorites = new Set();
let recipeFavorites = new Set();
try {
  favorites = loadFavorites(itemFavoritesKey, validItemFavorite);
} catch (error) {
  console.error("Unable to load favorites", error);
  storageError = true;
}
try {
  recipeFavorites = loadFavorites(recipeFavoritesKey, validRecipeFavorite);
} catch (error) {
  console.error("Unable to load recipe favorites", error);
  recipeStorageError = true;
}

const t = key => strings[language][key];
const displayName = item => item.name_zh || item.name;
const time = value => value ? `${new Date(value).toLocaleString(language)} (${t("localTime")}) · ${new Date(value).toLocaleString(language, {timeZone:"America/Los_Angeles", timeZoneName:"short"})} (${t("pacificTime")})` : t("unknown");

function observationAge(value) {
  const timestamp = Date.parse(value);
  if (!Number.isFinite(timestamp) || timestamp > Date.now()) return "—";
  const minutes = Math.floor((Date.now() - timestamp) / 60000);
  if (minutes < 60) return `${minutes} ${t("minutes")}`;
  if (minutes < 1440) return `${Math.floor(minutes / 60)} ${t("hours")}`;
  return `${Math.floor(minutes / 1440)} ${t("days")}`;
}

async function get(path, options = {}) {
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || data.error || `HTTP ${response.status}`);
  return data;
}

async function pollRefresh() {
  const key = houseKey;
  if (!key) return;
  const version = ++refreshPollVersion;
  try {
    const state = await get(`/api/refresh/${encodeURIComponent(key)}`, {cache:"no-store"});
    if (version !== refreshPollVersion || key !== houseKey) return;
    const previous = refreshFinished.get(key);
    refreshFinished.set(key, state.finished_at);
    if (previous !== undefined && state.finished_at != null && state.finished_at !== previous) {
      loadMarket();
    }
    $("#refresh-market").disabled = refreshRequesting || !state.online || state.running || state.pending || state.retry_after > 0;
    $("#refresh-status").textContent = !state.online ? t("refreshOffline") :
      state.running ? t("refreshRunning") : state.pending ? t("refreshQueued") :
      state.retry_after ? `${t("refreshWait")}: ${state.retry_after}s` : t("refreshReady");
  } catch (error) {
    if (version === refreshPollVersion && key === houseKey) {
      $("#refresh-market").disabled = true;
      $("#refresh-status").textContent = `${t("refreshError")}: ${error.message}`;
    }
  }
}

async function requestMarketRefresh() {
  const key = houseKey;
  if (!key || refreshRequesting) return;
  refreshRequesting = true;
  $("#refresh-market").disabled = true;
  try {
    const response = await fetch(`/api/refresh/${encodeURIComponent(key)}`, {
      method:"POST", headers:{"X-Requested-With":"XMLHttpRequest"},
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
    $("#refresh-status").textContent = t("refreshQueued");
    refreshRequesting = false;
    await pollRefresh();
  } catch (error) {
    refreshRequesting = false;
    if (key === houseKey) $("#refresh-status").textContent = `${t("refreshError")}: ${error.message}`;
  }
}

function message() {
  let status = "";
  if (statusError) status = `${t("sourceError")}: ${statusError}`;
  else if (loading) status = t("loading");
  else if (!houses.length) status = t("noHouses");
  else if (lastRun) status = `${lastRun.status === "ok" ? t("runOk") : t("runError")}: ${time(lastRun.at)}${lastRun.message ? ` — ${lastRun.message}` : ""}`;
  $("#status").textContent = [snapshotAt ? `${t("snapshot")}: ${time(snapshotAt)}` : "", status, storageError ? t("storageError") : "",
    recipeStorageError ? t("recipeStorageError") : "", favoriteBackupErrors.size ? t("backupError") : ""].filter(Boolean).join(" · ");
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
  try {
    const next = parseFavorites(localStorage.getItem(itemFavoritesKey) ?? "[]", validItemFavorite);
    if (next.has(item.id)) next.delete(item.id);
    else next.add(item.id);
    const value = JSON.stringify([...next]);
    localStorage.setItem(itemFavoritesKey, value);
    favorites = next;
    storageError = false;
    saveFavoriteBackup(itemFavoritesKey, value);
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
    button.className = `tile ${item.change_pct == null || item.change_pct === 0 ? "" : item.change_pct > 0 ? "up" : "down"}`;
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
    change.textContent = `${t("dailyChange")}: ${item.change_pct == null ? "—" : `${item.change_pct > 0 ? "+" : ""}${item.change_pct.toFixed(1)}%`}`;
    const marketValue = document.createElement("small");
    marketValue.append(`${t("marketValue")}: `);
    const marketAmount = document.createElement("span");
    marketCommon.renderMoney(marketAmount, item.market_value);
    marketValue.appendChild(marketAmount);
    const average = document.createElement("small");
    average.append(`${t("currentAverage")}: `);
    const averageAmount = document.createElement("span");
    marketCommon.renderMoney(averageAmount, item.mean_unit);
    average.appendChild(averageAmount);
    const quantity = document.createElement("small");
    quantity.textContent = `${t("listed")}: ${item.quantity == null ? "—" : item.quantity.toLocaleString(language)}`;
    const age = document.createElement("small");
    age.textContent = `${t("age")}: ${item.observed_at ? observationAge(item.observed_at) : "—"}`;
    if (item.observed_at) age.title = time(item.observed_at);
    labels.append(name, english);
    identity.append(marketCommon.icon(item.id), labels);
    button.append(identity, price, marketValue, average, quantity, age, change);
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
      location.href = `/history?${new URLSearchParams({house:houseKey, item:item.id, lang:language})}`;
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
  const selectedHouse = houses.find(entry => String(entry.key) === houseKey);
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
  try {
    const next = parseFavorites(localStorage.getItem(recipeFavoritesKey) ?? "[]", validRecipeFavorite);
    if (next.has(recipe.recipe_id)) next.delete(recipe.recipe_id);
    else next.add(recipe.recipe_id);
    const value = JSON.stringify([...next]);
    localStorage.setItem(recipeFavoritesKey, value);
    recipeFavorites = next;
    recipeStorageError = false;
    saveFavoriteBackup(recipeFavoritesKey, value);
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

window.addEventListener("storage", event => {
  if (event.key !== itemFavoritesKey && event.key !== recipeFavoritesKey) return;
  try {
    if (event.key === itemFavoritesKey) {
      favorites = parseFavorites(localStorage.getItem(itemFavoritesKey) ?? "[]", validItemFavorite);
      storageError = false;
      renderTiles();
    } else {
      recipeFavorites = parseFavorites(localStorage.getItem(recipeFavoritesKey) ?? "[]", validRecipeFavorite);
      recipeStorageError = false;
      renderRecipes();
    }
  } catch (error) {
    console.error("Unable to sync favorites", error);
    if (event.key === itemFavoritesKey) storageError = true;
    else recipeStorageError = true;
  }
  message();
});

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
  const priceStatus = snapshotAt ? `${t("recipeUpdated")}: ${time(snapshotAt)}` : "";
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
    if (product) title.href = `/history?${new URLSearchParams({house:houseKey, item:product.id, lang:language})}`;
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
  const key = houseKey;
  if (!key) return;
  const version = ++recipeVersion;
  if (recipeCatalog) {
    recipes = recipeCatalog;
    recipeLoading = false;
    recipeError = "";
    renderRecipes();
    return;
  }
  recipes = []; recipeLoading = true; recipeError = ""; renderRecipes();
  try {
    const data = await get("/api/recipes");
    if (version !== recipeVersion) return;
    if (!Array.isArray(data.rows) || !data.rows.every(row => row.item && Array.isArray(row.reagents))) {
      throw new Error("Invalid local recipe catalog");
    }
    recipeCatalog = data.rows;
    recipes = recipeCatalog;
  } catch (error) {
    if (version === recipeVersion) recipeError = error.message;
  } finally {
    if (version === recipeVersion) { recipeLoading = false; renderRecipes(); }
  }
}

async function loadMarket() {
  if (!houseKey) return;
  const version = ++marketVersion;
  loading = true; statusError = ""; message();
  try {
    const data = await get(`/api/market?house=${encodeURIComponent(houseKey)}`, {cache:"no-store"});
    if (version !== marketVersion) return;
    if (!Array.isArray(data.items) || !data.recipe_prices || typeof data.recipe_prices !== "object" ||
        Array.isArray(data.recipe_prices)) throw new Error("Invalid market prices");
    const priceEntries = Object.entries(data.recipe_prices);
    if (!priceEntries.every(([id, price]) => /^[1-9]\d*$/.test(id) && Number.isSafeInteger(Number(id)) &&
        Number.isSafeInteger(price) && price >= 0)) throw new Error("Invalid market prices");
    items = data.items;
    snapshotAt = data.snapshot_at;
    recipeMarketPrices = new Map(priceEntries.map(([id, price]) => [Number(id), price]));
    lastRun = data.last_run;
    renderTiles();
    loadRecipes();
  } catch (error) {
    if (version === marketVersion) {
      statusError = error.message; items = []; snapshotAt = null; recipeMarketPrices = new Map();
      renderTiles(); renderRecipes();
    }
  } finally {
    if (version === marketVersion) { loading = false; message(); }
  }
}

async function loadHouses() {
  try {
    const available = await get("/api/houses");
    houses = available.filter(item => item.key === 2 && item.house_id === 110);
    houseKey = houses.length ? String(houses[0].key) : "";
    if (houseKey) {
      await loadMarket();
      pollRefresh();
    } else {
      ++marketVersion; ++recipeVersion; ++refreshPollVersion;
      items = []; recipes = []; recipeMarketPrices = new Map(); lastRun = null; snapshotAt = null;
      loading = false; recipeLoading = false; statusError = ""; recipeError = "";
      $("#refresh-market").disabled = true;
      $("#refresh-status").textContent = "";
      renderTiles(); renderRecipes(); message();
    }
  } catch (error) { statusError = error.message; message(); }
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
  updateRecipeToggle(); message(); renderFilters(); renderTiles(); renderRecipes();
}

$("#recipe-toggle").addEventListener("click", () => setRecipeDrawer($("#recipe-drawer").inert));
$("#recipe-close").addEventListener("click", () => setRecipeDrawer(false));
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && !$("#recipe-drawer").inert) setRecipeDrawer(false);
});
$("#refresh-market").addEventListener("click", requestMarketRefresh);
search.addEventListener("input", renderTiles);
$("#size-by").addEventListener("change", renderTiles);
$("#recipe-search").addEventListener("input", renderRecipes);
$("#recipe-favorites-only").addEventListener("change", renderRecipes);
setLanguage();
loadHouses();
setInterval(loadHouses, 5 * 60 * 1000);
setInterval(pollRefresh, 5 * 1000);
