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
    if (!C.usPhone(body.phone)) throw new Error('Please add a 10-digit US phone number, so the cafe can reach you about your order. You have not been charged.');
    if (typeof body.token !== 'string' || !/^clv_/.test(body.token)) throw new Error('Please enter your card details.');
    if (body.wallet === 'apple' && !C.applePay(s.id)) throw new Error("Apple Pay isn't switched on for this cafe yet. Please pay by card.");
  } catch (e) { return C.fail(res, e, 'Something in your order is not valid.'); }
  // A card token only works with the keys of the cafe whose card boxes made it. If the page made it with another
  // cafe's (or an old) public key, stop now, before an order is created, instead of failing at the charge.
  if (body.payKey && body.payKey !== s.ecomPublic) {
    console.error('ALERT card form key does not match this store', s.id);
    return C.send(res, 409, { error: 'The payment form is out of date. Please refresh the page and enter your card again. You have not been charged.' });
  }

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
  // An Apple Pay wallet email (if given) lets Clover send the customer a receipt.
  const email = typeof body.email === 'string' && /^[^\s@]{1,64}@[^\s@]{1,190}\.[a-z]{2,}$/i.test(body.email) ? body.email : undefined;
  try { charge = await C.payOrder(s, order.id, body.token, ip, email); }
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
    console.error('payment failed', s.id, order.id, e.status, JSON.stringify(e.body || {}).slice(0, 2000));
    // 401/403 means Clover rejected our ecommerce key, not the customer's card. Say so, so nobody keeps retrying cards.
    if (e.status === 401 || e.status === 403) {
      console.error('ALERT ecommerce private key rejected; open /api/health?store=' + s.id);
      return C.send(res, 503, { error: "Online card payment isn't working at this cafe right now. Your card was not charged. Please order at the counter or call the cafe." });
    }
    const declined = e.body && e.body.error && (e.body.error.message || e.body.error.code);
    return C.send(res, 402, { error: declined ? `Your card didn't go through: ${declined}. You have not been charged.` : "Your card didn't go through. You have not been charged." });
    }
  }

  // Print the kitchen ticket. A failed print doesn't undo a paid order; it's logged so we can check the printer.
  try { await C.printOrder(s, order.id); } catch (e) { console.error('ALERT paid order did not print', s.id, order.id, e.message); }

  // The receipt link the customer can reopen later (receipt.html); its signature keeps it from being guessed.
  C.send(res, 200, { ok: true, orderId: order.id, number, total: order.total ?? charge.amount ?? null, pickup: cart.pickup,
    receiptLink: { store: s.id, id: order.id, k: C.receiptKey(s, order.id) } });
};
