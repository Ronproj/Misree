// POST /api/order {store, lines, name, phone, pickup, token} -> creates the order in that cafe's Clover,
// charges the card against it, then prints the ticket.
// The order is created before the charge, so a declined card never leaves a paid order missing from Clover.
const C = require('./_clover');

module.exports = async (req, res) => {
  if (req.method !== 'POST') return C.send(res, 405, { error: 'Use POST.' });
  let body, s, cart;
  const number = C.orderNumber(); // on the Clover ticket and on the customer's "Order placed" screen
  try {
    body = await C.readJson(req);
    s = C.storeConfig(body.store);
    if (!C.canPay(s)) return C.send(res, 503, { error: "Online ordering isn't switched on for this cafe yet." });
    cart = C.buildCart(body, number);
    if (!cart.name) throw new Error('Please add your name for the order.');
    if (typeof body.token !== 'string' || !/^clv_/.test(body.token)) throw new Error('Please enter your card details.');
  } catch (e) { return C.fail(res, e, 'Something in your order is not valid.'); }

  const late = C.pickupProblem(await C.loadHours(s), body.pickupMin, body.pickupDay);
  if (late) return C.send(res, 409, { error: late });

  // The menu can be a few minutes old in the browser, so check stock again before charging.
  try {
    const menu = await C.loadMenu(s);
    if (C.soldOut(menu, body.lines).length || C.nameOptions(menu, cart.orderCart).length) return C.send(res, 409, { error: 'Something in your bag just sold out. Please refresh the page to see what is available. You have not been charged.' });
    C.evenCart(menu, cart.orderCart, s.id);
  } catch (e) { return C.fail(res, e, "We couldn't reach the cafe. You have not been charged. Please try again."); }

  let order;
  try { order = await C.createOrder(s, cart.orderCart); }
  catch (e) { return C.fail(res, e, "We couldn't send your order to the cafe. You have not been charged. Please try again."); }

  const ip = String(req.headers['x-forwarded-for'] || '').split(',')[0].trim();
  let charge;
  try { charge = await C.payOrder(s, order.id, body.token, ip); }
  catch (e) {
    // Only a 4xx answer from Clover is a clear "no". On a timeout or a server error the card may have been charged.
    if (!(e instanceof C.CloverError) || e.status >= 500) {
      const paid = await C.isPaid(s, order.id).catch(() => false);
      if (!paid) {
        console.error('ALERT payment not confirmed, order kept', s.id, order.id, e.message);
        return C.send(res, 502, { error: "We couldn't confirm your payment. Please call the cafe before trying again, so you aren't charged twice." });
      }
      charge = {};
    } else {
    // Remove the unpaid order so staff don't make it.
    try { await C.deleteOrder(s, order.id); } catch (d) { console.error('ALERT unpaid order left in Clover', s.id, order.id, d.message); }
    const declined = e.body && e.body.error && (e.body.error.message || e.body.error.code);
    console.error('payment failed', s.id, order.id, JSON.stringify(e.body || {}).slice(0, 2000));
    return C.send(res, 402, { error: declined ? `Your card didn't go through: ${declined}. You have not been charged.` : "Your card didn't go through. You have not been charged." });
    }
  }

  // Print the kitchen ticket. A failed print doesn't undo a paid order; it's logged so we can check the printer.
  try { await C.printOrder(s, order.id); } catch (e) { console.error('ALERT paid order did not print', s.id, order.id, e.message); }

  C.send(res, 200, { ok: true, orderId: order.id, number, total: order.total ?? charge.amount ?? null, pickup: cart.pickup });
};
