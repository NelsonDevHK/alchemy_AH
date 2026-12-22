const {test} = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function dashboard(storage = new Map(), cookies = new Map(), clock = {now: 0}) {
  const elements = new Map();
  const documentEvents = new Map();
  const windowEvents = new Map();
  function element(selector) {
    if (!elements.has(selector)) {
      const classes = new Set();
      const events = new Map();
      elements.set(selector, {
        value: "", inert: selector === "#recipe-drawer",
        options: [], dataset: {}, attributes: {}, replaceChildren() {}, appendChild() {}, focus() { this.focused = true; },
        classList: {toggle(name, active) { if (active) classes.add(name); else classes.delete(name); },
          contains: name => classes.has(name)},
        setAttribute(name, value) { this.attributes[name] = value; },
        addEventListener(name, callback) { events.set(name, callback); },
        dispatch(name, event = {}) { events.get(name)(event); },
      });
    }
    return elements.get(selector);
  }
  const context = vm.createContext({
    document: {
      querySelector: element, querySelectorAll: () => [], createElement: () => element(Symbol()),
      documentElement: {}, addEventListener: (name, callback) => documentEvents.set(name, callback),
      dispatch: (name, event) => documentEvents.get(name)(event),
      get cookie() {
        return [...cookies].filter(([, cookie]) => cookie.expires > clock.now)
          .map(([name, cookie]) => `${name}=${cookie.value}`).join("; ");
      },
      set cookie(value) {
        const [pair, ...attributes] = value.split("; ");
        const separator = pair.indexOf("=");
        const maxAge = Number(attributes.find(attribute => attribute.startsWith("Max-Age=")).slice(8));
        cookies.set(pair.slice(0, separator), {value: pair.slice(separator + 1), expires: clock.now + maxAge * 1000});
      },
    },
    window: {addEventListener: (name, callback) => windowEvents.set(name, callback),
      dispatch: (name, event) => windowEvents.get(name)(event)},
    localStorage: {
      getItem: key => storage.has(key) ? storage.get(key) : null,
      setItem: (key, value) => storage.set(key, value),
    },
    location: {search: "", protocol: "http:", port: "8000"},
    URLSearchParams, console, setInterval() {}, clearTimeout() {}, setTimeout: fn => fn(), fetch: () => new Promise(() => {}),
  });
  vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "static", "app.js"), "utf8"), context);
  vm.runInContext('houses = [{key: 2, house_id: 110, faction: "Alliance"}]; houseKey = "2"', context);
  vm.runInContext("recipeMarketPrices = new Map([[10, 1000], [11, 100], [12, 50]])", context);
  return context;
}

const example = {
  crafted_quantity: 2, unit_value: 9999, item: {item_id: 10, sell_price: 101},
  reagents: [{item_id: 11, quantity: 3, unit_price: 999}, {item_id: 12, quantity: 1, unit_price: 999}],
};

test("dashboard uses only the collected PvP Alliance market, ignoring old market links", async () => {
  const context = dashboard();
  const calls = [];
  context.location.search = "?house=3";
  context.mockGet = async url => {
    calls.push(url);
    return [{key: 3, house_id: 111, faction: "Alliance"}, {key: 2, house_id: 110, faction: "Alliance"}];
  };
  vm.runInContext("get = mockGet; loadMarket = async () => { calls.push(houseKey); }; pollRefresh = () => {}", Object.assign(context, {calls}));
  await vm.runInContext("loadHouses()", context);
  assert.deepEqual(calls, ["/api/houses", "2"]);
  assert.equal(vm.runInContext("houseKey", context), "2");
});

test("dashboard reports missing PvP Alliance instead of loading another market", async () => {
  const context = dashboard();
  context.mockGet = async () => [{key: 3, house_id: 111}, {key: 2, house_id: 111}];
  vm.runInContext("get = mockGet; items = [{id: 1}]; renderTiles = () => {}; renderRecipes = () => {}", context);
  await vm.runInContext("loadHouses()", context);
  assert.equal(vm.runInContext("houseKey", context), "");
  assert.equal(vm.runInContext("items.length", context), 0);
  assert.equal(context.document.querySelector("#refresh-market").disabled, true);
  assert.match(context.document.querySelector("#status").textContent, /PvP Alliance.*110.*not been collected/i);
});

function calculate(context, recipe) {
  context.testRecipe = recipe;
  return vm.runInContext("recipePrices(testRecipe)", context);
}

