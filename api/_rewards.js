// Misree Chai Rewards: points kept in our own database, shared by both cafes (each cafe is its own Clover merchant,
// with its own customer list, so Clover can't hold one balance for both).
// Customers sign in with their phone number and a texted code (Twilio Verify). Staff give points by picking the
// paid sale from their cafe's Clover, so the amount always comes from the register, and each sale counts once.
// Every change to a balance is a row in rw_ledger, so the owner can see who gave or used what, and when.

const crypto = require('crypto');

// Points are built but on hold (Ron, 2026-12-31): accounts, past orders and settings work; nothing earns or spends points,
// and the staff and owner pages are off. Set this to true (and POINTS_ON in tools/build.py) to switch points back on.
const POINTS_ON = false;

// ---- Program rules. Modeled on how Starbucks Rewards works (2026), with our own names. Change freely. ----
const PROGRAM = {
  name: 'Misree Rewards',
  unit: 'points',
  // Levels are set by points earned in the last 12 months. rate = points per $1 spent before tax and tip.
  // expires: base-level points expire after this many days with no visit (a purchase or a reward resets the clock).
  // birthdayDays: how many days the birthday treat can be used, starting on the birthday.
  levels: [
    { id: 'member', name: 'Member', from: 0, rate: 1, expiresDays: 183, birthdayDays: 1 },
    { id: 'gold', name: 'Gold', from: 500, rate: 1.2, expiresDays: null, birthdayDays: 7 },
    { id: 'saffron', name: 'Saffron', from: 2500, rate: 1.7, expiresDays: null, birthdayDays: 30 },
  ],
  // What points buy. Staff apply the matching discount in Clover, up to the value shown.
  rewards: [
    { id: 'r25', cost: 25, title: 'Free add-on', detail: 'An extra topping, boba or milk swap, up to $1', upTo: 1 },
    { id: 'r60', cost: 60, title: '$2 off', detail: '$2 off any order', upTo: 2 },
    { id: 'r100', cost: 100, title: 'Chai or bakery item', detail: 'Any chai, coffee, tea or bakery item, up to $6', upTo: 6 },
    { id: 'r200', cost: 200, title: 'Drink, crepe or bowl', detail: 'Any milk tea, milkshake, crepe or acai bowl, up to $10', upTo: 10 },
    { id: 'r300', cost: 300, title: 'Treat for two', detail: 'Any items together, up to $16', upTo: 16 },
  ],
  birthday: { title: 'Birthday treat', detail: 'Any one drink or crepe, on us', upTo: 10 },
  welcomePoints: 0,             // points for joining (0 = none)
  doubleDays: [],               // 'YYYY-MM-DD' dates (New York time) when every level earns double
  doubleDaysMinLevel: 'gold',   // who gets double days, like Starbucks' Gold Double Star Days
  maxSaleDollars: 200,          // a sale over this needs the owner (stops typos and abuse)
  saleWindowHours: 24,          // staff can add a sale up to this long after it was paid
};

