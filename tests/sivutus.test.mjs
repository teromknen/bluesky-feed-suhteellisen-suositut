// node --test tests/sivutus.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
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

// Lukijoiden laskenta (ADR-006). Oikea SQL ajetaan SQLite-kantaan.

const SYOTE = "syote-a";
const FEED = `at://did:plc:tekija/app.bsky.feed.generator/${SYOTE}`;
const LUONTI = readFileSync(new URL("../sivutus/lukijat.sql", import.meta.url), "utf8");

const otsake = (iss) => `Bearer x.${Buffer.from(JSON.stringify({ iss })).toString("base64url")}.y`;

function laskuri(syote = SYOTE, kanta = new DatabaseSync(":memory:")) {
  kanta.exec(LUONTI);
  const LUKIJAT = {
    prepare: (sql) => ({ bind: (...arvot) => ({ run: async () => kanta.prepare(sql).run(...arvot) }) }),
  };
  return {
    kanta,
    env: { ...env, LUKIJAT, SYOTE: syote },
    rivit: () => kanta.prepare("SELECT paiva, syote, lukija, katsoi FROM lukijat").all(),
  };
}

async function kay(e, { auth = otsake("did:plc:lukija"), feed = FEED, ...parametrit } = {}) {
  const pyynto = new Request(`https://x.test${POLKU}?${new URLSearchParams({ feed, limit: 30, ...parametrit })}`, {
    headers: auth ? { Authorization: auth } : {},
  });
  const tyot = [];
  const r = await worker.fetch(pyynto, e, { waitUntil: (t) => tyot.push(t) });
  return { r, tyot };
}

async function kayJaOdota(e, valinnat) {
  const { r, tyot } = await kay(e, valinnat);
  await Promise.all(tyot);
  return r.json();
}

test("lukija on päivässä yksi rivi, ja katsominen jää voimaan", async () => {
  const l = laskuri();
  await kayJaOdota(l.env);
  assert.deepEqual(l.rivit().map((x) => x.katsoi), [0]);
  await kayJaOdota(l.env, { limit: 1 });
  assert.deepEqual(l.rivit().map((x) => x.katsoi), [1]);
  await kayJaOdota(l.env, { auth: otsake("did:plc:lukija#palvelu") });
  assert.deepEqual(l.rivit().map((x) => x.katsoi), [1]);
  await kayJaOdota(l.env, { auth: otsake("did:plc:toinen"), cursor: `${AJO}:30` });
  assert.deepEqual(l.rivit().map((x) => x.katsoi), [1, 1]);
  assert.ok(l.rivit().every((x) => /^[0-9a-f]{64}$/.test(x.lukija)));
});

test("tiiviste vaihtuu päivän ja syötteen mukaan, päivä vaihtuu Suomen keskiyöllä", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: new Date("2027-01-10T21:59:00Z") });
  const a = laskuri();
  const b = laskuri("syote-b", a.kanta);
  await kayJaOdota(a.env);
  await kayJaOdota(b.env, { feed: FEED.replace("syote-a", "syote-b") });
  t.mock.timers.setTime(Date.parse("2027-01-10T22:01:00Z"));
  await kayJaOdota(a.env);
  const rivit = a.rivit();
  assert.deepEqual(rivit.map((x) => [x.paiva, x.syote]), [
    ["2027-01-10", "syote-a"], ["2027-01-10", "syote-b"], ["2027-01-11", "syote-a"],
  ]);
  assert.equal(new Set(rivit.map((x) => x.lukija)).size, 3);
});

test("puuttuva tai rikkinäinen otsake ja väärä syöte eivät kirjoita mitään", async () => {
  const l = laskuri();
  const odotus = await hae(env, { limit: 30 });
  for (const auth of [null, "Bearer", "Bearer x", "Bearer a.b.c", "Bearer a.%%.c", otsake("lukija"), otsake(5), otsake()]) {
    assert.deepEqual(await kayJaOdota(l.env, { auth }), odotus, auth);
  }
  for (const feed of ["at://f", `${FEED}-testi`]) assert.deepEqual(await kayJaOdota(l.env, { feed }), odotus, feed);
  assert.deepEqual(l.rivit(), []);
});

test("tietokannan virhe tai vastaamaton tietokanta ei näy vastauksessa", async () => {
  const odotus = await hae(env, { limit: 30 });
  const rikki = { ...env, SYOTE, LUKIJAT: { prepare: () => { throw new Error("kiintiö"); } } };
  assert.deepEqual(await kayJaOdota(rikki), odotus);
  const jumissa = { ...env, SYOTE, LUKIJAT: { prepare: () => ({ bind: () => ({ run: () => new Promise(() => {}) }) }) } };
  const { r, tyot } = await kay(jumissa);
  assert.deepEqual(await r.json(), odotus);
  assert.equal(tyot.length, 1);
});
