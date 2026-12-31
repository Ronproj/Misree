// Shared Clover helpers for the order API (Vercel serverless functions).
// Each cafe is its own Clover merchant, so every call names a store and uses that store's keys.
// Keys live in Vercel environment variables, never in the page. See README "Online ordering".

const { randomInt, createHmac, timingSafeEqual } = require('crypto');

const ENV = process.env.CLOVER_ENV === 'production' ? 'production' : 'sandbox';
const HOSTS = {
  sandbox: { api: 'https://apisandbox.dev.clover.com', ecom: 'https://scl-sandbox.dev.clover.com', sdk: 'https://checkout.sandbox.dev.clover.com/sdk.js' },
  production: { api: 'https://api.clover.com', ecom: 'https://scl.clover.com', sdk: 'https://checkout.clover.com/sdk.js' },
}[ENV];

// Store id (as used by the site) -> environment variable prefix.
const STORES = { 'jersey-city': 'CLOVER_JC', 'jackson-heights': 'CLOVER_JH' };

function storeConfig(id) {
  const p = STORES[id];
  if (!p) return null;
  const e = process.env;
  return {
    id,
    merchantId: e[p + '_MERCHANT_ID'],
    apiToken: e[p + '_API_TOKEN'],           // REST API token (menu and orders)
    ecomPublic: e[p + '_ECOM_PUBLIC_KEY'],   // Ecommerce public key, used by the card fields in the browser
    ecomPrivate: e[p + '_ECOM_PRIVATE_KEY'], // Ecommerce private key, used to charge on the server
  };
}
const canMenu = s => !!(s && s.merchantId && s.apiToken);
const canPay = s => canMenu(s) && !!(s.ecomPublic && s.ecomPrivate);

class CloverError extends Error {
  constructor(status, body, where) { super(`Clover ${where} failed (${status})`); this.status = status; this.body = body; }
}

async function call(url, opts, where) {
  const r = await fetch(url, opts);
  const text = await r.text();
  let body; try { body = text ? JSON.parse(text) : {}; } catch { body = { raw: text }; }
  if (!r.ok) throw new CloverError(r.status, body, where);
  return body;
}
const rest = (s, path, init = {}) => call(`${HOSTS.api}/v3/merchants/${s.merchantId}${path}`, {
  ...init, headers: { Authorization: `Bearer ${s.apiToken}`, 'Content-Type': 'application/json', Accept: 'application/json', ...(init.headers || {}) },
}, 'REST ' + path.split('?')[0]);

// Clover list endpoints page with limit/offset; read every page.
async function all(s, path) {
  const out = [];
  for (let offset = 0; ; offset += 1000) {
    const sep = path.includes('?') ? '&' : '?';
    const page = await rest(s, `${path}${sep}limit=1000&offset=${offset}`);
    out.push(...(page.elements || []));
    if (!page.elements || page.elements.length < 1000) return out;
  }
}

// Menu: categories in Clover's order, each with its visible, available items and their option groups.
async function loadMenu(s) {
  const [cats, items, groups] = await Promise.all([
    all(s, '/categories'),
    all(s, '/items?expand=categories,modifierGroups'),
    all(s, '/modifier_groups?expand=modifiers'),
  ]);
  return normalizeMenu(cats, items, groups);
}

