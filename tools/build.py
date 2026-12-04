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
.top .btn{display:none;height:40px;font-size:14px}
@media (min-width:900px){.nav{display:flex}.top .btn{display:inline-flex}}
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
.obar{padding:110px 0 22px;background:linear-gradient(180deg,rgba(28,25,10,.3),rgba(28,25,10,.88)),url(assets/img/cafe-counter.jpg) center 45%/cover no-repeat,var(--night);color:#fff}
.obar .tag{color:rgba(255,248,236,.86);font-size:16px;line-height:1.45;margin:2px 0 14px;max-width:30ch}
.obar .demo{font-size:13px;color:rgba(255,248,236,.72);margin-top:4px}
.obar .psum{border-color:transparent;color:var(--ink)}
.psum{display:flex;align-items:center;gap:12px;width:100%;margin-top:16px;padding:12px 14px;background:var(--surface);border:1px solid var(--line);
  border-radius:var(--r);text-align:left;cursor:pointer}
.psum svg{flex:none;width:22px;height:22px;fill:none;stroke:var(--ink);stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
.psum b{display:block;font-weight:500}
.psum>span{min-width:0;flex:1}
.psum span span{display:block;font-size:14px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.psum em{margin-left:auto;font-style:normal;font-size:14px;font-weight:500;color:var(--accent)}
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
@media (min-width:900px){
  .cart{position:fixed;top:0;right:0;bottom:0;z-index:60;width:420px;max-width:100%;box-shadow:-10px 0 34px rgba(34,26,20,.16);
    transform:translateX(105%);visibility:hidden;transition:transform .26s cubic-bezier(.2,.8,.2,1),visibility .26s}
  .cart.open{transform:none;visibility:visible}
}
@media (max-width:899px){
  .cart{position:fixed;left:0;right:0;bottom:0;z-index:60;max-height:88vh;border-radius:var(--r) var(--r) 0 0;padding-bottom:var(--safe-b);
    transform:translateY(105%);visibility:hidden;transition:transform .26s cubic-bezier(.2,.8,.2,1),visibility .26s}
  .cart.open{transform:none;visibility:visible}
}
.cartbar{position:fixed;left:var(--gut);right:var(--gut);bottom:calc(var(--tab) + var(--safe-b) + 10px);z-index:35;height:56px;display:flex;align-items:center;justify-content:space-between;gap:10px;
  padding:0 18px;border:0;border-radius:var(--r);background:var(--ink);color:#fff;font-weight:500;cursor:pointer;box-shadow:0 8px 24px rgba(0,0,0,.22)}
.cartbar .ct{padding:2px 10px;border-radius:var(--r-sm);background:rgba(255,255,255,.16);font-size:14px}
.has-cartbar{padding-bottom:calc(var(--tab) + var(--safe-b) + 80px)}
.scrim{position:fixed;inset:0;z-index:55;background:rgba(20,14,8,.42)}
.toast{position:fixed;left:50%;bottom:calc(var(--tab) + var(--safe-b) + 78px);transform:translateX(-50%);z-index:80;white-space:nowrap;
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
.pt{min-width:0}
.slots{display:flex;gap:8px;overflow-x:auto;scroll-snap-type:x proximity;scrollbar-width:none;padding:2px;margin:-2px;
  -webkit-mask-image:linear-gradient(90deg,#000 85%,transparent);mask-image:linear-gradient(90deg,#000 85%,transparent)}
.slots::-webkit-scrollbar{display:none}
.slots button{flex:none;scroll-snap-align:start;min-width:74px;height:58px;padding:0 12px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1px;
  border:1px solid var(--line-2);border-radius:12px;background:var(--surface);color:var(--ink);font:inherit;cursor:pointer;transition:background .15s,color .15s,border-color .15s}
.slots b{font-size:17px;font-weight:600;line-height:1.1}
.slots small{font-size:11px;font-weight:500;letter-spacing:.06em;color:var(--muted)}
.slots [aria-checked="true"]{background:var(--ink);border-color:var(--ink);color:#fff}
.slots [aria-checked="true"] small{color:rgba(255,255,255,.72)}
.closedmsg{margin:0 0 12px;padding:10px 12px;border-radius:var(--r-sm);background:#fbe3de;color:#8a2a18;font-size:14px;line-height:1.4}
#c-go:disabled{opacity:.45;cursor:not-allowed}
.closedbox{padding:14px;border-radius:var(--r-sm);background:#fbe3de;color:#8a2a18}
.closedbox p{margin:0 0 12px;font-size:15px;line-height:1.45}
.schednote{margin:0 0 12px;font-size:14px;color:var(--muted)}
.linkbtn{padding:0;border:0;background:none;color:var(--accent);font:500 14px var(--font);text-decoration:underline;text-underline-offset:3px;cursor:pointer}
.slots.flash button{animation:flash 1.4s ease}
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
/* order page, photo grid layout (option A, 2026-12-04): title bar, pill tabs, square photo cards, floating bag */
.obar{padding:22px 0 10px;background:none;color:var(--ink)}
.obar .wrap{display:flex;flex-wrap:wrap;align-items:flex-end;gap:10px 24px}
.obar h1{color:var(--ink)}
.obar .tag{display:none}
.obar .demo{font-size:13px;color:var(--muted);margin-top:2px}
.obar .psum,.psum{width:auto;max-width:100%;margin:0;padding:9px 16px 9px 14px;gap:10px;border:1px solid var(--line-2);border-radius:14px;background:var(--surface);color:var(--ink)}
.psum svg{width:18px;height:18px}
.psum b{font-size:15px}
.psum span span{font-size:13px}
.psum em{margin-left:8px}
.psum:hover{border-color:var(--ink)}
@media (min-width:900px){
  .obar{padding:40px 0 14px}
  .obar .psum{margin:0 0 10px auto}
  .ocontrols{left:50%;right:auto;bottom:auto;top:50%;width:min(560px,calc(100vw - 48px));padding:26px;border-radius:12px;box-shadow:0 20px 60px rgba(34,26,20,.25);
    transform:translate(-50%,-46%);opacity:0;transition:transform .2s,opacity .2s,visibility .2s}
  .ocontrols.open{transform:translate(-50%,-50%);opacity:1}
  .ocontrols .seg{grid-template-columns:1fr 1fr}
}
.opage .chips{display:block;background:rgba(246,242,230,.94)}
.chips .wrap{gap:8px;padding-block:10px}
.chips a{height:38px;padding:0 16px;border:1px solid var(--line-2);border-radius:999px;font-size:14px;color:var(--muted);transition:background .2s,color .2s,border-color .2s}
.chips a:hover{color:var(--ink);border-color:var(--ink)}
.chips a[aria-current]{background:var(--ink);border-color:var(--ink);color:#fff;font-weight:500}
.opage .oside{display:none}
.olayout{display:block;padding-bottom:48px}
.opage .osec{background:none;box-shadow:none;border-radius:0;padding:26px 0 0;margin:0;scroll-margin-top:calc(var(--hh) + 70px)}
body .opage .osec h2{margin-bottom:14px}
body .opage .osec h2::after{display:none}
.ogrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.ocard{position:relative;display:flex;flex-direction:column;width:100%;padding:0;text-align:left;font:inherit;color:inherit;cursor:pointer;
  background:var(--surface);border:1px solid var(--line);border-radius:10px;overflow:hidden;transition:border-color .15s,box-shadow .15s}
.ocard .ph{position:relative;display:block;aspect-ratio:1;background:#fff}
.ocard .ph img{display:block;width:100%;height:100%;object-fit:cover}
.ocard.noph .ph{background:var(--soft)}
.ocard.noph .ph::before{content:"";position:absolute;inset:0;background:url(assets/img/art/wordmark.png) center/44% auto no-repeat;opacity:.22}
.ocard .txt{display:flex;flex-direction:column;flex:1;padding:10px 12px 12px}
.ocard .n{font-size:15px;font-weight:500;line-height:1.25}
.ocard small{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;margin-top:2px;font-size:13px;line-height:1.35;color:var(--muted)}
.ocard .p{margin-top:auto;padding-top:6px;font-size:14px;color:var(--muted)}
.ocard .add{position:absolute;top:10px;right:10px;width:34px;height:34px;border-radius:50%;display:grid;place-items:center;font-size:20px;line-height:1;
  background:var(--surface);border:1px solid var(--line-2);color:var(--accent);box-shadow:0 2px 6px rgba(34,26,20,.08);transition:background .15s,color .15s,border-color .15s}
.ocard .qtyb{position:absolute;top:10px;left:10px;min-width:24px;height:24px;padding:0 7px;border-radius:999px;background:var(--ink);color:#fff;font-size:13px;font-weight:600;display:grid;place-items:center}
.ocard .qtyb[hidden]{display:none}
.ocard:hover{border-color:var(--line-2);box-shadow:0 6px 18px rgba(34,26,20,.08)}
.ocard:hover .add{background:var(--accent);border-color:var(--accent);color:#fff}
.ocard:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.cartbar{height:54px;padding:0 8px 0 10px;border-radius:999px;background:var(--night)}
.cartbar .ct{min-width:28px;height:28px;padding:0 8px;display:grid;place-items:center;border-radius:999px;background:#fff;color:var(--night);font-weight:600}
.cartbar #cb-total{padding:8px 16px;border-radius:999px;background:rgba(255,255,255,.14)}
@media (min-width:900px){
  .ogrid{grid-template-columns:repeat(4,minmax(0,1fr));gap:18px}
  .ocard .n{font-size:16px}
  .opage .osec{padding-top:38px}
  .cartbar{left:auto;right:32px;bottom:28px;width:340px}
  .has-cartbar{padding-bottom:0}
  .toast{bottom:96px}
}
@media (min-width:1200px){.ogrid{grid-template-columns:repeat(5,minmax(0,1fr))}}
/* phones: Starbucks-style menu. Category list with round photos, one category per screen, store + bag bar at the bottom */
.ocats,.ocat-head,.sbar{display:none}
@media (max-width:899px){
  .opage .chips,.cartbar,.obar .psum{display:none!important}
  .ocats{display:block;padding:4px var(--gut) 24px}
  .ocat{display:flex;align-items:center;gap:16px;width:100%;padding:10px 0;border:0;background:none;text-align:left;font:inherit;color:inherit;cursor:pointer}
  .ocat .ci{flex:none;width:72px;height:72px;border-radius:50%;overflow:hidden;background:#fff;box-shadow:inset 0 0 0 1px var(--line)}
  .ocat .ci img{width:100%;height:100%;object-fit:cover}
  .ocat b{display:block;font-size:18px;font-weight:500}
  .ocat small{display:block;font-size:13px;color:var(--muted)}
  .opage .omenu .osec{display:none}
  body[data-cat] .obar,body[data-cat] .ocats{display:none}
  body[data-cat] .opage .omenu .osec.on{display:block;padding-top:8px}
  body[data-cat] .osec.on h2{display:none}
  body[data-cat] .ocat-head{display:flex;align-items:center;gap:12px;position:sticky;top:calc(var(--hh) + env(safe-area-inset-top,0px));z-index:20;
    padding:10px var(--gut);background:rgba(246,242,230,.96);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);border-bottom:1px solid var(--line)}
  .ocat-head button{width:40px;height:40px;border-radius:50%;border:1px solid var(--line-2);background:var(--surface);font-size:18px;cursor:pointer;color:var(--ink)}
  .ocat-head b{font-size:22px;font-weight:600}
  .ogrid{column-gap:16px;row-gap:22px}
  .ocard{background:none;border:0;border-radius:0;overflow:visible;align-items:center;text-align:center}
  .ocard:hover{box-shadow:none}
  .ocard .ph{width:100%;max-width:150px;border-radius:50%;overflow:hidden;background:#fff;box-shadow:inset 0 0 0 1px var(--line)}
  .ocard{container-type:inline-size}
  .ocard .add{top:calc(min(100cqw,150px) - 40px);right:calc(50% - min(50cqw,75px) + 2px)}
  .ocard .qtyb{top:6px;left:calc(50% - min(50cqw,75px) + 2px)}
  .ocard .txt{padding:10px 4px 0;align-items:center}
  .ocard .n{font-size:15px}
  .ocard .p{padding-top:2px}
  .sbar{display:flex;align-items:center;gap:10px;position:fixed;left:0;right:0;bottom:calc(var(--tab) + var(--safe-b));z-index:35;height:60px;padding:0 var(--gut);
    background:var(--night);color:#fff}
  .sbar button{border:0;background:none;color:inherit;font:inherit;cursor:pointer}
  .sbar .st{flex:1;min-width:0;display:grid;grid-template-columns:minmax(0,auto) 18px;column-gap:6px;justify-content:start;align-items:center;text-align:left}
  .sbar .st small{grid-column:1/-1;font-size:12px;color:rgba(255,248,236,.7)}
  .sbar .st b{font-weight:500;font-size:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .sbar svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
  .sbar .bag{position:relative;width:46px;height:46px;display:grid;place-items:center}
  .sbar .bag svg{width:26px;height:26px;stroke-width:1.6}
  .sbar .bc{position:absolute;top:4px;right:2px;min-width:20px;height:20px;padding:0 5px;border-radius:999px;background:#fff;color:var(--night);font-size:12px;font-weight:700;display:grid;place-items:center}
  .sbar .bc[hidden]{display:none}
  .opage{padding-bottom:70px}
  .toast{bottom:calc(var(--tab) + var(--safe-b) + 72px)}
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
const want=new URLSearchParams(location.search).get('store');if(D.stores.some(s=>s.id===want))state.store=want;
const store=()=>D.stores.find(s=>s.id===state.store);
// Live menus come from each cafe's Clover through /api/menu. Until a cafe's keys are set (or on a plain static host),
// the request fails or answers live:false and the built-in demo menu stays.
const LIVE={};let live=null;
const DEMO={menu:$('.omenu').innerHTML,chips:$('.oside').innerHTML,items:ITEMS,note:$('.obar .demo').textContent};
const segs=document.querySelectorAll('.seg button');
const setStore=id=>{state.store=id;segs.forEach(b=>b.setAttribute('aria-pressed',b.dataset.store===id));render();return loadLive(id)};
segs.forEach(b=>b.addEventListener('click',()=>setStore(b.dataset.store)));
async function loadLive(id){
  let m=LIVE[id];
  if(m===undefined){try{const r=await fetch('/api/menu?store='+encodeURIComponent(id));m=r.ok?await r.json():null}catch{m=null}
    LIVE[id]=m&&m.live?m:null;m=LIVE[id]}
  if(id!==state.store)return;
  if(m!==live){live=m;m?showMenu(m):showDemo()}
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
  if(lost.length)toast(lost.length===1?`${lost[0]} isn't on this cafe's menu, so it was taken out`:`${lost.length} items aren't on this cafe's menu, so they were taken out`)}
// keep the bag through reloads and visits to other pages (this tab only)
const BAG='misree-bag';try{const b=JSON.parse(sessionStorage.getItem(BAG)||'null');if(b&&Array.isArray(b.cart))state.cart=b.cart}catch{}
const saveBag=()=>{try{sessionStorage.setItem(BAG,JSON.stringify({cart:state.view==='done'?[]:state.cart}))}catch{}};
const row=it=>`<button class="ocard${it.sm?'':' noph'}" type="button" data-add="${it.id}" aria-label="${esc(it.name)}, ${money(it.price)}"><span class="ph">${it.sm?`<img src="${it.sm}" alt="" loading="lazy" width="320" height="320">`:''}</span>`+
  `<span class="add" aria-hidden="true">+</span><span class="qtyb" hidden></span><span class="txt"><span class="n">${esc(it.name)}</span>${it.desc?`<small>${esc(it.desc)}</small>`:''}<span class="p">${money(it.price)}</span></span></button>`;
// Clover has no item photos, so match each item to our photo set by name: exact, then all words of a photo name, then a general keyword.
const PHOTO_KEYS=[[/kunaf.*shake|shake.*kunaf/,'dubai-kunafa-milkshake'],[/kunaf/,'dubai-kunafa-crepe'],[/marshm/,'marshmallow-crunch-crepe'],[/osmania/,'osmania-biscuits'],[/hot choc/,'hot-chocolate'],[/mojito/,'virgin-mojito'],[/irani/,'irani-chai'],[/kulfi/,'mango-kulfi'],[/falooda/,'falooda-kulfi'],[/taro/,'taro-milk-tea'],[/fruit tea|refresher|lemonade/,'peach-fruit-tea'],[/milk ?tea|boba|bubble/,'classic-milk-tea'],
  [/chai|karak/,'masala-chai'],[/coff?ee?\b|latte|cappuccino|espresso|mocha/,'coffee'],[/crepe/,'nutella-crepe'],[/bowl|acai/,'protein-bowl'],
  [/croissant|crossiant/,'butter-croissant'],[/bun|maska|toast/,'bun-maska']];
function photoFor(name){name=name.replace(/crossiant/gi,'croissant');const s=slug(name);if(D.photos.includes(s))return s;const w=new Set(s.split('-'));
  const hit=D.photos.filter(p=>p.split('-').every(x=>w.has(x))).sort((a,b)=>b.length-a.length)[0];if(hit)return hit;
  const n=name.toLowerCase();const k=PHOTO_KEYS.find(([re])=>re.test(n));return k&&D.photos.includes(k[1])?k[1]:null}
function showMenu(m){
  ITEMS=new Map();let secs='',chips='';
  m.categories.forEach(c=>{const sid='o-'+slug(c.name||c.id);chips+=`<a href="#${sid}">${esc(c.name)}</a>`;
    secs+=`<section class="osec" id="${sid}" data-sec><h2>${esc(c.name)}</h2><div class="ogrid">${c.items.map(i=>{const ph=photoFor(i.name);
      const it={id:i.id,name:i.name,price:i.price/100,desc:i.desc,img:ph&&'assets/img/'+ph+'.jpg',sm:ph&&'assets/img/sm/'+ph+'.jpg',
        opts:i.opts.map(g=>({...g,mods:g.mods.map(x=>({...x,price:x.price/100}))}))};ITEMS.set(it.id,it);return row(it)}).join('')}</div></section>`});
  $('.omenu').innerHTML=secs;document.querySelectorAll('.chips .wrap, .oside').forEach(n=>n.innerHTML=chips);
  const note=$('.obar .demo');note.hidden=m.env==='production';note.textContent='Test mode. Orders go to a Clover test store and no real card is charged.';armSpy()}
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
const slotsEl=$('#slots'),closedEl=$('#closedmsg');let slot=null,slotList=[];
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
  if(slot&&!list.some(s=>same(s,slot)))slot=null;if(!state.closed)slot=slot||list[0]||null;
  const key=JSON.stringify(list);
  if(key!==slotsEl.dataset.k){const x=slotsEl.scrollLeft;slotsEl.dataset.k=key;slotList=list;
    slotsEl.innerHTML=list.map((s,i)=>`<button type="button" role="radio" data-i="${i}">${s.min==null?'<b>ASAP</b><small>~15 min</small>':`<b>${clock(s.min).slice(0,-3)}</b><small>${clock(s.min).slice(-2)}</small>`}</button>`).join('');slotsEl.scrollLeft=x}
  slotsEl.querySelectorAll('[data-i]').forEach(b=>b.setAttribute('aria-checked',!!same(slotList[b.dataset.i],slot)));
  $('#pt-l').textContent=state.closed&&list.length?'Order ahead for '+list[0].word.toLowerCase().replace(/^(mon|tue|wed|thu|fri|sat|sun)$/,m=>DAYN.find(d=>d.toLowerCase().startsWith(m))):'Pickup time';
  slotsEl.hidden=!list.length;closedEl.hidden=!state.closed;closedEl.textContent=state.closed?(list.length?state.closed+' Pick a time above to order ahead.':state.closed):''}
slotsEl.addEventListener('click',e=>{const b=e.target.closest('[data-i]');if(!b)return;slot=slotList[b.dataset.i];state.askAhead=false;render()});
setInterval(render,60000);
const pickText=()=>slot&&slot.sched?slot.label:state.closed?'Closed now':!slot||slot.min==null?'ASAP (~15 min)':slot.label;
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
  state.view='cart';closeItem();render();toast(cur.name+' added')});
// cart
const cart=$('#cart'),scrim=$('#scrim'),bar=$('#cartbar');
const cartOpen=()=>cart.classList.contains('open');
const openCart=()=>{cart.classList.add('open');scrim.hidden=false;document.body.style.overflow='hidden';cart.querySelector('.x').focus()};
const closeCart=()=>{cart.classList.remove('open');scrim.hidden=true;document.body.style.overflow='';bar.focus()};
// pickup details: a summary row that opens a bottom sheet on phones
const pick=$('#pick'),pickOpen=()=>pick.classList.contains('open');
const openPick=()=>{pick.classList.add('open');scrim.hidden=false;document.body.style.overflow='hidden';pick.querySelector('[aria-pressed=true]')?.focus()};
const closePick=()=>{pick.classList.remove('open');if(!cartOpen()){scrim.hidden=true;document.body.style.overflow=''}if(pick.dataset.o){delete pick.dataset.o;$('#psum').focus()}};
$('#psum').addEventListener('click',()=>{pick.dataset.o=1;openPick()});$('#pdone').addEventListener('click',closePick);
const pickup=()=>!slot||slot.min==null?'ASAP':slot.label;
function syncPick(){buildSlots();const s=store();$('#ps-store').textContent='Pickup at '+s.name;$('#ps-meta').textContent=s.line1+' · '+pickText()}
bar.addEventListener('click',openCart);scrim.addEventListener('click',()=>pickOpen()?closePick():closeCart());cart.querySelector('.x').addEventListener('click',closeCart);
addEventListener('keydown',e=>{if(e.key!=='Escape')return;if(!sheet.hidden)closeItem();else if(pickOpen())closePick();else if(cartOpen())closeCart()});
const totals=()=>{const sub=state.cart.reduce((s,l)=>s+l.unit*l.qty,0);const tax=Math.round(sub*store().tax*100)/100;return{sub,tax,total:sub+tax,count:state.cart.reduce((s,l)=>s+l.qty,0)}};
const sumHtml=(sub,tax,total,label)=>`<div class="sum"><span>Subtotal</span><span>${money(sub)}</span><span>${label}</span><span>${money(tax)}</span><b>Total</b><b>${money(total)}</b></div>`;
// what the server needs to rebuild the order in Clover; prices are never sent, Clover prices it
const wire=()=>state.cart.map(l=>({itemId:l.id,qty:l.qty,modIds:l.mods.map(m=>m.id).filter(Boolean),note:l.note}));
// Clover's exact tax and total for the checkout screen
async function quote(){const k=JSON.stringify([state.store,wire()]);if(state.qk===k)return;state.qk=k;
  try{const r=await fetch('/api/quote',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({store:state.store,lines:wire()})});const q=await r.json();
    if(!r.ok||q.total==null||state.qk!==k)return;const el=$('#c-foot .sum');if(el)el.outerHTML=sumHtml(q.subtotal/100,q.tax/100,q.total/100,'Tax');
    const b=$('#c-place');if(b)b.textContent='Place order · '+money(q.total/100)}catch{}}
// Clover's card fields: the card number goes straight from these frames to Clover, never through our server
let CL=null;
const loadSdk=src=>new Promise((ok,no)=>{if(window.Clover)return ok();const t=document.createElement('script');t.src=src;t.onload=ok;t.onerror=no;document.head.append(t)});
async function mountCard(p){try{await loadSdk(p.sdk);if(!CL||CL.key!==p.key)CL={key:p.key,c:new Clover(p.key,{merchantId:p.merchantId})};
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
    const mv=()=>{const f=document.querySelector('body>.clover-footer'),c=$('.payc');if(f&&c)c.append(f);return !!f};if(!mv())setTimeout(mv,800)}
  catch{payErr("The card form didn't load. Please refresh the page and try again.")}}
// one short line under the card boxes for whichever field Clover says is wrong
function cardHint(ev){const h=$('#cc-hint');if(!h||!ev)return;const bad=Object.values(ev).find(r=>r&&r.touched&&r.error);h.textContent=bad?bad.error:'';h.hidden=!bad}
const payErr=m=>{const e=$('#cc-err');if(e){e.textContent=m;e.hidden=!m;if(m)e.scrollIntoView({block:'nearest'})}};
async function placeLive(f,btn){
  const label=btn.textContent;btn.disabled=true;btn.textContent='Placing order…';payErr('');
  try{buildSlots();if(state.closed&&!(slot&&slot.sched))throw new Error(state.closed);
    if(!CL)throw new Error("The card form didn't load. Please refresh the page and try again.");
    const t=await CL.c.createToken();const errs=Object.values(t.errors||{}).filter(Boolean);if(errs.length||!t.token)throw new Error(errs[0]||'Please check your card details.');
    const r=await fetch('/api/order',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({store:state.store,lines:wire(),name:f.name.value.trim(),phone:f.phone.value.trim(),pickup:pickup(),pickupMin:slot?slot.min:null,pickupDay:slot&&slot.sched?slot.k:0,token:t.token})});
    const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.error||'Something went wrong. You have not been charged.');
    state.no=j.number;state.paid=j.total!=null?j.total/100:null;state.real=true;state.name=f.name.value.trim();
    state.time=readyText();state.view='done';render();cart.scrollIntoView({block:'nearest'})}
  catch(e){payErr(e.message);btn.disabled=false;btn.textContent=label}}
function render(){saveBag();
  const t=totals(),body=$('#c-body'),foot=$('#c-foot'),s=store();syncPick();
  document.querySelectorAll('[data-add]').forEach(b=>{const n=state.cart.filter(l=>l.id===b.dataset.add).reduce((a,l)=>a+l.qty,0);const q=b.querySelector('.qtyb');q.hidden=!n;q.textContent=n});
  bar.hidden=!t.count||state.view==='done';document.body.classList.toggle('has-cartbar',!bar.hidden);
  $('#cb-count').textContent=t.count+(t.count===1?' item':' items');$('#cb-total').textContent=money(t.total);
  $('#c-title').textContent=state.view==='checkout'?'Checkout':state.view==='done'?'Order placed':'Your order';
  if(state.view==='done'){body.innerHTML=`<div class="done"><div class="tick" aria-hidden="true">✓</div><h3>Thanks, ${esc(state.name)}!</h3>
    <p class="muted">Order #${esc(state.no)} for pickup at Misree Chai ${s.name}, ${s.line1}. Ready ${esc(state.time)}.</p>
    <p class="muted small" style="margin-top:12px">${state.real?`It's been sent to the cafe.${state.paid!=null?' Total charged: '+money(state.paid)+'.':''}`:'This is a demo, so no order was sent and no card was charged.'}</p></div>`;
    foot.innerHTML='<button class="btn block" type="button" id="c-new">Start a new order</button>';
    $('#c-new').onclick=()=>{state.cart=[];state.view='cart';state.real=false;state.qk=null;render();if(cartOpen())closeCart()};return}
  if(!state.cart.length){body.innerHTML='<p class="empty">Your bag is empty.<br>Tap any item to add it.</p>';foot.innerHTML='';state.view='cart';return}
  if(state.view==='checkout'){
    const pay=live&&live.pay;
    const box=pay?`<div class="payc"><div class="hd">Payment</div>
      <label class="field">Card number<div class="ccf" id="cc-num"></div></label>
      <div class="rowx"><label class="field">Expiry<div class="ccf" id="cc-date"></div></label><label class="field">CVV<div class="ccf" id="cc-cvv"></div></label><label class="field">ZIP<div class="ccf" id="cc-zip"></div></label></div>
      <p class="hint" id="cc-hint" hidden></p><p class="err" id="cc-err" hidden role="alert"></p></div>`
      :live?`<div class="paybox">Online payment for this cafe isn't switched on yet.</div>`
      :`<div class="paybox">Payment (demo, nothing is charged)<input aria-label="Card number" inputmode="numeric" placeholder="Card number" style="margin-top:8px"><div class="rowx"><input aria-label="Expiry" placeholder="MM / YY" inputmode="numeric"><input aria-label="CVC" placeholder="CVC" inputmode="numeric"></div></div>`;
    body.innerHTML=`<button class="back" type="button" id="c-back">← Back to order</button>
    <p class="muted small" style="margin-bottom:14px">Pickup at <b style="color:var(--ink);font-weight:500">${s.name}</b>, ${s.line1} · ${esc(pickText())}</p>
    <form class="form" id="c-form" novalidate><label class="field">Name<input name="name" autocomplete="given-name" required placeholder="Your name"></label>
    <label class="field">Phone, for a text when it's ready<input name="phone" type="tel" autocomplete="tel" inputmode="tel" placeholder="(555) 555-0123"></label>${box}</form>`;
    foot.innerHTML=sumHtml(t.sub,t.tax,t.total,'Est. tax')+`<button class="btn block" type="submit" form="c-form" id="c-place"${live&&!pay?' disabled':''}>Place order · ${money(t.total)}</button>`;
    $('#c-back').onclick=()=>{state.view='cart';render()};
    if(pay)mountCard(pay);if(live){state.qk=null;quote()}
    $('#c-form').addEventListener('submit',e=>{e.preventDefault();const f=e.target,n=f.name;if(!n.value.trim()){n.focus();n.style.borderColor='#b3261e';return}
      if(pay)return placeLive(f,$('#c-place'));
      state.name=n.value.trim();state.no=1000+Math.floor(Math.random()*9000);state.time=readyText();state.view='done';render();
      cart.scrollIntoView({block:'nearest'})});return}
  body.innerHTML=state.cart.map((l,i)=>{const it=ITEMS.get(l.id);const extra=[...l.names.map(esc),l.note&&('“'+esc(l.note)+'”')].filter(Boolean).join(' · ');
    return `<div class="cline"><b>${esc(it.name)}</b><span>${money(l.unit*l.qty)}</span>${extra?`<small>${extra}</small>`:''}${l.needs?`<button class="redo" type="button" data-redo="${i}">Choose options for this cafe</button>`:''}
    <div class="step" style="grid-column:1"><button type="button" aria-label="Remove one" data-dec="${i}">${l.qty>1?'−':'×'}</button><span>${l.qty}</span><button type="button" aria-label="Add one" data-inc="${i}">+</button></div></div>`}).join('');
  foot.innerHTML=sumHtml(t.sub,t.tax,t.total,'Est. tax')+`<button class="btn block" type="button" id="c-go">Checkout</button>`;
  body.querySelectorAll('[data-inc]').forEach(b=>b.onclick=()=>{state.cart[b.dataset.inc].qty++;render()});
  body.querySelectorAll('[data-dec]').forEach(b=>b.onclick=()=>{const l=state.cart[b.dataset.dec];if(--l.qty<1)state.cart.splice(b.dataset.dec,1);render();if(!state.cart.length&&cartOpen())closeCart()});
  body.querySelectorAll('[data-redo]').forEach(b=>b.onclick=()=>{const l=state.cart[b.dataset.redo];state.cart.splice(b.dataset.redo,1);render();if(cartOpen())closeCart();openItem(l.id);qty=l.qty;$('#s-note').value=l.note||'';
    cur.opts.forEach((g,gi)=>g.mods.forEach((m,mi)=>{if(l.mods.includes(m))sheet.querySelector(`[name=o${gi}][value="${mi}"]`).checked=true}));sync()});
  const g=$('#c-go');
  if(state.closed&&slot&&slot.sched)g.insertAdjacentHTML('beforebegin',`<p class="schednote">Scheduled for pickup ${esc(readyText())}. <button type="button" class="linkbtn" data-ahead>Change</button></p>`);
  else if(state.closed&&state.askAhead)g.outerHTML=`<div class="closedbox" role="alert"><p>${esc(state.closed)}</p>${slotList.length?`<button class="btn block" type="button" data-ahead>Schedule ahead</button>`:''}</div>`;
  foot.querySelectorAll('[data-ahead]').forEach(b=>b.onclick=()=>{if(cartOpen())closeCart();pick.dataset.o=1;openPick()});
  if(!$('#c-go'))return;
  $('#c-go').onclick=()=>{if(state.closed&&!(slot&&slot.sched)){state.askAhead=true;return render()}if(state.cart.some(l=>l.needs))return toast('Choose options for the marked item first');state.view='checkout';render()};
}
function esc(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
let tt;function toast(m){const el=$('#toast');el.textContent=m;el.hidden=false;clearTimeout(tt);tt=setTimeout(()=>el.hidden=true,1600)}
// order.html?item=<name> (from the Menu page) opens that item's options once the menu is in
function openWanted(){const q=new URLSearchParams(location.search),w=q.get('item');if(!w)return;q.delete('item');
  history.replaceState(null,'',location.pathname+(q.size?'?'+q:''));const s=slug(w),all=[...ITEMS.values()];
  const it=all.find(i=>slug(i.name)===s)||all.find(i=>{const iw=new Set(slug(i.name).split('-'));return s.split('-').every(x=>iw.has(x))});if(!it)return;
  const b=document.querySelector(`[data-add="${CSS.escape(it.id)}"]`);b&&b.scrollIntoView({block:'center'});openItem(it.id,b)}
setStore(state.store).then(openWanted,openWanted);
// preselect the closest cafe, unless the link already chose one
const rad=x=>x*Math.PI/180,dist=(a,b,c,d)=>Math.sin(rad(c-a)/2)**2+Math.cos(rad(a))*Math.cos(rad(c))*Math.sin(rad(d-b)/2)**2;
if(!want&&navigator.geolocation)navigator.geolocation.getCurrentPosition(p=>{const {latitude:a,longitude:b}=p.coords;
  const n=[...D.stores].sort((x,y)=>dist(a,b,x.lat,x.lng)-dist(a,b,y.lat,y.lng))[0];
  segs.forEach(x=>x.classList.toggle('is-near',x.dataset.store===n.id));if(n.id!==state.store)setStore(n.id)},()=>{},{timeout:10000,maximumAge:600000});
// phones: a list of categories with round photos; tap one to see its items; store + bag bar at the bottom
{const PH=matchMedia('(max-width:899px)'),menu=$('.omenu'),cats=$('#ocats'),head=$('#ocat-head'),sbar=$('#sbar');
 const secs=()=>[...menu.querySelectorAll('.osec')];
 function list(){cats.innerHTML=secs().map(s=>{const im=s.querySelector('.ocard img'),n=s.querySelectorAll('.ocard').length;
   return `<button type="button" class="ocat" data-cat="${s.id}"><span class="ci">${im?`<img src="${im.getAttribute('src')}" alt="" loading="lazy">`:''}</span><span><b>${esc(s.querySelector('h2').textContent)}</b><small>${n} item${n==1?'':'s'}</small></span></button>`}).join('');
   const cur=document.body.dataset.cat;if(cur&&!document.getElementById(cur))close(true)}
 function open(id,push){const s=document.getElementById(id);if(!s)return;document.body.dataset.cat=id;secs().forEach(x=>x.classList.toggle('on',x===s));
   head.querySelector('b').textContent=s.querySelector('h2').textContent;if(push)history.pushState({cat:id},'','#'+id);scrollTo(0,0)}
 function close(quiet){delete document.body.dataset.cat;secs().forEach(x=>x.classList.remove('on'));if(!quiet)scrollTo(0,0)}
 cats.addEventListener('click',e=>{const b=e.target.closest('[data-cat]');if(b)open(b.dataset.cat,true)});
 head.querySelector('button').addEventListener('click',()=>history.state&&history.state.cat?history.back():(history.replaceState(null,'',location.pathname+location.search),close()));
 addEventListener('popstate',()=>{const id=location.hash.slice(1);id&&PH.matches&&document.getElementById(id)?open(id):close()});
 new MutationObserver(list).observe(menu,{childList:true});list();
 if(PH.matches&&location.hash.length>1)open(location.hash.slice(1));
 // keep the bottom bar's store name and bag count in step with the page
 const sync=()=>{sbar.querySelector('b').textContent=store().name;sbar.querySelector('small').textContent='Pickup · '+pickText();const t=$('#cb-count').textContent.match(/\d+/);const c=sbar.querySelector('.bc');c.textContent=t?t[0]:'';c.hidden=!t||$('#cartbar').hidden};
 new MutationObserver(sync).observe($('#psum'),{childList:true,characterData:true,subtree:true});new MutationObserver(sync).observe($('#cartbar'),{attributes:true,childList:true,subtree:true,characterData:true});sync();
 sbar.querySelector('.st').addEventListener('click',()=>$('#psum').click());sbar.querySelector('.bag').addEventListener('click',()=>$('#cartbar').click())}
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
    "visit": '<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
}
PIN = '<svg viewBox="0 0 24 24" aria-hidden="true">' + ICONS["visit"] + '</svg>'
NAV = [("home", "Home", "index.html"), ("order", "Menu", "order.html"),
       ("rewards", "Rewards", "rewards.html"), ("visit", "Visit", "visit.html")]

def header(current="home", over=False):
    cur = lambda k: ' aria-current="page"' if k == current else ""
    links = "".join(f'<a href="{h}"{cur(k)}>{"Join our Rewards Program" if k == "rewards" else t}</a>' for k, t, h in NAV)
    tabs = "".join(f'<a href="{h}"{cur(k)}><svg viewBox="0 0 24 24" aria-hidden="true">{ICONS["menu" if k == "order" else k]}</svg>{t}</a>' for k, t, h in NAV)
    return (f'<header class="top{" over" if over else ""}"><div class="wrap"><a class="brand" href="index.html" aria-label="Misree Chai home"><img class="wm" src="assets/img/art/wordmark.png" alt="Misree Chai" width="404" height="219"></a>'
            f'<nav class="nav" aria-label="Main">{links}</nav>{"" if current == "order" else '<a class="btn" href="order.html">Order Online</a>'}</div></header>'
            f'<nav class="tabbar" aria-label="Main">{tabs}</nav>')

def footer():
    return (f'<footer><div class="wrap"><a class="brand" href="index.html" aria-label="Misree Chai home"><img class="wm" src="assets/img/art/wordmark-light.png" alt="Misree Chai" width="404" height="219" loading="lazy"></a>'
            f'<nav aria-label="More"><a href="order.html">Menu &amp; order</a><a href="rewards.html">Rewards</a><a href="visit.html">Visit</a>'
            f'<a href="{INSTA}" target="_blank" rel="noopener">Instagram</a><a href="{DOORDASH}" target="_blank" rel="noopener">DoorDash</a><a href="{UBER}" target="_blank" rel="noopener">Uber Eats</a></nav>'
            f'<p>Jersey City &amp; Jackson Heights. Prices are from the cafe\'s in-store menu and may change. Photos are styled representations.</p></div></footer>')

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
<p class="lede">Chai house and crepe bar in Jersey City and Jackson Heights.</p>
<div class="ctas"><a class="btn" href="order.html">Order pickup</a><a class="btn ghost" href="visit.html">Find a cafe</a></div></div></section>
<section class="sec-pad"><div class="wrap"><div class="panel"><div class="shead"><h2>Most popular</h2><a href="order.html">Full menu</a></div>
<div class="rail pops">{pops}</div></div></div></section>
<section class="sec-pad" style="padding-top:0"><div class="wrap"><div class="panel intro"><p class="eyebrow">Welcome</p>
<h2>Spiced chai, kulfi milk teas, warm crepes and acai bowls</h2>
<p>Made fresh at both cafes, for here or to go.</p>
<div class="tiles">{tiles}</div></div></div></section>
<section class="sec-pad" style="padding-top:0"><div class="wrap"><div class="promo"><div><h2>Skip the line</h2>
<p>Order ahead for pickup, or join our <a href="rewards.html">Rewards Program</a> to earn on every visit.</p></div><a class="btn" href="order.html">Start an order</a></div></div></section>
<section class="sec-pad" style="padding-top:0"><div class="wrap"><div class="panel"><div class="shead"><h2>Visit us</h2><a href="visit.html">Map</a></div>{loc_plain()}</div></div></section>
</main>{footer()}'''
    return page("Misree Chai", "Misree Chai: chai, kulfi milk tea, crepes and bowls in Jersey City and Jackson Heights. Order online for pickup.", body, True)

MENU_BANNERS = {"drinks": "milk-tea-pour", "crepes": "ferrero-crepe", "bowls": "nutella-acai-bowl", "bakery": "bun-maska-banner"}

def item_row(n, p, im, d, attrs, add=False):
    pic = f'<img src="{sm(im)}" alt="" loading="lazy" width="320" height="320">' if im else ""
    extra = '<span class="add" aria-hidden="true">+</span><span class="qtyb" hidden></span>' if add else ""
    return (f'<button class="ocard{"" if im else " noph"}" type="button" {attrs}><span class="ph">{pic}</span>{extra}'
            f'<span class="txt"><span class="n">{n}</span>{f"<small>{d}</small>" if d else ""}<span class="p">${p}</span></span></button>')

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
    stores = [dict(id=L["id"], name=L["name"], line1=L["line1"], tax=L["tax"], lat=L["lat"], lng=L["lng"], hours=HOURS.get(L["id"])) for L in LOCATIONS]
    photos = sorted({t[2] for c in CATS for t in items_of(c) if t[2]})
    data = json.dumps(dict(items=items, stores=stores, photos=photos)).replace("</", "<\\/")
    seg = "".join(f'<button type="button" data-store="{L["id"]}" aria-pressed="false"><b>{L["name"]}</b><span>{L["line1"]}</span></button>' for L in LOCATIONS)
    chips = "".join(f'<a href="#o-{c["slug"]}">{c["name"]}</a>' for c in CATS)
    body = f'''{header("order")}<main class="opage">
<section class="obar"><div class="wrap"><div><h1>Menu</h1><p class="tag">Chai, milk tea, crepes and bowls, made fresh for pickup.</p><p class="demo">Demo preview. Orders aren't sent to the cafe and no card is charged.</p>
</div><button class="psum" id="psum" type="button" aria-haspopup="dialog">{PIN}<span><b id="ps-store"></b><span id="ps-meta"></span></span><em>Change</em></button>
<div class="ocontrols" id="pick" role="dialog" aria-label="Pickup details"><h3 class="phd">Pickup details</h3>
<div><span class="lbl">Pick up from</span><div class="seg" role="group" aria-label="Pickup location">{seg}</div></div>
<div class="pt"><span class="lbl" id="pt-l">Pickup time</span><div class="slots" id="slots" role="radiogroup" aria-labelledby="pt-l"></div><p class="closedmsg" id="closedmsg" hidden></p></div>
<button class="btn block" id="pdone" type="button">Done</button></div></div></section>
<div class="ocats" id="ocats"></div><div class="ocat-head" id="ocat-head"><button type="button" aria-label="Back to all categories">&larr;</button><b></b></div>
<nav class="chips" aria-label="Order sections"><div class="wrap">{chips}</div></nav>
<div class="wrap olayout"><nav class="oside" aria-label="Menu sections">{chips}</nav><div class="omenu">{secs}</div>
<aside class="cart" id="cart" aria-label="Your order"><header><h2 id="c-title">Your order</h2><button class="x" type="button" aria-label="Close order">✕</button></header>
<div class="body" id="c-body"></div><div class="foot" id="c-foot"></div></aside></div></main>
<div class="scrim" id="scrim" hidden></div>
<button class="cartbar" id="cartbar" type="button" hidden><span class="ct" id="cb-count"></span><span>View order</span><span id="cb-total"></span></button>
<div class="sheet" id="sheet" hidden role="dialog" aria-modal="true" aria-labelledby="s-name"><div class="box"><button class="close" type="button" aria-label="Close">✕</button><img src="" alt="">
<div class="in"><h3 id="s-name"></h3><p class="price" id="s-price"></p><p class="desc" id="s-desc"></p><div id="s-opts"></div>
<label class="field" style="margin-top:20px">Special instructions<textarea id="s-note" rows="2" placeholder="Optional"></textarea></label></div>
<div class="bar"><div class="step"><button type="button" id="s-minus" aria-label="Fewer">−</button><span id="s-qty">1</span><button type="button" id="s-plus" aria-label="More">+</button></div>
<button class="btn" type="button" id="s-add">Add to order</button></div></div></div>
<div id="toast" class="toast" hidden role="status"></div>
<div class="sbar" id="sbar"><button type="button" class="st"><small>Pickup store</small><b></b><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button><button type="button" class="bag" aria-label="Your order"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 8h14l-1 12H6zM9 8V6a3 3 0 016 0v2"/></svg><span class="bc" hidden></span></button></div>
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
for name, fn in [("index.html", build_index), ("menu.html", build_menu_redirect), ("order.html", build_order), ("visit.html", build_visit), ("rewards.html", build_rewards)]:
    with open(os.path.join(OUT, name), "w") as fh:
        fh.write(fn())
print("built", OUT)