// ---- Database (Postgres: Neon through Vercel Storage gives DATABASE_URL) ----
let pool, ready;
function db() {
  const url = process.env.DATABASE_URL || process.env.POSTGRES_URL;
  if (!url) throw httpError(503, "Rewards aren't switched on yet.");
  if (!pool) {
    const { Pool } = require('pg');
    pool = new Pool({ connectionString: url, max: 3, ssl: /localhost|127\.0\.0\.1/.test(url) ? false : { rejectUnauthorized: false } });
  }
  if (!ready) ready = pool.query(SCHEMA).catch(e => { ready = null; throw e; });
  return ready.then(() => pool);
}
const SCHEMA = `
create table if not exists rw_customers (
  id bigserial primary key, phone text unique not null, name text, birthday text,
  created_at timestamptz not null default now(), last_visit timestamptz not null default now());
create table if not exists rw_sessions (
  token_hash text primary key, customer_id bigint not null references rw_customers(id) on delete cascade,
  created_at timestamptz not null default now(), expires_at timestamptz not null);
create table if not exists rw_staff (
  id bigserial primary key, name text not null, store text, role text not null default 'staff',
  pin_hash text unique not null, active boolean not null default true, created_at timestamptz not null default now());
create table if not exists rw_ledger (
  id bigserial primary key, customer_id bigint not null references rw_customers(id) on delete cascade,
  points integer not null, kind text not null, store text, ref text unique, dollars numeric(10,2),
  note text, staff_id bigint references rw_staff(id), staff_name text, voids bigint references rw_ledger(id),
  created_at timestamptz not null default now());
create index if not exists rw_ledger_customer on rw_ledger(customer_id, created_at desc);
create index if not exists rw_ledger_time on rw_ledger(created_at desc);
create table if not exists rw_receipts (
  id bigserial primary key, customer_id bigint references rw_customers(id) on delete set null, store text not null,
  order_id text not null, receipt jsonb not null, created_at timestamptz not null default now(), unique (store, order_id));
create index if not exists rw_receipts_customer on rw_receipts(customer_id, created_at desc);
alter table rw_customers add column if not exists email text;
create table if not exists rw_limits (key text not null, at timestamptz not null default now());
create index if not exists rw_limits_key on rw_limits(key, at);`;

// ---- Small helpers ----
function httpError(status, message) { const e = new Error(message); e.status = status; return e; }
const sha = s => crypto.createHash('sha256').update(String(s)).digest('hex');
const pinHash = pin => sha('misree-staff:' + (process.env.REWARDS_SECRET || '') + ':' + pin);
function phoneE164(raw) {
  const d = String(raw || '').replace(/\D/g, '').replace(/^1(?=\d{10}$)/, '');
  if (!/^[2-9]\d{2}[2-9]\d{6}$/.test(d)) throw httpError(400, 'Please enter a 10-digit US phone number.');
  return '+1' + d;
}
const pretty = p => `(${p.slice(2, 5)}) ${p.slice(5, 8)}-${p.slice(8)}`;
const nyDate = (d = new Date()) => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(d); // YYYY-MM-DD

// Count an action and refuse it past max in the last `minutes` (texts sent, wrong codes, wrong PINs).
async function limit(p, key, max, minutes) {
  const { rows } = await p.query(`select count(*)::int n from rw_limits where key=$1 and at > now() - ($2 || ' minutes')::interval`, [key, String(minutes)]);
  if (rows[0].n >= max) throw httpError(429, 'Too many tries. Please wait a little and try again.');
  await p.query('insert into rw_limits(key) values ($1)', [key]);
  if (Math.random() < 0.02) p.query(`delete from rw_limits where at < now() - interval '1 day'`).catch(() => {});
}

// ---- Texted codes (Twilio Verify; no A2P 10DLC registration needed for verification-only texts) ----
const testCode = () => (process.env.VERCEL_ENV !== 'production' && process.env.REWARDS_TEST_CODE) || null;
async function twilio(path, form) {
  const e = process.env;
  if (!e.TWILIO_ACCOUNT_SID || !e.TWILIO_AUTH_TOKEN || !e.TWILIO_VERIFY_SID) throw httpError(503, "Text codes aren't switched on yet.");
  const r = await fetch(`https://verify.twilio.com/v2/Services/${e.TWILIO_VERIFY_SID}/${path}`, {
    method: 'POST', body: new URLSearchParams(form),
    headers: { Authorization: 'Basic ' + Buffer.from(`${e.TWILIO_ACCOUNT_SID}:${e.TWILIO_AUTH_TOKEN}`).toString('base64') },
  });
  const body = await r.json().catch(() => ({}));
  if (!r.ok) {
    console.error('twilio', path, r.status, body.code, body.message);
    if (r.status === 404 && path === 'VerificationCheck') return { status: 'expired' };
    if (body.code === 60200 || body.code === 21211) throw httpError(400, "That number can't get texts. Please check it.");
    if (body.code === 60203) throw httpError(429, 'Too many codes sent to this number. Please try again later.');
    throw httpError(502, "We couldn't send the code. Please try again.");
  }
  return body;
}
async function sendCode(phone) { if (!testCode()) await twilio('Verifications', { To: phone, Channel: 'sms' }); }
async function checkCode(phone, code) {
  if (!/^\d{4,10}$/.test(String(code || ''))) return false;
  const t = testCode();
  if (t) return String(code) === t;
  return (await twilio('VerificationCheck', { To: phone, Code: String(code) })).status === 'approved';
}