test("calculates cost, auction cut, profit and deposits per full craft", () => {
  const actual = calculate(dashboard(), example);
  assert.deepEqual({...actual}, {cost: 350, sale: 2000, cut: 100, profit: 1550, deposit2: 10, deposit8: 40});
});

test("reports losses and does not invent missing prices", () => {
  const context = dashboard();
  vm.runInContext("recipeMarketPrices.set(10, 100)", context);
  assert.equal(calculate(context, example).profit, -160);
  const missing = calculate(context, {...example, reagents: [{item_id: 99, quantity: 1, unit_price: 1}]});
  assert.equal(missing.cost, null);
  assert.equal(missing.profit, null);
  assert.equal(missing.deposit2, 10);
  const missingVendor = calculate(context, {...example, item: {item_id: 10, sell_price: null}});
  assert.equal(missingVendor.deposit2, null);
  assert.equal(missingVendor.deposit8, null);
});

test("applies the minimum deposit and excludes unsupported houses", () => {
  const context = dashboard();
  const small = calculate(context, {...example, crafted_quantity: 1, item: {sell_price: 1}});
  assert.equal(small.deposit2, 1);
  assert.equal(small.deposit8, 1);
  vm.runInContext('houses = [{key: 2, faction: "Blackwater"}]', context);
  const neutral = calculate(context, example);
  assert.equal(neutral.deposit2, null);
  assert.equal(neutral.deposit8, null);
});

test("does not price or calculate a deposit for bind-on-pickup outputs", () => {
  const result = calculate(dashboard(), {...example, item: {item_id: 10, sell_price: 101, auctionable: false}});
  assert.equal(result.sale, null);
  assert.equal(result.profit, null);
  assert.equal(result.deposit2, null);
});

test("recipe favorites persist separately from item favorites and can be removed", () => {
  const storage = new Map([["forever-market-favorites", "[77]"]]);
  const context = dashboard(storage);
  vm.runInContext("toggleRecipeFavorite({recipe_id: 45})", context);
  assert.equal(storage.get("forever-market-recipe-favorites"), "[45]");
  assert.equal(storage.get("forever-market-favorites"), "[77]");
  const reloaded = dashboard(storage);
  assert.equal(vm.runInContext("recipeFavorites.has(45)", reloaded), true);
  vm.runInContext("toggleRecipeFavorite({recipe_id: 45})", reloaded);
  assert.equal(storage.get("forever-market-recipe-favorites"), "[]");
});

test("failed recipe favorite writes are reported without changing the saved selection", () => {
  const context = dashboard();
  context.localStorage.setItem = () => { throw new Error("storage unavailable"); };
  context.console = {error() {}};
  vm.runInContext("toggleRecipeFavorite({recipe_id: 45})", context);
  assert.equal(vm.runInContext("recipeStorageError", context), true);
  assert.equal(vm.runInContext("recipeFavorites.has(45)", context), false);
});

test("item favorites survive a new visit without an account", () => {
  const storage = new Map();
  const context = dashboard(storage);
  vm.runInContext("toggleFavorite({id: 8845})", context);
  assert.equal(storage.get("forever-market-favorites"), "[8845]");
  const reloaded = dashboard(storage);
  assert.equal(vm.runInContext("favorites.has(8845)", reloaded), true);
});

test("existing item and recipe favorites get a renewable one-day backup and can be restored", () => {
  const storage = new Map([["forever-market-favorites", "[77]"], ["forever-market-recipe-favorites", "[45]"]]);
  const cookies = new Map();
  const clock = {now: 0};
  dashboard(storage, cookies, clock);
  assert.equal(cookies.get("forever-market-favorites-backup-http-8000").expires, 86400000);
  assert.equal(cookies.get("forever-market-recipe-favorites-backup-http-8000").expires, 86400000);
  clock.now = 23 * 3600000;
  dashboard(storage, cookies, clock);
  assert.equal(cookies.get("forever-market-favorites-backup-http-8000").expires, 47 * 3600000);
  assert.equal(cookies.get("forever-market-recipe-favorites-backup-http-8000").expires, 47 * 3600000);
  storage.clear();
  clock.now = 46 * 3600000;
  const restored = dashboard(storage, cookies, clock);
  assert.equal(vm.runInContext("favorites.has(77) && recipeFavorites.has(45)", restored), true);
  assert.equal(storage.get("forever-market-favorites"), "[77]");
  assert.equal(storage.get("forever-market-recipe-favorites"), "[45]");
  vm.runInContext("toggleFavorite({id: 77}); toggleRecipeFavorite({recipe_id: 45})", restored);
  storage.clear();
  const afterRemoval = dashboard(storage, cookies, clock);
  assert.equal(vm.runInContext("favorites.size + recipeFavorites.size", afterRemoval), 0);
});

