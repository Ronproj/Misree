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
- `api/order.js` (`POST /api/order`): creates the order in Clover, charges the card against it, then prints the ticket. If the card is declined, the order is deleted, so staff never see an unpaid order.

Set these in Vercel under Project → Settings → Environment Variables, then redeploy:

| Variable | What it is |
| --- | --- |
| `CLOVER_ENV` | `sandbox` while testing, `production` for real orders |
| `CLOVER_JC_MERCHANT_ID` | Jersey City merchant ID (`C2814MP8WGP71` in production) |
| `CLOVER_JC_API_TOKEN` | Jersey City REST API token (inventory and orders) |
| `CLOVER_JC_ECOM_PUBLIC_KEY` | Jersey City Ecommerce public key (card fields) |
| `CLOVER_JC_ECOM_PRIVATE_KEY` | Jersey City Ecommerce private key (charges) |
| `CLOVER_JH_…` | The same four for Jackson Heights (merchant ID `T7P8GJV5QCR61` in production) |
| `CLOVER_ORDER_TYPE_ID` | Optional. A Clover order type such as "Online pickup" to tag web orders |

Only one cafe needs keys to go live. A cafe without keys keeps showing the demo menu. If a cafe has keys but its menu can't be loaded, the page says to call the cafe instead.

Photos are matched to live menu items by name: "Masala Chai" uses `assets/img/masala-chai.jpg`. Items without a matching photo show the logo.

## Rewards (in progress, not linked yet)

Points live in our own Postgres database, shared by both cafes. Rules and point values are in `PROGRAM` at the top of `api/_rewards.js`.

- `account.html`: customers join or sign in with their phone number and a texted code, and see points, level, rewards and history.
- `staff.html`: the register page. Staff sign in with their own PIN, find the customer by phone or member number, pick the paid sale from Clover to add points, and use rewards (then add the same discount in Clover). The owner PIN also adds staff PINs, shows a 7-day report and adjusts points.
- `api/rewards.js` (`/api/rewards?a=...`): everything above. Online orders by a signed-in member get points automatically after the charge (`api/order.js`).

| Variable | What it is |
| --- | --- |
| `DATABASE_URL` | Postgres connection string (Vercel → Storage → Neon adds it). Tables are created on first use. |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_VERIFY_SID` | Twilio Verify, for the texted sign-in codes |
| `REWARDS_OWNER_PIN` | The owner's PIN (4 to 8 digits) |
| `REWARDS_SECRET` | Any long random text. Set once and never change it, or staff PINs stop working. |
| `REWARDS_TEST_CODE` | Preview only: a fixed code that works instead of a text. Ignored in production. |
