import assert from "node:assert/strict";
import { test } from "node:test";
import worker from "./index.js";

const get = (path, init) =>
  worker.fetch(
    new Request("https://w.dev" + path, init),
  );

test("Safari downloads a profile", async () => {
  const start = await get("/udid");
  assert.match(await start.text(),
    /href="\/profile"/);
  const res = await get("/profile");
  assert.equal(
    res.headers.get("content-type"),
    "application/x-apple-aspen-config",
  );
  const xml = await res.text();
  assert.ok(xml.includes(
    "<string>https://w.dev/reply</string>",
  ));
  const attrs = xml.split("<array>")[1]
    .split("</array>")[0].trim();
  assert.equal(attrs,
    "<string>UDID</string>");
});

const reply = (id) => get("/reply", {
  method: "POST",
  body: "0\u0082<key>UDID</key>\n" +
    "<string>" + id + "</string>",
});

test("redirect uses a fragment", async () => {
  const id = "00008130-0123456789ABCDEF";
  const res = await reply(id);
  assert.equal(res.status, 301);
  assert.equal(res.headers.get("location"),
    "https://w.dev/done#" + id);
  const page = await get("/done");
  for (const r of [res, page]) {
    assert.equal(
      r.headers.get("cache-control"),
      "no-store",
    );
  }
  assert.match(await page.text(),
    /Copy UDID/);
});

test("reject bad replies", async () => {
  for (const id of ["", "<script>", "a&b"]) {
    assert.equal((await reply(id)).status,
      400);
  }
  assert.equal((await get("/reply")).status,
    404);
});

test("no unscoped installer", async () => {
  for (const path of [
    "/install", "/manifest.plist", "/app.ipa",
  ]) {
    assert.equal((await get(path)).status,
      404);
  }
});

const route = "/install/one-hundo";
const plist = route + "/manifest.plist";
const asset = "schema-123-1.ipa";
const meta = {
  bundle: "com.gastly92.onehundo.schema",
  version: "1.2.3",
  asset,
};

test("directory and install link", async () => {
  const home = await (await get("/")).text();
  assert.ok(home.includes(route));
  assert.ok(home.includes('href="/udid"'));
  const html = await (await get(route)).text();
  assert.ok(html.includes(
    encodeURIComponent("https://w.dev" + plist),
  ));
});

test("serve a matching build", async (t) => {
  const root = "https://github.com/Gastly92/" +
    "one-hundo/releases/download/schema-install/";
  t.mock.method(globalThis, "fetch", async url => {
    if (url === root + "schema.json") {
      return Response.json(meta);
    }
    assert.equal(url, root + asset);
    return new Response("IPA");
  });
  const xml = await (await get(plist)).text();
  assert.ok(xml.includes(meta.bundle));
  assert.ok(xml.includes(meta.version));
  assert.ok(xml.includes(
    "https://w.dev" + route + "/" + asset,
  ));
  const res = await get(route + "/" + asset);
  assert.equal(await res.text(), "IPA");
  const stale = await get(route + "/schema-1-1.ipa");
  assert.equal(stale.status, 503);
});

test("reject unknown sources", async (t) => {
  const f = t.mock.method(globalThis, "fetch",
    async () => new Response("bad"));
  for (const path of [
    "/install/other/manifest.plist",
    route + "/other.ipa", route + "/a/b",
  ]) {
    assert.equal((await get(path)).status, 404);
  }
  assert.equal(f.mock.callCount(), 0);
});

test("reject bad release data", async (t) => {
  for (const change of [
    { bundle: "other" }, { version: "<x>" },
    { asset: "https://other.example/x.ipa" },
    null,
  ]) {
    const mock = t.mock.method(globalThis,
      "fetch", async () => change ?
        Response.json({ ...meta, ...change }) :
        new Response(null, { status: 404 }));
    assert.equal((await get(plist)).status, 503);
    mock.mock.restore();
  }
});
