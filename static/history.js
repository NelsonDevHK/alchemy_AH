const text = {
  en: {language:"Language", history:"PRICE HISTORY", priceHistory:"Price history", candles:"CANDLES",
    lowest:"Lowest / unit", listed:"Listed units", estimated:"Est. auctions / day",
    chartNote:"Daily candles use observed hourly minimum prices, not actual sales or intrahour highs and lows.",
    sellTools:"SELLING TOOLS", deposit:"Deposit calculator", depositDesc:"Estimated listing deposit for the selected item.",
    quantity:"Quantity", duration:"Duration", estimatedDeposit:"Estimated deposit",
    depositNote:"Alliance/Horde only. Rounding is unverified. Returned on sale; lost on expiry or cancellation.",
    credit:"Data by", disclaimer:"Not affiliated with Blizzard.", fontLicense:"Font license", back:"← Back to market", noHistory:"No recorded history yet.",
    error:"Unable to load data", noDeposit:"Deposit unavailable", lastUpdate:"Last item update", samples:"observations",
    stale:"STALE", unlisted:"No current collected price; this item may be unlisted or not yet collected. Showing stored history."},
  "zh-Hant": {language:"語言", history:"價格紀錄", priceHistory:"價格紀錄", candles:"日線蠟燭圖",
    lowest:"最低單價", listed:"上架數量", estimated:"估計每日成交拍賣數",
    chartNote:"日線根據每小時觀察到的最低價格計算，並非實際成交價或小時內最高及最低價。",
    sellTools:"出售工具", deposit:"押金計算機", depositDesc:"所選物品的預估上架押金。",
    quantity:"數量", duration:"上架時間", estimatedDeposit:"預估押金",
    depositNote:"僅適用聯盟／部落。捨入方式尚未驗證。售出退還；到期或取消則損失押金。",
    credit:"資料來源：", disclaimer:"本程式與 Blizzard 無關。", fontLicense:"字型授權", back:"← 返回市場", noHistory:"尚無歷史紀錄。",
    error:"無法載入資料", noDeposit:"無法計算押金", lastUpdate:"物品最後更新", samples:"筆觀察資料",
    stale:"資料過期", unlisted:"尚無目前收集的價格；此物品可能未上架或尚未收集。顯示已儲存的歷史紀錄。"},
};
const $ = selector => document.querySelector(selector);
const language = $("#language");
const params = new URLSearchParams(location.search);
const houseKey = Number(params.get("house"));
const itemId = Number(params.get("item"));
const svg = $("#chart");
let item = null;
let currentHouse = null;
let unlisted = false;
let candles = [];
let depositVersion = 0;
language.value = params.get("lang") === "zh-Hant" ? "zh-Hant" : "en";
const t = key => text[language.value][key];

async function get(path) {
  const response = await fetch(path);
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
  return data;
}

function svgElement(tag, attributes) {
  const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
  svg.appendChild(element);
  return element;
}

function renderChart() {
  svg.replaceChildren();
  $("#chart-empty").textContent = t("noHistory");
  $("#chart-empty").hidden = candles.length > 0;
  if (!candles.length) return;
  const min = Math.min(...candles.map(c => c.low));
  const max = Math.max(...candles.map(c => c.high));
  const spread = max - min || 1;
  const firstDay = Date.parse(`${candles[0].date}T00:00:00Z`);
  const lastDay = Date.parse(`${candles[candles.length - 1].date}T00:00:00Z`);
  const days = Math.round((lastDay - firstDay) / 86400000) + 1;
  const width = 840 / days;
  const y = value => 240 - (value - min) / spread * 200;
  candles.forEach(candle => {
    const day = Math.round((Date.parse(`${candle.date}T00:00:00Z`) - firstDay) / 86400000);
    const x = 30 + width * (day + 0.5);
    const color = candle.close >= candle.open ? "#3af5e2" : "#f05c64";
    svgElement("line", {x1:x, x2:x, y1:y(candle.high), y2:y(candle.low), stroke:color, "stroke-width":2});
    const rect = svgElement("rect", {x:x - Math.min(width * 0.3, 10), y:Math.min(y(candle.open), y(candle.close)),
      width:Math.min(width * 0.6, 20), height:Math.max(2, Math.abs(y(candle.open) - y(candle.close))), fill:color, rx:2});
    const title = document.createElementNS("http://www.w3.org/2000/svg", "title");
    const money = marketCommon.moneyText;
    title.textContent = `${candle.date} UTC · O ${money(candle.open)} H ${money(candle.high)} L ${money(candle.low)} C ${money(candle.close)} · ${candle.samples} ${t("samples")}`;
    rect.appendChild(title);
  });
  const start = svgElement("text", {x:30, y:275, fill:"#89a7a5", "font-size":12});
  start.textContent = candles[0].date;
  if (candles.length > 1) {
    const end = svgElement("text", {x:870, y:275, fill:"#89a7a5", "font-size":12, "text-anchor":"end"});
    end.textContent = candles[candles.length - 1].date;
  }
}