test("expired backups are not restored when local storage is missing", () => {
  const storage = new Map([["forever-market-favorites", "[77]"]]);
  const cookies = new Map();
  const clock = {now: 0};
  dashboard(storage, cookies, clock);
  storage.clear();
  clock.now = 86400000;
  const reloaded = dashboard(storage, cookies, clock);
  assert.equal(vm.runInContext("favorites.size", reloaded), 0);
});

test("tabs use current saved favorites and update their displayed selections", () => {
  const storage = new Map();
  const cookies = new Map();
  const first = dashboard(storage, cookies);
  const second = dashboard(storage, cookies);
  vm.runInContext("toggleFavorite({id: 77}); toggleRecipeFavorite({recipe_id: 45})", first);
  vm.runInContext("toggleFavorite({id: 78}); toggleRecipeFavorite({recipe_id: 46})", second);
  assert.deepEqual(JSON.parse(storage.get("forever-market-favorites")), [77, 78]);
  assert.deepEqual(JSON.parse(storage.get("forever-market-recipe-favorites")), [45, 46]);
  first.window.dispatch("storage", {key: "forever-market-favorites", newValue: storage.get("forever-market-favorites")});
  first.window.dispatch("storage", {key: "forever-market-recipe-favorites", newValue: storage.get("forever-market-recipe-favorites")});
  assert.equal(vm.runInContext("favorites.has(78) && recipeFavorites.has(46)", first), true);
});

test("a blocked backup cookie is reported while local favorites remain saved", () => {
  const storage = new Map();
  const context = dashboard(storage);
  Object.defineProperty(context.document, "cookie", {get: () => "", set: () => {}});
  context.console = {error() {}};
  vm.runInContext("toggleFavorite({id: 77})", context);
  assert.equal(storage.get("forever-market-favorites"), "[77]");
  assert.equal(vm.runInContext("favorites.has(77)", context), true);
  assert.match(context.document.querySelector("#status").textContent, /backup unavailable/i);
});

test("an oversized backup is reported and the older backup is not restored", () => {
  const storage = new Map();
  const cookies = new Map();
  const context = dashboard(storage, cookies);
  vm.runInContext("toggleFavorite({id: 77})", context);
  context.console = {error() {}};
  storage.set("forever-market-favorites", JSON.stringify(Array.from({length: 1000}, (_, id) => id + 10000)));
  vm.runInContext("toggleFavorite({id: 77})", context);
  assert.match(context.document.querySelector("#status").textContent, /backup unavailable/i);
  storage.clear();
  assert.equal(vm.runInContext("favorites.size", dashboard(storage, cookies)), 0);
});

test("a backup from another port does not replace this origin's favorites", () => {
  const cookies = new Map([["forever-market-favorites-backup-http-9999", {value: "%5B77%5D", expires: 86400000}]]);
  const context = dashboard(new Map(), cookies);
  assert.equal(vm.runInContext("favorites.size", context), 0);
});

test("manual refresh queues a collection and reloads the completed market", async () => {
  const context = dashboard();
  let state = {online:true, running:false, pending:false, retry_after:0, finished_at:10};
  let calls = 0;
  context.mockGet = async () => state;
  context.mockLoadMarket = () => { calls++; };
  vm.runInContext("get = mockGet; loadMarket = mockLoadMarket", context);
  context.fetch = async (url, options) => {
    assert.equal(url, "/api/refresh/2");
    assert.equal(options.headers["X-Requested-With"], "XMLHttpRequest");
    state = {...state, pending:true};
    return {ok:true, json:async () => ({status:"queued"})};
  };
  await vm.runInContext("pollRefresh()", context);
  assert.match(vm.runInContext('$("#refresh-status").textContent', context), /hourly.*3-minute.*5 minutes.*2 minutes/i);
  await vm.runInContext("requestMarketRefresh()", context);
  assert.equal(vm.runInContext('$("#refresh-market").disabled', context), true);
  assert.match(vm.runInContext('$("#refresh-status").textContent', context), /queued/i);
  state = {...state, pending:false, finished_at:11, retry_after:100};
  await vm.runInContext("pollRefresh()", context);
  assert.equal(calls, 1);
  assert.match(vm.runInContext('$("#refresh-status").textContent', context), /100s/);
});