function normalizeMenu(cats, items, groups) {
  const G = new Map(groups.map(g => [g.id, g]));
    const opts = i => ((i.modifierGroups && i.modifierGroups.elements) || []).map(r => G.get(r.id)).filter(Boolean)
    .map(g => ({
      id: g.id, name: g.name,
      min: g.minRequired || 0, max: g.maxAllowed || 0, // 0 means no limit
      mods: ((g.modifiers && g.modifiers.elements) || []).filter(m => m.available !== false).map(m => ({ id: m.id, name: m.name, price: m.price || 0 })),
    })).filter(g => g.mods.length);
  // Register-only buttons (such as "FIRE ENTREE") have no price; never sell them online.
  const priced = i => i.price > 0 || opts(i).some(g => g.mods.some(m => m.price > 0));
  const sellable = items.filter(i => !i.hidden && i.available !== false && i.priceType !== 'VARIABLE' && priced(i));
  const shape = i => ({ id: i.id, name: i.name, price: i.price || 0, desc: i.alternateName || '', opts: opts(i) });
  const sorted = [...cats].sort((a, b) => (a.sortOrder || 0) - (b.sortOrder || 0));
  const out = sorted.map(c => ({
    id: c.id, name: c.name,
    items: sellable.filter(i => ((i.categories && i.categories.elements) || []).some(x => x.id === c.id)).map(shape),
  })).filter(c => c.items.length);
  // Items with no category would otherwise never show; list them under a catch-all section.
  const loose = sellable.filter(i => !((i.categories && i.categories.elements) || []).some(x => cats.some(c => c.id === x.id)));
  if (loose.length) out.push({ id: 'uncategorized', name: out.length ? 'More' : 'Menu', items: loose.map(shape) });
  return { categories: out };
}

// Opening hours from the cafe's Clover (Setup > Business Information > Hours), as 7 lists (Sunday first) of
// [open, close] in minutes after midnight; a close past 1440 runs into the next morning. null when none are set
// or the token can't read them, in which case pickup times aren't restricted.
const DAYS = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'];
const hm = v => Math.floor(Number(v) / 100) * 60 + (Number(v) % 100);
const HOURS_CACHE = {};
async function loadHours(s) {
  const c = HOURS_CACHE[s.id];
  if (c && Date.now() - c.at < 10 * 60e3) return c.hours;
  let hours = null;
  try {
    const sets = await all(s, '/opening_hours');
    const out = DAYS.map(() => []);
    for (const set of sets) DAYS.forEach((d, i) => {
      for (const r of (set[d] && set[d].elements) || []) {
        const a = hm(r.start); let b = hm(r.end);
        if (!(a >= 0) || !(b >= 0)) continue;
        if (b <= a) b += 1440;
        out[i].push([a, b]);
      }
    });
    if (out.some(x => x.length)) hours = out.map(x => x.sort((p, q) => p[0] - q[0]));
  } catch (e) { console.error('opening hours unavailable', s.id, e.message); }
  HOURS_CACHE[s.id] = { at: Date.now(), hours };
  return hours;
}

// Same rules as the order page: the cafe must be open now, and a chosen time must be at least 15 minutes out
// and at least 15 minutes before closing. Times are the cafe's clock (New York).
const LEAD = 15, LAST = 15;
function nyNow(d = new Date()) {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' })
    .formatToParts(d).map(x => [x.type, x.value]));
  return { day: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(p.weekday), min: (Number(p.hour) % 24) * 60 + Number(p.minute) };
}
// pickupDay: days from today for an order placed ahead while the cafe is closed (0 = today).
function pickupProblem(hours, pickupMin, pickupDay) {
  if (!hours) return null;
  const n = nyNow();
  const w = hours[n.day].map(x => [...x]);
  for (const [a, b] of hours[(n.day + 6) % 7]) if (b > 1440) w.push([0, b - 1440]);
  const open = w.some(([a, b]) => n.min >= a && n.min + LEAD <= b - LAST);
  if (!open && pickupMin == null) return "The cafe is closed right now. Please pick a time to order ahead. You have not been charged.";
  if (pickupMin == null) return null;
  const t = Number(pickupMin), k = pickupDay == null ? 0 : Number(pickupDay);
  if (!Number.isInteger(k) || k < 0 || k > 7 || !Number.isFinite(t)) return 'That pickup time is not valid. Please pick a new time. You have not been charged.';
  if (k === 0 && t < n.min + LEAD - 5) return 'That pickup time has passed. Please pick a new time. You have not been charged.';
  if (k > 0 && open) return 'Please pick a time for today. You have not been charged.';
  const day = k === 0 ? w : hours[(n.day + k) % 7];
  if (!day.some(([a, b]) => t >= a && t <= Math.min(b, 1440) - LAST)) return "That pickup time is outside the cafe's hours. Please pick a new time. You have not been charged.";
  return null;
}

