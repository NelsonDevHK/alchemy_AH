const text = {
  en: {language:"Language", history:"PRICE HISTORY", priceHistory:"Price history", historyWindow:"HISTORY",
    lowest:"Lowest / unit", listed:"Listed units", marketValue:"14-day market value", estimated:"Est. disappeared auctions / day",
    lowestLine:"Lowest listing", meanLine:"Average listing", chartLabel:"Observed lowest and average listing prices over time",
    chartNote:"Prices are listing snapshots, not trades. Dashed lines connect observations across missing data; prices between them are unknown. Average prices were not saved in older snapshots. Forever AH's market value is a recency-weighted 14-day average of daily 10th-percentile prices. Estimated disappeared auctions include cancellations.",
    gapLine:"Missing data between observations",
    sellTools:"SELLING TOOLS", deposit:"Deposit calculator", depositDesc:"Estimated listing deposit for the selected item.",
    quantity:"Quantity", duration:"Duration", estimatedDeposit:"Estimated deposit",
    depositNote:"Alliance/Horde only. Rounding is unverified. Returned on sale; lost on expiry or cancellation.",
    credit:"Data by", disclaimer:"Not affiliated with Blizzard.", fontLicense:"Font license", back:"← Back to market", noHistory:"No recorded history yet.",
    error:"Unable to load data", noDeposit:"Deposit unavailable", lastUpdate:"Last item update", samples:"observations",
    stale:"STALE", localTime:"local", pacificTime:"US Pacific", unlisted:"No current collected price; this item may be unlisted or not yet collected. Showing stored history."},
  "zh-Hant": {language:"語言", history:"價格紀錄", priceHistory:"價格紀錄", historyWindow:"紀錄",
    lowest:"最低單價", listed:"上架數量", marketValue:"14 日市場價值", estimated:"每日估計消失拍賣數",
    lowestLine:"最低上架價", meanLine:"平均上架價", chartLabel:"最低及平均上架價格走勢",
    chartNote:"價格為上架快照，並非成交價。虛線連接缺少資料前後的觀察點；期間價格不明。較舊的快照沒有儲存平均價格。Forever AH 的市場價值是每日第 10 百分位價格的 14 日近期加權平均。估計消失拍賣數包含取消的拍賣。",
    gapLine:"觀察點之間缺少資料",
    sellTools:"出售工具", deposit:"押金計算機", depositDesc:"所選物品的預估上架押金。",
    quantity:"數量", duration:"上架時間", estimatedDeposit:"預估押金",
    depositNote:"僅適用聯盟／部落。捨入方式尚未驗證。售出退還；到期或取消則損失押金。",
    credit:"資料來源：", disclaimer:"本程式與 Blizzard 無關。", fontLicense:"字型授權", back:"← 返回市場", noHistory:"尚無歷史紀錄。",
    error:"無法載入資料", noDeposit:"無法計算押金", lastUpdate:"物品最後更新", samples:"筆觀察資料",
    stale:"資料過期", localTime:"本地時間", pacificTime:"美國太平洋時間", unlisted:"尚無目前收集的價格；此物品可能未上架或尚未收集。顯示已儲存的歷史紀錄。"},
};
const $ = selector => document.querySelector(selector);
const params = new URLSearchParams(location.search);
const language = params.get("lang") === "zh-Hant" ? "zh-Hant" : "en";
const houseKey = Number(params.get("house"));
const itemId = Number(params.get("item"));
const svg = $("#chart");
let item = null;
let currentHouse = null;
let unlisted = false;
let points = [];
let depositVersion = 0;
const t = key => text[language][key];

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
  const values = points.flatMap(point => [point.price, point.mean]).filter(Number.isFinite);
  $("#chart-empty").hidden = values.length > 0;
  if (!values.length) return;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const first = Date.parse(points[0].time);
  const last = Date.parse(points[points.length - 1].time);
  const x = timestamp => first === last ? 475 : 90 + (timestamp - first) / (last - first) * 770;
  const y = value => min === max ? 135 : 235 - (value - min) / (max - min) * 200;
  for (const [field, color, label] of [["price", "#3af5e2", "lowestLine"], ["mean", "#ffba5c", "meanLine"]]) {
    let previous = null;
    let missing = false;
    for (const point of points) {
      if (!Number.isFinite(point[field])) { missing = true; continue; }
      const timestamp = Date.parse(point.time);
      const current = {x:x(timestamp), y:y(point[field]), timestamp};
      if (previous) {
        const gap = missing || timestamp - previous.timestamp > 90 * 60 * 1000;
        const attributes = {x1:previous.x, y1:previous.y, x2:current.x, y2:current.y,
          stroke:color, "stroke-width":2, class:`series-${field}`};
        if (gap) attributes["stroke-dasharray"] = "5 4";
        const line = svgElement("line", attributes);
        if (gap) {
          const title = document.createElementNS("http://www.w3.org/2000/svg", "title");
          title.textContent = t("gapLine");
          line.appendChild(title);
        }
      }
      const marker = svgElement("circle", {cx:current.x, cy:current.y, r:3, fill:color, class:`series-${field}`});
      const title = document.createElementNS("http://www.w3.org/2000/svg", "title");
      title.textContent = `${point.time.slice(0, 16).replace("T", " ")} UTC · ${t(label)}: ${marketCommon.moneyText(point[field])}`;
      marker.appendChild(title);
      previous = current;
      missing = false;
    }
  }
  for (const value of min === max ? [min] : [min, max]) {
    const label = svgElement("text", {x:82, y:y(value) + 4, fill:"#89a7a5", "font-size":10, "text-anchor":"end"});
    label.textContent = marketCommon.moneyText(value);
  }
  const start = svgElement("text", {x:90, y:275, fill:"#89a7a5", "font-size":12});
  start.textContent = `${points[0].time.slice(0, 16).replace("T", " ")} UTC`;
  if (points.length > 1) {
    const end = svgElement("text", {x:860, y:275, fill:"#89a7a5", "font-size":12, "text-anchor":"end"});
    end.textContent = `${points[points.length - 1].time.slice(0, 16).replace("T", " ")} UTC`;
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
  document.documentElement.lang = language;
  document.querySelectorAll("[data-i18n]").forEach(element => { element.textContent = t(element.dataset.i18n); });
  svg.setAttribute("aria-label", t("chartLabel"));
  $("#back").textContent = t("back");
  $("#back").href = `/?${new URLSearchParams({house:houseKey, lang:language})}`;
  if (item) {
    const stale = item.observed_at && Date.now() - new Date(item.observed_at).getTime() > 2 * 3600000;
    $("#selected-subtitle").textContent = item.observed_at ? `${t("lastUpdate")}: ${new Date(item.observed_at).toLocaleString(language)} (${t("localTime")}) · ${new Date(item.observed_at).toLocaleString(language, {timeZone:"America/Los_Angeles", timeZoneName:"short"})} (${t("pacificTime")})${stale ? ` · ${t("stale")}` : ""}` : "";
    $("#metric-quantity").textContent = item.quantity?.toLocaleString(language) ?? "—";
    marketCommon.renderMoney($("#metric-market-value"), item.market_value);
    $("#metric-sold").textContent = item.sold_per_day == null ? "—" : item.sold_per_day.toLocaleString(language, {maximumFractionDigits:1});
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
      get(`/api/history/${houseKey}/${itemId}?days=7`),
    ]);
    currentHouse = houses.find(entry => entry.key === houseKey);
    item = market.items.find(entry => entry.id === itemId);
    if (!currentHouse) throw new Error("Market not found");
    if (!item) {
      item = await get(`/api/items/${itemId}`);
      unlisted = true;
    } else unlisted = item.unavailable === true;
    points = history.points;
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

$("#quantity").addEventListener("input", calculateDeposit);
$("#duration").addEventListener("change", calculateDeposit);
setLanguage();
load();
