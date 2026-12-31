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
    const sums = C.evenCart(await C.loadMenu(s), cart, s.id);
    const q = await C.quote(s, cart);
    const tax = q.totalTaxAmount ?? q.taxAmount ?? q.tax ?? null;
    const total = q.total ?? null;
    // Subtotal is the even prices on the page; any card fee is the rest of Clover's pre-tax total.
    const beforeTax = total != null && tax != null ? total - tax : null;
    const fee = C.cardFee(s.id) > 0 && beforeTax != null ? Math.max(0, beforeTax - sums.even) : 0;
    C.send(res, 200, { subtotal: beforeTax != null ? beforeTax - fee : (q.subtotal ?? null), fee, tax, total });
  } catch (e) { C.fail(res, e, "We couldn't price your order. Please try again."); }
};
