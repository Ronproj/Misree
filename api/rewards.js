// /api/rewards?a=<action>  One function for the whole rewards program (Vercel Hobby allows only 12 functions).
// Customer actions use the sign-in cookie (or a Bearer token from an app). Staff and owner actions send a PIN.
// Rules and point values live in api/_rewards.js (PROGRAM).
const R = require('./_rewards');
const C = require('./_clover');

const STORE_NAMES = { 'jersey-city': 'Jersey City', 'jackson-heights': 'Jackson Heights' };
const ipOf = req => String(req.headers['x-forwarded-for'] || req.socket?.remoteAddress || '').split(',')[0].trim();

const customer = {
  // The program, for the sign-up page and apps.
  async config() { return publicProgram(); },

  // Text a sign-in code to a phone number.
  async send({ body, p, ip }) {
    const phone = R.phoneE164(body.phone);
    await R.limit(p, 'send:' + phone, 5, 60);
    await R.limit(p, 'sendip:' + ip, 20, 60);
    await R.sendCode(phone);
    return { sent: true, phone: R.pretty(phone), test: !!R.testCode() };
  },

  // Check the code. A new number becomes a new member. Signs the browser in for 180 days.
  async verify({ body, p, res }) {
    const phone = R.phoneE164(body.phone);
    await R.limit(p, 'code:' + phone, 8, 15);
    if (!(await R.checkCode(phone, body.code))) throw R.httpError(400, "That code isn't right, or it has expired. Please try again.");
    const name = cleanName(body.name);
    const ins = await p.query(`insert into rw_customers(phone, name) values ($1,$2) on conflict (phone) do nothing returning *`, [phone, name]);
    let c = ins.rows[0], isNew = !!c;
    if (!c) c = (await p.query('select * from rw_customers where phone=$1', [phone])).rows[0];
    if (isNew && R.PROGRAM.welcomePoints > 0) await p.query(`insert into rw_ledger(customer_id, points, kind, note) values ($1,$2,'bonus','Welcome bonus')`, [c.id, R.PROGRAM.welcomePoints]);
    const token = await R.newSession(p, c.id);
    res.setHeader('Set-Cookie', R.cookieHeader(token, R.SESSION_DAYS * 86400));
    return { ...(await mine(p, c)), isNew, ...(body.app ? { token } : {}) };
  },

  async me({ p, c }) { return mine(p, needMember(c)); },

  // Past orders (online, and in-store sales staff added), newest first.
  async orders({ p, c, body }) {
    needMember(c);
    const before = Number(body.before) || 0;
    const { rows } = await p.query(`select id, receipt from rw_receipts where customer_id=$1 and ($2 = 0 or id < $2) order by id desc limit 20`, [c.id, before]);
    return { orders: rows.map(r => ({ id: Number(r.id), ...r.receipt })), more: rows.length === 20 };
  },

  // Name any time; birthday once (month and day), so the birthday treat can't be moved around.
  async profile({ body, p, c }) {
    needMember(c);
    if (body.name !== undefined) await p.query('update rw_customers set name=$1 where id=$2', [cleanName(body.name), c.id]);
    if (body.email !== undefined) await p.query('update rw_customers set email=$1 where id=$2', [cleanEmail(body.email), c.id]);
    if (body.birthday) {
      if (c.birthday) throw R.httpError(400, 'Your birthday is already set. Ask at the counter if it needs fixing.');
      await p.query('update rw_customers set birthday=$1 where id=$2', [cleanBirthday(body.birthday), c.id]);
    }
    return mine(p, (await p.query('select * from rw_customers where id=$1', [c.id])).rows[0]);
  },

  // Change the phone number: the new number gets a code first, since the phone is how members sign in.
  async phoneSend({ body, p, c, ip }) {
    needMember(c);
    const phone = R.phoneE164(body.phone);
    if (phone === c.phone) throw R.httpError(400, "That's already your number.");
    if ((await p.query('select 1 from rw_customers where phone=$1', [phone])).rows.length) throw R.httpError(409, 'That number already has a Misree Rewards account. Ask at the counter to merge them.');
    await R.limit(p, 'send:' + phone, 5, 60);
    await R.limit(p, 'sendip:' + ip, 20, 60);
    await R.sendCode(phone);
    return { sent: true, phone: R.pretty(phone), test: !!R.testCode() };
  },
  async phoneVerify({ body, p, c }) {
    needMember(c);
    const phone = R.phoneE164(body.phone);
    await R.limit(p, 'code:' + phone, 8, 15);
    if (!(await R.checkCode(phone, body.code))) throw R.httpError(400, "That code isn't right, or it has expired. Please try again.");
    try { await p.query('update rw_customers set phone=$1 where id=$2', [phone, c.id]); }
    catch (e) { if (e.code === '23505') throw R.httpError(409, 'That number already has a Misree Rewards account.'); throw e; }
    return mine(p, (await p.query('select * from rw_customers where id=$1', [c.id])).rows[0]);
  },

  async logout({ req, p, res }) {
    const t = R.tokenOf(req);
    if (t) await p.query('delete from rw_sessions where token_hash=$1', [R.sha(t)]);
    res.setHeader('Set-Cookie', R.cookieHeader('', 0));
    return { ok: true };
  },
};