test("manual refresh reports an offline collector", async () => {
  const context = dashboard();
  context.mockGet = async () => ({online:false, running:false, pending:false, retry_after:0, finished_at:null});
  vm.runInContext("get = mockGet", context);
  await vm.runInContext("pollRefresh()", context);
  assert.equal(vm.runInContext('$("#refresh-market").disabled', context), true);
  assert.match(vm.runInContext('$("#refresh-status").textContent', context), /offline/i);
});

test("update time includes a DST-aware US Pacific time", () => {
  const context = dashboard();
  const winter = vm.runInContext('time("2026-01-15T20:00:00Z")', context);
  const summer = vm.runInContext('time("2026-07-15T20:00:00Z")', context);
  assert.match(winter, /12:00:00 PM PST.*US Pacific/);
  assert.match(summer, /1:00:00 PM PDT.*US Pacific/);
});

test("recipe prices reuse the local market snapshot without provider requests", async () => {
  const context = dashboard();
  const recipe = {item: {item_id: 10}, reagents: [{item_id: 11}]};
  const calls = [];
  let prices = {"10":1000, "11":100};
  context.mockGet = async url => {
    calls.push(url);
    if (url === "/api/recipes") return {rows: [recipe]};
    assert.equal(url, "/api/market?house=2");
    return {items:[], recipe_prices:prices, snapshot_at:"2026-12-18T14:32:19Z", last_run:null};
  };
  vm.runInContext("get = mockGet; renderTiles = () => {}; renderRecipes = () => {}", context);
  await vm.runInContext("loadMarket()", context);
  assert.equal(vm.runInContext("recipeMarketPrices.get(10)", context), 1000);
  assert.equal(vm.runInContext("recipeMarketPrices.get(11)", context), 100);
  prices = {"10":2000};
  await vm.runInContext("loadMarket()", context);
  assert.equal(vm.runInContext("recipeMarketPrices.get(10)", context), 2000);
  assert.equal(vm.runInContext("recipeMarketPrices.has(11)", context), false);
  assert.deepEqual(calls, ["/api/market?house=2", "/api/recipes", "/api/market?house=2"]);
});

test("reports invalid market data without retaining stale recipe prices", async () => {
  const context = dashboard();
  context.mockGet = async () => ({items:[], recipe_prices:{"10":"invalid"}});
  vm.runInContext("get = mockGet; renderTiles = () => {}; renderRecipes = () => {}", context);
  await vm.runInContext("loadMarket()", context);
  assert.equal(vm.runInContext("recipeMarketPrices.size", context), 0);
  assert.match(vm.runInContext("statusError", context), /Invalid market prices/);
});

test("renders and searches cached Chinese names without market listings", () => {
  const context = dashboard();
  const cards = [];
  function node() {
    return {children: [], dataset: {}, classList: {add() {}},
      append(...children) { this.children.push(...children); },
      appendChild(child) { this.children.push(child); },
      setAttribute() {}, addEventListener() {}};
  }
  context.document.createElement = node;
  const container = context.document.querySelector("#recipes");
  container.replaceChildren = () => { cards.length = 0; };
  container.appendChild = card => cards.push(card);
  context.marketCommon = {icon: () => node(), renderMoney() {}};
  context.testRecipe = {recipe_id: 1, recipe_name: "Purification Potion", crafted_quantity: 1,
    item: {item_id: 13462, name: "Purification Potion", name_zh: "淨化藥水", sell_price: 750},
    reagents: [{item_id: 1288, name: "Large Venom Sac", name_zh: "大毒囊", quantity: 1}]};
  vm.runInContext("recipes = [testRecipe]; items = []", context);
  const search = context.document.querySelector("#recipe-search");
  search.value = "淨化藥水";
  vm.runInContext("renderRecipes()", context);
  assert.equal(cards.length, 1);
  assert.equal(cards[0].children[0].children[1].children[0].textContent, "淨化藥水");
  assert.equal(cards[0].children[0].children[1].children[1].textContent, "Purification Potion");
  assert.equal(cards[0].children[2].children[0].children[1].textContent, "1 × 大毒囊");
  search.value = "大毒囊";
  vm.runInContext("renderRecipes()", context);
  assert.equal(cards.length, 1);
  context.testRecipe.recipe_name = "Transmute: Iron to Gold";
  context.testRecipe.item.name = "Gold Bar";
  context.testRecipe.item.name_zh = "金錠";
  context.testRecipe.reagents[0].name_zh = "鐵錠";
  search.value = "轉化";
  vm.runInContext("renderRecipes()", context);
  assert.equal(cards.length, 1);
  assert.equal(cards[0].children[0].children[1].children[0].textContent, "轉化：鐵錠 → 金錠");
  assert.equal(cards[0].children[0].children[1].children[1].textContent, "Transmute: Iron to Gold");
});

