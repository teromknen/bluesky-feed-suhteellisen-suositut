// Syötteen sivutus: lukee limit- ja cursor-parametrit ja palauttaa sivun valmiista listasta.
// ADR: docs/decisions/ADR-005-sivutus-uudella-cloudflare-tililla.md
// Ei syötekohtaisia arvoja. Ei lue Authorization-otsaketta, jossa on lukijan tunniste.

const OTSAKKEET = {
  "Content-Type": "application/json; charset=utf-8",
  "Access-Control-Allow-Origin": "*",
};
const CURSOR = /^(\d{12}):(\d{1,4})$/;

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

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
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
