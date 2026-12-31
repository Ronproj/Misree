// GET /api/health?store=jersey-city -> a pass/fail check of everything a card order needs, without charging
// anything, creating anything, or showing any key. Open it before a busy day or after changing keys in Vercel.
// Each check is "ok", "fail" (with what to fix) or "unknown" (Clover didn't give a clear answer).
const C = require('./_clover');

const status = async (url, init) => { try { const r = await fetch(url, init); return { code: r.status, body: await r.json().catch(() => ({})) }; } catch (e) { return { code: 0, err: e.message }; } };

module.exports = async (req, res) => {
  const id = String((req.query && req.query.store) || new URL(req.url, 'http://x').searchParams.get('store') || '');
  const s = C.storeConfig(id);
  if (!s) return C.send(res, 400, { error: 'Use ?store=jersey-city or ?store=jackson-heights' });
  const pre = C.STORES[id];
  const checks = [];
  const add = (name, result, fix) => checks.push({ name, result, ...(result !== 'ok' && fix && { fix }) });

  add('CLOVER_ENV is production', C.ENV === 'production' ? 'ok' : 'fail', 'Set CLOVER_ENV=production for Production in Vercel, then redeploy.');
  for (const [k, v] of [['MERCHANT_ID', s.merchantId], ['API_TOKEN', s.apiToken], ['ECOM_PUBLIC_KEY', s.ecomPublic], ['ECOM_PRIVATE_KEY', s.ecomPrivate]]) {
    const bad = !v ? 'missing' : v !== v.trim() ? 'has a space or line break at the start or end' : '';
    add(`${pre}_${k} is set`, bad ? 'fail' : 'ok', `${pre}_${k} ${bad}. Fix it in Vercel (Production), then redeploy.`);
  }
  if (!C.canPay(s)) return C.send(res, 200, { store: id, ready: false, checks });

  // REST API token: each permission the site uses, read-only.
  const api = `${C.HOSTS.api}/v3/merchants/${s.merchantId}`;
  const auth = { headers: { Authorization: `Bearer ${s.apiToken}`, Accept: 'application/json' } };
  const tokFix = perm => `The API token can't ${perm}. In this store's Clover: Setup > API Tokens, make a new token with Inventory Read, Merchant Read, Orders Read and Write, Payments Read, put it in ${pre}_API_TOKEN, then redeploy.`;
  const m = await status(api, auth);
  add('API token belongs to this merchant', m.code === 200 ? (m.body.id === s.merchantId ? 'ok' : 'fail') : m.code === 401 || m.code === 403 ? 'fail' : 'unknown',
    m.code === 200 ? `The token is for a different merchant than ${pre}_MERCHANT_ID.` : tokFix('read the merchant (or it belongs to the other store)'));
  for (const [path, perm] of [['/items?limit=1', 'read the menu (Inventory Read)'], ['/orders?limit=1', 'read orders (Orders Read)'], ['/payments?limit=1', 'read payments (Payments Read)']]) {
    const r = await status(api + path, auth);
    add(`API token can ${perm}`, r.code === 200 ? 'ok' : r.code === 401 || r.code === 403 ? 'fail' : 'unknown', tokFix(perm));
  }
  // Orders Write without writing: updating an order that doesn't exist answers "not found" only when writing is allowed.
  const w = await status(`${api}/orders/ZZZZZZZZZZZZZ`, { method: 'POST', headers: { ...auth.headers, 'Content-Type': 'application/json' }, body: '{}' });
  add('API token can create orders (Orders Write)', w.code === 404 || w.code === 400 ? 'ok' : w.code === 401 || w.code === 403 ? 'fail' : 'unknown', tokFix('create orders (Orders Write)'));

  // Ecommerce private key: the key that charges the card.
  const eauth = { headers: { Authorization: `Bearer ${s.ecomPrivate}`, Accept: 'application/json' } };
  const e = await status(`${C.HOSTS.ecom}/v1/orders?limit=1`, eauth);
  add('Ecommerce private key is accepted', e.code === 200 ? 'ok' : e.code === 401 || e.code === 403 ? 'fail' : 'unknown',
    `Clover rejected ${pre}_ECOM_PRIVATE_KEY. In this store's Clover: Setup > Ecommerce > Ecommerce API Tokens ("Hosted iFrame + API/SDK"), copy the private key into it, then redeploy.`);
  // The public key (card boxes) and private key (charge) must be the same pair, from this store.
  const k = await status(`${C.HOSTS.ecom}/pakms/apikey`, eauth);
  if (k.code === 200 && k.body.apiAccessKey) {
    add('Public and private ecommerce keys are a matching pair', k.body.apiAccessKey === s.ecomPublic ? 'ok' : 'fail',
      `${pre}_ECOM_PUBLIC_KEY isn't the public key that goes with the private key. Copy both from the same row in this store's Clover Ecommerce API Tokens, then redeploy.`);
    if (k.body.merchantUuid) add('Ecommerce keys belong to this merchant', k.body.merchantUuid === s.merchantId ? 'ok' : 'fail',
      `The ecommerce keys are from a different Clover merchant (maybe the other store). Make them in this store's Clover.`);
  } else add('Public and private ecommerce keys are a matching pair', 'unknown', 'Clover would not say. Check that both were copied from the same row in Ecommerce API Tokens.');

  const ready = checks.every(c => c.result !== 'fail');
  C.send(res, 200, { store: id, ready, checks });
};