const staff = {
  // Check a PIN and say who it is.
  async login({ s }) { return { staff: { name: s.name, role: s.role, store: s.store }, program: publicProgram(), stores: STORE_NAMES }; },

  // Find a member by phone number or member number (from their card or QR code).
  async find({ body, p }) {
    const c = await findMember(p, body.q);
    return R.view(p, c, { history: 12 });
  },

  // This cafe's paid sales from Clover in the last few hours, newest first, with the ones already counted marked.
  async sales({ body, p, s }) {
    const store = storeFor(s, body.store), sc = cloverStore(store);
    const since = Date.now() - 3 * 3600e3;
    const page = await C.rest(sc, `/orders?filter=createdTime>=${since}&expand=lineItems,payments&orderBy=createdTime%20DESC&limit=40`);
    const orders = (page.elements || []).filter(o => o.paymentState === 'PAID');
    const refs = orders.map(o => `clover:${store}:${o.id}`);
    const done = new Set((await p.query('select ref from rw_ledger where ref = any($1)', [refs])).rows.map(r => r.ref));
    return { store, sales: orders.map(o => ({ id: o.id, at: o.createdTime, dollars: spend(o), total: (o.total || 0) / 100,
      items: (o.lineItems?.elements || []).map(l => l.name).filter(Boolean).slice(0, 4), counted: done.has(`clover:${store}:${o.id}`) })) };
  },

  // Give points for one paid Clover sale. The amount comes from Clover, and each sale counts once.
  async earn({ body, p, s }) {
    const store = storeFor(s, body.store), sc = cloverStore(store);
    const c = await findMember(p, body.member);
    const id = String(body.orderId || '');
    if (!/^[A-Z0-9]{8,20}$/.test(id)) throw R.httpError(400, 'Pick the sale from the list.');
    const o = await C.rest(sc, `/orders/${id}?expand=lineItems,payments`);
    if (o.paymentState !== 'PAID') throw R.httpError(409, "That sale isn't fully paid in Clover (or it was refunded).");
    if (Date.now() - o.createdTime > R.PROGRAM.saleWindowHours * 3600e3) throw R.httpError(409, `Sales can only be added within ${R.PROGRAM.saleWindowHours} hours.`);
    const dollars = spend(o);
    if (dollars > R.PROGRAM.maxSaleDollars && s.role !== 'owner') throw R.httpError(409, `Sales over $${R.PROGRAM.maxSaleDollars} need the owner.`);
    const r = await addPoints(p, c, { store, dollars, ref: `clover:${store}:${id}`, s, note: `Visit at ${STORE_NAMES[store]}` });
    const rc = await snapshot(store, id);
    if (rc) await saveReceipt(p, c.id, store, id, { ...rc, channel: 'in-store' });
    return r;
  },

  // Use points (or the birthday treat). Staff then add the matching discount in Clover.
  async redeem({ body, p, s }) {
    const store = storeFor(s, body.store);
    const c = await findMember(p, body.member);
    const st = await R.standing(p, c);
    if (body.reward === 'birthday') {
      if (!st.birthday.open) throw R.httpError(409, "There's no birthday treat to use right now.");
      const b = R.PROGRAM.birthday;
      await ledger(p, c, { points: 0, kind: 'birthday', store, ref: `bday:${c.id}:${st.birthday.year}`, note: b.title, s });
      return { ok: true, discount: b.upTo, title: b.title, member: await R.view(p, c, { history: 12 }) };
    }
    const r = R.PROGRAM.rewards.find(x => x.id === body.reward);
    if (!r) throw R.httpError(400, 'Pick a reward.');
    if (st.balance < r.cost) throw R.httpError(409, `They need ${r.cost} points for this. They have ${st.balance}.`);
    await ledger(p, c, { points: -r.cost, kind: 'redeem', store, note: r.title, s });
    return { ok: true, discount: r.upTo, title: r.title, member: await R.view(p, c, { history: 12 }) };
  },

  // Undo a mistake. Staff can undo their own entries for 30 minutes; the owner can undo any.
  async void({ body, p, s }) {
    const { rows } = await p.query(`select l.*, exists(select 1 from rw_ledger v where v.voids=l.id) voided from rw_ledger l where l.id=$1`, [Number(body.entry) || 0]);
    const e = rows[0];
    if (!e || e.voided || e.voids || !['earn', 'redeem', 'birthday', 'adjust'].includes(e.kind)) throw R.httpError(409, "That entry can't be undone.");
    if (s.role !== 'owner' && (Number(e.staff_id) !== s.id || Date.now() - new Date(e.created_at) > 30 * 60e3)) throw R.httpError(403, 'Only the owner can undo this one.');
    await p.query(`insert into rw_ledger(customer_id, points, kind, store, note, staff_id, staff_name, voids) values ($1,$2,'void',$3,$4,$5,$6,$7)`,
      [e.customer_id, -e.points, e.store, 'Undid: ' + (e.note || e.kind), s.id, s.name, e.id]);
    if (e.kind === 'birthday') await p.query(`update rw_ledger set ref = ref || ':void' || id where id=$1`, [e.id]); // lets the treat be used again
    if (e.kind === 'earn' && e.ref) await p.query(`update rw_ledger set ref = ref || ':void' || id where id=$1`, [e.id]); // lets the sale be added to the right member
    const c = (await p.query('select * from rw_customers where id=$1', [e.customer_id])).rows[0];
    return { ok: true, member: await R.view(p, c, { history: 12 }) };
  },
};