// ---- Customer sessions: a random token in an httpOnly cookie (web), or as a Bearer token (a phone app) ----
const COOKIE = 'mc_rewards';
const SESSION_DAYS = 180;
async function newSession(p, customerId) {
  const token = crypto.randomBytes(32).toString('base64url');
  await p.query(`insert into rw_sessions(token_hash, customer_id, expires_at) values ($1,$2, now() + interval '${SESSION_DAYS} days')`, [sha(token), customerId]);
  return token;
}
function cookieHeader(token, maxAge) {
  return `${COOKIE}=${token}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=${maxAge}`;
}
function tokenOf(req) {
  const a = String(req.headers.authorization || '');
  if (a.startsWith('Bearer ')) return a.slice(7);
  const m = String(req.headers.cookie || '').match(new RegExp(`(?:^|;\\s*)${COOKIE}=([^;]+)`));
  return m ? m[1] : null;
}
async function customerOf(p, req) {
  const t = tokenOf(req);
  if (!t) return null;
  const { rows } = await p.query(`select c.* from rw_sessions s join rw_customers c on c.id = s.customer_id where s.token_hash=$1 and s.expires_at > now()`, [sha(t)]);
  return rows[0] || null;
}

// ---- Balances, levels and expiry ----
const levelById = id => PROGRAM.levels.find(l => l.id === id);
function levelFor(earned12) { return [...PROGRAM.levels].reverse().find(l => earned12 >= l.from); }

// Reads a customer's standing. Expires base-level points after a long gap first (one 'expire' row, so it shows in history).
async function standing(p, c) {
  const q = await p.query(`select coalesce(sum(points),0)::int balance,
      coalesce(sum(points) filter (where kind in ('earn','bonus') and created_at > now() - interval '12 months'),0)::int earned12
    from rw_ledger where customer_id=$1`, [c.id]);
  let { balance, earned12 } = q.rows[0];
  const level = levelFor(earned12);
  if (level.expiresDays && balance > 0 && Date.now() - new Date(c.last_visit).getTime() > level.expiresDays * 864e5) {
    await p.query(`insert into rw_ledger(customer_id, points, kind, note) values ($1,$2,'expire','Points expired after ${level.expiresDays} days without a visit')`, [c.id, -balance]);
    balance = 0;
  }
  const next = PROGRAM.levels.find(l => l.from > earned12) || null;
  const expiresOn = level.expiresDays && balance > 0 ? nyDate(new Date(new Date(c.last_visit).getTime() + level.expiresDays * 864e5)) : null;
  return { balance, earned12, level, next, expiresOn, birthday: await birthdayState(p, c, level) };
}

// Birthday treat: from the birthday (MM-DD) for the level's window, once a year.
async function birthdayState(p, c, level) {
  if (!c.birthday) return { set: false };
  const today = nyDate(), year = Number(today.slice(0, 4));
  for (const y of [year, year - 1]) {
    const start = `${y}-${c.birthday}`;
    const end = nyDate(new Date(new Date(start + 'T12:00:00Z').getTime() + (level.birthdayDays - 1) * 864e5));
    if (today >= start && today <= end) {
      const used = await p.query(`select 1 from rw_ledger where ref=$1`, [`bday:${c.id}:${y}`]);
      return { set: true, open: !used.rows.length, used: !!used.rows.length, year: y, until: end };
    }
  }
  return { set: true, open: false };
}

