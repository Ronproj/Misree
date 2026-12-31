"""Misree Chai static site generator (minimal mobile-first edition).
Usage: python3 tools/build.py OUTDIR [--artifact]
Pages reference photos at assets/img/<name>.jpg, with 520px copies in assets/img/sm/ for cards and lists."""
import os, sys, html, json
from urllib.parse import quote, quote_plus

OUT = sys.argv[1]
ARTIFACT = "--artifact" in sys.argv

LOCATIONS = [
    dict(id="jersey-city", name="Jersey City", line1="789 Newark Ave", line2="Jersey City, NJ 07306",
         query="Misree Chai, 789 Newark Ave, Jersey City, NJ 07306", phone="(856) 210-2029", photo="store-jersey-city", tax=0.06625, lat=40.7353, lng=-74.0617),
    dict(id="jackson-heights", name="Jackson Heights", line1="72-35 Broadway", line2="Jackson Heights, NY 11372",
         query="Misree Chai NY, 72-35 Broadway, Jackson Heights, NY 11372", phone="(347) 448-6367", photo="store-jackson-heights", tax=0.08875, lat=40.7467, lng=-73.8935),
]
# Fallback opening hours, used only when a cafe's Clover has none: 7 lists (Sunday first) of [open, close] in minutes
# after midnight, e.g. [[600, 1320]] for 10 AM to 10 PM; a close past 1440 runs into the next morning.
# None means unknown, which leaves pickup times unrestricted.
# Jersey City: 9 AM to midnight daily, Friday to 12:30 AM (Restaurantji listing, checked 2026-12-03; Clover's hours win if set).
_JC = [[540, 1440]]
HOURS = {"jersey-city": [_JC, _JC, _JC, _JC, _JC, [[540, 1470]], _JC], "jackson-heights": [_JC, _JC, _JC, _JC, _JC, [[540, 1470]], _JC]}  # assumed same as Jersey City (Ron, 2026-12-03)

for L in LOCATIONS:
    L["embed"] = f"https://www.google.com/maps?q={quote_plus(L['query'])}&z=16&output=embed"
    L["dir"] = f"https://www.google.com/maps/dir/?api=1&destination={quote_plus(L['query'])}"
DOORDASH = "https://www.doordash.com/store/misree-chai-jersey-city-33169529/"
UBER = "https://www.ubereats.com/store/misree-chai/WD4OQXx5XaaWosChalkFYA"
# Rewards is hidden until the phone-number sign-up launches (planned end of January 2027).
# Set this to True and rebuild to bring back the nav tab, phone tab, footer link, home page line and rewards.html.
SHOW_REWARDS = False
# Customer accounts (account.html) are on. The points program is built but on hold (Ron, 2026-12-31): set POINTS_ON to
# True here and in api/_rewards.js to bring back points, levels, rewards, the birthday treat and the staff page.
POINTS_ON = False
INSTA = "https://www.instagram.com/misreechai/"
# Set these to the Misree Chai app's store links once known.
APP_STORE = None
PLAY_STORE = None

def store_btn(url, small, big):
    if url:
        return f'<a class="store" href="{url}" target="_blank" rel="noopener"><small>{small}</small><b>{big}</b></a>'
    return ""

# Menu data from the cafe's in-store menu board (Misree Chai NY, photo sent by Ron on 2026-11-06).
# Item: (name, price, photo or None, description[, options key]). A category's opts names its default entry in OPTIONS.
# Acai bowl prices aren't printed on the board; the bowls keep their delivery-app prices until the cafe confirms them.
CATS = [
    dict(slug="chai", name="Tea & Coffee", opts="hot",
         items=[("Irani Chai", "2.50", "irani-chai", ""), ("Zafrani Chai", "3.00", "zafrani-chai", "Saffron chai."),
                ("Masala Chai", "3.50", "masala-chai", "Slow-brewed with whole spices."),
                ("Coffee", "3.00", "coffee", ""), ("Hot Chocolate", "3.00", "hot-chocolate", "", "none")]),
    dict(slug="milktea", name="Milk Tea", opts="boba",
         items=[("Mango Kulfi Milk Tea", "7.00", "mango-kulfi", ""), ("Falooda Kulfi Milk Tea", "7.00", "falooda-kulfi", ""),
                ("Pista Kulfi Milk Tea", "7.00", "pista-kulfi", ""), ("Taro Milk Tea", "6.00", "taro-milk-tea", ""),
                ("Classic Milk Tea", "6.00", "classic-milk-tea", ""), ("Strawberry Milk Tea", "6.00", "strawberry-milk-tea", ""),
                ("Honeydew Milk Tea", "6.00", "honeydew-milk-tea", ""), ("Mango Milk Tea", "6.00", "mango-milk-tea", ""), ("Watermelon Milk Tea", "6.00", "watermelon-milk-tea", "")]),
    dict(slug="fruittea", name="Fruit Tea", opts="boba",
         items=[("Passion Fruit Tea", "5.00", "passion-fruit-tea", ""), ("Strawberry Fruit Tea", "5.00", "strawberry-fruit-tea", ""),
                ("Mango Fruit Tea", "5.00", "mango-fruit-tea", ""), ("Peach Fruit Tea", "5.00", "peach-fruit-tea", "")]),
    dict(slug="refreshers", name="Refreshers", opts="cold",
         items=[("Passion Fruit Lime", "5.00", "passion-fruit-lime", ""), ("Blue Raz Sparkler", "5.00", "blue-raz-sparkler", ""), ("Pink Berry", "5.00", "pink-berry", ""),
                ("Lychee Refresher", "5.00", "lychee-refresher", ""), ("Virgin Mojito", "5.00", "virgin-mojito", ""),
                ("Kiwi Guava Sparkler", "5.00", "kiwi-guava-sparkler", ""), ("Jaljeera Refresher", "5.00", "jaljeera-refresher", "")]),
    dict(slug="shakes", name="Milkshakes", opts="none",
         items=[("Oreo Milkshake", "8.00", "oreo-milkshake", ""), ("Ferrero Rocher Milkshake", "8.00", "ferrero-rocher-milkshake", ""), ("Lotus Biscoff Milkshake", "8.00", "lotus-biscoff-milkshake", ""),
                ("Nutella Milkshake", "8.00", "nutella-milkshake", ""), ("Brownie Milkshake", "8.00", "brownie-milkshake", ""), ("KitKat Milkshake", "8.00", "kitkat-milkshake", ""),
                ("Vanilla Caramel Milkshake", "8.00", "vanilla-caramel-milkshake", ""), ("Dubai Kunafa Milkshake", "8.00", "dubai-kunafa-milkshake", "")]),
    dict(slug="crepes", name="Crepes", opts="none",
         items=[("Nutella Crepe", "10.00", "nutella-crepe", "Nutella, strawberry, banana."),
                ("Fudge Brownie Crepe", "10.00", "fudge-brownie-crepe", "Brownies, strawberries, Nutella."),
                ("Oreo Crepe", "10.00", "oreo-crepe", "Oreo cookie crumble, Nutella, banana."),
                ("Royal Pistachio Crepe", "10.00", "royal-pistachio-crepe", "Nutella, pistachio, banana."),
                ("Marshmallow Crunch Crepe", "10.00", "marshmallow-crunch-crepe", "Biscoff, marshmallow, Nutella."),
                ("Triple Chocolate Crepe", "13.00", "triple-chocolate-crepe", "Kinder Bueno, Ferrero, Nutella."),
                ("Dubai Kunafa Crepe", "13.00", "dubai-kunafa-crepe", "Strawberry, kunafa, pistachio, Nutella.")]),
    dict(slug="bowls", name="Acai Bowls", opts="none",
         items=[("Nutella Bowl", "12.99", "nutella-bowl", "Acai blended, granola, strawberry, banana."),
                ("Almond Lover Bowl", "13.99", "almond-lover-bowl", "Acai blended, almond, granola, strawberry, blueberry."),
                ("Coconut Honey Bowl", "13.99", "coconut-honey-bowl", "Acai blended, granola, strawberry, blueberry, honey, coconut."),
                ("Protein Bowl", "12.99", "protein-bowl", "Acai blended, granola, peanut butter, banana.")]),
    dict(slug="bakery", name="Bakery", opts="none",
         items=[("Butter Croissant", "4.00", "butter-croissant", ""), ("Osmania Biscuits (3 pc)", "2.00", "osmania-biscuits", "Hyderabadi tea biscuits."),
                ("Bun Maska", "3.00", "bun-maska", "Soft bun with a thick layer of butter.", "jam")]),
]
SWEET = ("Sweetness", 1, 1, [("Regular", 0), ("Less sweet", 0), ("No sugar", 0)])
ICE = ("Ice", 1, 1, [("Regular ice", 0), ("Light ice", 0), ("No ice", 0)])
TOPPINGS = ("Toppings", 0, 3, [(t, 0) for t in ["Tapioca pearls", "Lychee popping pearls", "Strawberry popping pearls", "Mango popping pearls",
            "Energy popping pearls", "Pineapple jelly", "Lychee jelly", "Strawberry jelly", "Rainbow jelly", "Mango jelly", "Coconut jelly"]])
# Option groups: (name, min, max, [(choice, extra price)]). These drive the demo order page; live ordering uses Clover's own modifiers.
OPTIONS = {
    "hot": [SWEET],
    "boba": [SWEET, ICE, TOPPINGS],
    "cold": [ICE],
    "jam": [("Add jam", 0, 1, [("Strawberry jam", 0.50), ("Pineapple jam", 0.50)])],
    "none": [],
}
GROUPS = [("drinks", "Drinks", ["chai", "milktea", "fruittea", "refreshers", "shakes"]), ("crepes", "Crepes", ["crepes"]),
          ("bowls", "Acai Bowls", ["bowls"]), ("bakery", "Bakery", ["bakery"])]
BYSLUG = {c["slug"]: c for c in CATS}

def items_of(c):
    """Yield (name, price, photo, desc, options key) for a category; the options key falls back to the category's."""
    for t in c["items"]:
        yield (*t[:4], t[4] if len(t) > 4 else c["opts"])

def img(name): return f"assets/img/{name}.jpg"
def sm(name): return f"assets/img/sm/{name}.jpg"
def slug(s): return s.lower().replace(" ", "-").replace("&", "and")
def esc(s): return html.escape(s, quote=True)

