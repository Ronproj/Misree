// GET /api/receipt?store=jersey-city&id=<Clover order id>&k=<signature> -> one paid order's receipt.
// The link comes from /api/order right after checkout. Without the right signature it answers "not found",
// the same as for an order that doesn't exist, so receipts can't be found by guessing.
const C = require('./_clover');

module.exports = async (req, res) => {
  const q = (req.query && Object.keys(req.query).length) ? req.query : Object.fromEntries(new URL(req.url, 'http://x').searchParams);
  const s = C.storeConfig(String(q.store || ''));
  const id = String(q.id || ''), k = String(q.k || '');
  const missing = () => C.send(res, 404, { error: "We couldn't find that receipt. Please check the link, or call the cafe." });
  if (!s || !C.canMenu(s) || !C.receiptOk(s, id, k)) return missing();
  try {
    const r = await C.loadReceipt(s, id);
    if (!r) return missing();
    C.send(res, 200, { store: s.id, id, env: C.ENV, ...r });
  } catch (e) {
    if (e instanceof C.CloverError && e.status === 404) return missing();
    C.fail(res, e, "We couldn't load your receipt right now. Please try again in a moment.");
  }
};