function rateOn(level, date = nyDate()) {
  const minIdx = PROGRAM.levels.findIndex(l => l.id === PROGRAM.doubleDaysMinLevel);
  const idx = PROGRAM.levels.findIndex(l => l.id === level.id);
  const double = PROGRAM.doubleDays.includes(date) && idx >= minIdx;
  return { rate: level.rate * (double ? 2 : 1), double };
}

// Public view of a customer for the customer page, the staff page or an app.
async function view(p, c, { history = 20 } = {}) {
  const st = await standing(p, c);
  const h = await p.query(`select l.id, l.points, l.kind, l.store, l.dollars, l.note, l.created_at, l.voids, l.staff_name,
      exists(select 1 from rw_ledger v where v.voids = l.id) voided
    from rw_ledger l where l.customer_id=$1 order by l.id desc limit $2`, [c.id, history]);
  return {
    member: { number: memberNumber(c.id), phone: pretty(c.phone), name: c.name || '', email: c.email || '', birthday: c.birthday || '', since: c.created_at },
    points: st.balance, level: { id: st.level.id, name: st.level.name, rate: st.level.rate },
    next: st.next && { name: st.next.name, need: st.next.from - st.earned12, from: st.next.from }, earned12: st.earned12,
    expiresOn: st.expiresOn, birthday: st.birthday, double: rateOn(st.level).double,
    rewards: PROGRAM.rewards.map(r => ({ ...r, ready: st.balance >= r.cost })),
    history: h.rows.map(r => ({ id: Number(r.id), points: r.points, kind: r.kind, store: r.store, dollars: r.dollars && Number(r.dollars), note: r.note, at: r.created_at, voided: r.voided, by: r.staff_name || null })),
  };
}
// A short number to read out at the counter, with a check digit so typos are caught.
function memberNumber(id) { const s = String(id).padStart(5, '0'); const sum = [...s].reduce((a, d, i) => a + Number(d) * (i % 2 ? 3 : 1), 0); return s + ((10 - sum % 10) % 10); }
function idFromMember(num) {
  const s = String(num).replace(/\D/g, '').replace(/^0+/, '');
  if (s.length < 2) return null;
  const id = Number(s.slice(0, -1));
  return id > 0 && memberNumber(id).replace(/^0+/, '') === s ? id : null;
}

// ---- Staff and owner logins: each person has their own PIN, so the history shows who did what ----
// The owner PIN comes from REWARDS_OWNER_PIN; the owner adds staff PINs on the staff page.
async function staffOf(p, req, body, ip) {
  const pin = String(body.pin || '');
  if (!/^\d{4,8}$/.test(pin)) throw httpError(401, 'Enter your staff PIN.');
  const owner = process.env.REWARDS_OWNER_PIN;
  if (owner && owner.length >= 4 && crypto.timingSafeEqual(Buffer.from(sha(pin)), Buffer.from(sha(owner)))) return { id: null, name: 'Owner', role: 'owner', store: null };
  const { rows } = await p.query(`select id, name, role, store from rw_staff where pin_hash=$1 and active`, [pinHash(pin)]);
  if (!rows.length) { await limit(p, 'pin:' + ip, 8, 15); throw httpError(401, "That PIN isn't right."); }
  return { ...rows[0], id: Number(rows[0].id) };
}

module.exports = { POINTS_ON, PROGRAM, db, httpError, sha, pinHash, phoneE164, pretty, nyDate, limit, sendCode, checkCode, testCode, newSession, cookieHeader, tokenOf,
  customerOf, standing, view, levelFor, levelById, rateOn, memberNumber, idFromMember, staffOf, SESSION_DAYS };