CSS = r"""
/* Misree Chai: one small system, themed on the cafe's menu board: cream paper, olive ink, pale engraved flowers.
   Type: 34/24/18/16/14. Radius: 16 cards, 12 controls. Spacing on an 4px grid. Mobile first. */
:root{
  --bg:#f6f2e6; --surface:#fffdf8; --soft:#efe9d8; --ink:#2f2b14; --muted:#6c6748; --line:#e7e0cc; --line-2:#d5ccb1;
  --accent:#5b5320; --night:#46411d;
  --display:"Tulpen One","Jost",sans-serif;
  --hh:56px; --tab:62px; --safe-b:env(safe-area-inset-bottom,0px); --gut:20px;
  --font:"Jost",system-ui,-apple-system,"Segoe UI",sans-serif;
  --r:6px; --r-sm:4px;
  color-scheme:light;
}
*{box-sizing:border-box}
[hidden]{display:none!important}
html{-webkit-text-size-adjust:100%;scroll-padding-top:calc(var(--hh) + 64px)}
body{margin:0;background:var(--bg);color:var(--ink);font:400 16px/1.5 var(--font);-webkit-font-smoothing:antialiased;
  padding-bottom:calc(var(--tab) + var(--safe-b));-webkit-tap-highlight-color:transparent}
a{color:inherit;text-decoration:none}
img{display:block;max-width:100%;height:auto}
button{font:inherit;color:inherit}
h1,h2,h3,p{margin:0}
h1,h2,h3{font-weight:400;letter-spacing:-.01em;line-height:1.15;text-wrap:balance}
h1{font-size:34px}
h2{font-size:24px}
h3{font-size:18px;font-weight:500}
.muted{color:var(--muted)}
.small{font-size:14px}
.wrap{max-width:1180px;margin:0 auto;padding-left:max(var(--gut),env(safe-area-inset-left,0px));padding-right:max(var(--gut),env(safe-area-inset-right,0px))}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:6px}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;height:48px;padding:0 20px;border:0;border-radius:var(--r-sm);
  background:var(--ink);color:#fff;font-size:15px;font-weight:500;white-space:nowrap;cursor:pointer;transition:transform .12s,opacity .12s}
.btn:active{transform:scale(.98)}
.btn.sec{background:var(--surface);color:var(--ink);box-shadow:inset 0 0 0 1px var(--line-2)}
.btn.block{width:100%}
.btn[disabled]{opacity:.4;cursor:not-allowed}
.sec-pad{padding-block:40px}
.shead{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin-bottom:16px}
.shead a{font-size:15px;font-weight:500;color:var(--accent);padding:8px 0}
@media (min-width:900px){
  :root{--hh:68px;--tab:0px;--gut:32px}
  h1{font-size:48px} h2{font-size:32px}
  .sec-pad{padding-block:72px}
  .shead{margin-bottom:24px}
}

/* header */
.top{position:sticky;top:0;z-index:30;background:rgba(250,246,239,.92);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);
  border-bottom:1px solid var(--line);padding-top:env(safe-area-inset-top,0px)}
.top .wrap{display:flex;align-items:center;gap:24px;height:var(--hh)}
.brand{display:flex;align-items:center;gap:10px;font-size:18px;font-weight:500}
.brand img{width:32px;height:32px;border-radius:50%;border:1px solid var(--line)}
.nav{display:none;gap:4px;margin-left:auto}
.nav a{padding:8px 12px;border-radius:var(--r-sm);font-size:15px;color:var(--muted)}
.nav a:hover{color:var(--ink)}
.nav a[aria-current]{color:var(--ink);background:var(--soft)}
/* same size and place on every page: "Order online", or the bag on the Menu page */
.top .btn{height:38px;min-width:116px;padding:0 14px;margin-left:auto;font-size:14px}
.top .btn i{font-style:normal;min-width:20px;height:20px;padding:0 6px;border-radius:10px;background:rgba(255,255,255,.2);font-size:12px;line-height:20px}
@media (min-width:900px){.nav{display:flex}.top .btn{height:40px;min-width:132px;margin-left:0}}
.top.over{position:fixed;left:0;right:0;transition:background .25s,border-color .25s,color .25s}
.top.over:not(.solid){background:transparent;border-color:transparent;backdrop-filter:none;-webkit-backdrop-filter:none;color:#fff}
.top.over:not(.solid) .brand img{border-color:transparent}
.top.over:not(.solid) .nav a{color:rgba(255,255,255,.85)}
.top.over:not(.solid) .nav a[aria-current]{background:rgba(255,255,255,.15);color:#fff}
.top.over:not(.solid) .btn{background:#fff;color:var(--ink)}

/* bottom tab bar on phones */
.tabbar{position:fixed;left:0;right:0;bottom:0;z-index:40;display:grid;grid-auto-flow:column;grid-auto-columns:1fr;background:rgba(255,255,255,.96);
  backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border-top:1px solid var(--line);padding:0 env(safe-area-inset-right,0px) var(--safe-b) env(safe-area-inset-left,0px)}
.tabbar a{height:var(--tab);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;font-size:11px;font-weight:500;color:#8c8379}
.tabbar svg{width:22px;height:22px;fill:none;stroke:currentColor;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}
.tabbar a[aria-current]{color:var(--ink)}
.tabbar a[aria-current] svg{stroke-width:2.1}
@media (min-width:900px){.tabbar{display:none}}

/* home hero: one full-screen photo */
.hero{position:relative;height:calc(100svh - var(--tab) - var(--safe-b));min-height:520px;max-height:980px;display:flex;align-items:flex-end;
  color:#fff;background:var(--night);overflow:hidden;isolation:isolate}
.hero>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:36% center;z-index:-2}
.hero::after{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(180deg,rgba(20,12,6,.5) 0%,rgba(20,12,6,0) 24%,rgba(20,12,6,.2) 50%,rgba(20,12,6,.86) 100%)}
.hero .wrap{width:100%;padding-bottom:32px}
.kicker{font-size:14px;color:rgba(255,255,255,.8);margin-bottom:8px}
.hero h1{font-size:52px;font-weight:400;line-height:1}
.hero .lede{color:rgba(255,255,255,.88);max-width:32ch;margin:12px 0 24px}
.hero .ctas{display:grid;grid-template-columns:1fr 1fr;gap:10px;max-width:400px}
.hero .btn{background:#fff;color:var(--ink)}
.hero .btn.ghost{background:rgba(255,255,255,.16);color:#fff;backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px)}
@media (min-width:900px){.hero .wrap{padding-bottom:80px}.hero h1{font-size:96px}.hero .lede{font-size:18px}}

/* swipeable rows on phones, grids on desktop */
.rail{display:flex;gap:12px;overflow-x:auto;scroll-snap-type:x mandatory;scroll-padding-inline:var(--gut);
  margin-inline:calc(var(--gut) * -1);padding:0 var(--gut) 4px;scrollbar-width:none}
.rail::-webkit-scrollbar{display:none}
.rail>*{flex:none;scroll-snap-align:start}
.cat{width:128px}
.cat img,.pick img{width:100%;aspect-ratio:1;object-fit:cover;border-radius:var(--r);background:var(--soft)}
.cat b,.pick b{display:block;margin-top:8px;font-size:15px;font-weight:500;line-height:1.3}
.cat span,.pick span{font-size:14px;color:var(--muted)}
.pick{width:160px}
.pick .ph{position:relative}
.pick i{position:absolute;right:8px;bottom:8px;width:32px;height:32px;border-radius:50%;background:#fff;display:grid;place-items:center;
  font-style:normal;font-size:20px;line-height:1;box-shadow:0 2px 8px rgba(0,0,0,.15)}
.strip img{width:220px;aspect-ratio:4/5;object-fit:cover;border-radius:var(--r)}
@media (min-width:900px){
  .rail{display:grid;overflow:visible;margin:0;padding:0;gap:20px}
  .rail.cats{grid-template-columns:repeat(6,1fr)}
  .rail.picks{grid-template-columns:repeat(4,1fr)}
  .rail.strip{grid-template-columns:repeat(5,1fr)}
  .cat,.pick{width:auto}
  .strip img{width:100%}
}

/* home sections */
.promo{background:url(assets/img/art/sprig-2-d.png) right -60px bottom -40px/340px auto no-repeat,var(--night);color:#fff;border-radius:var(--r);padding:28px 24px}
.promo p{color:rgba(255,255,255,.75);margin:8px 0 20px}
.promo .btn{background:#fff;color:var(--ink)}
@media (min-width:900px){.promo{display:flex;align-items:center;justify-content:space-between;gap:32px;padding:44px 48px}.promo p{margin-bottom:0}}
.story{display:grid;gap:20px}
.story img{width:100%;aspect-ratio:16/10;object-fit:cover;border-radius:var(--r)}
.story p{color:var(--muted);margin-top:12px;max-width:52ch}
@media (min-width:900px){.story{grid-template-columns:1fr 1fr;gap:56px;align-items:center}.story img{aspect-ratio:4/3}}
.app{background:var(--soft);border-radius:var(--r);padding:28px 24px;display:grid;gap:20px}
.app p{color:var(--muted);margin-top:8px;max-width:44ch}
.stores{display:flex;gap:10px;flex-wrap:wrap}
.store{display:inline-flex;flex-direction:column;justify-content:center;height:52px;padding:0 18px;border-radius:var(--r-sm);background:var(--ink);color:#fff;line-height:1.15}
.store small{font-size:11px;opacity:.75}
.store b{font-size:16px;font-weight:500}
.store[aria-disabled="true"]{opacity:.4}
@media (min-width:900px){.app{grid-template-columns:1fr auto;align-items:center;padding:44px 48px}}
.card{background:var(--surface);border:1px solid var(--line);border-radius:var(--r)}
.locs{display:grid;gap:12px}
.loc{padding:20px}
.loc p{font-size:15px;color:var(--muted);margin-top:2px}
.acts{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:16px}
@media (min-width:760px){.locs{grid-template-columns:1fr 1fr;gap:20px}}

footer{background:url(assets/img/art/border-d.png) center top/auto 70px repeat-x,var(--night);padding-top:96px!important;color:rgba(255,248,236,.66);font-size:14px;padding-block:32px 40px}
footer .wrap{display:grid;gap:16px}
footer .brand{color:#fff}
footer nav{display:flex;flex-wrap:wrap;gap:2px 20px}
footer nav a{color:#fff8ec;padding:6px 0}
footer .by a{color:#fff8ec;display:inline-block;padding:6px 0;text-decoration:underline;text-underline-offset:3px}

/* page heads and sticky section tabs */
.phead{padding-block:120px 24px;background:linear-gradient(180deg,rgba(28,25,10,.3),rgba(28,25,10,.86)),var(--ph,none) center 45%/cover no-repeat,var(--night);color:#fff}
.phead.sky{padding-block:36px 150px;background:url(assets/img/skyline.svg) center bottom/auto 150px repeat-x,linear-gradient(180deg,#3a3517 0%,#5e5626 55%,#a08f4a 100%)}
@media (min-width:900px){.phead.sky{padding-block:48px 190px;background-size:auto 210px,auto}}
.phead p{margin-top:6px;color:rgba(255,248,236,.86);font-size:16px}
@media (min-width:900px){.phead{padding-block:170px 36px}}
/* section tabs: plain text with an underline on the section in view */
.chips{position:sticky;top:calc(var(--hh) + env(safe-area-inset-top,0px));z-index:20;background:rgba(255,253,248,.96);
  backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}
.chips .wrap{display:flex;gap:24px;overflow-x:auto;scrollbar-width:none}
.chips .wrap::-webkit-scrollbar{display:none}
.chips a{flex:none;height:46px;display:inline-flex;align-items:center;padding:0 2px;border-bottom:2px solid transparent;color:var(--muted);font-size:15px;font-weight:500;transition:color .2s,border-color .2s}
.chips a[aria-current]{color:var(--ink);border-bottom-color:var(--ink);font-weight:600}

/* item rows: text left, photo right (menu and order) */
.rows{list-style:none;margin:0;padding:0}
.row{display:grid;grid-template-columns:minmax(0,1fr) 84px;gap:16px;align-items:center;width:100%;padding:14px 0;border:0;border-bottom:1px solid var(--line);
  background:none;text-align:left;cursor:pointer}
.row .n{display:block;font-size:16px;font-weight:500;line-height:1.3}
.row small{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;margin-top:2px;font-size:14px;line-height:1.4;color:var(--muted)}
.row .p{display:block;margin-top:6px;font-size:15px}
.row .ph{position:relative}
.row img{width:84px;height:84px;object-fit:cover;border-radius:var(--r-sm);background:var(--soft)}
.row .add{position:absolute;right:-6px;bottom:-6px;width:30px;height:30px;border-radius:50%;background:var(--surface);display:grid;place-items:center;
  font-size:19px;line-height:1;box-shadow:0 1px 6px rgba(0,0,0,.18)}
.row .qtyb{position:absolute;left:-6px;top:-6px;min-width:22px;height:22px;padding:0 6px;border-radius:var(--r-sm);background:var(--ink);color:#fff;
  font-size:12px;font-weight:500;display:grid;place-items:center}

/* menu page */
.mgroup{scroll-margin-top:calc(var(--hh) + 60px);overflow:hidden}
.mban{position:relative;margin:calc(var(--pp) * -1) calc(var(--pp) * -1) 8px;color:#fff}
.mban img{display:block;width:100%;aspect-ratio:16/8;object-fit:cover}
.mban::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(20,14,10,0) 35%,rgba(20,14,10,.78))}
.mban div{position:absolute;left:var(--pp);right:var(--pp);bottom:16px;z-index:1;display:flex;align-items:baseline;justify-content:space-between;gap:12px}
.mban h2{font-size:32px;font-weight:400;color:#fff}
.mban span{font-size:14px;color:rgba(255,248,236,.8)}
.msub{display:flex;align-items:center;gap:14px;margin:26px 0 6px;font-size:15px;font-weight:500;color:var(--accent);scroll-margin-top:calc(var(--hh) + 60px)}
.msub::before,.msub::after{content:"";flex:1;height:1px;background:var(--line-2)}
.mlist{list-style:none;margin:0;padding:0}
.mi{display:block;width:100%;padding:14px 0;border:0;border-bottom:1px dashed var(--line-2);background:none;text-align:left;font:inherit;color:inherit;cursor:pointer}
.mlist li:last-child .mi{border-bottom:0}
.mi .mt{display:flex;align-items:baseline;gap:8px}
.mi .n{font-size:17px;font-weight:500}
.mi .dots{flex:1;min-width:16px;border-bottom:2px dotted var(--line-2);transform:translateY(-4px)}
.mi .p{font-size:16px;font-weight:500;font-variant-numeric:tabular-nums}
.mi{display:flex;align-items:center;gap:14px}
.mi .mtx{flex:1;min-width:0}
.mth{flex:none;width:56px;height:56px;object-fit:cover;border-radius:var(--r-sm);background:#fff}
.mth.none{background:none}
.mi small{display:block;margin-top:3px;font-size:14px;line-height:1.45;color:var(--muted);max-width:52ch}
.mi:hover .n{color:var(--accent)}
.note{font-size:14px;color:var(--muted);text-align:center;margin:32px auto 0;max-width:46ch}
.endcta{display:flex;justify-content:center;margin:20px 0 48px}
@media (min-width:900px){
  .mban img{aspect-ratio:16/4.5}
  .mban div{bottom:24px}
  .mban h2{font-size:44px}
  .mlist{display:grid;grid-template-columns:1fr 1fr;column-gap:56px}
  .mlist li:nth-last-child(2):nth-child(odd) .mi{border-bottom:0}
}

/* order page */
/* the cafe's botanical print: whole flowers at every width, and it repeats without a seam on very wide screens */
.obar{position:relative;padding:34px 0 20px;background:linear-gradient(90deg,rgba(255,255,255,.72),rgba(255,255,255,.3) 60%,rgba(255,255,255,0)),url(assets/img/art/menu-banner-sm.webp) 22% 40%/1100px auto repeat-x,#fff;border-bottom:1px solid var(--line);color:var(--ink)}
.mlogo{position:absolute;right:var(--gut);top:26px;width:min(30vw,150px);height:auto}
.obar .tag{color:#57522f;font-size:16px;line-height:1.45;margin:2px 0 10px;max-width:30ch}
.obar .demo,.obar .cnote{font-size:14px;color:#57522f;margin-top:4px}
/* the one pickup choice up here: which cafe, since each has its own menu and prices. The time is picked at checkout. */
.psum{display:flex;align-items:center;gap:8px;max-width:100%;min-height:40px;padding:0;border:0;background:none;color:var(--ink);font-size:15px;text-align:left;cursor:pointer}
.psum svg{flex:none;width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
.psum b{font-weight:500}
.psum span span{color:#57522f}
.psum em{font-style:normal;font-weight:500;text-decoration:underline;text-underline-offset:3px}
.lbl{display:block;font-size:13px;color:var(--muted);margin-bottom:8px}
.seg{display:grid;gap:8px}
.seg button{display:block;width:100%;padding:14px 16px;border:1px solid var(--line);border-radius:var(--r-sm);background:var(--surface);text-align:left;cursor:pointer}
.seg button b{display:block;font-weight:500}
.seg button span{font-size:14px;color:var(--muted)}
.seg button[aria-pressed="true"]{border-color:var(--ink);box-shadow:inset 0 0 0 1px var(--ink)}
.ocontrols{color:var(--ink)}
.seg button.is-near b::after{content:"Closest";margin-left:8px;font-size:12px;font-weight:500;color:var(--accent)}
select,input,textarea{width:100%;min-height:48px;padding:12px 14px;font:inherit;font-size:16px;color:var(--ink);background:var(--surface);border:1px solid var(--line-2);border-radius:var(--r-sm)}
select:focus,input:focus,textarea:focus{outline:none;border-color:var(--ink)}
.field{display:flex;flex-direction:column;gap:6px;font-size:14px;color:var(--muted)}
.ocontrols{position:fixed;left:0;right:0;bottom:0;z-index:60;display:grid;gap:18px;background:var(--surface);border-radius:var(--r) var(--r) 0 0;
  padding:20px var(--gut) calc(20px + var(--safe-b));transform:translateY(105%);visibility:hidden;transition:transform .26s cubic-bezier(.2,.8,.2,1),visibility .26s}
.ocontrols.open{transform:none;visibility:visible}
.olayout{display:grid;gap:24px;padding-bottom:32px}
.oside{display:none}
.osec{padding-top:24px;scroll-margin-top:calc(var(--hh) + 60px)}
.osec h2{font-size:20px;font-weight:500;margin-bottom:2px}
@media (min-width:900px){
  .obar{z-index:20;padding:44px 0 32px;background:linear-gradient(90deg,rgba(255,255,255,.72),rgba(255,255,255,.4) 34%,rgba(255,255,255,0) 58%),url(assets/img/art/menu-banner.webp) center 42%/max(100%,1440px) auto repeat-x,#fff}
  .obar .wrap{position:relative}
  .mlogo{top:50%;translate:0 -50%;width:300px}
  .obar .tag{font-size:18px;max-width:none}
  .psum{font-size:16px}
  .pwrap{position:relative;width:max-content}
  .ocontrols{position:absolute;left:0;right:auto;top:calc(100% + 6px);bottom:auto;width:340px;padding:16px;gap:0;border-radius:var(--r);box-shadow:0 12px 36px rgba(20,14,8,.28);transform:translateY(-6px);opacity:0;transition:transform .16s,opacity .16s,visibility .16s}
  .ocontrols.open{opacity:1}
  .ocontrols .phd{display:none}
  .osec h2{font-size:24px;font-weight:400;margin-bottom:14px}
  .opage .wrap{max-width:1360px}
  .ogrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}
  .ogrid .row{grid-template-columns:minmax(0,1fr) 104px;gap:14px;padding:14px;border:1px solid var(--line);border-radius:var(--r);background:var(--surface);transition:border-color .15s,box-shadow .15s}
  .ogrid .row:hover{border-color:var(--line-2);box-shadow:0 4px 14px rgba(34,26,20,.08)}
  .ogrid .row img{width:104px;height:104px}
  .ogrid .row.noph{min-height:104px}
  .ogrid .row .txt{align-self:stretch;display:flex;flex-direction:column}
  .ogrid .row .p{margin-top:auto;padding-top:6px}
}
@media (min-width:1000px){.olayout{grid-template-columns:minmax(0,1fr) 340px;gap:24px}}
@media (min-width:900px) and (max-width:1199px){.opage .cart{top:calc(var(--hh) + 74px);max-height:calc(100vh - var(--hh) - 90px)}}
@media (min-width:1200px){
  .opage .chips{display:none}
  .olayout{grid-template-columns:190px minmax(0,1fr) 340px}
  .oside{display:flex;flex-direction:column;position:sticky;top:calc(var(--hh) + 16px);align-self:start}
  .oside a{padding:9px 0 9px 14px;border-left:2px solid var(--line);color:var(--muted);font-weight:500}
  .oside a[aria-current]{color:var(--ink);border-color:var(--ink)}
}

.omenu.busy{opacity:.45;pointer-events:none}
/* cart: sidebar on desktop, bottom sheet on phones */
.cart{background:var(--surface);display:flex;flex-direction:column;overflow:hidden}
.cart header{display:flex;justify-content:space-between;align-items:center;padding:16px 20px;border-bottom:1px solid var(--line)}
.cart header h2{font-size:20px;font-weight:500}
.x{width:36px;height:36px;border:0;border-radius:50%;background:var(--soft);font-size:15px;cursor:pointer}
.cart .body{flex:1;overflow:auto;padding:0 20px}
.cart .foot{padding:16px 20px 20px;border-top:1px solid var(--line)}
.cart .foot:empty{display:none}
.cline{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 12px;padding:14px 0;border-bottom:1px solid var(--line)}
.cline b{font-weight:500}
.cline small{grid-column:1;font-size:13px;color:var(--muted)}
.step{display:inline-flex;align-items:center;width:max-content;margin-top:8px;background:var(--soft);border-radius:var(--r-sm)}
.step button{width:36px;height:34px;border:0;background:none;font-size:17px;cursor:pointer}
.step span{min-width:18px;text-align:center;font-size:15px}
.sum{display:grid;grid-template-columns:1fr auto;gap:4px;margin-bottom:16px;font-size:15px;color:var(--muted)}
.sum b{color:var(--ink);font-weight:500;font-size:17px;margin-top:4px}
.empty{padding:32px 0;text-align:center;color:var(--muted)}
.form{display:grid;gap:14px;padding-bottom:8px}
.paybox{display:grid;gap:8px;padding:14px;border:1px dashed var(--line-2);border-radius:var(--r-sm);font-size:14px;color:var(--muted)}
.paybox .rowx{display:grid;grid-template-columns:1fr 96px;gap:8px}
.payc{display:grid;gap:14px;margin-top:4px;padding-top:16px;border-top:1px solid var(--line)}
.payc .hd{display:flex;align-items:center;justify-content:space-between;gap:12px;font-size:16px;font-weight:500;color:var(--ink)}
.payc .hd span{display:inline-flex;align-items:center;gap:6px;font-size:13px;font-weight:400;color:var(--muted)}
.payc .hd svg{width:14px;height:14px;fill:none;stroke:currentColor;stroke-width:2}
.payc .rowx{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px}
.ccf{position:relative;height:48px;padding:0 14px;background:var(--surface);border:1px solid var(--line-2);border-radius:var(--r-sm);overflow:hidden;transition:border-color .15s,box-shadow .15s}
.ccf.focus{border-color:var(--ink);box-shadow:0 0 0 1px var(--ink)}
.ccf.bad{border-color:#b3261e}
.ccf iframe{display:block;width:100%!important;height:46px!important;border:0}
.payc .hint{margin-top:-6px;font-size:13px;color:#b3261e}
.apw{position:relative;height:48px}
.apw .apb{height:48px}
.apw .apb iframe{width:100%!important;height:48px!important}
.apw .apblock{position:absolute;inset:0;width:100%;background:transparent;border:0;cursor:pointer}
.payor{display:flex;align-items:center;gap:10px;font-size:13px;color:var(--muted)}
.payor:before,.payor:after{content:"";flex:1;border-top:1px solid var(--line)}
.payc .clover-footer{display:flex!important;align-items:center;justify-content:space-between;gap:8px;padding:0!important;background:none!important;border-radius:0!important;text-align:left!important}
.payc .clover-footer *{font-family:inherit!important;font-size:12px!important;font-weight:400!important;color:var(--muted)!important}
.payc .clover-secure-payments{display:inline-flex!important;align-items:center;gap:4px;line-height:1!important}
.payc .clover-footer img{display:inline-block!important;margin:0!important;max-width:none!important;width:auto!important;height:12px!important}
.payc .clover-footer .clover-privacy-link{text-decoration:underline}
.err{color:#b3261e;font-size:14px}
.ogrid .row.noph,.row.noph{grid-template-columns:minmax(0,1fr) auto;align-items:end}
.row.noph .ph{width:auto;height:auto}
.row.noph .add{position:static;display:grid;width:36px;height:36px;background:var(--soft);box-shadow:none}
.row.noph .qtyb{left:auto;right:28px;top:-8px}
.done{text-align:center;padding:20px 0 8px}
.done .tick{width:56px;height:56px;margin:0 auto 14px;border-radius:50%;background:var(--accent);color:#fff;display:grid;place-items:center;font-size:24px}
.done h3{font-size:22px;font-weight:400;margin-bottom:6px}
.back{padding:12px 0;border:0;background:none;color:var(--accent);font-weight:500;cursor:pointer}
@media (min-width:1000px){
  .cart{position:sticky;top:calc(var(--hh) + 16px);margin-top:16px;align-self:start;max-height:calc(100vh - var(--hh) - 32px);border:1px solid var(--line);border-radius:var(--r);box-shadow:0 1px 3px rgba(34,26,20,.06)}
  .cart .x{display:none}
  .cartbar{display:none!important}
}
@media (max-width:999px){
  .cart{position:fixed;left:0;right:0;bottom:0;z-index:60;max-height:88vh;border-radius:var(--r) var(--r) 0 0;padding-bottom:var(--safe-b);
    transform:translateY(105%);visibility:hidden;transition:transform .26s cubic-bezier(.2,.8,.2,1),visibility .26s}
  .cart.open{transform:none;visibility:visible}
}
.cartbar{position:fixed;left:var(--gut);right:var(--gut);bottom:calc(var(--tab) + var(--safe-b) + 10px);z-index:35;height:56px;display:flex;align-items:center;justify-content:space-between;gap:10px;
  padding:0 18px;border:0;border-radius:var(--r);background:var(--ink);color:#fff;font-weight:500;cursor:pointer;box-shadow:0 8px 24px rgba(0,0,0,.22)}
.cartbar .ct{padding:2px 10px;border-radius:var(--r-sm);background:rgba(255,255,255,.16);font-size:14px}
.has-cartbar{padding-bottom:calc(var(--tab) + var(--safe-b) + 80px)}
.scrim{position:fixed;inset:0;z-index:55;background:rgba(20,14,8,.42)}
.toast{position:fixed;left:50%;bottom:calc(var(--tab) + var(--safe-b) + 78px);transform:translateX(-50%);z-index:80;width:max-content;max-width:calc(100vw - 32px);text-align:center;
  padding:10px 16px;border-radius:var(--r-sm);background:var(--ink);color:#fff;font-size:14px;box-shadow:0 6px 20px rgba(0,0,0,.2)}
@media (min-width:1000px){.toast{bottom:28px}}

/* bottom sheets: item details and menu quick view */
.sheet{position:fixed;inset:0;z-index:70;display:flex;align-items:flex-end;justify-content:center;background:rgba(20,14,8,.45)}
.sheet .box{position:relative;display:flex;flex-direction:column;width:100%;max-width:520px;max-height:90vh;overflow:auto;background:var(--surface);
  border-radius:var(--r) var(--r) 0 0;padding-bottom:var(--safe-b);animation:up .22s ease-out}
.sheet .box>img{flex:none;width:100%;aspect-ratio:16/10;object-fit:cover}
.sheet .in{padding:20px var(--gut) 8px}
.sheet h3{font-size:24px;font-weight:400}
.sheet .price{margin-top:4px;font-size:17px;font-weight:500}
.sheet .desc{margin-top:8px;color:var(--muted)}
/* option groups, one list per group like a delivery app: a header with Required/Optional, then a full-width row per choice */
.og{margin:20px calc(-1*var(--gut)) 0;padding:0;border:0;border-top:8px solid var(--soft)}
.og legend{float:left;width:100%;padding:16px var(--gut) 10px}
.ogt{display:flex;align-items:flex-start;justify-content:space-between;gap:12px}
.ogt b{display:block;font-size:17px;font-weight:500}
.ogt small{display:block;margin-top:2px;color:var(--muted);font-size:14px}
.req{flex:none;padding:3px 10px;border-radius:999px;background:var(--soft);font-size:12px;font-weight:500;transition:background .2s,color .2s}
.req.opt{background:none;color:var(--muted)}
.og.ok .req{background:#e3f1e7;color:#1d6a37}
.og.ok .req::before{content:"✓ "}
.og.miss .req{background:#fbe3de;color:#a3301c}
.oc{position:relative;clear:both;display:flex;align-items:center;gap:12px;min-height:56px;padding:6px var(--gut);border-top:1px solid var(--line);cursor:pointer;-webkit-tap-highlight-color:transparent}
.oc:active{background:var(--soft)}
.oc .on{flex:1;font-size:16px}
.oc .op{color:var(--muted);font-size:15px}
.oc input{position:absolute;opacity:0;width:1px;height:1px;min-height:0}
.oc i{flex:none;display:grid;place-items:center;width:24px;height:24px;border:2px solid var(--line-2);border-radius:50%;transition:background .15s,border-color .15s}
.oc input[type=checkbox]+i{border-radius:6px}
.oc input:checked+i{background:var(--ink);border-color:var(--ink)}
.oc input:checked+i::after{content:"";width:8px;height:8px;border-radius:50%;background:#fff}
.oc input[type=checkbox]:checked+i::after{width:11px;height:6px;margin-top:-3px;border-radius:0;background:none;border:2px solid #fff;border-top:0;border-right:0;transform:rotate(-45deg)}
.oc input:focus-visible+i{outline:2px solid var(--accent);outline-offset:2px}
.oc:has(input:disabled){opacity:.45;cursor:default}
.og+.field{margin-inline:calc(-1*var(--gut));padding:16px var(--gut) 0;border-top:8px solid var(--soft)}
.sheet .bar{position:sticky;bottom:0;display:flex;align-items:center;gap:10px;margin-top:auto;padding:14px var(--gut) 16px;background:var(--surface);border-top:1px solid var(--line)}
.sheet .bar .step{margin:0}
.sheet .bar .btn{flex:1}
.sheet .close{position:absolute;top:12px;right:12px;z-index:1;width:36px;height:36px;border:0;border-radius:50%;background:rgba(255,255,255,.94);font-size:15px;cursor:pointer;box-shadow:0 1px 6px rgba(0,0,0,.15)}
@media (min-width:600px){.sheet{align-items:center;padding:24px}.sheet .box{border-radius:var(--r);max-height:88vh}}
@keyframes up{from{transform:translateY(32px);opacity:.6}}

/* visit page */
.ltabs{display:grid;grid-template-columns:1fr 1fr;gap:4px;padding:4px;margin:16px 0 12px;background:#ece3d3;border-radius:var(--r-sm)}
.loc-tab{height:44px;border:0;border-radius:3px;background:none;font-weight:500;color:var(--muted);cursor:pointer}
.loc-tab[aria-selected="true"]{background:var(--surface);color:var(--ink);box-shadow:0 1px 3px rgba(0,0,0,.08)}
.bigmap{position:relative;height:320px;overflow:hidden;border-radius:var(--r);background:var(--soft)}
.bigmap iframe,.bigmap .map-fallback{position:absolute;inset:0;width:100%;height:100%;border:0}
.bigmap .map-fallback img{width:100%;height:100%;object-fit:cover;opacity:.35}
.bigmap .map-fallback span{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);max-width:80%;padding:10px 14px;border-radius:var(--r-sm);background:var(--surface);font-size:14px;text-align:center}
.mapinfo{margin-top:12px;padding:20px}
.mapinfo p{font-size:15px;color:var(--muted);margin-top:2px}
@media (min-width:900px){
  .ltabs{max-width:420px}
  .bigmap{height:520px}
  .mapinfo{display:flex;align-items:center;justify-content:space-between;gap:24px;padding:24px 28px}
  .mapinfo .acts{margin-top:0;display:flex}
}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
/* white reading panels over the wallpaper */
:root{--pp:16px}
@media (min-width:900px){:root{--pp:28px}}
.panel,.mgroup,.osec{background:#fff;border-radius:var(--r);padding:var(--pp);box-shadow:0 1px 3px rgba(34,26,20,.06)}
.mgroup,.osec{margin-top:16px}
.rows>li:last-child .row{border-bottom:0}
@media (max-width:899px){.ogrid>.row:last-child{border-bottom:0;padding-bottom:0}}
.panel .rail{margin-inline:calc(var(--pp) * -1);padding-inline:var(--pp);scroll-padding-inline:var(--pp)}
@media (min-width:900px){.panel .rail{margin-inline:0;padding-inline:0}}
.panel .card,.mgroup .card{box-shadow:none}
.story.panel{gap:16px}
.app{background:#fff}
.mapinfo{background:#fff}
.ltabs{background:#fff}
.ltabs .loc-tab[aria-selected="true"]{background:var(--ink);color:#fff}
@media (min-width:900px){.oside{background:#fff;border-radius:var(--r);padding:16px;margin-top:16px}}

/* rewards page */
.rwrap{display:grid;gap:16px}
.rhero{display:grid;gap:18px}
.rhero img{width:100%;aspect-ratio:16/10;object-fit:cover;border-radius:var(--r-sm)}
.rhero p{color:var(--muted);margin:8px 0 18px;max-width:46ch}
.steps{list-style:none;margin:16px 0 0;padding:0;display:grid;gap:18px}
.steps li{display:grid;grid-template-columns:40px 1fr;gap:14px;align-items:start}
.steps .num{width:40px;height:40px;border-radius:50%;background:var(--ink);color:#fff;display:grid;place-items:center;font-weight:500}
.steps h3{font-size:17px;font-weight:500}
.steps p{color:var(--muted);font-size:15px;margin-top:2px}
@media (min-width:900px){.rhero{grid-template-columns:1.1fr 1fr;align-items:center;gap:36px}.steps{grid-template-columns:repeat(3,1fr);gap:28px}}

/* home */
.hero .wrap{text-align:center;display:flex;flex-direction:column;align-items:center}
.hlogo{width:64px;height:64px;border-radius:50%;margin-bottom:14px;box-shadow:0 0 0 3px rgba(255,255,255,.25)}
.hero h1{font-size:56px}
.hero .lede{margin:12px auto 24px}
.hero .ctas{width:100%}
/* two lines take turns in the same spot, so nothing below moves; without motion the first one stays */
.hero .swap{display:grid;align-items:center;text-shadow:0 1px 14px rgba(20,12,6,.6);max-width:min(38ch,100%);text-wrap:balance}
.swap span{grid-area:1/1}
.swap span+span{opacity:0}
.motion .swap span{animation:swap 12s ease-in-out infinite}
.motion .swap span+span{animation-delay:-6s}
.motion .swap:hover span{animation-play-state:paused}
@keyframes swap{0%,44%{opacity:1}50%,94%{opacity:0}100%{opacity:1}}
@media (min-width:900px){.hero .swap{max-width:none}}
.eyebrow{font-size:15px;font-weight:500;color:var(--accent);margin-bottom:6px}
.intro{text-align:center}
.intro h2{max-width:22ch;margin:0 auto}
.intro>p:not(.eyebrow){color:var(--muted);margin:10px auto 22px}
.tiles{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.tile{position:relative;display:block;border-radius:var(--r-sm);overflow:hidden;aspect-ratio:1}
.tile img{width:100%;height:100%;object-fit:cover;transition:transform .4s}
.tile::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(20,14,10,0) 45%,rgba(20,14,10,.72))}
.tile span{position:absolute;left:14px;bottom:12px;z-index:1;color:#fff;font-size:20px;font-weight:500}
.tile:hover img{transform:scale(1.04)}
.split{display:grid;gap:20px}
.split img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:var(--r-sm)}
.split p:not(.eyebrow){color:var(--muted);margin:10px 0 20px;max-width:52ch}
.favs{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.fav img{width:100%;aspect-ratio:1;object-fit:cover;border-radius:var(--r-sm)}
.fav span{display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin-top:8px}
.fav b{font-weight:500;font-size:15px;line-height:1.3}
.fav em{font-style:normal;font-size:14px;color:var(--muted)}
.duo{display:grid;gap:16px}
.rewcard{display:block}
.rewcard p:not(.eyebrow){color:var(--muted);margin:8px 0 16px}
.rewcard .more{font-weight:500;color:var(--accent)}
@media (min-width:900px){
  .hero h1{font-size:88px}
  .hlogo{width:80px;height:80px}
  .tiles{grid-template-columns:repeat(4,1fr);gap:16px}
  .tile{aspect-ratio:4/5}
  .tile span{font-size:24px;left:20px;bottom:18px}
  .split{grid-template-columns:1.1fr 1fr;align-items:center;gap:40px}
  .favs{grid-template-columns:repeat(4,1fr);gap:20px}
  .duo{grid-template-columns:1.4fr 1fr}
  .duo .promo{display:flex;flex-direction:column;justify-content:center}
}

.lps{display:grid;gap:20px}
.lp+.lp{padding-top:20px;border-top:1px solid var(--line)}
.lp img{width:100%;aspect-ratio:4/3;object-fit:cover;object-position:50% 40%;border-radius:var(--r-sm);margin-bottom:14px}
.lp h3{font-size:18px;font-weight:500}
.lp p{color:var(--muted);font-size:15px;margin-top:2px}
.lp .lk{display:flex;gap:20px;margin-top:10px}
.lp .lk a{color:var(--accent);font-weight:500}
.promo a:not(.btn){color:#fff;text-decoration:underline;text-underline-offset:3px}
@media (min-width:900px){.lps{grid-template-columns:1fr 1fr;gap:40px}.lp+.lp{padding-top:0;border-top:0;padding-left:40px;border-left:1px solid var(--line)}}


/* menu-board theme: engraved flowers in the page margins, the board's tall lettering for headings */
body::before,body::after{content:"";position:fixed;z-index:-1;pointer-events:none;background-repeat:no-repeat;background-size:contain}
body::before{left:-90px;top:calc(var(--hh) + 10px);width:460px;height:280px;background-image:url(assets/img/art/sprig-1-l.png)}
body::after{right:-80px;bottom:calc(var(--tab) + 10px);width:500px;height:280px;background-image:url(assets/img/art/sprig-2-l.png);background-position:right bottom}
@media (min-width:900px){body::after{bottom:-10px}}
h1,.phead h1,.hero h1{font-family:var(--display);font-weight:400;letter-spacing:.01em;line-height:1}
.phead h1,.obar h1{font-size:64px}
.hero h1{font-size:84px}
.osec h2,.mban h2,.panel>h2,.panel h2,.sec h2,.promo h2,.app h2{font-family:var(--display);font-weight:400;font-size:46px;line-height:1;letter-spacing:.01em}
.osec h2{display:flex;align-items:center;gap:14px;color:var(--accent)}
.osec h2::after{content:"";flex:1;height:1px;background:linear-gradient(90deg,var(--line-2),transparent)}
.msub{font-family:var(--display);font-size:38px;font-weight:400;color:var(--accent)}
.msub i{font:normal 13px/1 var(--font);color:var(--accent)}
.mi .n{text-transform:uppercase;letter-spacing:.12em;font-size:14px;font-weight:500;color:var(--ink)}
.mi .p{font-weight:500}
.brand .wm{display:block;height:42px;width:auto;border:0!important;border-radius:0!important}
.top.over:not(.solid) .brand .wm{filter:brightness(0) invert(1)}
footer .brand .wm{height:44px}
.hero .hwm{width:min(300px,70vw);height:auto;margin-bottom:10px}
@media (min-width:900px){.phead h1,.obar h1{font-size:80px}.osec h2,.mban h2,.panel h2,.sec h2{font-size:54px}}

/* scroll motion: on only when the head script adds .motion (never for reduced motion or old browsers).
   .rv fades and rises in, .rvi is a photo that unveils from the top, .px photos drift slowly as the page scrolls. */
.motion .rv{opacity:0;transform:translateY(28px);transition:opacity .8s cubic-bezier(.2,.7,.2,1),transform 1s cubic-bezier(.2,.7,.2,1);transition-delay:var(--d,0s)}
.motion .rv.in{opacity:1;transform:none}
.motion .rvi{clip-path:inset(0 0 100% 0);scale:1.12;transition:clip-path 1.1s cubic-bezier(.65,0,.25,1),scale 1.5s cubic-bezier(.2,.7,.2,1),transform .4s;transition-delay:var(--d,0s),var(--d,0s),0s}
.motion .rvi.in{clip-path:inset(0 0 0 0);scale:1}
.motion .px{scale:1.16;will-change:translate}
.motion .px.rvi{scale:1.3}
.motion .px.rvi.in{scale:1.16}
.mban{overflow:hidden}
@keyframes rise{from{opacity:0;transform:translateY(22px)}}
@keyframes settle{from{transform:scale(1.12)}}
.motion .hero>img{animation:settle 2.2s cubic-bezier(.2,.7,.2,1) both}
.motion .hero .wrap>*,.motion .phead .wrap>*,.motion .obar .wrap>div>h1{animation:rise .9s cubic-bezier(.2,.7,.2,1) both}
.motion .hero .wrap>:nth-child(1){animation-delay:.25s}
.motion .hero .wrap>:nth-child(2){animation-delay:.4s}
.motion .hero .wrap>:nth-child(3){animation-delay:.55s}
.motion .phead .wrap>:nth-child(2){animation-delay:.12s}
.motion .hero .wrap{will-change:opacity,translate}
/* pickup time, at checkout: ASAP or a list of times */
.pt{display:grid;gap:8px;min-width:0;margin-bottom:18px;font-size:14px;color:var(--muted)}
.when{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.when button{padding:10px 14px;border:1px solid var(--line-2);border-radius:var(--r-sm);background:var(--surface);color:var(--muted);text-align:left;cursor:pointer}
.when button b{display:block;font-size:16px;font-weight:500;color:var(--ink)}
.when button[aria-pressed="true"]{border-color:var(--ink);box-shadow:inset 0 0 0 1px var(--ink)}
.when button:disabled{opacity:.45;cursor:not-allowed}
.pt select.bad{border-color:#b3261e}
.closedmsg{margin:0;padding:10px 12px;border-radius:var(--r-sm);background:#fbe3de;color:#8a2a18;font-size:14px;line-height:1.4}
#c-go:disabled{opacity:.45;cursor:not-allowed}
.closedbox{padding:14px;border-radius:var(--r-sm);background:#fbe3de;color:#8a2a18}
.closedbox p{margin:0 0 12px;font-size:15px;line-height:1.45}
.schednote{margin:0 0 12px;font-size:14px;color:var(--muted)}
.cart.flash{animation:flash 1.2s ease}
@keyframes flash{30%{box-shadow:0 0 0 3px #e1c37d}}
.cline .redo{grid-column:1/-1;justify-self:start;margin-top:4px;padding:0;border:0;background:none;color:#a3301c;font:500 14px/1.3 var(--font);text-decoration:underline;text-underline-offset:3px;cursor:pointer}

/* design pass (2026-12-02) */
/* section titles in Jost; the tall board lettering stays for page titles and big statements */
body .osec h2,body .shead h2,body .panel:not(.intro)>h2{font-family:var(--font);font-weight:600;font-size:22px;line-height:1.2;letter-spacing:-.01em;color:var(--ink)}
body .osec h2{margin-bottom:4px}
@media (min-width:900px){body .osec h2,body .shead h2,body .panel:not(.intro)>h2{font-size:26px}body .osec h2{margin-bottom:14px}}
/* tighter item rows: about 7 per phone screen */
.row{grid-template-columns:minmax(0,1fr) 72px;gap:14px;padding:10px 0}
.row img{width:72px;height:72px}
.row .p{margin-top:3px}
.row small{-webkit-line-clamp:1}
.row .add{width:28px;height:28px;right:-4px;bottom:-4px}
@media (min-width:900px){
  .ogrid .row{grid-template-columns:minmax(0,1fr) 88px;padding:12px}
  .ogrid .row img{width:88px;height:88px}
  .ogrid .row.noph{min-height:88px}
  .row small{-webkit-line-clamp:2}
}
/* home: the hero already shows the big wordmark, so the header logo waits until you scroll */
.top.over .brand{transition:opacity .25s}
.top.over:not(.solid) .brand{opacity:0;pointer-events:none}
/* most popular */
.pops>*{width:148px}
.pop{display:block;color:var(--ink)}
.pim{position:relative;display:block}
.pim img{display:block;width:100%;aspect-ratio:1;object-fit:cover;border-radius:var(--r-sm);background:#fff;box-shadow:inset 0 0 0 1px var(--line)}
.pim i{position:absolute;right:8px;bottom:8px;width:32px;height:32px;border-radius:50%;background:var(--ink);color:#fff;display:grid;place-items:center;font:normal 20px/1 var(--font);box-shadow:0 2px 8px rgba(0,0,0,.18)}
.pop b{display:block;margin-top:8px;font-size:15px;font-weight:500;line-height:1.3}
.pop em{display:block;margin-top:2px;font-style:normal;font-size:14px;color:var(--muted)}
.pop:hover .pim img{box-shadow:inset 0 0 0 1px var(--line-2)}
@media (min-width:900px){.lps{column-gap:0}.lp:first-child{padding-right:40px}}
@media (min-width:900px){.rail.pops{grid-template-columns:repeat(6,1fr)}.pops>*{width:auto}}
.soon{font-size:15px;color:var(--muted);padding:12px 14px;border-radius:var(--r-sm);background:var(--soft);max-width:44ch}
/* desktop home: open full-width sections instead of narrow cards on a cream page */
@media (min-width:900px){
  .home .sec-pad .panel{background:none;box-shadow:none;padding:0}
  .home .sec-pad{padding-block:56px}
  .home .sec-pad+.sec-pad{border-top:1px solid var(--line)}
  .home .sec-pad[style]{padding-top:56px!important}
  .home .split{gap:64px}
  .home .split img{aspect-ratio:5/4}
  .home .intro h2{font-size:64px}
}
"""