const owner = {
  async staffList({ p }) {
    const { rows } = await p.query('select id, name, store, role, active, created_at from rw_staff order by active desc, name');
    return { staff: rows.map(r => ({ ...r, id: Number(r.id) })) };
  },
  async staffAdd({ body, p }) {
    const name = cleanName(body.name);
    if (!name) throw R.httpError(400, 'Add their name.');
    const pin = String(body.newPin || '');
    if (!/^\d{4,8}$/.test(pin)) throw R.httpError(400, 'A PIN is 4 to 8 digits.');
    const store = body.store in STORE_NAMES ? body.store : null;
    const role = body.role === 'manager' ? 'manager' : 'staff';
    try { await p.query('insert into rw_staff(name, store, role, pin_hash) values ($1,$2,$3,$4)', [name, store, role, R.pinHash(pin)]); }
    catch (e) { if (e.code === '23505') throw R.httpError(409, 'Someone already has that PIN. Pick another.'); throw e; }
    return owner.staffList({ p });
  },
  async staffRemove({ body, p }) { await p.query('update rw_staff set active=false where id=$1', [Number(body.id) || 0]); return owner.staffList({ p }); },

  // Totals and the latest entries, for the owner to check who gave or used points.
  async report({ body, p }) {
    const days = Math.min(Math.max(Number(body.days) || 7, 1), 90);
    const tot = await p.query(`select coalesce(store,'online') store, kind, count(*)::int n, coalesce(sum(points),0)::int points, coalesce(sum(dollars),0)::float dollars
      from rw_ledger where created_at > now() - ($1 || ' days')::interval group by 1,2 order by 1,2`, [String(days)]);
    const rows = await p.query(`select l.id, l.points, l.kind, l.store, l.dollars, l.note, l.staff_name, l.created_at, c.phone, c.name,
        exists(select 1 from rw_ledger v where v.voids=l.id) voided
      from rw_ledger l join rw_customers c on c.id=l.customer_id where l.created_at > now() - ($1 || ' days')::interval order by l.id desc limit 300`, [String(days)]);
    const members = await p.query(`select count(*)::int n, count(*) filter (where created_at > now() - ($1 || ' days')::interval)::int new from rw_customers`, [String(days)]);
    return { days, members: members.rows[0], totals: tot.rows, entries: rows.rows.map(r => ({ ...r, id: Number(r.id), phone: R.pretty(r.phone), dollars: r.dollars && Number(r.dollars) })) };
  },

  // Add or take away points by hand (a sale that wasn't in Clover, a complaint), with a reason.
  async adjust({ body, p, s }) {
    const c = await findMember(p, body.member);
    const pts = Math.trunc(Number(body.points));
    if (!pts || Math.abs(pts) > 2000) throw R.httpError(400, 'Enter the points to add (or take away with a minus).');
    const note = String(body.note || '').trim().slice(0, 120);
    if (!note) throw R.httpError(400, 'Add a reason.');
    await ledger(p, c, { points: pts, kind: 'adjust', note, s });
    if (body.birthday !== undefined) await p.query('update rw_customers set birthday=$1 where id=$2', [body.birthday ? cleanBirthday(body.birthday) : null, c.id]);
    return { ok: true, member: await R.view(p, c, { history: 12 }) };
  },
};

