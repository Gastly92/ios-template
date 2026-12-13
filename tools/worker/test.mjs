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

test("directory offers UDID only", async () => {
  const home = await (await get("/")).text();
  assert.ok(home.includes('href="/udid"'));
  assert.doesNotMatch(home, /install|ipa/i);
});

test("no installer or proxy", async (t) => {
  const upstream = t.mock.method(
    globalThis, "fetch",
    async () => new Response("unexpected"),
  );
  const app = "/install/one-hundo";
  for (const path of [
    "/install", "/manifest.plist", "/app.ipa",
    app, app + "/manifest.plist",
    app + "/schema-123-1.ipa",
    app + "/schema.json",
  ]) {
    for (const method of ["GET", "HEAD"]) {
      const res = await get(path, { method });
      assert.equal(res.status, 404);
    }
  }
  assert.equal(upstream.mock.callCount(), 0);
});