JS = r"""
// scroll motion (see the .motion styles): reveal blocks as they enter, drift photos, ease the home hero out
if(document.documentElement.classList.contains('motion')){
  const $$=q=>document.querySelectorAll(q);
  const RV='.intro>.eyebrow,.intro>h2,.intro>p:not(.eyebrow),.tile,.split>div>*,.promo,.shead,.lp,.mban>div,.msub,.mlist>li,.note,.endcta,.rhero>div>*,.panel>h2,.steps li,.bigmap,.mapinfo,.strip img,footer .wrap>*';
  const RVI='.split>img,.rhero>img,.mban img';
  $$(RV).forEach(e=>e.classList.add('rv'));$$(RVI).forEach(e=>e.classList.add('rvi'));
  $$('.mban img,.tile img').forEach(e=>e.classList.add('px'));
  // a photo is watched through its frame, since its own clip hides it from the observer until it is shown
  const show=(t,i)=>{t.style.setProperty('--d',Math.min(i*.08,.48)+'s');t.classList.add('in');setTimeout(()=>t.style.removeProperty('--d'),1600)};
  const who=new Map(),io=new IntersectionObserver(es=>{let i=0;
    es.filter(e=>e.isIntersecting).flatMap(e=>(io.unobserve(e.target),who.get(e.target)))
      .sort((a,b)=>a.compareDocumentPosition(b)&2?1:-1).forEach(t=>show(t,i++))},{rootMargin:'0px 0px -6% 0px'});
  $$('.rv,.rvi').forEach(e=>{const o=e.classList.contains('rvi')?e.parentElement:e;who.has(o)?who.get(o).push(e):(who.set(o,[e]),io.observe(o))});
  // parallax: only for photos on screen, at most once a frame
  const live=new Set(),pio=new IntersectionObserver(es=>es.forEach(e=>e.isIntersecting?live.add(e.target):live.delete(e.target)));
  $$('.px').forEach(e=>pio.observe(e));
  const hero=document.querySelector('.hero'),himg=hero&&hero.querySelector('img'),htxt=hero&&hero.querySelector('.wrap');
  let raf=0,done=0;const tick=()=>{raf=0;const vh=innerHeight;
    // at the very bottom, show whatever is left (the last footer line can sit below the reveal line)
    if(!done&&scrollY+vh>=document.documentElement.scrollHeight-4){done=1;let i=0;$$('.rv:not(.in),.rvi:not(.in)').forEach(t=>{if(t.getBoundingClientRect().top<vh)show(t,i++)})}
    live.forEach(e=>{const r=e.parentElement.getBoundingClientRect(),p=(r.top+r.height/2-vh/2)/(vh/2+r.height/2);e.style.translate=`0 ${(p*r.height*.07).toFixed(1)}px`});
    if(hero){const y=scrollY,h=hero.offsetHeight;if(y<h){himg.style.translate=`0 ${(y*.35).toFixed(1)}px`;htxt.style.translate=`0 ${(y*-.12).toFixed(1)}px`;htxt.style.opacity=Math.max(0,1-y/(h*.6)).toFixed(3)}}};
  const req=()=>{if(!raf)raf=requestAnimationFrame(tick)};addEventListener('scroll',req,{passive:true});addEventListener('resize',req);req();
}
const over=document.querySelector('.top.over');
if(over){const f=()=>over.classList.toggle('solid',scrollY>40);addEventListener('scroll',f,{passive:true});f()}
// menu + order chips scrollspy (armSpy runs again after the order page swaps in a live menu)
let spy;function armSpy(){const chips=document.querySelectorAll('.chips a, .oside a');if(!chips.length)return;
  // the current section is the last one whose top has passed just under the sticky header and tabs
  const secs=[...document.querySelectorAll('[data-sec]')];let curId=null;
  const pick=()=>{const line=innerHeight*.28;let id=secs[0]&&secs[0].id;for(const s of secs){if(s.getBoundingClientRect().top<=line)id=s.id;else break}
    if(id===curId)return;curId=id;chips.forEach(a=>{const on=a.getAttribute('href').slice(1)===id;a.toggleAttribute('aria-current',on);if(on)a.setAttribute('aria-current','true');
      const w=a.parentElement;if(on&&w.scrollWidth>w.clientWidth)w.scrollTo({left:a.offsetLeft-w.clientWidth/2+a.clientWidth/2,behavior:'smooth'})})};
  let raf=0;const on=()=>{if(!raf)raf=requestAnimationFrame(()=>{raf=0;pick()})};
  spy&&removeEventListener('scroll',spy);spy=on;addEventListener('scroll',on,{passive:true});pick()}
armSpy();
// visit page location switcher
const ltabs=document.querySelectorAll('.loc-tab');
ltabs.forEach(t=>t.addEventListener('click',()=>{const d=t.dataset;ltabs.forEach(x=>x.setAttribute('aria-selected',x===t));
  document.getElementById('loc-map').src=d.embed;document.getElementById('loc-dir').href=d.dir;
  document.getElementById('loc-order').href='order.html?store='+d.loc;
  document.getElementById('loc-name').textContent='Misree Chai · '+d.name;
  document.getElementById('loc-l1').textContent=d.l1+', '+d.l2;
  document.getElementById('loc-meta').textContent=d.phone?'Open daily · '+d.phone:'Open daily · check hours on Google Maps';}));
// menu quick view
const qv=document.getElementById('qv');
if(qv){
  let last=null;const close=()=>{qv.hidden=true;document.body.style.overflow='';last&&last.focus()};
  document.querySelectorAll('[data-qv]').forEach(c=>c.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();c.click()}}));
  document.querySelectorAll('[data-qv]').forEach(c=>c.addEventListener('click',()=>{last=c;const d=c.dataset;
    const qi=qv.querySelector('img');qi.hidden=!d.img;if(d.img)qi.src=d.img;qv.querySelector('h3').textContent=d.title;qv.querySelector('.price').textContent=d.price;
    qv.querySelector('.desc').textContent=d.desc||'';qv.querySelector('.bar a').href='order.html?item='+encodeURIComponent(d.title);qv.hidden=false;document.body.style.overflow='hidden';qv.querySelector('.close').focus()}));
  qv.addEventListener('click',e=>{if(e.target===qv)close()});qv.querySelector('.close').addEventListener('click',close);
  addEventListener('keydown',e=>{if(e.key==='Escape'&&!qv.hidden)close()});
}
"""