// ---- helpers ----
function publicProgram() {
  const P = R.PROGRAM;
  return { name: P.name, unit: P.unit, levels: P.levels.map(({ id, name, from, rate, expiresDays, birthdayDays }) => ({ id, name, from, rate, expiresDays, birthdayDays })),
    rewards: P.rewards, birthday: P.birthday, doubleDays: P.doubleDays };
}
async function mine(p, c) {
  const v = await R.view(p, c);
  v.history = v.history.map(({ by, ...h }) => h); // customers don't see staff names
  return v;
}
function needMember(c) { if (!c) throw R.httpError(401, 'Please sign in.'); return c; }
function cleanName(n) { return String(n || '').replace(/[<>]/g, '').trim().slice(0, 40) || null; }
function cleanEmail(e) {
  const v = String(e || '').trim().toLowerCase().slice(0, 120);
  if (!v) return null;
  if (!/^[^\s@<>]+@[^\s@<>]+\.[a-z]{2,}$/.test(v)) throw R.httpError(400, 'Please check your email address.');
  return v;
}
function cleanBirthday(b) {
  const m = String(b).match(/^(?:\d{4}-)?(\d{2})-(\d{2})$/);
  if (!m || +m[1] < 1 || +m[1] > 12 || +m[2] < 1 || +m[2] > 31) throw R.httpError(400, 'Please pick your birthday.');
  return `${m[1]}-${m[2]}`;
}
async function findMember(p, q) {
  const raw = String(q || '').trim();
  const digits = raw.replace(/\D/g, '');
  let row;
  if (digits.length === 10 || (digits.length === 11 && digits[0] === '1')) row = (await p.query('select * from rw_customers where phone=$1', [R.phoneE164(digits)])).rows[0];
  else { const id = R.idFromMember(raw); if (id) row = (await p.query('select * from rw_customers where id=$1', [id])).rows[0]; }
  if (!row) throw R.httpError(404, 'No member found. Check the number, or have them join on their phone.');
  return row;
}
function storeFor(s, store) {
  if (!(store in STORE_NAMES)) throw R.httpError(400, 'Pick the cafe.');
  if (s.store && s.store !== store && s.role !== 'owner') throw R.httpError(403, `Your PIN is for ${STORE_NAMES[s.store]}.`);
  return store;
}
function cloverStore(store) {
  const sc = C.storeConfig(store);
  if (!C.canMenu(sc)) throw R.httpError(503, "This cafe's Clover isn't connected.");
  return sc;
}
// What the customer spent before tax and tip, in dollars, from the order's successful payments.
function spend(o) {
  const pays = (o.payments?.elements || []).filter(x => !x.result || x.result === 'SUCCESS');
  const cents = pays.length ? pays.reduce((a, x) => a + (x.amount || 0) - (x.taxAmount || 0) - (x.tipAmount || 0), 0) : (o.total || 0);
  return Math.max(0, Math.round(cents) / 100);
}
async function ledger(p, c, { points, kind, store = null, ref = null, dollars = null, note = null, s = null }) {
  try {
    const { rows } = await p.query(`insert into rw_ledger(customer_id, points, kind, store, ref, dollars, note, staff_id, staff_name) values ($1,$2,$3,$4,$5,$6,$7,$8,$9) returning id`,
      [c.id, points, kind, store, ref, dollars, note, s ? s.id : null, s ? s.name : null]);
    if (kind !== 'adjust') await p.query('update rw_customers set last_visit=now() where id=$1', [c.id]);
    return Number(rows[0].id);
  } catch (e) {
    if (e.code === '23505') throw R.httpError(409, kind === 'birthday' ? 'The birthday treat was already used this year.' : 'That sale already got its points.');
    throw e;
  }
}
// Points for a purchase at the member's level (double on Double Points Days). Used by staff and by online orders.
async function addPoints(p, c, { store, dollars, ref, s = null, note }) {
  const st = await R.standing(p, c); // also expires old points first
  const { rate, double } = R.rateOn(st.level);
  const points = Math.floor(dollars * rate + 1e-9);
  await ledger(p, c, { points, kind: 'earn', store, ref, dollars, note: note + (double ? ' (double points day)' : ''), s });
  return { ok: true, points, dollars, double, member: await R.view(p, c, { history: 12 }) };
}

