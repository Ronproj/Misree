# Misree Chai website

Static site for Misree Chai, 789 Newark Ave, Jersey City.

- `index.html`: home page (hero, most popular, categories, visit)
- `order.html`: the menu, which you can order from for pickup (live Clover menu when keys are set)
- `menu.html`: redirects to `order.html` (keeps old links working)
- `rewards.html`, `visit.html`: rewards program and locations. Rewards is hidden for now (`SHOW_REWARDS = False` in `tools/build.py`, and `rewards.html` forwards home); set it to `True` and rebuild to bring it back
- `assets/`: photos and simple photo layout

There is no build step. Deploy the repo root as a static site (Vercel: Framework Preset "Other", no build command, output directory `.`).

To change menu items, prices or links, edit `tools/build.py` and regenerate:

```
python3 tools/build.py .
```

Set `APP_STORE` and `PLAY_STORE` in `tools/build.py` once the app links are known.

## Online ordering (Clover)

`order.html` shows a built-in demo menu until a cafe's Clover keys are set. With keys, the page loads that cafe's live menu from Clover, prices the order with Clover, takes the card with Clover's card fields, and sends the order to that cafe's Clover, where it prints.

The `api/` folder holds the server side as Vercel functions, so no secret key ever reaches the browser:

- `api/menu.js` (`GET /api/menu?store=jersey-city`): the live menu, including categories, items, and option groups with prices. It answers `{live:false}` until keys are set.
- `api/quote.js` (`POST /api/quote`): Clover's exact tax and total for a cart.
- `api/order.js` (`POST /api/order`): creates the order in Clover, charges the card against it, then prints the ticket. If the card is declined, the order is deleted, so staff never see an unpaid order. The answer includes `receiptLink: {store, id, k}`.
- `api/receipt.js` (`GET /api/receipt?store=&id=&k=`): one paid order's receipt, read back from Clover. `k` is a signature (HMAC of the store and order id, keyed by `RECEIPT_SECRET` or else the store's API token), so receipts can't be opened by guessing order ids. `receipt.html` shows it, and the browser keeps the customer's last 20 receipt links so they can reopen them from the page (no account needed). A rewards account can store the same links.

Set these in Vercel under Project → Settings → Environment Variables, then redeploy:

| Variable | What it is |
| --- | --- |
| `CLOVER_ENV` | `sandbox` while testing, `production` for real orders |
| `CLOVER_JC_MERCHANT_ID` | Jersey City merchant ID (`C2814MP8WGP71` in production) |
| `CLOVER_JC_API_TOKEN` | Jersey City REST API token (inventory and orders) |
| `CLOVER_JC_ECOM_PUBLIC_KEY` | Jersey City Ecommerce public key (card fields) |
| `CLOVER_JC_ECOM_PRIVATE_KEY` | Jersey City Ecommerce private key (charges) |
| `CLOVER_JH_…` | The same four for Jackson Heights (merchant ID `T7P8GJV5QCR61` in production) |
| `RECEIPT_SECRET` | Optional. Signs receipt links; without it the store's API token is used (rotating the token retires old receipt links) |
| `CLOVER_ORDER_TYPE_ID` | Optional. A Clover order type such as "Online pickup" to tag web orders |

Only one cafe needs keys to go live. A cafe without keys keeps showing the demo menu. If a cafe has keys but its menu can't be loaded, the page says to call the cafe instead.

Photos are matched to live menu items by name: "Masala Chai" uses `assets/img/masala-chai.jpg`. Items without a matching photo show the logo.