# Ordering: shows the built-in demo menu until /api/menu answers with a cafe's live Clover menu (see api/ and README).
ORDER_JS = r"""
const D=JSON.parse(document.getElementById('menu-data').textContent);
let ITEMS=new Map(D.items.map(i=>[i.id,i]));
const $=s=>document.querySelector(s);
const money=n=>'$'+n.toFixed(2);
const slug=s=>s.toLowerCase().replace(/&/g,'and').replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
const state={store:D.stores[0].id,cart:[],view:'cart'};
const want=new URLSearchParams(location.search).get('store');if(D.stores.some(s=>s.id===want)){state.store=want;state.kept=true}
const store=()=>D.stores.find(s=>s.id===state.store);
// Live menus come from each cafe's Clover through /api/menu. Until a cafe's keys are set (or on a plain static host),
// the request fails or answers live:false and the built-in demo menu stays.
const LIVE={};let live=null;
const DEMO={menu:$('.omenu').innerHTML,chips:$('.oside').innerHTML,items:ITEMS,note:"Demo preview. Orders aren't sent to the cafe and no card is charged."};
// 'loading' until the cafe's menu answers, then 'live', 'demo' (keys not set) or 'down' (the menu request failed).
let mode='loading';const setMode=m=>{mode=m;$('.omenu').classList.toggle('busy',m==='loading')};setMode('loading');
const segs=document.querySelectorAll('.seg button');
const setStore=id=>{state.store=id;if(!LIVE[id]){setMode('loading');$('.obar .demo').hidden=false;$('.obar .demo').textContent="Loading today's menu…"}segs.forEach(b=>b.setAttribute('aria-pressed',b.dataset.store===id));render();return loadLive(id)};
segs.forEach(b=>b.addEventListener('click',()=>{state.kept=true;setStore(b.dataset.store)}));
async function loadLive(id){
  let m=LIVE[id],down=false;
  if(!m){try{const r=await fetch('/api/menu?store='+encodeURIComponent(id));if(r.ok)m=await r.json();else down=true}catch{down=true}
    if(m&&m.live)LIVE[id]=m;else m=null}
  if(id!==state.store)return;
  // A failed request must never fall back to the demo menu: its checkout looks real but sends nothing.
  if(down){live=null;setMode('down');showDown();return render()}
  setMode(m?'live':'demo');
  if(m!==live||!m){live=m;m?showMenu(m):showDemo()}
  if(state.cart.length)carry();render()}
// The bag survives a cafe switch (each cafe's Clover menu has its own item ids): every line is matched to the
// new menu by item and option names. Only items this cafe doesn't sell drop out, and the toast names them.
function carry(){const all=[...ITEMS.values()],kept=[],lost=[];let moved=false;
  const find=n=>{const s=slug(n);return all.find(i=>slug(i.name)===s)||all.find(i=>{const w=new Set(slug(i.name).split('-'));return s.split('-').every(x=>w.has(x))})};
  for(const l of state.cart){const name=l.name||(ITEMS.get(l.id)||{}).name;const it=name&&find(name);
    if(!it){lost.push(name||'An item');moved=true;continue}
    // want: the options first picked, so switching cafes and back restores ones the other cafe didn't offer
    const want=l.want||l.mods.map(m=>m.name);
    const mods=want.map(n=>{for(const g of it.opts){const f=g.mods.find(x=>slug(x.name)===slug(n));if(f)return f}return null}).filter(Boolean);
    const needs=it.opts.some(g=>mods.filter(m=>g.mods.includes(m)).length<g.min);
    const key=it.id+'|'+mods.map(m=>m.id||m.name).join(',')+'|'+l.note;if(key!==l.key)moved=true;
    const nl={...l,want,key,id:it.id,name:it.name,mods,names:mods.map(m=>m.name).filter(v=>!/^Regular/.test(v)),unit:it.price+mods.reduce((a,m)=>a+m.price,0),needs};
    const hit=kept.find(k=>k.key===key);if(hit)hit.qty+=l.qty;else kept.push(nl)}
  state.cart=kept;if(moved&&state.view==='checkout')state.view='cart';
  if(lost.length)toast(lost.length===1?`${lost[0]} isn't on this cafe's menu, so it was taken out`:`${lost.length} items aren't on this cafe's menu, so they were taken out`,5000)}
// keep the bag through reloads and visits to other pages (this tab only)
const BAG='misree-bag';try{const b=JSON.parse(sessionStorage.getItem(BAG)||'null');if(b&&Array.isArray(b.cart)){state.cart=b.cart;if(!D.stores.some(s=>s.id===want)&&D.stores.some(s=>s.id===b.store)){state.store=b.store;state.kept=true}}}catch{}
const saveBag=()=>{try{sessionStorage.setItem(BAG,JSON.stringify({store:state.kept?state.store:null,cart:state.view==='done'?[]:state.cart}))}catch{}};
const row=it=>`<button class="row${it.sm?'':' noph'}" type="button" data-add="${it.id}" aria-label="${esc(it.name)}, ${money(it.price)}"><span class="txt"><span class="n">${esc(it.name)}</span>${it.desc?`<small>${esc(it.desc)}</small>`:''}<span class="p">${money(it.price)}</span></span>`+
  `<span class="ph">${it.sm?`<img src="${it.sm}" alt="" loading="lazy" width="84" height="84">`:''}<span class="add" aria-hidden="true">+</span><span class="qtyb" hidden></span></span></button>`;
// Clover has no item photos, so match each item to our photo set by name: exact, then all words of a photo name, then a general keyword.
const PHOTO_KEYS=[[/kunaf.*shake|shake.*kunaf/,'dubai-kunafa-milkshake'],[/kunaf/,'dubai-kunafa-crepe'],[/marshm/,'marshmallow-crunch-crepe'],[/osmania/,'osmania-biscuits'],[/hot choc/,'hot-chocolate'],[/mojito/,'virgin-mojito'],[/irani/,'irani-chai'],[/kulfi/,'mango-kulfi'],[/falooda/,'falooda-kulfi'],[/taro/,'taro-milk-tea'],[/fruit tea|refresher|lemonade/,'peach-fruit-tea'],[/milk ?tea|boba|bubble/,'classic-milk-tea'],
  [/chai|karak/,'masala-chai'],[/coff?ee?\b|latte|cappuccino|espresso|mocha/,'coffee'],[/crepe/,'nutella-crepe'],[/bowl|acai/,'protein-bowl'],
  [/croissant|crossiant/,'butter-croissant'],[/bun|maska|toast/,'bun-maska']];
function photoFor(name){const s=slug(name);if(D.photos.includes(s))return s;const w=new Set(s.split('-'));
  const hit=D.photos.filter(p=>p.split('-').every(x=>w.has(x))).sort((a,b)=>b.length-a.length)[0];if(hit)return hit;
  const n=name.toLowerCase();const k=PHOTO_KEYS.find(([re])=>re.test(n));return k&&D.photos.includes(k[1])?k[1]:null}
function showMenu(m){
  ITEMS=new Map();let secs='',chips='';
  m.categories.forEach(c=>{const sid='o-'+slug(c.name||c.id);chips+=`<a href="#${sid}">${esc(c.name)}</a>`;
    secs+=`<section class="osec" id="${sid}" data-sec><h2>${esc(c.name)}</h2><div class="ogrid">${c.items.map(i=>{const ph=photoFor(i.name);
      const it={id:i.id,name:i.name,price:i.price/100,desc:i.desc,img:ph&&'assets/img/'+ph+'.jpg',sm:ph&&'assets/img/sm/'+ph+'.jpg',
        opts:i.opts.map(g=>({...g,mods:g.mods.map(x=>({...x,price:x.price/100}))}))};ITEMS.set(it.id,it);return row(it)}).join('')}</div></section>`});
  $('.omenu').innerHTML=secs;document.querySelectorAll('.chips .wrap, .oside').forEach(n=>n.innerHTML=chips);
  const note=$('.obar .demo'),fee=m.cardFee?`A ${Math.round(m.cardFee*100)}% card fee is added at checkout.`:'';note.hidden=m.env==='production'&&!fee;note.textContent=m.env==='production'?fee:'Test mode. Orders go to a Clover test store and no real card is charged.'+(fee?' '+fee:'');armSpy()}
function showDown(){ITEMS=new Map();document.querySelectorAll('.chips .wrap, .oside').forEach(n=>n.innerHTML='');
  $('.omenu').innerHTML=`<p class="empty">Online ordering is not available right now. Please call ${esc(store().name)} at ${esc(store().phone)} to order.</p>`;
  $('.obar .demo').hidden=true}
function showDemo(){ITEMS=DEMO.items;$('.omenu').innerHTML=DEMO.menu;document.querySelectorAll('.chips .wrap, .oside').forEach(n=>n.innerHTML=DEMO.chips);
  const note=$('.obar .demo');note.hidden=false;note.textContent=DEMO.note;armSpy()}
// Pickup times: only while the cafe is open, on the cafe's own clock (New York) whatever the visitor's timezone.
// Hours come from the cafe's Clover (api/menu) or HOURS in build.py; each day is a list of [open, close] in minutes.
const TZ='America/New_York',LEAD=15,LAST=15,DAYN=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
const nyNow=()=>{const p=Object.fromEntries(new Intl.DateTimeFormat('en-US',{timeZone:TZ,weekday:'short',hour:'numeric',minute:'numeric',hourCycle:'h23'}).formatToParts(new Date()).map(x=>[x.type,x.value]));
  return{day:['Sun','Mon','Tue','Wed','Thu','Fri','Sat'].indexOf(p.weekday),min:(+p.hour%24)*60+ +p.minute}};
const clock=m=>{m=((m%1440)+1440)%1440;const h=Math.floor(m/60);return (h%12||12)+':'+String(m%60).padStart(2,'0')+' '+(h<12?'AM':'PM')};
const hoursOf=()=>(live&&live.hours)||store().hours||null;
// today's open windows, including the tail of last night if it ran past midnight
const todayWins=(h,d)=>{const w=h[d].map(x=>[...x]);for(const [a,b] of h[(d+6)%7])if(b>1440)w.push([0,b-1440]);return w.sort((x,y)=>x[0]-y[0])};
function nextOpen(h,n){for(let k=0;k<8;k++){const d=(n.day+k)%7;for(const [a] of h[d]){if(k===0&&a<=n.min)continue;return (k===0?'today':k===1?'tomorrow':DAYN[d])+' at '+clock(a)}}return null}
const ptEl=$('#pt'),ptL=$('#pt-l'),ptErr=$('#pt-err'),whenEl=$('#when'),slotsEl=$('#slots'),closedEl=$('#closedmsg');let slot=null,slotList=[];
// Closed: offer the next opening day's times to order ahead (k = days from today), from 15 minutes after opening.
function aheadSlots(h,n){for(let k=0;k<8;k++){const d=(n.day+k)%7,word=k===0?'Today':k===1?'Tomorrow':DAYN[d].slice(0,3),out=[];
    for(const [a,b] of h[d])for(let t=Math.ceil((a+LEAD)/15)*15;t<=Math.min(b,1440)-LAST;t+=15)if(k>0||t>=n.min+LEAD)out.push({label:word+' '+clock(t),min:t,k,word,sched:true});
    if(out.length)return out}return[]}
function buildSlots(){const h=hoursOf(),n=nyNow();let list=[];state.closed=null;
  if(!h){list.push({label:'ASAP',min:null});const s=Math.ceil((n.min+20)/15)*15;for(let i=0;i<12;i++)list.push({label:clock(s+i*15),min:s+i*15})}
  else{const w=todayWins(h,n.day);
    if(!w.some(([a,b])=>n.min>=a&&n.min+LEAD<=b-LAST)){const nx=nextOpen(h,n);state.closed=nx?`We're closed right now. Online ordering opens ${nx}.`:"Online ordering is closed right now.";list=aheadSlots(h,n)}
    else{list.push({label:'ASAP',min:null});for(const [a,b] of w){for(let t=Math.max(a,Math.ceil((n.min+LEAD+5)/15)*15);t<=b-LAST;t+=15)list.push({label:clock(t),min:t})}}}
  const same=(x,y)=>x&&y&&x.min===y.min&&(x.k||0)===(y.k||0);
  const had=slot;if(slot&&!list.some(s=>same(s,slot)))slot=null;if(!state.closed)slot=slot||list[0]||null;
  if(had&&had.min!=null&&!same(had,slot)&&state.view==='checkout')toast(had.label+' is no longer available. Please check your pickup time.',5000);
  const later=list.filter(s=>s.min!=null),asap=list.some(s=>s.min==null),pickOne=!!state.closed&&!slot,key=JSON.stringify([list,pickOne]);slotList=list;
  if(key!==slotsEl.dataset.k){slotsEl.dataset.k=key;slotsEl.innerHTML=(pickOne?'<option value="">Choose a time</option>':'')+later.map(s=>`<option value="${list.indexOf(s)}">${s.label}</option>`).join('')}
  const at=list.findIndex(s=>same(s,slot));if(slot&&slot.min!=null)slotsEl.value=at;else if(pickOne)slotsEl.value='';
  whenEl.hidden=!asap;whenEl.querySelectorAll('button').forEach(b=>{const l=b.dataset.when==='later';b.setAttribute('aria-pressed',!!slot&&l===(slot.min!=null));b.disabled=l&&!later.length});
  slotsEl.hidden=!later.length||(asap&&(!slot||slot.min==null));if(slot)noTime(false);
  ptL.textContent=state.closed&&list.length?'Order ahead for '+aheadDay():'Pickup time';
  closedEl.hidden=!state.closed;closedEl.textContent=state.closed?(list.length?state.closed+' Pick a time below to order ahead.':state.closed):''}
const aheadDay=()=>{const w=slotList[0].word.toLowerCase();return DAYN.find(d=>d.toLowerCase().slice(0,3)===w)||w};
const noTime=on=>{ptErr.hidden=!on;slotsEl.classList.toggle('bad',on);if(on)slotsEl.focus()};
const needTime=()=>!!state.closed&&!(slot&&slot.sched);
slotsEl.addEventListener('change',()=>{slot=slotList[slotsEl.value]||null;render()});
whenEl.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;const l=b.dataset.when==='later';
  if(l&&slot&&slot.min!=null)return;slot=slotList.find(s=>l===(s.min!=null))||slot;render();if(l)slotsEl.focus()});
setInterval(render,60000);
const readyText=()=>!slot||slot.min==null?'in about 15 minutes':slot.sched?(slot.k<2?slot.word.toLowerCase():slot.word)+' at '+clock(slot.min):'at '+slot.label;
// item sheet. Option groups: max 1 shows as one-choice buttons, otherwise as checkboxes; min is how many are required.
const sheet=$('#sheet');let cur=null,qty=1,lastBtn=null;
const chosen=()=>cur.opts.flatMap((g,gi)=>[...sheet.querySelectorAll(`[name=o${gi}]:checked`)].map(i=>g.mods[i.value]));
const unit=()=>cur.price+chosen().reduce((a,m)=>a+m.price,0);
const sync=()=>{cur.opts.forEach((g,gi)=>{const fs=sheet.querySelector(`.og[data-g="${gi}"]`),ins=[...fs.querySelectorAll('input')],n=ins.filter(i=>i.checked).length;
    fs.classList.toggle('ok',g.min>0&&n>=g.min);if(n>=g.min)fs.classList.remove('miss');
    if(g.max>1)ins.forEach(i=>i.disabled=!i.checked&&n>=g.max)});$('#s-qty').textContent=qty;$('#s-add').textContent='Add '+qty+' to order · '+money(unit()*qty)};
function openItem(id,btn){cur=ITEMS.get(id);qty=1;lastBtn=btn;const im=sheet.querySelector('img');
  im.hidden=!cur.img;if(cur.img){im.src=cur.img;im.alt=cur.name}$('#s-name').textContent=cur.name;$('#s-price').textContent=money(cur.price);
  $('#s-desc').textContent=cur.desc;$('#s-desc').hidden=!cur.desc;
  $('#s-opts').innerHTML=cur.opts.map((g,gi)=>{const one=g.max===1;
    const sub=one?'Select 1':g.min&&g.min===g.max?`Select ${g.min}`:g.min?`Select at least ${g.min}`:g.max?`Select up to ${g.max}`:'Select any';
    return `<fieldset class="og" data-g="${gi}"><legend><span class="ogt"><span><b>${esc(g.name)}</b><small>${sub}</small></span><span class="req${g.min?'':' opt'}">${g.min?'Required':'Optional'}</span></span></legend>${g.mods.map((o,oi)=>
      `<label class="oc"><span class="on">${esc(o.name)}</span>${o.price?`<span class="op">+${money(o.price)}</span>`:''}<input type="${one?'radio':'checkbox'}" name="o${gi}" value="${oi}"><i aria-hidden="true"></i></label>`).join('')}</fieldset>`}).join('');
  $('#s-note').value='';sync();sheet.hidden=false;document.body.style.overflow='hidden';sheet.querySelector('.close').focus()}
function closeItem(){sheet.hidden=true;if(!cartOpen())document.body.style.overflow='';lastBtn&&lastBtn.focus()}
$('.omenu').addEventListener('click',e=>{const b=e.target.closest('[data-add]');if(b)openItem(b.dataset.add,b)});
sheet.addEventListener('click',e=>{if(e.target===sheet)closeItem()});sheet.querySelector('.close').addEventListener('click',closeItem);
sheet.addEventListener('change',sync);
$('#s-minus').addEventListener('click',()=>{qty=Math.max(1,qty-1);sync()});$('#s-plus').addEventListener('click',()=>{qty=Math.min(20,qty+1);sync()});
$('#s-add').addEventListener('click',()=>{
  for(const [gi,g] of cur.opts.entries()){const n=sheet.querySelectorAll(`[name=o${gi}]:checked`).length;
    if(n<g.min){const fs=sheet.querySelector(`.og[data-g="${gi}"]`);fs.classList.add('miss');fs.scrollIntoView({behavior:'smooth',block:'center'});return toast(g.max===1?`Choose a ${g.name.toLowerCase()}`:`Choose at least ${g.min} for ${g.name}`)}
    if(g.max&&n>g.max)return toast(`Choose up to ${g.max} for ${g.name}`)}
  const mods=chosen(),names=mods.map(m=>m.name).filter(v=>!/^Regular/.test(v)),note=$('#s-note').value.trim();
  const key=cur.id+'|'+mods.map(m=>m.id||m.name).join(',')+'|'+note;
  const hit=state.cart.find(l=>l.key===key);if(hit)hit.qty+=qty;else state.cart.push({key,id:cur.id,name:cur.name,qty,mods,names,note,unit:unit()});
  state.view='cart';state.kept=true;closeItem();render();toast(cur.name+' added')});
// cart
const cart=$('#cart'),scrim=$('#scrim'),bar=$('#cartbar');
const cartOpen=()=>cart.classList.contains('open');
const openCart=()=>{cart.classList.add('open');scrim.hidden=false;document.body.style.overflow='hidden';cart.querySelector('.x').focus()};
const closeCart=()=>{cart.classList.remove('open');scrim.hidden=true;document.body.style.overflow='';(bar.hidden?$('#topbag'):bar).focus()};
// which cafe: one line at the top that opens the two choices, as a bottom sheet on phones and a small panel on laptops
const pick=$('#pick'),psum=$('#psum'),topbag=$('#topbag'),phone=()=>matchMedia('(max-width:899px)').matches,pickOpen=()=>pick.classList.contains('open');
const openPick=()=>{pick.classList.add('open');psum.setAttribute('aria-expanded','true');if(phone()){scrim.hidden=false;document.body.style.overflow='hidden'}pick.querySelector('[aria-pressed=true]')?.focus()};
const closePick=()=>{pick.classList.remove('open');psum.setAttribute('aria-expanded','false');if(!cartOpen()){scrim.hidden=true;document.body.style.overflow=''}psum.focus({preventScroll:true})};
psum.addEventListener('click',()=>pickOpen()?closePick():openPick());segs.forEach(b=>b.addEventListener('click',()=>pickOpen()&&closePick()));
document.addEventListener('click',e=>{if(pickOpen()&&!phone()&&!e.target.closest('.pwrap'))closePick()});
// the header's bag: opens the drawer, or points to the order panel where that is always in view
topbag.addEventListener('click',()=>{if(matchMedia('(max-width:999px)').matches)return openCart();cart.classList.remove('flash');void cart.offsetWidth;cart.classList.add('flash')});
const pickup=()=>!slot||slot.min==null?'ASAP':slot.label;
function syncPick(){buildSlots();const s=store(),c=$('#cnote');$('#ps-store').textContent=s.name;$('#ps-meta').textContent=s.line1;
  c.hidden=!state.closed||mode==='down';c.textContent=state.closed?(slotList.length?`Closed right now. You can order ahead for ${aheadDay()}.`:state.closed):''}
bar.addEventListener('click',openCart);scrim.addEventListener('click',()=>pickOpen()?closePick():closeCart());cart.querySelector('.x').addEventListener('click',closeCart);
addEventListener('keydown',e=>{if(e.key!=='Escape')return;if(!sheet.hidden)closeItem();else if(pickOpen())closePick();else if(cartOpen())closeCart()});
// cardFee: the cafe's online card fee (api/_clover.js CARD_FEE), added after the subtotal and taxed with it
const feeRate=()=>(mode==='live'&&live&&live.cardFee)||0;
const totals=()=>{const sub=state.cart.reduce((s,l)=>s+l.unit*l.qty,0);const fee=Math.round(sub*feeRate()*100)/100;const tax=Math.round((sub+fee)*store().tax*100)/100;return{sub,fee,tax,total:sub+fee+tax,count:state.cart.reduce((s,l)=>s+l.qty,0)}};
const sumHtml=(sub,fee,tax,total,label)=>`<div class="sum"><span>Subtotal</span><span>${money(sub)}</span>${fee?`<span>Card fee (${Math.round(feeRate()*100)}%)</span><span>${money(fee)}</span>`:''}<span>${label}</span><span>${money(tax)}</span><b>Total</b><b>${money(total)}</b></div>`;
// what the server needs to rebuild the order in Clover; prices are never sent, Clover prices it
const wire=()=>state.cart.map(l=>({itemId:l.id,qty:l.qty,modIds:l.mods.map(m=>m.id).filter(Boolean),note:l.note}));
// Clover's exact tax and total for the checkout screen
async function quote(){const k=JSON.stringify([state.store,wire()]);if(state.qk===k)return;state.qk=k;
  try{const r=await fetch('/api/quote',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({store:state.store,lines:wire()})});const q=await r.json();
    if(!r.ok||q.total==null||state.qk!==k)return;const el=$('#c-foot .sum');if(el)el.outerHTML=sumHtml(q.subtotal/100,(q.fee||0)/100,q.tax/100,q.total/100,'Tax');
    const b=$('#c-place');if(b)b.textContent='Place order · '+money(q.total/100);apAmount(q.total)}catch{}}
// Clover's card fields: the card number goes straight from these frames to Clover, never through our server
let CL=null;
const loadSdk=src=>new Promise((ok,no)=>{if(window.Clover)return ok();const t=document.createElement('script');t.src=src;t.onload=ok;t.onerror=no;document.head.append(t)});
async function mountCard(p,cents){try{await loadSdk(p.sdk);if(!CL||CL.key!==p.key)CL={key:p.key,c:new Clover(p.key,{merchantId:p.merchantId})};
    const els=CL.c.elements(),F='Jost, -apple-system, "Segoe UI", Roboto, sans-serif';
    // the frames are Clover's; these styles make their inputs sit flush inside our boxes and drop Clover's own labels
    const st={body:{margin:'0',padding:'0',fontFamily:F,fontSize:'16px',color:'#221a14',background:'transparent'},
      input:{margin:'0',padding:'0',width:'100%',height:'46px',border:'0',outline:'none',boxShadow:'none',background:'transparent',fontFamily:F,fontSize:'16px',color:'#221a14'},
      'input::placeholder':{color:'#9a9086'},label:{display:'none'},'.checkoutElements':{margin:'0',padding:'0'}};
    [['CARD_NUMBER','#cc-num'],['CARD_DATE','#cc-date'],['CARD_CVV','#cc-cvv'],['CARD_POSTAL_CODE','#cc-zip']].forEach(([t,s])=>{const box=document.querySelector(s);if(!box)return;
      const el=els.create(t,st);el.mount(s);
      el.addEventListener('focus',()=>box.classList.add('focus'));
      el.addEventListener('blur',ev=>{box.classList.remove('focus');const r=ev&&ev[t]||{};box.classList.toggle('bad',!!(r.touched&&r.error));cardHint(ev)});
      el.addEventListener('change',ev=>{const r=ev&&ev[t]||{};if(!r.error)box.classList.remove('bad');cardHint(ev)})})
    // Clover adds its "Secure payments" footer to the end of the page; keep it, but inside the payment box
    const mv=()=>{const f=document.querySelector('body>.clover-footer'),c=$('.payc');if(f&&c)c.append(f);return !!f};if(!mv())setTimeout(mv,800);
    mountApple(p,els,cents)}
  catch{payErr("The card form didn't load. Please refresh the page and try again.")}}
// Apple Pay: Clover's own button, shown only when api/_clover.js APPLE_PAY is on for this cafe (its domain is
// verified in Clover) and this is Safari on a device with Apple Pay. Card payment below it always stays.
const canApple=()=>{try{return !!(window.ApplePaySession&&ApplePaySession.canMakePayments())}catch{return false}};
function mountApple(p,els,cents){CL.ap=false;const w=$('#ap-wrap');if(!w||!p.applePay||!canApple()||!(cents>0))return;
  try{const req=CL.c.createApplePaymentRequest({amount:cents,countryCode:'US',currencyCode:'USD'});
    els.create('PAYMENT_REQUEST_BUTTON_APPLE_PAY',{applePaymentRequest:req,sessionIdentifier:p.merchantId}).mount('#ap-btn');
    CL.ap=true;CL.apc=cents;w.hidden=false;$('#ap-or').hidden=false;apGate()}catch(e){console.warn('Apple Pay unavailable',e)}}
function apAmount(cents){if(!CL||!CL.ap||!(cents>0)||CL.apc===cents)return;try{CL.c.updateApplePaymentRequest({amount:cents,countryCode:'US',currencyCode:'USD'});CL.apc=cents}catch(e){console.warn(e)}}
// the Apple Pay sheet opens inside Clover's frame, so we can't check the form on tap; until the name and pickup time
// are filled in, a clear cover over the button catches the tap and points at what's missing
const ckReady=()=>{const f=$('#c-form');if(!f||!f.name.value.trim())return false;buildSlots();return !needTime()};
function apGate(){const b=$('#ap-block');if(b)b.hidden=ckReady()}
function ckPrompt(){const f=$('#c-form');if(!f)return;const n=f.name;if(!n.value.trim()){n.focus();n.style.borderColor='#b3261e';payErr('Add your name first, then tap Apple Pay.');return}
  buildSlots();if(needTime()){if(slotList.length)noTime(true);else payErr(state.closed)}}
// Clover sends the Apple Pay token here; the order then goes through the same path as a card, and the sheet is told
// whether it worked (Apple gives it about 30 seconds)
addEventListener('paymentMethod',async ev=>{const d=ev.detail||{},t=d.tokenRecieved||d.tokenReceived||{},f=$('#c-form');let ok=false;
  if(f&&t.id&&ckReady())ok=await placeLive(f,$('#c-place'),{token:t.id,email:d.customerEmail});
  else payErr(t.id?'Add your name and pickup time, then try Apple Pay again. You have not been charged.':'Apple Pay did not go through. You have not been charged.');
  try{CL&&CL.c.updateApplePaymentStatus(ok?'success':'failed')}catch{}});
// one short line under the card boxes for whichever field Clover says is wrong
function cardHint(ev){const h=$('#cc-hint');if(!h||!ev)return;const bad=Object.values(ev).find(r=>r&&r.touched&&r.error);h.textContent=bad?bad.error:'';h.hidden=!bad}
const payErr=m=>{const e=$('#cc-err');if(e){e.textContent=m;e.hidden=!m;if(m)e.scrollIntoView({block:'nearest'})}};
async function placeLive(f,btn,wallet){
  const label=btn.textContent;btn.disabled=true;btn.textContent='Placing order…';payErr('');
  try{buildSlots();if(needTime())throw new Error(slotList.length?'Choose a pickup time first.':state.closed);
    if(!CL||!live||!live.pay||CL.key!==live.pay.key)throw new Error("The card form didn't load. Please refresh the page and try again.");
    const t=wallet||await CL.c.createToken();const errs=Object.values(t.errors||{}).filter(Boolean);if(errs.length||!t.token)throw new Error(errs[0]||'Please check your card details.');
    const r=await fetch('/api/order',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({store:state.store,lines:wire(),name:f.name.value.trim(),phone:f.phone.value.trim(),pickup:pickup(),pickupMin:slot?slot.min:null,pickupDay:slot&&slot.sched?slot.k:0,token:t.token,payKey:CL.key,...(wallet&&{wallet:'apple',email:wallet.email})})});
    const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.error||'Something went wrong. You have not been charged.');
    state.no=j.number;state.paid=j.total!=null?j.total/100:null;state.real=true;state.name=f.name.value.trim();
    state.time=readyText();state.view='done';render();cart.scrollIntoView({block:'nearest'});return true}
  catch(e){payErr(e.message);btn.disabled=false;btn.textContent=label;return false}}
function render(){saveBag();
  const t=totals(),body=$('#c-body'),foot=$('#c-foot'),s=store();syncPick();
  document.querySelectorAll('[data-add]').forEach(b=>{const n=state.cart.filter(l=>l.id===b.dataset.add).reduce((a,l)=>a+l.qty,0);const q=b.querySelector('.qtyb');q.hidden=!n;q.textContent=n});
  bar.hidden=!t.count||state.view==='done';document.body.classList.toggle('has-cartbar',!bar.hidden);
  $('#cb-count').textContent=t.count+(t.count===1?' item':' items');$('#cb-total').textContent=money(t.total);
  const tn=$('#tb-n'),n=state.view==='done'?0:t.count;tn.hidden=!n;tn.textContent=n;
  $('#c-title').textContent=state.view==='checkout'?'Checkout':state.view==='done'?'Order placed':'Your order';
  if(state.view==='done'){body.innerHTML=`<div class="done"><div class="tick" aria-hidden="true">✓</div><h3>Thanks, ${esc(state.name)}!</h3>
    <p class="muted">Order #${esc(state.no)} for pickup at Misree Chai ${s.name}, ${s.line1}. Ready ${esc(state.time)}.</p>
    <p class="muted small" style="margin-top:12px">${state.real?`It's been sent to the cafe.${state.paid!=null?' Total charged: '+money(state.paid)+'.':''}`:'This is a demo, so no order was sent and no card was charged.'}</p></div>`;
    foot.innerHTML='<button class="btn block" type="button" id="c-new">Start a new order</button>';
    $('#c-new').onclick=()=>{state.cart=[];state.view='cart';state.real=false;state.qk=null;render();if(cartOpen())closeCart()};return}
  if(!state.cart.length){body.innerHTML='<p class="empty">Your bag is empty.<br>Tap any item to add it.</p>';foot.innerHTML='';state.view='cart';return}
  if(state.view==='checkout'&&(mode==='loading'||mode==='down'))state.view='cart';
  if(state.view!=='checkout')state.ck=null;
  if(state.view==='checkout'){
    const pay=live&&live.pay;
    // render() also runs every minute and on each time choice: leave the open form alone, or the name and card boxes would empty
    const ck=JSON.stringify([state.store,mode,!!pay,state.cart.map(l=>[l.key,l.qty])]);if(state.ck===ck&&$('#c-form'))return;state.ck=ck;
    const box=pay?`<div class="payc"><div class="hd">Payment</div>
      <div class="apw" id="ap-wrap" hidden><div class="apb" id="ap-btn"></div><button type="button" class="apblock" id="ap-block" aria-label="Pay with Apple Pay"></button></div>
      <p class="payor" id="ap-or" hidden>or pay with card</p>
      <label class="field">Card number<div class="ccf" id="cc-num"></div></label>
      <div class="rowx"><label class="field">Expiry<div class="ccf" id="cc-date"></div></label><label class="field">CVV<div class="ccf" id="cc-cvv"></div></label><label class="field">ZIP<div class="ccf" id="cc-zip"></div></label></div>
      <p class="hint" id="cc-hint" hidden></p><p class="err" id="cc-err" hidden role="alert"></p></div>`
      :live?`<div class="paybox">Online payment for this cafe isn't switched on yet.</div>`
      :`<div class="paybox">Payment (demo, nothing is charged)<input aria-label="Card number" inputmode="numeric" placeholder="Card number" style="margin-top:8px"><div class="rowx"><input aria-label="Expiry" placeholder="MM / YY" inputmode="numeric"><input aria-label="CVC" placeholder="CVC" inputmode="numeric"></div></div>`;
    body.innerHTML=`<button class="back" type="button" id="c-back">← Back to order</button>
    <p class="muted small" style="margin-bottom:14px">Pickup at <b style="color:var(--ink);font-weight:500">${s.name}</b>, ${s.line1}</p><div id="pt-at"></div>
    <form class="form" id="c-form" novalidate><label class="field">Name<input name="name" autocomplete="given-name" required placeholder="Your name" value="${esc(state.who||'')}"></label>
    <label class="field">Phone, for your Misree account and in case the cafe needs to reach you<input name="phone" type="tel" autocomplete="tel" inputmode="tel" placeholder="(555) 555-0123" value="${esc(state.tel||'')}"></label>${box}</form>`;
    foot.innerHTML=sumHtml(t.sub,t.fee,t.tax,t.total,'Est. tax')+`<button class="btn block" type="submit" form="c-form" id="c-place"${live&&!pay?' disabled':''}>Place order · ${money(t.total)}</button>`;
    $('#pt-at').replaceWith(ptEl);noTime(false);
    $('#c-form').addEventListener('input',e=>{if(e.target.name==='name')state.who=e.target.value;if(e.target.name==='phone')state.tel=e.target.value});
    $('#c-back').onclick=()=>{state.view='cart';render()};
    if(pay)mountCard(pay,Math.round(t.total*100));if(live){state.qk=null;quote()}
    $('#ap-block')&&$('#ap-block').addEventListener('click',ckPrompt);
    if(!body.dataset.apg){body.dataset.apg=1;['input','change','click'].forEach(k=>body.addEventListener(k,()=>setTimeout(apGate)))}
    $('#c-form').addEventListener('submit',e=>{e.preventDefault();const f=e.target,n=f.name;if(!n.value.trim()){n.focus();n.style.borderColor='#b3261e';return}
      buildSlots();if(needTime()&&slotList.length)return noTime(true);
      if(pay)return placeLive(f,$('#c-place'));
      state.name=n.value.trim();state.no=1000+Math.floor(Math.random()*9000);state.time=readyText();state.view='done';render();
      cart.scrollIntoView({block:'nearest'})});return}
  body.innerHTML=state.cart.map((l,i)=>{const it=ITEMS.get(l.id);const extra=[...l.names.map(esc),l.note&&('“'+esc(l.note)+'”')].filter(Boolean).join(' · ');
    return `<div class="cline"><b>${esc(l.name||(it&&it.name)||'Item')}</b><span>${money(l.unit*l.qty)}</span>${extra?`<small>${extra}</small>`:''}${l.needs?`<button class="redo" type="button" data-redo="${i}">Choose options for this cafe</button>`:''}
    <div class="step" style="grid-column:1"><button type="button" aria-label="Remove one" data-dec="${i}">${l.qty>1?'−':'×'}</button><span>${l.qty}</span><button type="button" aria-label="Add one" data-inc="${i}">+</button></div></div>`}).join('');
  foot.innerHTML=sumHtml(t.sub,t.fee,t.tax,t.total,'Est. tax')+`<button class="btn block" type="button" id="c-go"${mode==='loading'||mode==='down'?' disabled':''}>${mode==='down'?'Online ordering is unavailable':'Checkout'}</button>`;
  body.querySelectorAll('[data-inc]').forEach(b=>b.onclick=()=>{state.cart[b.dataset.inc].qty++;render()});
  body.querySelectorAll('[data-dec]').forEach(b=>b.onclick=()=>{const l=state.cart[b.dataset.dec];if(--l.qty<1)state.cart.splice(b.dataset.dec,1);render();if(!state.cart.length&&cartOpen())closeCart()});
  body.querySelectorAll('[data-redo]').forEach(b=>b.onclick=()=>{const l=state.cart[b.dataset.redo];state.cart.splice(b.dataset.redo,1);render();if(cartOpen())closeCart();openItem(l.id);qty=l.qty;$('#s-note').value=l.note||'';
    cur.opts.forEach((g,gi)=>g.mods.forEach((m,mi)=>{if(l.mods.includes(m))sheet.querySelector(`[name=o${gi}][value="${mi}"]`).checked=true}));sync()});
  const g=$('#c-go');
  if(state.closed&&mode!=='loading'&&mode!=='down'){if(slotList.length)g.insertAdjacentHTML('beforebegin',`<p class="schednote">Closed right now. Pick a time for ${esc(aheadDay())} at checkout.</p>`);
    else g.outerHTML=`<div class="closedbox" role="alert"><p>${esc(state.closed)}</p></div>`}
  if(!$('#c-go'))return;
  $('#c-go').onclick=()=>{if(state.cart.some(l=>l.needs))return toast('Choose options for the marked item first');state.view='checkout';render()};
}
function esc(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
let tt;function toast(m,ms=1600){const el=$('#toast');el.textContent=m;el.hidden=false;clearTimeout(tt);tt=setTimeout(()=>el.hidden=true,ms)}
// order.html?item=<name> (from the Menu page) opens that item's options once the menu is in
const ALIAS={'mango-kulfi-milk-tea':'mango-kulfi','falooda-kulfi-milk-tea':'falooda-kulfi','pista-kulfi-milk-tea':'pista-kulfi','dubai-kunafa-crepe':'dubai-kunafe-crepe'};
const SECTION={'o-chai':'o-tea-and-coffee','o-bowls':'o-acai-bowls'};
function openSection(){const h=location.hash.slice(1);if(!h||mode!=='live')return;const el=document.getElementById(h)||document.getElementById(SECTION[h]);el&&el.scrollIntoView()}
function openWanted(){openSection();const q=new URLSearchParams(location.search),w=q.get('item');if(!w)return;q.delete('item');
  history.replaceState(null,'',location.pathname+(q.size?'?'+q:''));const s=slug(w),all=[...ITEMS.values()];
  const it=all.find(i=>slug(i.name)===s)||all.find(i=>slug(i.name)===ALIAS[s])||all.find(i=>{const iw=new Set(slug(i.name).split('-'));return s.split('-').every(x=>iw.has(x))});if(!it)return;
  const b=document.querySelector(`[data-add="${CSS.escape(it.id)}"]`);b&&b.scrollIntoView({block:'center'});openItem(it.id,b)}
setStore(state.store).then(openWanted,openWanted);
// preselect the closest cafe, unless the link already chose one
const rad=x=>x*Math.PI/180,dist=(a,b,c,d)=>Math.sin(rad(c-a)/2)**2+Math.cos(rad(a))*Math.cos(rad(c))*Math.sin(rad(d-b)/2)**2;
if(!want&&navigator.geolocation)navigator.geolocation.getCurrentPosition(p=>{const {latitude:a,longitude:b}=p.coords;
  const n=[...D.stores].sort((x,y)=>dist(a,b,x.lat,x.lng)-dist(a,b,y.lat,y.lng))[0];
  segs.forEach(x=>x.classList.toggle('is-near',x.dataset.store===n.id));if(n.id!==state.store&&!state.kept)setStore(n.id)},()=>{},{timeout:10000,maximumAge:600000});
"""

FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Jost:wght@300;400;500;600&family=Tulpen+One&display=swap">'

# Turns scroll motion on before first paint, so revealed blocks never flash; skipped for reduced motion and browsers without IntersectionObserver.
MOTION_ON = "<script>if('IntersectionObserver'in window&&matchMedia('(prefers-reduced-motion: no-preference)').matches)document.documentElement.classList.add('motion')</script>"

def page(title, desc, body, is_index=False, extra_js=""):
    head = (f'<title>{title}</title><meta name="claude:viewport-fit-sides" content="cover"><meta name="theme-color" content="#faf6ef">'
            f'<meta name="description" content="{esc(desc)}"><meta property="og:image" content="{img("cafe-spread")}"><link rel="icon" href="assets/img/logo.png">{FONTS}<style>{CSS}</style>{MOTION_ON}')
    tail = f'<script>{JS}{extra_js}</script>'
    if ARTIFACT and is_index:
        return head + body + tail
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
            f'{head}</head><body>{body}{tail}</body></html>')

ICONS = {
    "home": '<path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z"/>',
    "menu": '<path d="M6 3.5h12a1 1 0 0 1 1 1v15a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1v-15a1 1 0 0 1 1-1z"/><path d="M9 8.5h6M9 12h6M9 15.5h3.5"/>',
    "order": '<path d="M5.5 8h13l-1 12.5h-11z"/><path d="M9 8V6.5a3 3 0 0 1 6 0V8"/>',
    "rewards": '<path d="m12 3.5 2.6 5.3 5.9.9-4.3 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8-4.3-4.1 5.9-.9z"/>',
    "account": '<circle cx="12" cy="8" r="3.75"/><path d="M4.5 20.5c.8-4 3.8-6.25 7.5-6.25s6.7 2.25 7.5 6.25"/>',
    "visit": '<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
}
PIN = '<svg viewBox="0 0 24 24" aria-hidden="true">' + ICONS["visit"] + '</svg>'
NAV = [("home", "Home", "index.html"), ("order", "Menu", "order.html"),
       ("rewards", "Rewards", "rewards.html"), ("visit", "Visit", "visit.html"), ("account", "Account", "account.html")]
