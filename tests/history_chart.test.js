const {test} = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function historyPage() {
  const elements = new Map();
  function element(selector) {
    if (!elements.has(selector)) elements.set(selector, {
      value: "", children: [], attributes: {}, dataset: {},
      replaceChildren() { this.children = []; },
      appendChild(child) { this.children.push(child); },
      setAttribute(name, value) { this.attributes[name] = value; },
      addEventListener() {},
    });
    return elements.get(selector);
  }
  const context = vm.createContext({
    document: {
      querySelector: element, querySelectorAll: () => [], documentElement: {},
      createElementNS(namespace, tag) {
        return {tag, attributes: {}, children: [],
          setAttribute(name, value) { this.attributes[name] = value; },
          appendChild(child) { this.children.push(child); }};
      },
    },
    location: {search: "?house=2&item=13468"}, URLSearchParams,
    marketCommon: {moneyText: value => `${value}c`},
    fetch: () => new Promise(() => {}), console,
  });
  vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "static", "history.js"), "utf8"), context);
  return context;
}

test("plots lowest and mean as separate lines and preserves missing-data gaps", () => {
  const context = historyPage();
  context.testPoints = [
    {time: "2026-12-18T00:00:00+00:00", price: 10, mean: 20},
    {time: "2026-12-18T01:00:00+00:00", price: 15, mean: 25},
    {time: "2026-12-18T02:00:00+00:00", price: 12, mean: null},
    {time: "2026-12-18T03:00:00+00:00", price: 13, mean: 30},
    {time: "2026-12-18T05:00:00+00:00", price: 14, mean: 31},
  ];
  vm.runInContext("points = testPoints; renderChart()", context);
  const nodes = context.document.querySelector("#chart").children;
  const series = (tag, name) => nodes.filter(node => node.tag === tag && node.attributes.class === `series-${name}`);
  assert.equal(series("line", "price").length, 3);
  assert.equal(series("line", "mean").length, 1);
  assert.equal(series("circle", "price").length, 5);
  assert.equal(series("circle", "mean").length, 4);
  assert.notEqual(series("line", "price")[0].attributes.stroke, series("line", "mean")[0].attributes.stroke);
  assert.match(series("circle", "mean")[0].children[0].textContent, /Average listing: 20c/);
});

test("handles a single observation and an empty history", () => {
  const context = historyPage();
  context.testPoints = [{time: "2026-12-18T00:00:00+00:00", price: 10, mean: null}];
  vm.runInContext("points = testPoints; renderChart()", context);
  assert.equal(context.document.querySelector("#chart").children.filter(node => node.tag === "circle").length, 1);
  assert.equal(context.document.querySelector("#chart-empty").hidden, true);
  vm.runInContext("points = []; renderChart()", context);
  assert.equal(context.document.querySelector("#chart").children.length, 0);
  assert.equal(context.document.querySelector("#chart-empty").hidden, false);
});
