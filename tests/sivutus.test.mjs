// node --test tests/sivutus.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

// _worker.js ei ole .mjs, joten se ladataan data-osoitteena ilman package.json-tiedostoa.
const koodi = readFileSync(new URL("../sivutus/_worker.js", import.meta.url));
const { default: worker } = await import(`data:text/javascript;base64,${koodi.toString("base64")}`);

const POLKU = "/xrpc/app.bsky.feed.getFeedSkeleton";
const uris = (n, alku = "a") => Array.from({ length: n }, (_, i) => `at://did:${alku}/p/${i}`);
const lista = (ajo, feed) => JSON.stringify({ ajo, feed });

function ymparisto(tiedostot) {
  return {
    ASSETS: {
      fetch: async (url) => {
        const sisalto = tiedostot[new URL(url).pathname];
        return sisalto === undefined ? new Response("ei ole", { status: 404 }) : new Response(sisalto);
      },
    },
  };
}

async function hae(env, parametrit = {}) {
  const pyynto = new Request(`https://x.test${POLKU}?${new URLSearchParams({ feed: "at://f", ...parametrit })}`);
  const r = await worker.fetch(pyynto, env);
  assert.equal(r.status, 200);
  assert.equal(r.headers.get("Content-Type"), "application/json; charset=utf-8");
  assert.equal(r.headers.get("Access-Control-Allow-Origin"), "*");
  return r.json();
}

async function selaa(env, limit) {
  const kaikki = [];
  let cursor;
  do {
    const sivu = await hae(env, { limit, ...(cursor && { cursor }) });
    assert.ok(sivu.feed.length > 0 && sivu.feed.length <= limit);
    assert.notEqual(sivu.cursor, cursor ?? null);
    kaikki.push(...sivu.feed.map((x) => x.post));
    cursor = sivu.cursor;
  } while (cursor);
  return kaikki;
}

const AJO = "202701011253";
const feed = uris(210);
const env = ymparisto({ "/listat/uusin.json": lista(AJO, feed), [`/listat/${AJO}.json`]: lista(AJO, feed) });

for (const limit of [1, 10, 30, 100]) {
  test(`sivut antavat koko listan ilman toistoja, limit ${limit}`, async () => {
    assert.deepEqual(await selaa(env, limit), feed);
  });
}

test("limit rajataan välille 1–100, oletus 50", async () => {
  for (const [arvo, odotus] of [["500", 100], ["0", 1], ["-5", 1], ["x", 50], ["", 50], ["1.5", 50]]) {
    assert.equal((await hae(env, { limit: arvo })).feed.length, odotus, arvo);
  }
  assert.equal((await hae(env)).feed.length, 50);
});

test("virheellinen, vanhentunut ja yli menevä cursor päättävät selauksen", async () => {
  for (const cursor of ["x", "../uusin:0", `${AJO}:-1`, `${AJO}:12345`, "202601010000:30", `${AJO}:210`, `${AJO}:9999`]) {
    assert.deepEqual(await hae(env, { cursor }), { feed: [] }, cursor);
  }
});

test("uusi lista kesken selauksen: seuraava sivu jatkaa samaa listaa", async () => {
  const { cursor } = await hae(env, { limit: 30 });
  const uusi = lista("202701011353", uris(200, "b"));
  const paivitetty = ymparisto({
    "/listat/uusin.json": uusi,
    "/listat/202701011353.json": uusi,
    [`/listat/${AJO}.json`]: lista(AJO, feed),
  });
  const sivu = await hae(paivitetty, { limit: 30, cursor });
  assert.deepEqual(sivu.feed.map((x) => x.post), feed.slice(30, 60));
});

test("lista puuttuu tai on HTML-sivu: staattinen varalista", async () => {
  const varalista = { feed: [{ post: "at://did:v/p/1" }] };
  for (const lisa of [{}, { "/listat/uusin.json": "<html>" }]) {
    assert.deepEqual(await hae(ymparisto({ [POLKU]: JSON.stringify(varalista), ...lisa })), varalista);
  }
});

test("tyhjä lista", async () => {
  assert.deepEqual(await hae(ymparisto({ "/listat/uusin.json": lista(AJO, []) })), { feed: [] });
});