if not SHOW_REWARDS:
    NAV = [n for n in NAV if n[0] != "rewards"]

def header(current="home", over=False):
    cur = lambda k: ' aria-current="page"' if k == current else ""
    links = "".join(f'<a href="{h}"{cur(k)}>{"Join our Rewards Program" if k == "rewards" else t}</a>' for k, t, h in NAV)
    tabs = "".join(f'<a href="{h}"{cur(k)}><svg viewBox="0 0 24 24" aria-hidden="true">{ICONS["menu" if k == "order" else k]}</svg>{t}</a>' for k, t, h in NAV)
    act = ('<button class="btn" id="topbag" type="button">Your bag<i id="tb-n" hidden></i></button>' if current == "order"
           else '<a class="btn" href="order.html">Order online</a>')
    return (f'<header class="top{" over" if over else ""}"><div class="wrap"><a class="brand" href="index.html" aria-label="Misree Chai home"><img class="wm" src="assets/img/art/wordmark.png" alt="Misree Chai" width="404" height="219"></a>'
            f'<nav class="nav" aria-label="Main">{links}</nav>{act}</div></header>'
            f'<nav class="tabbar" aria-label="Main">{tabs}</nav>')

def footer():
    return (f'<footer><div class="wrap"><a class="brand" href="index.html" aria-label="Misree Chai home"><img class="wm" src="assets/img/art/wordmark-light.png" alt="Misree Chai" width="404" height="219" loading="lazy"></a>'
            f'<nav aria-label="More"><a href="order.html">Menu &amp; order</a>{'<a href="rewards.html">Rewards</a>' if SHOW_REWARDS else ''}<a href="visit.html">Visit</a><a href="account.html">Your account</a>'
            f'<a href="{INSTA}" target="_blank" rel="noopener">Instagram</a><a href="{DOORDASH}" target="_blank" rel="noopener">DoorDash</a><a href="{UBER}" target="_blank" rel="noopener">Uber Eats</a></nav>'
            f'<p>Jersey City &amp; Jackson Heights. Prices are from the cafe\'s in-store menu and may change. Photos are styled representations.</p>'
            f'<p class="by">Website by <a href="https://webrsites.net" target="_blank" rel="noopener">Webr Sites</a></p></div></footer>')

def loc_plain():
    def one(L):
        meta = f'Open daily · {L["phone"]}' if L["phone"] else "Open daily"
        return (f'<div class="lp"><img src="{sm(L["photo"])}" alt="Misree Chai storefront in {L["name"]}" loading="lazy" width="480" height="640"><h3>{L["name"]}</h3><p>{L["line1"]}, {L["line2"]}</p><p>{meta}</p>'
                f'<p class="lk"><a href="{L["dir"]}" target="_blank" rel="noopener">Directions</a><a href="order.html?store={L["id"]}">Order pickup</a></p></div>')
    return f'<div class="lps">{"".join(one(L) for L in LOCATIONS)}</div>'

def loc_cards():
    def card(L):
        meta = f'Open daily · {L["phone"]}' if L["phone"] else "Open daily"
        return (f'<div class="card loc"><h3>{L["name"]}</h3><p>{L["line1"]}, {L["line2"]}</p><p>{meta}</p>'
                f'<div class="acts"><a class="btn sec" href="{L["dir"]}" target="_blank" rel="noopener">Directions</a><a class="btn" href="order.html?store={L["id"]}">Order</a></div></div>')
    return f'<div class="locs">{"".join(card(L) for L in LOCATIONS)}</div>'

# Shown in the "Most popular" row on the home page; each opens that item's options on the menu page.
POPULAR = ["Mango Kulfi Milk Tea", "Ferrero Rocher Milkshake", "Dubai Kunafa Crepe", "Nutella Bowl", "Masala Chai", "Pink Berry"]

def build_index():
    tiles = "".join(f'<a class="tile" href="order.html#{GROUP_FIRST[g]}"><img src="{img(MENU_BANNERS[g])}" alt="" loading="lazy" width="1400" height="1054"><span>{name}</span></a>' for g, name, _ in GROUPS)
    price = {n: p for c in CATS for n, p, *_ in items_of(c)}
    photo = {n: im for c in CATS for n, _, im, *_ in items_of(c)}
    pops = "".join(f'<a class="pop" href="order.html?item={quote(n)}"><span class="pim"><img src="{sm(photo[n])}" alt="" loading="lazy" width="320" height="320"><i aria-hidden="true">+</i></span>'
                   f'<b>{n}</b><em>${price[n]}</em></a>' for n in POPULAR)
    body = f'''{header("home", over=True)}
<main class="home">
<section class="hero"><img src="{img("cafe-spread")}" alt="Crepes, kulfi milk tea, sparklers and a Ferrero shake on a wooden table at Misree Chai" width="1400" height="1052" fetchpriority="high">
<div class="wrap"><h1><img class="hwm" src="assets/img/art/wordmark-light.png" alt="Misree Chai" width="404" height="219"></h1>
<p class="lede swap"><span>Asian-inspired cafe, for every craving.</span> <span>South Asian cafe celebrating rich flavors, drinks, and savories.</span></p>
<div class="ctas"><a class="btn" href="order.html">Order pickup</a><a class="btn ghost" href="visit.html">Find a cafe</a></div></div></section>
<section class="sec-pad"><div class="wrap"><div class="panel"><div class="shead"><h2>Most popular</h2><a href="order.html">Full menu</a></div>
<div class="rail pops">{pops}</div></div></div></section>
<section class="sec-pad" style="padding-top:0"><div class="wrap"><div class="panel intro"><p class="eyebrow">Welcome</p>
<h2>Sip. Snack. Stay.</h2>
<p>Made fresh at both cafes, for here or to go.</p>
<div class="tiles">{tiles}</div></div></div></section>
<section class="sec-pad" style="padding-top:0"><div class="wrap"><div class="promo"><div><h2>Skip the line</h2>
<p>{'Order ahead for pickup, or join our <a href="rewards.html">Rewards Program</a> to earn on every visit.' if SHOW_REWARDS else 'Order ahead online and pick it up at either cafe.'}</p></div><a class="btn" href="order.html">Start an order</a></div></div></section>
<section class="sec-pad" style="padding-top:0"><div class="wrap"><div class="panel"><div class="shead"><h2>Visit us</h2><a href="visit.html">Map</a></div>{loc_plain()}</div></div></section>
</main>{footer()}'''
    return page("Misree Chai", "Misree Chai: chai, kulfi milk tea, crepes and bowls in Jersey City and Jackson Heights. Order online for pickup.", body, True)

MENU_BANNERS = {"drinks": "milk-tea-pour", "crepes": "ferrero-crepe", "bowls": "nutella-acai-bowl", "bakery": "bun-maska-banner"}

def item_row(n, p, im, d, attrs, add=False):
    extra = '<span class="add" aria-hidden="true">+</span><span class="qtyb" hidden></span>' if add else ""
    pic = f'<img src="{sm(im)}" alt="" loading="lazy" width="84" height="84">' if im else ""
    return (f'<button class="row{"" if im else " noph"}" type="button" {attrs}><span class="txt"><span class="n">{n}</span>{f"<small>{d}</small>" if d else ""}<span class="p">${p}</span></span>'
            f'<span class="ph">{pic}{extra}</span></button>')

GROUP_FIRST = {g: f"o-{slugs[0]}" for g, _, slugs in GROUPS}

def build_menu_redirect():
    """menu.html used to be a separate menu board; it now forwards to the one menu you can order from."""
    m = json.dumps(GROUP_FIRST)
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Menu · Misree Chai</title><meta name="robots" content="noindex">'
            f'<link rel="canonical" href="order.html"><meta http-equiv="refresh" content="0;url=order.html">'
            f'<script>var m={m},h=location.hash.slice(1);location.replace("order.html"+(m[h]?"#"+m[h]:location.hash))</script></head>'
            f'<body><a href="order.html">See the menu</a></body></html>')

def build_order():
    items = []
    secs = ""
    for c in CATS:
        rows = ""
        for n, p, im, d, ok in items_of(c):
            iid = slug(n)
            items.append(dict(id=iid, name=n, price=float(p), img=im and img(im), sm=im and sm(im), desc=d,
                              opts=[dict(id=None, name=g, min=mn, max=mx, mods=[dict(id=None, name=o, price=pr) for o, pr in ch]) for g, mn, mx, ch in OPTIONS[ok]]))
            rows += item_row(n, p, im, d, f'data-add="{iid}" aria-label="{esc(n)}, ${p}"', add=True)
        secs += f'<section class="osec" id="o-{c["slug"]}" data-sec><h2>{c["name"]}</h2><div class="ogrid">{rows}</div></section>'
    stores = [dict(id=L["id"], name=L["name"], line1=L["line1"], tax=L["tax"], lat=L["lat"], lng=L["lng"], phone=L["phone"], hours=HOURS.get(L["id"])) for L in LOCATIONS]
    photos = sorted({t[2] for c in CATS for t in items_of(c) if t[2]})
    data = json.dumps(dict(items=items, stores=stores, photos=photos)).replace("</", "<\\/")
    seg = "".join(f'<button type="button" data-store="{L["id"]}" aria-pressed="false"><b>{L["name"]}</b><span>{L["line1"]}</span></button>' for L in LOCATIONS)
    chips = "".join(f'<a href="#o-{c["slug"]}">{c["name"]}</a>' for c in CATS)
    body = f'''{header("order")}<main class="opage">
<section class="obar"><div class="wrap"><img class="mlogo" src="assets/img/art/menu-logo.webp" alt="" width="900" height="509"><div><h1>Menu</h1><p class="tag">Chai, milk tea, crepes and bowls, made fresh for pickup.</p><p class="demo">Loading today's menu…</p>
<div class="pwrap"><button class="psum" id="psum" type="button" aria-haspopup="dialog">{PIN}<span><b id="ps-store"></b> <span id="ps-meta"></span></span><em>Change</em></button>
<div class="ocontrols" id="pick" role="dialog" aria-label="Choose a cafe"><h3 class="phd">Pick up from</h3>
<div class="seg" role="group" aria-label="Pickup location">{seg}</div></div></div>
<p class="cnote" id="cnote" hidden></p></div></div></section>
<nav class="chips" aria-label="Order sections"><div class="wrap">{chips}</div></nav>
<div class="wrap olayout"><nav class="oside" aria-label="Menu sections">{chips}</nav><div class="omenu">{secs}</div>
<aside class="cart" id="cart" aria-label="Your order"><header><h2 id="c-title">Your order</h2><button class="x" type="button" aria-label="Close order">✕</button></header>
<div class="body" id="c-body"></div><div class="foot" id="c-foot"></div></aside></div></main>
<div hidden><div class="pt" id="pt" role="group" aria-labelledby="pt-l"><span id="pt-l">Pickup time</span><p class="closedmsg" id="closedmsg" hidden></p>
<div class="when" id="when"><button type="button" data-when="asap"><b>ASAP</b>About 15 min</button><button type="button" data-when="later"><b>Later</b>Pick a time</button></div>
<select id="slots" aria-labelledby="pt-l"></select><p class="err" id="pt-err" hidden role="alert">Choose a pickup time first.</p></div></div>
<div class="scrim" id="scrim" hidden></div>
<button class="cartbar" id="cartbar" type="button" hidden><span class="ct" id="cb-count"></span><span>View order</span><span id="cb-total"></span></button>
<div class="sheet" id="sheet" hidden role="dialog" aria-modal="true" aria-labelledby="s-name"><div class="box"><button class="close" type="button" aria-label="Close">✕</button><img src="" alt="">
<div class="in"><h3 id="s-name"></h3><p class="price" id="s-price"></p><p class="desc" id="s-desc"></p><div id="s-opts"></div>
<label class="field" style="margin-top:20px">Special instructions<textarea id="s-note" rows="2" placeholder="Optional"></textarea></label></div>
<div class="bar"><div class="step"><button type="button" id="s-minus" aria-label="Fewer">−</button><span id="s-qty">1</span><button type="button" id="s-plus" aria-label="More">+</button></div>
<button class="btn" type="button" id="s-add">Add to order</button></div></div></div>
<div id="toast" class="toast" hidden role="status"></div>
<script type="application/json" id="menu-data">{data}</script>
{footer()}'''
    return page("Menu · Misree Chai", "The Misree Chai menu: chai, milk tea, refreshers, shakes, crepes, bowls and bakery. Order online for pickup in Jersey City or Jackson Heights.", body, extra_js=ORDER_JS)

