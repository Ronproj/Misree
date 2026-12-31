// POST /api/quote {store, lines} -> Clover's own subtotal, tax and total for the cart, shown at checkout.
// The cart gets the same even-price discounts as a real order, so this is what the card will be charged.
const C = require('./_clover');

module.exports = async (req, res) => {
  if (req.method !== 'POST') return C.send(res, 405, { error: 'Use POST.' });
  try {
    const body = await C.readJson(req);
    const s = C.storeConfig(body.store);
    if (!C.canMenu(s)) return C.send(res, 503, { error: "Online ordering isn't switched on for this cafe yet." });
    const cart = C.buildCart(body).orderCart;
    C.evenCart(await C.loadMenu(s), cart);
    const q = await C.quote(s, cart);
    const tax = q.totalTaxAmount ?? q.taxAmount ?? q.tax ?? null;
    // Clover's subtotal can be before discounts; show the subtotal the customer actually pays.
    const subtotal = q.total != null && tax != null ? q.total - tax : (q.subtotal ?? null);
    C.send(res, 200, { subtotal, tax, total: q.total ?? null });
  } catch (e) { C.fail(res, e, "We couldn't price your order. Please try again."); }
};