// Cart lines from the browser -> an atomic order cart. Prices and tax always come from Clover, never the browser.
// Quantity is sent as repeated line items, which keeps each line's modifiers and note on the kitchen ticket.
// number is the order number the customer sees. It leads both the title and the note, because Clover prints the
// note only when "Show order notes" is on, and may leave the title off when order numbers are set to None.
function buildCart(body, number) {
  const lines = Array.isArray(body.lines) ? body.lines : [];
  if (!lines.length || lines.length > 40) throw new Error('Your order needs between 1 and 40 lines.');
  const lineItems = [];
  for (const l of lines) {
    const qty = Math.floor(Number(l.qty));
    if (typeof l.itemId !== 'string' || !(qty >= 1 && qty <= 20)) throw new Error('One of the items in your order is not valid.');
    const mods = (Array.isArray(l.modIds) ? l.modIds : []).filter(m => typeof m === 'string').slice(0, 20);
    const note = typeof l.note === 'string' ? l.note.slice(0, 200) : '';
    for (let k = 0; k < qty; k++) {
      lineItems.push({ item: { id: l.itemId }, ...(mods.length && { modifications: mods.map(id => ({ modifier: { id } })) }), ...(note && { note }) });
    }
  }
  if (lineItems.length > 60) throw new Error('That order is too large to place online. Please call the cafe.');
  const name = String(body.name || '').trim().slice(0, 60);
  const phone = usPhone(body.phone) || String(body.phone || '').trim().slice(0, 30);
  const pickup = String(body.pickup || 'ASAP').trim().slice(0, 40);
  const tag = number ? `#${number} ` : '';
  const orderCart = {
    lineItems,
    title: `${tag}ONLINE PICKUP${pickup === 'ASAP' ? '' : ' ' + pickup}: ${name}`.slice(0, 127),
    note: `${tag}Online order for pickup ${pickup}. ${name}${phone ? ', ' + phone : ''}`.slice(0, 255),
  };
  if (process.env.CLOVER_ORDER_TYPE_ID) orderCart.orderType = { id: process.env.CLOVER_ORDER_TYPE_ID };
  return { orderCart, name, phone, pickup };
}

// A real 10-digit US phone number, as "(201) 555-0123", or null. Same rule as the order page.
function usPhone(v) {
  let d = String(v || '').replace(/\D/g, '');
  if (d.length === 11 && d[0] === '1') d = d.slice(1);
  return /^[2-9]\d{2}[2-9]\d{6}$/.test(d) ? `(${d.slice(0, 3)}) ${d.slice(3, 6)}-${d.slice(6)}` : null;
}

// Short order number, made before the order so it can be on the ticket. No vowels or look-alike characters
// (0/O, 1/I/L, 5/S), so staff and customers can read it out.
const ORDER_CHARS = '2346789BCDFGHJKMNPQRTVWXYZ';
const orderNumber = () => Array.from({ length: 4 }, () => ORDER_CHARS[randomInt(ORDER_CHARS.length)]).join('');

const quote = (s, orderCart) => rest(s, '/atomic_order/checkouts', { method: 'POST', body: JSON.stringify({ orderCart }) });
const createOrder = (s, orderCart) => rest(s, '/atomic_order/orders', { method: 'POST', body: JSON.stringify({ orderCart }) });
const deleteOrder = (s, id) => rest(s, `/orders/${id}`, { method: 'DELETE' });
const printOrder = (s, id) => rest(s, '/print_event', { method: 'POST', body: JSON.stringify({ orderRef: { id } }) });