async function calculateDeposit() {
  const version = ++depositVersion;
  $("#deposit-result").textContent = "—";
  if (!item || !currentHouse) return;
  const quantity = Number($("#quantity").value);
  if (!Number.isInteger(quantity) || quantity < 1 || quantity > 1000000) {
    $("#deposit-result").textContent = t("noDeposit"); return;
  }
  try {
    const query = new URLSearchParams({item_id:itemId, quantity, hours:$("#duration").value, faction:currentHouse.faction});
    const result = await get(`/api/deposit?${query}`);
    if (version === depositVersion) marketCommon.renderMoney($("#deposit-result"), result.deposit);
  } catch (error) {
    if (version === depositVersion) $("#deposit-result").textContent = `${t("noDeposit")}: ${error.message}`;
  }
}

function setLanguage() {
  document.documentElement.lang = language.value;
  document.querySelectorAll("[data-i18n]").forEach(element => { element.textContent = t(element.dataset.i18n); });
  $("#back").textContent = t("back");
  $("#back").href = `/?${new URLSearchParams({house:houseKey, lang:language.value})}`;
  if (item) {
    const stale = item.observed_at && Date.now() - new Date(item.observed_at).getTime() > 2 * 3600000;
    $("#selected-subtitle").textContent = item.observed_at ? `${t("lastUpdate")}: ${new Date(item.observed_at).toLocaleString(language.value)}${stale ? ` · ${t("stale")}` : ""}` : "";
    $("#metric-quantity").textContent = item.quantity?.toLocaleString(language.value) ?? "—";
    $("#metric-sold").textContent = item.sold_per_day == null ? "—" : item.sold_per_day.toLocaleString(language.value, {maximumFractionDigits:1});
    if (unlisted) $("#status").textContent = t("unlisted");
  }
  renderChart();
  calculateDeposit();
}

async function load() {
  if (!Number.isSafeInteger(houseKey) || houseKey <= 0 || !Number.isSafeInteger(itemId) || itemId <= 0) {
    $("#status").textContent = `${t("error")}: Invalid market or item`;
    return;
  }
  try {
    const [houses, market, history] = await Promise.all([
      get("/api/houses"), get(`/api/market?house=${houseKey}&q=${itemId}`),
      get(`/api/history/${houseKey}/${itemId}?days=30`),
    ]);
    currentHouse = houses.find(entry => entry.key === houseKey);
    item = market.items.find(entry => entry.id === itemId);
    if (!currentHouse) throw new Error("Market not found");
    if (!item) {
      item = await get(`/api/items/${itemId}`);
      unlisted = true;
    } else unlisted = item.unavailable === true;
    candles = history.candles;
    $("#selected-name").textContent = item.name_zh || item.name;
    $("#selected-english").textContent = item.name_zh ? item.name : "";
    $("#item-icon").replaceChildren(marketCommon.icon(item.id));
    marketCommon.renderMoney($("#metric-price"), item.min_unit);
    setLanguage();
  } catch (error) {
    $("#status").textContent = `${t("error")}: ${error.message}`;
    $("#selected-name").textContent = t("error");
  }
}

language.addEventListener("change", setLanguage);
$("#quantity").addEventListener("input", calculateDeposit);
$("#duration").addEventListener("change", calculateDeposit);
setLanguage();
load();
