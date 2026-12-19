const {test} = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function dashboard(storage = new Map()) {
  const elements = new Map();
  const documentEvents = new Map();
  function element(selector) {
    if (!elements.has(selector)) {
      const classes = new Set();
      const events = new Map();
      elements.set(selector, {
        value: selector === "#house" ? "2" : "", inert: selector === "#recipe-drawer",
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
    },
    localStorage: {
      getItem: key => storage.has(key) ? storage.get(key) : null,
      setItem: (key, value) => storage.set(key, value),
    },
    location: {search: ""},
    URLSearchParams, console, setInterval() {}, clearTimeout() {}, setTimeout: fn => fn(), fetch: () => new Promise(() => {}),
  });
  vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "static", "app.js"), "utf8"), context);
  vm.runInContext('houses = [{key: 2, faction: "Alliance"}]', context);
  vm.runInContext("recipeMarketPrices = new Map([[10, 1000], [11, 100], [12, 50]])", context);
  return context;
}

const example = {
  crafted_quantity: 2, unit_value: 9999, item: {item_id: 10, sell_price: 101},
  reagents: [{item_id: 11, quantity: 3, unit_price: 999}, {item_id: 12, quantity: 1, unit_price: 999}],
};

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

test("update time includes a DST-aware US Pacific time", () => {
  const context = dashboard();
  const winter = vm.runInContext('time("2026-01-15T20:00:00Z")', context);
  const summer = vm.runInContext('time("2026-07-15T20:00:00Z")', context);
  assert.match(winter, /12:00:00 PM PST.*US Pacific/);
  assert.match(summer, /1:00:00 PM PDT.*US Pacific/);
});

test("loads batched lowest listing prices and ignores older item snapshots", async () => {
  const context = dashboard();
  const timestamp = "2026-12-18T14:32:19Z";
  const recipe = {item: {item_id: 1, item_subclass: "Potions"},
    reagents: Array.from({length: 101}, (_, i) => ({item_id: i + 2}))};
  const calls = [];
  context.mockGet = async url => {
    calls.push(url);
    if (url === "/api/recipes") return {rows: [recipe]};
    const ids = new URL(url).searchParams.get("ids").split(",").map(Number);
    return {house: {house_key: 2}, as_of: timestamp, total: ids.length,
      rows: ids.map(id => ({item: {item_id: id}, current: {
        ts: id === 2 ? "2026-12-18T13:32:19Z" : timestamp, min_unit: id * 10,
      }}))};
  };
  vm.runInContext("get = mockGet; renderRecipes = () => {}", context);
  await vm.runInContext("loadRecipes()", context);
  assert.equal(calls.length, 3);
  assert.equal(vm.runInContext("recipeMarketPrices.get(1)", context), 10);
  assert.equal(vm.runInContext("recipeMarketPrices.has(2)", context), false);
  assert.equal(vm.runInContext("recipeMarketPrices.get(102)", context), 1020);
  await vm.runInContext("loadRecipes()", context);
  assert.equal(calls.length, 3);
});

test("rejects market batches from different snapshots", async () => {
  const context = dashboard();
  const recipe = {item: {item_id: 1, item_subclass: "Potions"},
    reagents: Array.from({length: 100}, (_, i) => ({item_id: i + 2}))};
  let batch = 0;
  context.mockGet = async url => {
    if (url === "/api/recipes") return {rows: [recipe]};
    const ids = new URL(url).searchParams.get("ids").split(",").map(Number);
    const timestamp = ++batch === 1 ? "2026-12-18T14:00:00Z" : "2026-12-18T15:00:00Z";
    return {house: {house_key: 2}, as_of: timestamp, total: ids.length,
      rows: ids.map(id => ({item: {item_id: id}, current: {ts: timestamp, min_unit: 10}}))};
  };
  vm.runInContext("get = mockGet; renderRecipes = () => {}", context);
  await vm.runInContext("loadRecipes()", context);
  assert.match(vm.runInContext("recipePriceError", context), /inconsistent market price/);
  assert.equal(vm.runInContext("recipes.length", context), 1);
  assert.equal(vm.runInContext("recipeMarketPrices.size", context), 0);
});

test("shows cached recipes even when market price retrieval fails", async () => {
  const context = dashboard();
  const recipe = {item: {item_id: 10}, reagents: [{item_id: 11}]};
  context.mockGet = async url => {
    if (url === "/api/recipes") return {rows: [recipe]};
    throw new Error("upstream unavailable");
  };
  vm.runInContext("get = mockGet; renderRecipes = () => {}", context);
  await vm.runInContext("loadRecipes()", context);
  assert.equal(vm.runInContext("recipes.length", context), 1);
  assert.equal(vm.runInContext("recipePriceError", context), "upstream unavailable");
  assert.equal(vm.runInContext("recipeError", context), "");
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