// Charge the card token against the Clover order, so the payment is attached to that order.
const payOrder = (s, orderId, token, ip, email) => call(`${HOSTS.ecom}/v1/orders/${orderId}/pay`, {
  method: 'POST',
  headers: { Authorization: `Bearer ${s.ecomPrivate}`, 'Content-Type': 'application/json', Accept: 'application/json', ...(ip && { 'x-forwarded-for': ip }) },
  body: JSON.stringify({ source: token, ecomind: 'ecom', ...(email && { email }) }),
}, 'payment');

// Whether a payment is already on the order; used when the charge request failed without a clear answer.
async function isPaid(s, id) {
  const o = await rest(s, `/orders/${id}?expand=payments`);
  return ((o.payments && o.payments.elements) || []).some(p => p.result === 'SUCCESS');
}
// Ids of items that sold out (or were hidden) after the customer opened the menu; [] when all are fine.
function soldOut(menu, lines) {
  const ids = new Set(menu.categories.flatMap(c => c.items.map(i => i.id)));
  return lines.filter(l => !ids.has(l.itemId)).map(l => l.itemId);
}
// Clover prices a cart whose options carry only an id, but refuses to create the order ("data validation error").
// Each option also needs its name and price, taken here from the cafe's own menu, never from the browser.
// Returns the ids of options that are no longer on that item; [] when all are fine.
function nameOptions(menu, orderCart) {
  const items = new Map(menu.categories.flatMap(c => c.items.map(i => [i.id, i])));
  const gone = [];
  for (const line of orderCart.lineItems) for (const m of line.modifications || []) {
    const opt = ((items.get(line.item.id) || {}).opts || []).flatMap(g => g.mods).find(o => o.id === m.modifier.id);
    if (!opt) { gone.push(m.modifier.id); continue; }
    m.name = opt.name;
    m.amount = opt.price;
  }
  return gone;
}

// The cafes' Clover prices carry a 4% card markup (a $3.00 chai is stored as $3.12). Online, show and charge the
// menu-board price instead: take the 4% off and round to the nearest 25 cents. A price that is already a whole
// quarter (such as $13.00) was entered without the markup and stays as it is.
const MARKUP = 1.04;
function evenCents(p) {
  if (!(p > 0) || p % 25 === 0) return p || 0;
  return Math.max(25, Math.round(p / MARKUP / 25) * 25);
}
// The menu as the customer sees it, with even prices. loadMenu keeps Clover's own prices for building orders.
function evenMenu(menu) {
  return { categories: menu.categories.map(c => ({ ...c, items: c.items.map(i => ({
    ...i, price: evenCents(i.price), opts: i.opts.map(g => ({ ...g, mods: g.mods.map(m => ({ ...m, price: evenCents(m.price) })) })),
  })) })) };
}
// Online card fee, per cafe, as a fraction of the even subtotal. With a fee, Clover charges its own (card) prices
// and the page shows the difference as a "Card fee" line at checkout. With 0, each line gets a discount down to
// the even price, so the customer pays the menu-board price. Jackson Heights is 0 because New York (General
// Business Law 518) doesn't allow a card surcharge added only at checkout; the card price has to be shown up front.
// New Jersey allows it if the menu and the checkout page say so, which the order page does.
const CARD_FEE = { 'jersey-city': 0.04, 'jackson-heights': 0 };
const cardFee = id => CARD_FEE[id] || 0;
// Apple Pay, per cafe. Turn a cafe on only after its Clover dashboard (Ecommerce Payments > Apple Pay) shows the
// site's domain as Verified; the verification file lives at /.well-known/apple-developer-merchantid-domain-association.
// Card payment is unaffected either way, and the button only shows in Safari on Apple devices with a card in Wallet.
const APPLE_PAY = { 'jersey-city': true, 'jackson-heights': true };
const applePay = id => !!APPLE_PAY[id];
// Returns the cart's totals before tax in cents: raw (Clover's prices) and even (the prices shown on the page).
function evenCart(menu, orderCart, storeId) {
  const fee = cardFee(storeId) > 0;
  let rawSum = 0, evenSum = 0;
  const items = new Map(menu.categories.flatMap(c => c.items.map(i => [i.id, i])));
  for (const line of orderCart.lineItems) {
    const it = items.get(line.item.id);
    if (!it) continue;
    const mods = (line.modifications || []).map(m => it.opts.flatMap(g => g.mods).find(o => o.id === m.modifier.id)).filter(Boolean);
    const raw = it.price + mods.reduce((a, m) => a + m.price, 0);
    const even = evenCents(it.price) + mods.reduce((a, m) => a + evenCents(m.price), 0);
    rawSum += raw; evenSum += even;
    if (!fee && even < raw) line.discounts = [{ name: 'Online menu price', amount: even - raw }];
  }
  return { raw: rawSum, even: evenSum };
}