module.exports = async (req, res) => {
  const a = String((req.query && req.query.a) || new URL(req.url, 'http://x').searchParams.get('a') || '');
  try {
    if (a === 'config') return C.send(res, 200, publicProgram(), 'public, max-age=300');
    if (req.method !== 'POST' && a !== 'me' && a !== 'orders') return C.send(res, 405, { error: 'Use POST.' });
    const body = req.method === 'POST' ? await C.readJson(req) : {};
    const p = await R.db(), ip = ipOf(req);
    const ctx = { req, res, body, p, ip };
    if (customer[a]) { ctx.c = await R.customerOf(p, req); return C.send(res, 200, await customer[a](ctx)); }
    const [group, name] = a.split('.');
    if (R.POINTS_ON && ((group === 'staff' && staff[name]) || (group === 'owner' && owner[name]))) {
      ctx.s = await R.staffOf(p, req, body, ip);
      if (group === 'owner' && ctx.s.role !== 'owner') throw R.httpError(403, 'Only the owner can do that.');
      return C.send(res, 200, await (group === 'staff' ? staff : owner)[name](ctx));
    }
    return C.send(res, 404, { error: 'Unknown action.' });
  } catch (e) {
    if (e.status) return C.send(res, e.status, { error: e.message });
    if (e instanceof C.CloverError) { console.error('rewards clover', a, e.message); return C.send(res, 502, { error: "We couldn't reach this cafe's Clover. Please try again." }); }
    console.error('rewards', a, e);
    return C.send(res, 500, { error: 'Something went wrong. Please try again.' });
  }
};
module.exports.addPoints = addPoints;
// ---- Receipts: the receipt thread's builder in api/_clover.js (C.loadReceipt / C.receiptKey) makes them, in one format
// for the confirmation page and the member's order history. We keep a copy per member, so history loads without Clover.
async function snapshot(store, orderId) {
  if (typeof C.loadReceipt !== 'function') return null;
  const s = C.storeConfig(store);
  const r = await C.loadReceipt(s, orderId).catch(e => { console.error('receipt load failed', store, orderId, e.message); return null; });
  if (r && typeof C.receiptKey === 'function') r.link = `receipt.html?store=${encodeURIComponent(store)}&id=${encodeURIComponent(orderId)}&k=${C.receiptKey(s, orderId)}`;
  return r;
}
async function saveReceipt(p, customerId, store, orderId, receipt) {
  await p.query(`insert into rw_receipts(customer_id, store, order_id, receipt) values ($1,$2,$3,$4)
    on conflict (store, order_id) do update set customer_id = coalesce(rw_receipts.customer_id, excluded.customer_id)`, [customerId, store, orderId, receipt]);
}