test("ingredient heatmap filter includes herbs and shows unavailable prices", () => {
  const context = dashboard();
  const cards = [];
  function node() {
    return {children: [], dataset: {}, classList: {add() {}},
      append(...children) { this.children.push(...children); },
      appendChild(child) { this.children.push(child); },
      setAttribute() {}, addEventListener() {}};
  }
  context.document.createElement = node;
  const container = context.document.querySelector("#tiles");
  container.replaceChildren = () => { cards.length = 0; };
  container.appendChild = card => cards.push(card);
  context.marketCommon = {icon: () => node(), renderMoney(element, value) { element.textContent = String(value); }};
  context.testItems = [
    {id: 13468, name: "Black Lotus", name_zh: "黑蓮花", category: "herb", is_ingredient: true, min_unit: 10},
    {id: 6371, name: "Fire Oil", name_zh: "火焰之油", category: "ingredient", is_ingredient: true, unavailable: true},
    {id: 1, name: "Potion", category: "potion", is_ingredient: false, min_unit: 20},
  ];
  vm.runInContext('items = testItems; filter = "ingredients"', context);
  vm.runInContext("renderTiles()", context);
  assert.equal(cards.length, 2);
  const oil = cards.find(card => card.dataset.itemId === 6371);
  assert.equal(oil.children[0].children[0].children[1].children[0].textContent, "火焰之油");
  assert.equal(oil.children[0].children[1].textContent, "No collected price");
});

test("daily change colors and sizing distinguish gains, losses and neutral values", () => {
  const context = dashboard();
  const cards = [];
  function node() {
    return {children: [], dataset: {}, classList: {add() {}},
      append(...children) { this.children.push(...children); },
      appendChild(child) { this.children.push(child); },
      setAttribute() {}, addEventListener() {}};
  }
  context.document.createElement = node;
  const container = context.document.querySelector("#tiles");
  container.replaceChildren = () => { cards.length = 0; };
  container.appendChild = card => cards.push(card);
  context.marketCommon = {icon: () => node(), renderMoney() {}};
  context.testItems = [10, -20, 0, null].map((change, i) =>
    ({id: i + 1, name: `Item ${i + 1}`, category: "herb", min_unit: 100, change_pct: change}));
  vm.runInContext('items = testItems; $("#size-by").value = "gainers"; renderTiles()', context);
  assert.deepEqual(cards.map(card => card.children[0].className.trim()), ["tile up", "tile down", "tile", "tile"]);
  assert.deepEqual(cards.map(card => card.children[0].children[6].textContent),
    ["Daily change: +10.0%", "Daily change: -20.0%", "Daily change: 0.0%", "Daily change: —"]);
  assert.equal(vm.runInContext('sizeScore(testItems[0], "gainers")', context), 10);
  assert.equal(vm.runInContext('sizeScore(testItems[1], "gainers")', context), null);
  assert.equal(vm.runInContext('sizeScore(testItems[1], "losers")', context), 20);
});