def build_visit():
    strip = "".join(f'<img src="{sm(n)}" alt="" loading="lazy" width="520" height="650">' for n in ["cafe-counter", "store-jersey-city", "ferrero-crepe", "loaded-pancakes", "store-jackson-heights"])
    L0 = LOCATIONS[0]
    tabs = "".join(f'<button type="button" role="tab" class="loc-tab" aria-selected="{"true" if i == 0 else "false"}" data-loc="{L["id"]}" data-embed="{L["embed"]}" data-dir="{L["dir"]}" '
                   f'data-l1="{esc(L["line1"])}" data-l2="{esc(L["line2"])}" data-phone="{L["phone"]}" data-name="{L["name"]}">{L["name"]}</button>' for i, L in enumerate(LOCATIONS))
    body = f'''{header("visit")}<main>
<div class="phead sky"><div class="wrap"><h1>Visit</h1><p>Two cafes, one menu. Pick a location for the map and directions.</p></div></div>
<div class="wrap"><div class="ltabs" role="tablist" aria-label="Choose a location">{tabs}</div>
<div class="bigmap"><div class="map-fallback"><img src="{sm("cafe-counter")}" alt=""><span>The live Google Map loads here on the published site.</span></div>
<iframe id="loc-map" src="{L0["embed"]}" title="Google Map showing Misree Chai" loading="lazy" referrerpolicy="no-referrer-when-downgrade" allowfullscreen></iframe></div>
<div class="card mapinfo"><div><h3 id="loc-name">Misree Chai · {L0["name"]}</h3><p id="loc-l1">{L0["line1"]}, {L0["line2"]}</p><p id="loc-meta">Open daily · {L0["phone"]}</p></div>
<div class="acts"><a class="btn sec" id="loc-dir" href="{L0["dir"]}" target="_blank" rel="noopener">Directions</a><a class="btn" id="loc-order" href="order.html?store={L0["id"]}">Order pickup</a></div></div></div>
<section class="sec-pad"><div class="wrap"><div class="panel"><div class="shead"><h2>Inside Misree</h2><a href="{INSTA}" target="_blank" rel="noopener">Instagram</a></div><div class="rail strip">{strip}</div></div></div></section>
</main>{footer()}'''
    return page("Visit · Misree Chai", "Find Misree Chai in Jersey City and Jackson Heights: maps and directions.", body)


def build_rewards():
    if not SHOW_REWARDS:
        return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Misree Chai</title><meta name="robots" content="noindex">'
                '<meta http-equiv="refresh" content="0;url=index.html"><script>location.replace("index.html")</script></head>'
                '<body><a href="index.html">Misree Chai home</a></body></html>')
    steps = [("1", "Get the app", "Download the Misree Chai app and create your free account."),
             ("2", "Order or check in", "Order ahead in the app, or show it at the counter when you pay."),
             ("3", "Earn rewards", "Every visit counts toward rewards you can use at either cafe.")]
    st = "".join(f'<li><span class="num">{n}</span><div><h3>{t}</h3><p>{d}</p></div></li>' for n, t, d in steps)
    btns = store_btn(APP_STORE, "Download on the", "App Store") + store_btn(PLAY_STORE, "Get it on", "Google Play")
    stores = f'<div class="stores">{btns}</div>' if btns else '<p class="soon">App download links are coming soon. Ask at the counter to join today.</p>'
    body = f'''{header("rewards")}<main>
<div class="phead" style="--ph:url(assets/img/milk-tea-pour.jpg)"><div class="wrap"><h1>Rewards</h1><p>Join our Rewards Program through the Misree Chai app.</p></div></div>
<section class="sec-pad" style="padding-top:16px"><div class="wrap rwrap">
<div class="panel rhero"><img src="{img("chai-cheers")}" alt="Two glasses of chai raised over bun maska and a crepe" width="1400" height="1054">
<div><h2>Every cup brings you closer to the next one</h2><p>Order ahead, skip the line, earn rewards on every visit, and hear about new drinks first.</p>
{stores}</div></div>
<div class="panel"><h2>How it works</h2><ol class="steps">{st}</ol></div>
<div class="promo"><div><h2>Hungry now?</h2><p>Order on the website for pickup at Jersey City or Jackson Heights.</p></div><a class="btn" href="order.html">Start an order</a></div>
</div></section>
</main>{footer()}'''
    return page("Rewards · Misree Chai", "Join the Misree Chai Rewards Program: get the app, order ahead and earn rewards at both cafes.", body)


# ---- Rewards: customer page (account.html) and register page (staff.html) ----
# Both talk to /api/rewards (see api/rewards.js). Neither is linked from the nav until the program launches.
RW_CSS = """
.rw{display:grid;gap:16px;max-width:620px;margin:0 auto}
.rw .panel h2{font-size:34px}
.rw .lead{color:var(--muted);margin:8px 0 18px}
.rw .fine{font-size:13px;color:var(--muted);margin-top:10px}
.rw .err{color:#9a2f22;font-size:14px;margin-top:10px;min-height:1em}
.rw .link{background:none;border:0;padding:8px 0;font:inherit;font-size:14px;color:var(--accent);text-decoration:underline;cursor:pointer}
.rw .form{padding:0}
.rw .code{letter-spacing:.4em;font-size:24px;text-align:center}
.rcard{background:var(--night,#2b2712);color:#fff;border-radius:var(--r);padding:22px;display:grid;gap:14px}
.rcard .rtop{display:flex;justify-content:space-between;align-items:baseline;gap:10px;font-size:15px;opacity:.9}
.rcard .lvl{font-size:13px;letter-spacing:.12em;text-transform:uppercase;padding:4px 10px;border:1px solid rgba(255,255,255,.4);border-radius:99px}
.rcard .pts{font-size:52px;line-height:1;font-weight:400}
.rcard .pts small{font-size:16px;margin-left:6px;opacity:.85}
.rbar{height:8px;border-radius:99px;background:rgba(255,255,255,.2);overflow:hidden}
.rbar i{display:block;height:100%;background:#e1c37d;border-radius:inherit}
.rcard .sub{font-size:14px;opacity:.85}
.rcard .num{display:flex;justify-content:space-between;gap:10px;align-items:center;border-top:1px solid rgba(255,255,255,.2);padding-top:12px;font-size:14px}
.rcard .num b{font-size:22px;letter-spacing:.12em;font-weight:500}
.rlist{list-style:none;margin:12px 0 0;padding:0;display:grid;gap:8px}
.rlist li{display:grid;grid-template-columns:64px 1fr auto;gap:12px;align-items:center;padding:12px;border:1px solid var(--line);border-radius:var(--r-sm)}
.rlist .c{font-weight:500;font-size:18px;text-align:center}
.rlist .c small{display:block;font-size:11px;font-weight:400;color:var(--muted)}
.rlist h3{font-size:16px;font-weight:500}
.rlist p{font-size:14px;color:var(--muted)}
.rlist .ok{font-size:12px;font-weight:500;color:#3d6b2a}
.rlist li.no{opacity:.6}
.rlevels{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:12px}
.rlevels div{border:1px solid var(--line);border-radius:var(--r-sm);padding:10px;font-size:13px;color:var(--muted)}
.rlevels b{display:block;font-size:15px;color:var(--ink);font-weight:500}
.rlevels .on{border-color:var(--ink)}
.rhist{list-style:none;margin:10px 0 0;padding:0}
.rhist li{display:flex;justify-content:space-between;gap:12px;padding:10px 0;border-bottom:1px solid var(--line);font-size:14px}
.rhist li:last-child{border:0}
.rhist .p{font-weight:500;white-space:nowrap}
.rhist .p.neg{color:var(--muted)}
.rhist .x{text-decoration:line-through;opacity:.6}
.rnote{background:var(--soft);border-radius:var(--r-sm);padding:12px 14px;font-size:14px;margin-top:12px}
.bday{display:flex;gap:8px;margin-top:10px}.bday select{flex:1}
.sline{display:flex;justify-content:space-between;align-items:center;gap:10px}
.rcpt{border-top:1px solid var(--line);padding:4px 0}
.rcpt:first-child{border-top:0}
.rcpt summary{display:flex;justify-content:space-between;gap:12px;padding:10px 0;cursor:pointer;font-size:15px;list-style:none}
.rcpt summary::-webkit-details-marker{display:none}
.rcpt ul{list-style:none;margin:0 0 8px;padding:0}
.rcpt li,.rrow{display:flex;justify-content:space-between;gap:12px;font-size:14px;padding:4px 0}
.rrow.tot{font-weight:500;border-top:1px solid var(--line);margin-top:4px;padding-top:8px}
/* register page */
.st{max-width:760px}
.st .srow{display:flex;gap:8px;flex-wrap:wrap}.st .srow>*{flex:1;min-width:140px}
.st .who{display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:14px;color:var(--muted)}
.sales{list-style:none;margin:10px 0 0;padding:0;display:grid;gap:8px}
.sales button{width:100%;display:grid;grid-template-columns:auto 1fr auto;gap:12px;align-items:center;text-align:left;padding:12px;border:1px solid var(--line-2);border-radius:var(--r-sm);background:var(--surface);font:inherit;cursor:pointer;color:var(--ink)}
.sales button[disabled]{opacity:.45;cursor:default}
.sales .t{font-size:13px;color:var(--muted)}
.sales .d{font-weight:500;font-size:17px}
.sales .i{font-size:14px;color:var(--muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.rdone{background:#eef4e6;border-radius:var(--r-sm);padding:16px;font-size:17px;margin-top:12px}
.rdone b{font-size:22px}
.tbl{width:100%;border-collapse:collapse;font-size:13px;margin-top:10px}
.tbl td,.tbl th{text-align:left;padding:6px 4px;border-bottom:1px solid var(--line);vertical-align:top}
"""

RW_JS_COMMON = r"""
const rw$=s=>document.querySelector(s),rwEsc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function rwApi(a,body){const r=await fetch('/api/rewards?a='+a,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{credentials:'same-origin'});
  let j={};try{j=await r.json()}catch(e){}if(!r.ok){const e=new Error(j.error||'Something went wrong. Please try again.');e.status=r.status;throw e}return j}
const rwDate=d=>new Date(d).toLocaleDateString('en-US',{month:'short',day:'numeric'});
const rwKind={earn:'Visit',redeem:'Reward',bonus:'Bonus',adjust:'Adjustment',expire:'Expired',birthday:'Birthday treat',void:'Undone'};
function rwHistory(h,undo){if(!h.length)return '<p class="muted small">Nothing yet.</p>';
  return '<ul class="rhist">'+h.map(e=>`<li><span class="${e.voided?'x':''}">${rwEsc(e.note||rwKind[e.kind]||e.kind)}<br><span class="muted">${rwDate(e.at)}${e.dollars?' · $'+Number(e.dollars).toFixed(2):''}${e.by?' · '+rwEsc(e.by):''}</span></span>
  <span class="p ${e.points<0?'neg':''}">${e.points>0?'+':''}${e.points}${undo&&!e.voided&&['earn','redeem','birthday','adjust'].includes(e.kind)?`<br><button class="link" data-undo="${e.id}">Undo</button>`:''}</span></li>`).join('')+'</ul>'}
function rwCard(m){const nr=m.rewards.find(r=>r.cost>m.points)||m.rewards[m.rewards.length-1],pct=Math.min(100,Math.round(m.points/nr.cost*100));
  return `<div class="rcard"><div class="rtop"><span>${m.member.name?rwEsc(m.member.name):'Misree Rewards'}</span><span class="lvl">${rwEsc(m.level.name)}</span></div>
  <div class="pts">${m.points}<small>points</small></div>
  <div class="rbar" role="progressbar" aria-valuemin="0" aria-valuemax="${nr.cost}" aria-valuenow="${Math.min(m.points,nr.cost)}"><i style="width:${pct}%"></i></div>
  <div class="sub">${m.points>=nr.cost?'You can use your top reward':`${nr.cost-m.points} more for ${rwEsc(nr.title.toLowerCase())}`}${m.double?' · Double points today':''}</div>
  <div class="num"><span>Member number<br>${rwEsc(m.member.phone)}</span><b>${rwEsc(m.member.number)}</b></div></div>`}
"""

ACCOUNT_JS = r"""
(()=>{const box=rw$('#rw');let st={step:'phone',phone:''},prog=null;
const levels=(m)=>prog?`<div class="rlevels">${prog.levels.map(l=>`<div class="${m&&m.level.id===l.id?'on':''}"><b>${rwEsc(l.name)}</b>${l.from?l.from+' points a year':'When you join'}<br>${l.rate} per $1${l.expiresDays?'':'<br>Points never expire'}</div>`).join('')}</div>`:'';
const rewards=(list,pts)=>`<ul class="rlist">${list.map(r=>`<li class="${pts!=null&&pts<r.cost?'no':''}"><span class="c">${r.cost}<small>points</small></span><div><h3>${rwEsc(r.title)}</h3><p>${rwEsc(r.detail)}</p></div>${pts!=null&&pts>=r.cost?'<span class="ok">Ready</span>':''}</li>`).join('')}</ul>`;
function err(m){const e=box.querySelector('.err');if(e)e.textContent=m||''}
function busy(f,on){f.querySelectorAll('button,input').forEach(x=>x.disabled=on)}
function draw(m){
  if(st.step==='phone'){box.innerHTML=`<div class="panel">${RW_POINTS?'<h2>Join Misree Rewards</h2><p class="lead">Free to join. Earn points every time you visit either cafe, and use them on drinks, crepes and more.</p>':'<h2>Your account</h2><p class="lead">Sign in with your phone number to see your past orders and change your details. Ordered online before? Your account is already set up.</p>'}
    <form class="form" id="f"><label class="field">Your phone number<input name="phone" type="tel" inputmode="tel" autocomplete="tel" placeholder="(555) 555-0123" required value="${rwEsc(st.phone)}"></label>
    <button class="btn block">Text me a code</button><p class="err" role="alert"></p>
    <p class="fine">${RW_POINTS?'Already a member? Use the same number to sign in. ':'New here? Your account is made when you sign in. '} We text a one-time code to check it's your phone. Message and data rates may apply. We never sell your number.</p></form></div>${RW_POINTS?`
    <div class="panel"><h2>How it works</h2><p class="lead">Earn on every purchase before tax. The more you visit, the faster you earn.</p>${levels()}<h3 style="margin-top:20px;font-size:18px">Rewards</h3>${prog?rewards(prog.rewards):''}
    <p class="rnote">Plus a free ${rwEsc(prog?prog.birthday.detail.toLowerCase().replace('any one ',''):'treat')} on your birthday.</p></div>`:''}`;
    rw$('#f').onsubmit=async e=>{e.preventDefault();const f=e.target;st.phone=f.phone.value;busy(f,1);
      try{const r=await rwApi('send',{phone:st.phone});st.pretty=r.phone;st.test=r.test;st.step='code';draw()}catch(x){busy(f,0);err(x.message)}}}
  else if(st.step==='code'){box.innerHTML=`<div class="panel"><h2>Enter your code</h2><p class="lead">We texted a code to ${rwEsc(st.pretty)}.${st.test?' (Test mode: use the test code.)':''}</p>
    <form class="form" id="f"><label class="field">Code<input class="code" name="code" inputmode="numeric" autocomplete="one-time-code" maxlength="6" required></label>
    <label class="field">First name (optional, so we can greet you)<input name="name" autocomplete="given-name"></label>
    <button class="btn block">Continue</button><p class="err" role="alert"></p>
    <button type="button" class="link" id="back">Use a different number</button> <button type="button" class="link" id="again">Text me a new code</button></form></div>`;
    const f=rw$('#f');f.code.focus();
    f.onsubmit=async e=>{e.preventDefault();busy(f,1);try{const r=await rwApi('verify',{phone:st.phone,code:f.code.value,name:f.name.value});st.step='in';draw(r)}catch(x){busy(f,0);err(x.message)}};
    rw$('#back').onclick=()=>{st.step='phone';draw()};
    rw$('#again').onclick=async()=>{try{await rwApi('send',{phone:st.phone});err('A new code is on its way.')}catch(x){err(x.message)}}}
  else{const b=m.birthday;
    box.innerHTML=`${RW_POINTS?`${rwCard(m)}
    <p class="small muted" style="text-align:center">At the counter, tell the cashier your phone number or member number.</p>
    ${b.open?`<div class="panel"><h2>Happy birthday${m.member.name?', '+rwEsc(m.member.name):''}!</h2><p class="lead">${rwEsc(prog.birthday.detail)}. Ask for it at the counter until ${rwDate(b.until+'T12:00')}.</p></div>`:''}
    <div class="panel"><h2>Your rewards</h2>${rewards(m.rewards,m.points)}<p class="rnote">To use a reward, ask the cashier when you order. It works at both cafes.</p></div>
    <div class="panel"><h2>Your level</h2><p class="lead">${m.next?`Earn ${m.next.need} more points by this time next year to reach ${rwEsc(m.next.name)}.`:'You are at our top level. Thank you!'}${m.expiresOn?` Your points expire on ${rwDate(m.expiresOn+'T12:00')} unless you visit before then.`:''}</p>${levels(m)}
</div>`:`<div class="panel"><h2>Hi${m.member.name?', '+rwEsc(m.member.name):''}</h2><p class="lead">Your past orders and account details are below. Signed in with ${rwEsc(m.member.phone)}.</p><a class="btn block" href="order.html">Start an order</a></div>`}
    <div class="panel"><h2>Your orders</h2><div id="ords"><p class="muted small">Loading…</p></div></div>
    ${RW_POINTS?`<div class="panel"><h2>Points history</h2>${rwHistory(m.history)}</div>`:''}
    <div class="panel" id="settings"><h2>Settings</h2>
    <form class="form" id="pf" style="margin-top:12px"><label class="field">Name<input name="name" autocomplete="given-name" value="${rwEsc(m.member.name)}"></label>
    <label class="field">Email (optional)<input name="email" type="email" autocomplete="email" value="${rwEsc(m.member.email)}"></label>
    ${RW_POINTS?`<div class="field">Birthday${b.set?`<span style="color:var(--ink);font-size:16px">${MON[+m.member.birthday.slice(0,2)-1]} ${+m.member.birthday.slice(3)}</span>`:`<div class="bday" style="margin:0"><select name="m" aria-label="Birthday month"><option value="">Month</option>${MON.map((x,i)=>`<option value="${String(i+1).padStart(2,'0')}">${x}</option>`).join('')}</select><select name="d" aria-label="Birthday day"><option value="">Day</option>${Array.from({length:31},(_,i)=>`<option>${String(i+1).padStart(2,'0')}</option>`).join('')}</select></div><span class="fine" style="margin:0">For a free birthday treat. You can set it once.</span>`}</div>`:''}
    <button class="btn">Save</button><p class="err" id="pe" role="alert"></p></form>
    <div class="field" style="margin-top:18px">Phone number (how you sign in)<div class="sline"><span style="color:var(--ink);font-size:16px">${rwEsc(m.member.phone)}</span><button class="link" id="chg">Change</button></div></div><div id="ph"></div>
    <p style="margin-top:18px"><button class="btn sec block" id="out">Sign out</button></p></div>`;
    loadOrders();
    const pf=rw$('#pf'),pe=t=>rw$('#pe').textContent=t||'';
    pf.onsubmit=async e=>{e.preventDefault();const q={name:pf.name.value,email:pf.email.value};
      if(pf.m&&(pf.m.value||pf.d.value)){if(!pf.m.value||!pf.d.value)return pe('Pick the month and day of your birthday.');q.birthday=pf.m.value+'-'+pf.d.value}
      try{draw(await rwApi('profile',q));rwOk('Saved.');rw$('#settings').scrollIntoView({block:'center'})}catch(x){pe(x.message)}};
    rw$('#chg').onclick=()=>{const ph=rw$('#ph');ph.innerHTML=`<form class="form" id="nf" style="margin-top:10px"><label class="field">New phone number<input name="phone" type="tel" inputmode="tel" autocomplete="tel" required></label><button class="btn sec block">Text a code to the new number</button><p class="err" role="alert"></p></form>`;
      const nf=rw$('#nf'),ne=t=>nf.querySelector('.err').textContent=t||'';let sent=null;
      nf.onsubmit=async e=>{e.preventDefault();try{if(!sent){const r=await rwApi('phoneSend',{phone:nf.phone.value});sent=nf.phone.value;nf.phone.readOnly=true;
        nf.querySelector('button').insertAdjacentHTML('beforebegin',`<label class="field">Code sent to ${rwEsc(r.phone)}${r.test?' (test mode)':''}<input class="code" name="code" inputmode="numeric" autocomplete="one-time-code" maxlength="6" required></label>`);nf.querySelector('button').textContent='Confirm new number';nf.code.focus()}
        else{draw(await rwApi('phoneVerify',{phone:sent,code:nf.code.value}));rwOk('Your phone number is updated.');rw$('#settings').scrollIntoView({block:'center'})}}catch(x){ne(x.message)}}};
    rw$('#out').onclick=async()=>{await rwApi('logout',{}).catch(()=>{});st={step:'phone',phone:''};draw()}}
}
const rwOk=t=>{const x=rw$('#pe');x.textContent=t;x.style.color='#3d6b2a'},$m=n=>'$'+Number(n||0).toFixed(2),MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
function receipt(o){const row=(l,v)=>v?`<div class="rrow"><span>${l}</span><span>${v<0?'-':''}${$m(Math.abs(v))}</span></div>`:'';
  return `<details class="rcpt"><summary><span><b>${rwEsc(o.storeName)}</b> · ${o.channel==='in-store'?'In store':'Online pickup'}${o.number?' #'+rwEsc(o.number):''}<br><span class="muted">${new Date(o.placedAt).toLocaleString('en-US',{month:'short',day:'numeric',year:'numeric',hour:'numeric',minute:'2-digit'})}</span></span><span>${$m(o.total)}</span></summary>
  <ul>${o.lines.map(l=>`<li><span>${l.qty>1?l.qty+' × ':''}${rwEsc(l.name)}${l.options.length?`<br><span class="muted">${rwEsc(l.options.join(', '))}</span>`:''}</span><span>${$m(l.price)}</span></li>`).join('')}</ul>
  ${row('Subtotal',o.subtotal)}${row('Discount',-o.discount)}${row('Card fee',o.fee)}${row('Tax',o.tax)}${row('Tip',o.tip)}<div class="rrow tot"><span>Total</span><span>${$m(o.total)}</span></div>
  ${o.paidWith&&o.paidWith.last4?`<p class="muted small">Paid with ${rwEsc(o.paidWith.brand||'card')} ending ${rwEsc(o.paidWith.last4)}</p>`:''}${o.link&&/^receipt\.html\?/.test(o.link)?`<p><a class="link" href="${rwEsc(o.link)}">Open full receipt</a></p>`:''}</details>`}
let before=0;
async function loadOrders(more){const el=rw$('#ords');if(!el)return;try{const r=await rwApi('orders',{before});const h=r.orders.map(receipt).join('');
  if(!more)el.innerHTML=h||(RW_POINTS?'<p class="muted small">Online orders show up here, with in-store visits the cashier adds to your account.</p>':'<p class="muted small">Your online orders will show up here.</p>');else{el.querySelector('#more')?.remove();el.insertAdjacentHTML('beforeend',h)}
  if(r.more){before=r.orders[r.orders.length-1].id;el.insertAdjacentHTML('beforeend','<button class="link" id="more">Show older orders</button>');rw$('#more').onclick=()=>loadOrders(1)}}catch(x){el.innerHTML='<p class="muted small">Your orders couldn\'t be loaded.</p>'}}
Promise.all([rwApi('config').catch(()=>null),rwApi('me').catch(e=>e)]).then(([p,m])=>{prog=p;
  if(m instanceof Error){if(m.status!==401&&!p){box.innerHTML='<div class="panel"><h2>Accounts are coming soon</h2><p class="lead">You can still order online without one.</p></div>';return}draw()}else{st.step='in';draw(m)}})})();
"""

