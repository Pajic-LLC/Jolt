const {test} = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const source = fs.readFileSync(path.join(__dirname, "../jolt/web/app.js"), "utf8");

async function mount(mode, hash = "#Overview") {
  const elements = new Map(), calls = [], events = new Map();
  function query(selector) {
    if (!elements.has(selector)) elements.set(selector, {
      content: selector === "meta[name=jolt-mode]" ? mode : "fixture-token",
      value: "system", innerHTML: "", textContent: "", setAttribute() {},
      classList: {toggle() {}}
    });
    return elements.get(selector);
  }
  const document = {querySelector: query, body: query("body"), hidden: false};
  const location = {hash};
  const window = {addEventListener(name, fn) {events.set(name, fn);}};
  const payload = {devices: [{id: "fixture", name: "Synthetic phone", status: mode === "discovery-only" ? "detected" : "ready", transport: "usb"}], message: "Found fixture"};
  const context = {document, window, location, localStorage: {getItem() {}, setItem() {}},
    matchMedia() {return {matches: false, addEventListener() {}};},
    setInterval() {}, fetch: async (url) => {calls.push(url); return {ok: true, json: async () => payload};}};
  vm.runInNewContext(source, context);
  await new Promise(setImmediate);
  return {query, calls, events, location};
}

test("discovery mode starts on real inventory and blocks location or external UI routes", async () => {
  const app = await mount("discovery-only", "#Virtual%20location");
  assert.deepEqual(app.calls, ["/api/devices"]);
  const nav = app.query("#nav").innerHTML;
  assert.match(nav, /Overview/);
  assert.match(nav, /Diagnostics/);
  for (const label of ["Virtual location", "Firmware", "Media", "Backups", "Files"]) assert.ok(!nav.includes(label));
  const view = app.query("#view").innerHTML;
  assert.match(view, /Discovery-only mode/);
  assert.match(view, /Synthetic phone/);
  assert.match(view, /USB detected/);
  assert.doesNotMatch(view, /USB connected|Sample data/);
  assert.doesNotMatch(view, /Set test location|Enable online map|Set up iPhone/);
  assert.equal(app.query("#demo").hidden, true);
  app.query("#demo").onclick();
  assert.doesNotMatch(app.query("#view").innerHTML, /Sample data/);
  app.location.hash = "#Firmware";
  app.events.get("hashchange")();
  assert.match(app.query("#view").innerHTML, /Discovery-only mode/);
  assert.deepEqual(app.calls, ["/api/devices"]);
  app.location.hash = "#Diagnostics";
  app.events.get("hashchange")();
  assert.match(app.query("#view").innerHTML, /Review|Read-only information/);
});

test("the normal desktop still exposes its original routes and refreshes status", async () => {
  const app = await mount("normal");
  assert.deepEqual(app.calls, ["/api/devices", "/api/location"]);
  assert.match(app.query("#nav").innerHTML, /Virtual location/);
  assert.match(app.query("#nav").innerHTML, /Firmware/);
  assert.equal(app.query("#demo").hidden, false);
});