test("heatmap shows source market value, quantity, age and missing values", () => {
  const context = dashboard();
  const cards = [];
  function node() {
    return {children: [], dataset: {}, classList: {add() {}},
      append(...children) { this.children.push(...children); },
      appendChild(child) { this.children.push(child); },
      setAttribute() {}, addEventListener() {}};
  }
  context.document.createElement = node;
  const container = context.document.querySelector("#tiles");
  container.replaceChildren = () => { cards.length = 0; };
  container.appendChild = card => cards.push(card);
  context.marketCommon = {icon: () => node(), renderMoney(element, value) { element.textContent = value == null ? "—" : `${value}c`; }};
  context.testItems = [
    {id: 1, name: "Herb", category: "herb", min_unit: 2520, market_value: 5328, mean_unit: 2874, quantity: 3527,
      observed_at: new Date(Date.now() - 62 * 60000).toISOString()},
    {id: 2, name: "Unlisted", category: "herb", unavailable: true},
  ];
  vm.runInContext("items = testItems; renderTiles()", context);
  const listed = cards[0].children[0].children;
  assert.equal(listed[2].children[0], "14-day market value: ");
  assert.equal(listed[2].children[1].textContent, "5328c");
  assert.equal(listed[3].children[1].textContent, "2874c");
  assert.equal(listed[4].textContent, "Listed units: 3,527");
  assert.equal(listed[5].textContent, "Age: 1 h");
  const unlisted = cards[1].children[0].children;
  assert.equal(unlisted[2].children[1].textContent, "—");
  assert.equal(unlisted[3].children[1].textContent, "—");
  assert.equal(unlisted[4].textContent, "Listed units: —");
  assert.equal(unlisted[5].textContent, "Age: —");
  assert.equal(vm.runInContext('observationAge("invalid")', context), "—");
});

test("activity ranks current items globally without promoting favorites", () => {
  const context = dashboard();
  const cards = [];
  function node() {
    return {children: [], dataset: {}, classList: {add() {}},
      append(...children) { this.children.push(...children); },
      appendChild(child) { this.children.push(child); },
      setAttribute() {}, addEventListener() {}};
  }
  context.document.createElement = node;
  const container = context.document.querySelector("#tiles");
  container.replaceChildren = () => { cards.length = 0; };
  container.appendChild = card => cards.push(card);
  context.marketCommon = {icon: () => node(), renderMoney(element, value) { element.textContent = String(value); }};
  context.testItems = Array.from({length: 12}, (_, i) =>
    ({id: i + 1, name: `Item ${i + 1}`, category: "herb", min_unit: i + 1, sold_per_day: 12 - i}));
  context.testItems.push({id: 13, name: "Unavailable", category: "herb", unavailable: true, sold_per_day: 100});
  context.testItems.push({id: 14, name: "No activity", category: "herb", sold_per_day: 0});
  context.document.querySelector("#size-by").value = "activity";
  vm.runInContext("items = testItems; favorites = new Set([12]); renderTiles()", context);
  assert.deepEqual(cards.map(card => card.dataset.itemId), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]);
  const badge = card => card.children[0].children.find(child => child.className === "hot-tag");
  assert.equal(badge(cards[0]).textContent, "HOT #1");
  assert.equal(badge(cards[9]).textContent, "HOT #10");
  assert.equal(badge(cards[11]), undefined);
  assert.equal(badge(cards[12]), undefined);
  context.document.querySelector("#search").value = "Item 12";
  vm.runInContext("renderTiles()", context);
  assert.equal(cards.length, 1);
  assert.equal(badge(cards[0]), undefined);
  context.document.querySelector("#search").value = "";
  context.document.querySelector("#size-by").value = "equal";
  vm.runInContext("renderTiles()", context);
  assert.equal(cards[0].dataset.itemId, 1);
});

test("recipe drawer toggles, restores focus, and closes on Escape", () => {
  const context = dashboard();
  const toggle = context.document.querySelector("#recipe-toggle");
  const drawer = context.document.querySelector("#recipe-drawer");
  const search = context.document.querySelector("#recipe-search");
  toggle.dispatch("click");
  assert.equal(drawer.inert, false);
  assert.equal(drawer.classList.contains("open"), true);
  assert.equal(toggle.attributes["aria-expanded"], "true");
  assert.equal(toggle.attributes["aria-label"], "Close recipes");
  assert.equal(toggle.textContent, "›");
  assert.equal(drawer.attributes["aria-hidden"], "false");
  assert.equal(search.focused, true);
  context.document.dispatch("keydown", {key: "Escape"});
  assert.equal(drawer.inert, true);
  assert.equal(drawer.classList.contains("open"), false);
  assert.equal(toggle.attributes["aria-expanded"], "false");
  assert.equal(toggle.attributes["aria-label"], "Open recipes");
  assert.equal(toggle.textContent, "‹");
  assert.equal(drawer.attributes["aria-hidden"], "true");
  assert.equal(toggle.focused, true);
  toggle.dispatch("click");
  context.document.querySelector("#recipe-close").dispatch("click");
  assert.equal(drawer.inert, true);
});