// After an online order is paid: give the points to the member for the phone number at checkout (or the signed-in
// member), and keep the receipt in their order history. A number we haven't seen becomes a new account with the order's
// name. Signing in to see points and receipts still needs the texted code. Never throws: the order is already paid.
module.exports.afterOrder = async (req, store, orderId, { name, phone, channel = 'online' } = {}) => {
  try {
    if (!(process.env.DATABASE_URL || process.env.POSTGRES_URL)) return null;
    const p = await R.db();
    let c = await R.customerOf(p, req), isNew = false;
    if (!c && phone) {
      let e164; try { e164 = R.phoneE164(phone); } catch { e164 = null; }
      if (e164) {
        const ins = await p.query(`insert into rw_customers(phone, name) values ($1,$2) on conflict (phone) do nothing returning *`, [e164, cleanName(name)]);
        c = ins.rows[0] || (await p.query('select * from rw_customers where phone=$1', [e164])).rows[0];
        isNew = !!ins.rows[0];
        if (isNew && R.PROGRAM.welcomePoints > 0) await p.query(`insert into rw_ledger(customer_id, points, kind, note) values ($1,$2,'bonus','Welcome bonus')`, [c.id, R.PROGRAM.welcomePoints]);
        if (!isNew && !c.name && cleanName(name)) await p.query('update rw_customers set name=$1 where id=$2', [cleanName(name), c.id]);
      }
    }
    if (!c) return null;
    const rc = await snapshot(store, orderId);
    if (rc) await saveReceipt(p, c.id, store, orderId, { ...rc, channel });
    await p.query('update rw_customers set last_visit=now() where id=$1', [c.id]);
    const out = { account: true, isNew, phone: R.pretty(c.phone) };
    if (R.POINTS_ON) {
      const o = await C.rest(C.storeConfig(store), `/orders/${orderId}?expand=payments`);
      const r = await addPoints(p, c, { store, dollars: spend(o), ref: `clover:${store}:${orderId}`, note: `Online order, ${STORE_NAMES[store]}` });
      Object.assign(out, { points: r.points, balance: r.member.points });
    }
    return out;
  } catch (e) { console.error('ALERT rewards not saved for online order', store, orderId, e.message); return null; }
};