// Receipts. A receipt link names the cafe and the Clover order, plus a signature only our server can make, so
// nobody can open another customer's receipt by guessing order ids. The signing secret is RECEIPT_SECRET if set,
// otherwise the cafe's own API token (changing either one retires the old links). A rewards account can keep the
// same {store, id, k} triples later and list them.
function receiptKey(s, orderId) {
  const secret = process.env.RECEIPT_SECRET || s.apiToken || '';
  return createHmac('sha256', 'misree-receipt|' + secret).update(s.id + '|' + orderId).digest('base64url').slice(0, 22);
}
function receiptOk(s, orderId, k) {
  if (typeof k !== 'string' || typeof orderId !== 'string' || !/^[A-Z0-9]{8,20}$/.test(orderId)) return false;
  const a = Buffer.from(receiptKey(s, orderId)), b = Buffer.from(k);
  return a.length === b.length && timingSafeEqual(a, b);
}
async function loadReceipt(s, orderId) {
  // Payments and refunds need the token's Payments Read permission. Without it, read the order alone: the totals
  // still come out right from the order itself; only the card's last 4 digits and refunds are left off.
  const order = await rest(s, `/orders/${orderId}?expand=payments,refunds,discounts`).catch(e => {
    if (e instanceof CloverError && (e.status === 401 || e.status === 403)) return rest(s, `/orders/${orderId}?expand=discounts`);
    throw e;
  });
  const lines = await all(s, `/orders/${orderId}/line_items?expand=modifications,discounts`);
  return shapeReceipt(order, lines, s.id);
}
const els = x => (x && x.elements) || [];
const STORE_NAMES = { 'jersey-city': 'Jersey City', 'jackson-heights': 'Jackson Heights' };
const dollars = c => Math.round(c) / 100;
// A Clover order -> one receipt, in the same shape the rewards account will list. Money is in dollars. Lines show
// the even menu prices the order page showed, then any card fee, tax and the amount actually charged. Returns null
// for an order that was never paid (a declined card), which has no receipt.
function shapeReceipt(order, lines, storeId) {
  const paid = els(order.payments).filter(p => p.result === 'SUCCESS');
  const state = String(order.paymentState || '');
  if (!paid.length && !/PAID|REFUNDED/.test(state)) return null;
  const groups = new Map();
  let discount = els(order.discounts).reduce((a, d) => a - (d.amount || 0), 0);
  let charged = 0; // the order's lines at the price Clover charged, before tax and other discounts
  for (const l of lines) {
    if (l.exchanged) continue;
    const mods = els(l.modifications).map(m => ({ name: m.name || '', amount: m.amount || 0 }));
    const each = evenCents(l.price || 0) + mods.reduce((a, m) => a + evenCents(m.amount), 0);
    const ds = els(l.discounts);
    // "Online menu price" discounts only bring a line down to the even price, which `each` already is.
    charged += (l.price || 0) + mods.reduce((a, m) => a + m.amount, 0) + ds.filter(d => d.name === 'Online menu price').reduce((a, d) => a + (d.amount || 0), 0);
    discount += ds.filter(d => d.name !== 'Online menu price').reduce((a, d) => a - (d.amount || 0), 0);
    const options = mods.map(m => m.name).filter(n => n && !/^Regular/.test(n));
    const note = l.note || '';
    const key = JSON.stringify([l.name, options, note, each]);
    const g = groups.get(key);
    if (g) { g.qty++; g.cents += each; }
    else groups.set(key, { name: l.name || 'Item', qty: 1, options, note, cents: each });
  }
  const out = [...groups.values()].map(({ cents, ...g }) => ({ ...g, price: dollars(cents) }));
  const subtotal = [...groups.values()].reduce((a, g) => a + g.cents, 0);
  // With a card fee, Clover charged its own (card) prices; the fee is the difference from the even prices.
  const fee = cardFee(storeId) > 0 ? Math.max(0, charged - subtotal) : 0;
  const tip = paid.reduce((a, p) => a + (p.tipAmount || 0), 0);
  const total = paid.length ? paid.reduce((a, p) => a + (p.amount || 0), 0) : (order.total || 0);
  const tax = paid.length ? paid.reduce((a, p) => a + (p.taxAmount || 0), 0) : Math.max(0, total - (subtotal + fee - discount));
  const refunded = els(order.refunds).reduce((a, r) => a + (r.amount || 0), 0)
    || paid.reduce((a, p) => a + els(p.refunds).reduce((b, r) => b + (r.amount || 0), 0), 0);
  const card = paid.map(p => p.cardTransaction).find(c => c && c.last4);
  // The order page writes "#ABCD ONLINE PICKUP [time]: Name" as the title (see buildCart).
  const t = String(order.title || '').match(/^(?:#(\w{4}) )?ONLINE PICKUP(?: (.+?))?: (.*)$/);
  return {
    number: t ? t[1] || null : null, store: storeId, storeName: STORE_NAMES[storeId] || storeId,
    placedAt: order.createdTime || (paid[0] && paid[0].createdTime) || null,
    pickup: t ? t[2] || 'ASAP' : null, name: t ? t[3] || null : null, channel: t ? 'online' : 'in-store',
    lines: out, subtotal: dollars(subtotal), discount: dollars(discount), fee: dollars(fee), feeRate: cardFee(storeId),
    tax: dollars(tax), tip: dollars(tip), total: dollars(total), refunded: dollars(refunded),
    paidWith: card ? { brand: card.cardType || null, last4: card.last4 } : null,
  };
}

function send(res, status, data, cache) {
  res.statusCode = status;
  res.setHeader('Content-Type', 'application/json');
  res.setHeader('Cache-Control', cache || 'no-store');
  res.end(JSON.stringify(data));
}
async function readJson(req) {
  if (req.body && typeof req.body === 'object') return req.body;
  if (typeof req.body === 'string') return JSON.parse(req.body);
  let raw = ''; for await (const c of req) { raw += c; if (raw.length > 50000) throw new Error('Request too large'); }
  return raw ? JSON.parse(raw) : {};
}
// Log the details for us; show the customer a plain message.
function fail(res, err, msg) {
  console.error(err && err.message, err && err.body ? JSON.stringify(err.body).slice(0, 2000) : '');
  send(res, err instanceof CloverError ? 502 : 400, { error: err instanceof CloverError ? msg : (err && err.message) || msg });
}

module.exports = { usPhone, orderNumber, loadHours, pickupProblem, ENV, HOSTS, STORES, storeConfig, canMenu, canPay, CloverError, loadMenu, normalizeMenu, buildCart, quote, createOrder, deleteOrder, printOrder, payOrder, isPaid, soldOut, nameOptions, evenCents, evenMenu, evenCart, cardFee, applePay, receiptKey, receiptOk, loadReceipt, shapeReceipt, send, readJson, fail };
