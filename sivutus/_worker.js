// Syötteen sivutus: lukee limit- ja cursor-parametrit ja palauttaa sivun valmiista listasta.
// ADR: docs/decisions/ADR-005-sivutus-uudella-cloudflare-tililla.md
// Ei syötekohtaisia arvoja.
// Laskee päivän lukijat, jos projektilla on D1-sidos LUKIJAT ja muuttuja SYOTE.
// ADR: docs/decisions/ADR-006-lukijamaarat-syotteittain.md

const OTSAKKEET = {
  "Content-Type": "application/json; charset=utf-8",
  "Access-Control-Allow-Origin": "*",
};
const CURSOR = /^(\d{12}):(\d{1,4})$/;

const KIRJAA_LUKIJA = `INSERT INTO lukijat VALUES (?, ?, ?, ?)
  ON CONFLICT DO UPDATE SET katsoi = 1 WHERE katsoi < excluded.katsoi`;

const vastaa = (sisalto) => new Response(JSON.stringify(sisalto), { headers: OTSAKKEET });

function lueLimit(arvo) {
  return /^-?\d+$/.test(arvo ?? "") ? Math.min(Math.max(Number(arvo), 1), 100) : 50;
}

async function lueLista(env, url, nimi) {
  const r = await env.ASSETS.fetch(new URL(`/listat/${nimi}.json`, url));
  if (!r.ok) return null;
  try {
    return await r.json();
  } catch {
    return null; // Pages voi vastata puuttuvaan tiedostoon HTML-sivulla
  }
}

// Lukijan DID pyynnön jwt:stä. Allekirjoitusta ei tarkisteta (ADR-006).
function lueTunniste(request) {
  const jwt = /^Bearer [^.]+\.([^.]+)\./.exec(request.headers.get("Authorization") ?? "");
  if (!jwt) return null;
  const { iss } = JSON.parse(atob(jwt[1].replaceAll("-", "+").replaceAll("_", "/")));
  return typeof iss === "string" && iss.startsWith("did:") ? iss.split("#")[0] : null;
}

async function laskeLukija(request, env, url) {
  const parametrit = url.searchParams;
  if (!parametrit.get("feed")?.endsWith(`/app.bsky.feed.generator/${env.SYOTE}`)) return;
  const did = lueTunniste(request);
  if (!did) return;
  const paiva = new Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Helsinki" }).format(new Date());
  const tavut = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(`${paiva}|${env.SYOTE}|${did}`));
  const lukija = Array.from(new Uint8Array(tavut), (t) => t.toString(16).padStart(2, "0")).join("");
  // Sovellus esilataa viereisen syötteen, mutta kysyy uusia (limit=1) vain näkyvissä olevaan.
  const katsoi = parametrit.get("cursor") || parametrit.get("limit") === "1" ? 1 : 0;
  await env.LUKIJAT.prepare(KIRJAA_LUKIJA).bind(paiva, env.SYOTE, lukija, katsoi).run();
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    // Vastaus ei odota laskentaa, eikä laskennan virhe vaikuta siihen.
    if (env.LUKIJAT && env.SYOTE) ctx.waitUntil(laskeLukija(request, env, url).catch(() => {}));

    const limit = lueLimit(url.searchParams.get("limit"));
    const cursor = url.searchParams.get("cursor");

    let nimi = "uusin";
    let kohta = 0;
    if (cursor) {
      const osat = CURSOR.exec(cursor);
      if (!osat) return vastaa({ feed: [] });
      nimi = osat[1];
      kohta = Number(osat[2]);
    }

    const lista = await lueLista(env, url, nimi);
    if (!lista) {
      if (cursor) return vastaa({ feed: [] }); // lista on poistunut: selaus päättyy
      const varalista = await env.ASSETS.fetch(new URL(url.pathname, url));
      return new Response(varalista.body, { status: varalista.status, headers: OTSAKKEET });
    }

    const loppu = kohta + limit;
    const sivu = { feed: lista.feed.slice(kohta, loppu).map((post) => ({ post })) };
    if (loppu < lista.feed.length) sivu.cursor = `${lista.ajo}:${loppu}`;
    return vastaa(sivu);
  },
};
