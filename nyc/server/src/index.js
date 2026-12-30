// Train alert server for NYC Brief. Downloads the MTA's public alert feed, stores a copy, and gives that copy to the app.
// The MTA's terms require this: apps for the public may not call its servers directly.
// It never sees ZIP codes or train choices, and keeps no log of who asked.
import { DurableObject } from 'cloudflare:workers';

const FEED = 'https://api-endpoint.mta.info/Dataservice/mtagtfsfeeds/camsys%2Fsubway-alerts.json';
const FRESH = 45e3;       // ask the MTA again once our copy is this old
const TOO_OLD = 15 * 60e3; // if the MTA is down, stop handing out a copy older than this
const RETRY = 15e3;       // wait between tries while the MTA is failing
const PART = 1024 * 1024; // stored in pieces, well under the row size limit
const HEADERS = { 'Access-Control-Allow-Origin': '*', 'Access-Control-Expose-Headers': 'X-Fetched-At', 'Cache-Control': 'no-store' };
const say = (status, text) => new Response(text + '\n', { status, headers: { ...HEADERS, 'Content-Type': 'text/plain; charset=utf-8' } });

export class Feed extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.feed = env.FEED_URL || FEED; this.tried = 0; this.job = null;
    ctx.storage.sql.exec('CREATE TABLE IF NOT EXISTS copy (part INTEGER PRIMARY KEY, at INTEGER, data BLOB)');
    const rows = ctx.storage.sql.exec('SELECT at, data FROM copy ORDER BY part').toArray();
    this.at = rows.length ? rows[0].at : 0;
    this.parts = rows.map(r => r.data);
  }
  async download() {
    this.tried = Date.now();
    const r = await fetch(this.feed, { signal: AbortSignal.timeout(10e3) });
    if (!r.ok) throw new Error('MTA answered ' + r.status);
    const all = await r.arrayBuffer(), start = new TextDecoder().decode(all.slice(0, 2000)), end = new TextDecoder().decode(all.slice(-20)).trim();
    if (!start.trimStart().startsWith('{') || !start.includes('"header"') || !end.endsWith('}')) throw new Error('MTA sent something unexpected');
    const parts = [], at = Date.now();
    for (let i = 0; i < all.byteLength; i += PART) parts.push(all.slice(i, i + PART));
    this.ctx.storage.transactionSync(() => {
      this.ctx.storage.sql.exec('DELETE FROM copy');
      parts.forEach((p, i) => this.ctx.storage.sql.exec('INSERT INTO copy VALUES (?, ?, ?)', i, at, p));
    });
    this.parts = parts; this.at = at;
  }
  async fetch() {
    const now = Date.now();
    if (now - this.at > FRESH && (this.job || now - this.tried > RETRY)) {
      this.job = this.job || this.download().catch(e => console.error(e.message)).finally(() => { this.job = null; }); // everyone waiting shares one download
      await this.job;
    }
    if (!this.parts.length || Date.now() - this.at > TOO_OLD) return say(503, 'Train alerts are unavailable right now.');
    return new Response(new Blob(this.parts).stream(), { headers: { ...HEADERS, 'Content-Type': 'application/json; charset=utf-8', 'X-Fetched-At': String(Math.floor(this.at / 1000)) } });
  }
}

export default {
  async fetch(request, env) {
    if (request.method !== 'GET') return say(405, 'Only GET is supported.');
    const path = new URL(request.url).pathname;
    if (path === '/') return say(200, 'Train alert server for the NYC Brief watch app. Alerts were obtained from the MTA and stored here. They may not be real time.');
    if (path !== '/subway-alerts.json') return say(404, 'Not found.');
    return env.FEED.get(env.FEED.idFromName('subway')).fetch(request);
  }
};