STAFF_JS = r"""
(()=>{const box=rw$('#st');let S=JSON.parse(sessionStorage.getItem('mc_staff')||'null'),store=localStorage.getItem('mc_store')||'',m=null,info=null,msg='';
const call=(a,b={})=>rwApi(a,{pin:S.pin,store,...b});
const out=()=>{sessionStorage.removeItem('mc_staff');S=null;m=null;draw()};
let idle;const poke=()=>{clearTimeout(idle);idle=setTimeout(()=>{if(S)out()},20*60e3)};addEventListener('pointerdown',poke);
function err(t){const e=box.querySelector('.err');if(e)e.textContent=t||''}
async function login(pin){info=await rwApi('staff.login',{pin});S={pin};sessionStorage.setItem('mc_staff',JSON.stringify(S));if(info.staff.store){store=info.staff.store;localStorage.setItem('mc_store',store)}}
function draw(){poke();
  if(!S){box.innerHTML=`<div class="panel"><h2>Staff sign in</h2><form class="form" id="f"><label class="field">Your staff PIN<input name="pin" type="password" inputmode="numeric" autocomplete="off" required></label><button class="btn block">Sign in</button><p class="err" role="alert"></p></form></div>`;
    rw$('#f').onsubmit=async e=>{e.preventDefault();try{await login(e.target.pin.value);draw()}catch(x){err(x.message)}};return}
  if(!info){login(S.pin).then(draw,out);return}
  const stores=Object.entries(info.stores);
  let h=`<div class="who"><span>${rwEsc(info.staff.name)} · <select id="store" style="width:auto;min-height:36px;padding:4px 8px">${stores.map(([k,v])=>`<option value="${k}" ${k===store?'selected':''} ${info.staff.store&&info.staff.store!==k?'disabled':''}>${v}</option>`).join('')}</select></span><button class="link" id="out">Sign out</button></div>
  <div class="panel"><form class="form" id="find"><label class="field">Customer's phone or member number<input name="q" inputmode="numeric" autocomplete="off" required></label><button class="btn block">Find member</button></form><p class="err" role="alert"></p>${msg}</div>`;
  if(m){h+=rwCard(m)+`<div class="panel"><h2>Add points</h2><p class="lead">After they pay in Clover, pick their sale.</p><button class="btn sec block" id="sales">Show recent sales</button><ul class="sales" id="sl"></ul></div>
  <div class="panel"><h2>Use a reward</h2><p class="lead">Use it here first, then add the same discount in Clover.</p><ul class="rlist">
  ${m.birthday.open?`<li><span class="c">🎂</span><div><h3>${rwEsc(info.program.birthday.title)}</h3><p>${rwEsc(info.program.birthday.detail)}</p></div><button class="btn" data-r="birthday">Use</button></li>`:''}
  ${m.rewards.map(r=>`<li class="${r.ready?'':'no'}"><span class="c">${r.cost}<small>points</small></span><div><h3>${rwEsc(r.title)}</h3><p>${rwEsc(r.detail)}</p></div><button class="btn" data-r="${r.id}" ${r.ready?'':'disabled'}>Use</button></li>`).join('')}</ul></div>
  <div class="panel"><h2>Recent</h2>${rwHistory(m.history,true)}</div>`}
  if(info.staff.role==='owner')h+=`<div class="panel"><h2>Owner</h2><div class="srow"><button class="btn sec" id="rep">Last 7 days</button><button class="btn sec" id="team">Staff PINs</button>${m?'<button class="btn sec" id="adj">Adjust points</button>':''}</div><div id="own"></div></div>`;
  box.innerHTML=h;msg='';
  rw$('#out').onclick=out;rw$('#store').onchange=e=>{store=e.target.value;localStorage.setItem('mc_store',store)};
  rw$('#find').onsubmit=async e=>{e.preventDefault();try{m=await call('staff.find',{q:e.target.q.value});draw()}catch(x){m=null;err(x.message)}};
  const sb=rw$('#sales');if(sb)sb.onclick=async()=>{if(!store)return err('Pick the cafe first.');sb.disabled=true;sb.textContent='Loading sales…';
    try{const r=await call('staff.sales');sb.textContent='Refresh sales';sb.disabled=false;
      rw$('#sl').innerHTML=r.sales.length?r.sales.map(s=>`<li><button data-o="${s.id}" ${s.counted?'disabled':''}><span class="t">${new Date(s.at).toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit'})}</span><span class="i">${rwEsc(s.items.join(', ')||'Sale')}${s.counted?' · already counted':''}</span><span class="d">$${s.dollars.toFixed(2)}</span></button></li>`).join(''):'<li class="muted small">No paid sales in the last 3 hours.</li>';
      rw$('#sl').querySelectorAll('[data-o]').forEach(b=>b.onclick=async()=>{b.disabled=true;try{const r=await call('staff.earn',{member:m.member.number,orderId:b.dataset.o});m=r.member;msg=`<div class="rdone">Added <b>${r.points} points</b> for $${r.dollars.toFixed(2)}.</div>`;draw()}catch(x){b.disabled=false;err(x.message)}})}
    catch(x){sb.disabled=false;sb.textContent='Show recent sales';err(x.message)}};
  box.querySelectorAll('[data-r]').forEach(b=>b.onclick=async()=>{b.disabled=true;try{const r=await call('staff.redeem',{member:m.member.number,reward:b.dataset.r});m=r.member;
    msg=`<div class="rdone">${rwEsc(r.title)} used. Now add a <b>$${r.discount.toFixed(2)}</b> "Rewards" discount in Clover (or the item free, if it costs less).</div>`;draw();scrollTo(0,0)}catch(x){b.disabled=false;err(x.message)}});
  box.querySelectorAll('[data-undo]').forEach(b=>b.onclick=async()=>{try{m=(await call('staff.void',{entry:b.dataset.undo})).member;msg='<div class="rdone">Undone.</div>';draw()}catch(x){err(x.message)}});
  const own=rw$('#own');if(!own)return;
  rw$('#rep').onclick=async()=>{try{const r=await call('owner.report',{days:7});own.innerHTML=`<p class="lead" style="margin-top:12px">${r.members.n} members, ${r.members.new} new this week.</p>
    <table class="tbl"><tr><th>Cafe</th><th>Type</th><th>Count</th><th>Points</th><th>Sales</th></tr>${r.totals.map(t=>`<tr><td>${rwEsc(info.stores[t.store]||t.store)}</td><td>${rwKind[t.kind]||t.kind}</td><td>${t.n}</td><td>${t.points}</td><td>${t.dollars?'$'+t.dollars.toFixed(2):''}</td></tr>`).join('')}</table>
    <table class="tbl"><tr><th>When</th><th>Member</th><th>What</th><th>Points</th><th>By</th></tr>${r.entries.map(e=>`<tr class="${e.voided?'x':''}"><td>${new Date(e.created_at).toLocaleString('en-US',{month:'short',day:'numeric',hour:'numeric',minute:'2-digit'})}</td><td>${rwEsc(e.name||'')} ${rwEsc(e.phone)}</td><td>${rwEsc(e.note||e.kind)}${e.voided?' (undone)':''}</td><td>${e.points}</td><td>${rwEsc(e.staff_name||'')}</td></tr>`).join('')}</table>`}catch(x){err(x.message)}};
  const team=async(a,b)=>{try{const r=await call(a||'owner.staffList',b);own.innerHTML=`<form class="form" id="add" style="margin-top:12px"><div class="srow"><input name="name" placeholder="Name" required><input name="newPin" placeholder="New PIN (4-8 digits)" inputmode="numeric" required>
    <select name="store"><option value="">Both cafes</option>${stores.map(([k,v])=>`<option value="${k}">${v}</option>`).join('')}</select></div><button class="btn">Add staff</button></form>
    <ul class="rhist">${r.staff.filter(s=>s.active).map(s=>`<li><span>${rwEsc(s.name)}<br><span class="muted">${rwEsc(info.stores[s.store]||'Both cafes')}</span></span><button class="link" data-rm="${s.id}">Remove</button></li>`).join('')}</ul>`;
    rw$('#add').onsubmit=e=>{e.preventDefault();const f=e.target;team('owner.staffAdd',{name:f.name.value,newPin:f.newPin.value,store:f.store.value})};
    own.querySelectorAll('[data-rm]').forEach(b=>b.onclick=()=>team('owner.staffRemove',{id:b.dataset.rm}))}catch(x){err(x.message)}};
  rw$('#team').onclick=()=>team();
  const adj=rw$('#adj');if(adj)adj.onclick=()=>{own.innerHTML=`<form class="form" id="af" style="margin-top:12px"><div class="srow"><input name="points" placeholder="Points, e.g. 50 or -50" inputmode="numeric" required><input name="note" placeholder="Reason" required></div><button class="btn">Save</button></form>`;
    rw$('#af').onsubmit=async e=>{e.preventDefault();try{m=(await call('owner.adjust',{member:m.member.number,points:e.target.points.value,note:e.target.note.value})).member;msg='<div class="rdone">Saved.</div>';draw()}catch(x){err(x.message)}}};
}
draw()})();
"""

def build_account():
    head = ("<h1>Rewards</h1><p>Earn points at both cafes. Sign in with your phone number.</p>" if POINTS_ON
            else "<h1>Your account</h1><p>Your past orders and details, at both cafes.</p>")
    body = f'''{header("account")}<main>
<div class="phead" style="--ph:url(assets/img/milk-tea-pour.jpg)"><div class="wrap">{head}</div></div>
<section class="sec-pad" style="padding-top:16px"><div class="wrap"><div class="rw" id="rw"><div class="panel"><p class="muted">Loading…</p></div></div></div></section>
</main>{footer()}'''
    return page("Your account · Misree Chai", "Sign in to see your Misree Chai orders and account details.", body, extra_js=f"const RW_POINTS={'true' if POINTS_ON else 'false'};" + RW_JS_COMMON + ACCOUNT_JS).replace("<head>", '<head><meta name="robots" content="noindex">', 1).replace("</style>", RW_CSS + "</style>", 1)

def build_staff():
    body = f'''<main><section class="sec-pad" style="padding-top:24px"><div class="wrap"><div class="rw st" id="st"></div></div></section></main>'''
    return page("Rewards register · Misree Chai", "Misree Rewards register page for staff.", body, extra_js=RW_JS_COMMON + STAFF_JS).replace("<head>", '<head><meta name="robots" content="noindex">', 1).replace("</style>", RW_CSS + "</style>", 1)


# Block-print wallpaper and ornaments, drawn as SVG so they stay crisp and tiny.
def buta(cx, cy, s, bg):
    g = f'<g transform="translate({cx} {cy}) scale({s})">'
    g += '<path d="M0 38 C-2 24 3 12 0 -4" fill="none" stroke="var(--l)" stroke-width="2.2" stroke-linecap="round"/>'
    g += '<path d="M-14 40 Q0 30 14 40" fill="none" stroke="var(--l)" stroke-width="2"/>'
    for d in (1, -1):
        g += f'<path d="M{d} 22 C{d*10} 12 {d*22} 14 {d*26} 6 C{d*16} 4 {d*6} 12 {d} 22Z" fill="var(--l)"/>'
        g += f'<path d="M{d} 22 C{d*10} 15 {d*18} 12 {d*24} 7" fill="none" stroke="{bg}" stroke-width=".9"/>'
        g += f'<path d="M0 8 C{d*8} 2 {d*12} -2 {d*16} -10 C{d*8} -9 {d*2} -2 0 8Z" fill="var(--l)" opacity=".75"/>'
    for a in (-64, -32, 0, 32, 64):
        g += f'<path transform="rotate({a} 0 -6)" d="M0 -6 C-6 -14 -5 -26 0 -32 C5 -26 6 -14 0 -6Z" fill="var(--f)" opacity="{1 if a == 0 else .82}"/>'
        g += f'<path transform="rotate({a} 0 -6)" d="M0 -9 L0 -27" stroke="{bg}" stroke-width=".8"/>'
    g += f'<circle cx="0" cy="-6" r="4.2" fill="var(--l)"/><circle cx="0" cy="-6" r="1.8" fill="{bg}"/>'
    g += "".join(f'<circle cx="{x}" cy="{y}" r="1.4" fill="var(--f)"/>' for x, y in ((0, -38), (-10, -35), (10, -35)))
    return g + '</g>'

def star(cx, cy, color):
    g = f'<g transform="translate({cx} {cy})" fill="{color}">'
    g += "".join(f'<path transform="rotate({a})" d="M0 0 C-3 -3 -3 -8 0 -10 C3 -8 3 -3 0 0Z" opacity=".75"/>' for a in (0, 90, 180, 270))
    return g + '<circle r="1.6"/></g>'

def wallpaper(leaf, flower, bg, op):
    body = "".join(buta(x, y, .78, bg) for x, y in ((30, 50), (90, 135), (90, -35))) + "".join(star(x, y, leaf) for x, y in ((90, 50), (30, 135), (30, -35)))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="120" height="170" viewBox="0 0 120 170"><rect width="120" height="170" fill="{bg}"/>'
            f'<g opacity="{op}">{body.replace("var(--l)", leaf).replace("var(--f)", flower)}</g></svg>')

def ornament(color, flower):
    lotus = buta(70, 13, .32, "none").replace('var(--l)', color).replace('var(--f)', flower)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="140" height="26" viewBox="0 0 140 26">'
            f'<path d="M4 15H52M88 15H136" stroke="{color}" stroke-width="1.2"/><circle cx="56" cy="15" r="1.8" fill="{color}"/><circle cx="84" cy="15" r="1.8" fill="{color}"/>'
            f'<circle cx="4" cy="15" r="1.6" fill="{color}"/><circle cx="136" cy="15" r="1.6" fill="{color}"/>{lotus}</svg>')

def border_tile():
    gold = "#c9a55a"
    tiny = buta(30, 15.5, .26, "#2b1d14").replace('var(--l)', gold).replace('var(--f)', "#c46a52")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="60" height="30" viewBox="0 0 60 30"><rect width="60" height="30" fill="#2b1d14"/>'
            f'<path d="M0 3.5H60M0 26.5H60" stroke="{gold}" stroke-width="1"/><path d="M0 6H60M0 24H60" stroke="{gold}" stroke-width=".5" opacity=".6"/>'
            f'{tiny}<circle cx="0" cy="15" r="2" fill="{gold}"/><circle cx="60" cy="15" r="2" fill="{gold}"/></svg>')

def write_ornaments(out):
    d = os.path.join(out, "assets", "img"); os.makedirs(d, exist_ok=True)
    files = {"wallpaper.svg": wallpaper("#5f5820", "#9a4434", "#f5ecdc", .2),
             "wallpaper-dark.svg": wallpaper("#c9a55a", "#c46a52", "#2b1d14", .22),
             "orn.svg": ornament("#8a7a3a", "#9a4434"), "orn-light.svg": ornament("#e1c37d", "#e8a08a"), "border.svg": border_tile()}
    for n, svg in files.items():
        with open(os.path.join(d, n), "w") as fh:
            fh.write(svg)

os.makedirs(OUT, exist_ok=True)
write_ornaments(OUT)
for name, fn in [("index.html", build_index), ("menu.html", build_menu_redirect), ("order.html", build_order), ("visit.html", build_visit), ("rewards.html", build_rewards), ("account.html", build_account)] + ([("staff.html", build_staff)] if POINTS_ON else []):
    with open(os.path.join(OUT, name), "w") as fh:
        fh.write(fn())
print("built", OUT)
