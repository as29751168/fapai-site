"""每週法拍得標記錄（2026-12-07）：/results、/results/<週一日期>、/results/<縣市>
資料：上架助手/data/得標記錄/*.csv（透明房訊，weekly_results.py 產出）→ data/win_records.json 累積保留，舊的不刪。
- 「未列入原因」有字的不列；不放得標人、債務人、法院案號；不寫出價建議
- 點交只寫透明房訊「點交否」欄明寫的點交／不點交；「詳如備註」「部份點交」不顯示
- 配到已結束物件頁：完整地址（含樓層、之號、逗號）一字不差，而且開標日相同才算（漏洞 63：同棟不同戶不能混）
"""
import csv, datetime, glob, json, os, re

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "上架助手", "data", "得標記錄")
OUT = "data/win_records.json"
SURE = {"有點交": "點交", "依現況點交": "點交", "點交": "點交", "不點交": "不點交"}
ROUND = {"第四拍": "最後一拍"}


def load():
    """讀累積檔，再用本機 CSV 更新（同一案號＋日期覆蓋；改成不列入的就拿掉）"""
    try: R = {r["id"]: r for r in json.load(open(OUT, encoding="utf-8"))}
    except (FileNotFoundError, ValueError): R = {}
    try: C = json.load(open(os.path.join(SRC, "詳文快取.json"), encoding="utf-8"))
    except (FileNotFoundError, ValueError): C = {}
    num = lambda s: float(s) if str(s or "").strip() else None
    for f in sorted(glob.glob(os.path.join(SRC, "得標記錄_*.csv"))):
        for r in csv.DictReader(open(f, encoding="utf-8-sig")):
            m = re.search(r"m_1_db1=(\w+)&no=(\d+)", r["詳文網址"])
            if not m: continue
            k = f'{r["日期"]}-{m.group(1)[:3]}-{m.group(2)}'
            if r["未列入原因"].strip() or not r["地址"] or not num(r["得標(萬)"]) or not num(r["底價(萬)"]): R.pop(k, None); continue
            d = C.get("|".join(m.groups())) or {}
            comm = re.sub(r"[（(].*$", "", d.get("community") or "").strip()
            R[k] = {"id": k, "date": r["日期"], "city": r["縣市"], "comm": comm if len(comm) >= 2 and comm != d.get("kind") else "", "kind": d.get("kind") or r["案名"],
                    "addr": r["地址"], "base": num(r["底價(萬)"]), "win": num(r["得標(萬)"]), "n": int(num(r["標數"]) or 0), "round": r["拍次"],
                    "ping": num(r["建坪"]), "unit": num(r["建坪單價(萬/坪)"]), "dv": SURE.get(d.get("deliver_raw", ""), "")}
    out = sorted(R.values(), key=lambda r: (r["date"], r["id"]))
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    return out


def ukey(a): return re.sub(r"\s", "", str(a or "")).replace("臺", "台").replace("之", "-").replace("、", ",").replace("，", ",")
def roc(d): y, m, dd = (int(t) for t in d.split("-")); return f"{y - 1911}/{m}/{dd}"
def wan(v): return f"{v:,.2f}".rstrip("0").rstrip(".") + " 萬"
def up(r):
    d = round(r["win"] - r["base"], 2)
    return f"比底價高 {wan(d)}（{d / r['base'] * 100:.1f}%）" if d > 0 else "底價得標"
def week(d):
    x = datetime.date.fromisoformat(d); return x - datetime.timedelta(days=x.weekday())
def wname(w):
    f = w + datetime.timedelta(days=4); return f"{w.year}/{w.month}/{w.day}～{f.month}/{f.day}"
def district(r):
    m = re.match(r"(..)[縣市](.{1,3}?[區鄉鎮市])", r["addr"]); return m.group(1) + m.group(2) if m else ""
def dname(r): d = district(r); return d + "區" if d[2:] in ("平鎮", "前鎮", "左鎮") else d   # 網站舊區名沒有「區」，網址不改，只補顯示

R = []
def for_gone(v):
    """已結束物件 → 得標記錄；門牌含樓層要完全相同，開標日也要相同"""
    k = ukey(v.get("full"))
    d = re.sub(r"/0", "/", v.get("date", ""))
    return next((r for r in R if len(k) >= 8 and ukey(r["addr"]) == k and roc(r["date"]) == d), None)
def for_comm(name, areas): return [r for r in R if r["comm"] == name and district(r) in areas]

CSS = ("<style>.rs{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:12px;margin:12px 0 22px}.rs>div{border:1px solid #d9d3c5;border-radius:10px;background:#fff;padding:14px;display:flex;flex-direction:column;gap:5px}"
       ".rs h3{margin:0;font-size:18px;line-height:1.4}.rs p{margin:0;font-size:15px;line-height:1.6}.rs .w{font-size:22px;font-weight:800;color:#b3261e}.rs .a{display:flex;flex-wrap:wrap;gap:4px 18px;margin-top:auto}.rs .a a{display:inline-flex;align-items:center;min-height:44px;font-size:15px}.rs .lbh{display:none}</style>")


def pages(B):
    e, page, card, SITE, NAME, slug = B["e"], B["page"], B["card"], B["SITE"], B["NAME"], B["slug"]
    ITEMS, CITIES, live = B["ITEMS"], B["CITIES"], B["live"]
    G = B["community_groups"]()
    areas = {B["area_of"](x) for x in ITEMS if live(x)}
    def city(r): return next(c for c in CITIES if c[0] != "greater-taipei" and r["city"][:2] in c[2])
    def more(r):
        k = f'{r["city"][:2]}-{B["_safe"](r["comm"])}' if r["comm"] else ""
        g = G.get(k)
        if g and any(B["area_of"](x) == district(r) for x in g["cur"]): return f"/c/{slug(k)}", f'看{r["comm"]}待拍物件'
        if district(r) in areas: return f"/area/{slug(district(r))}", f"看{dname(r)}待拍物件"
        c = city(r); return "/" + c[0], f"看{c[3]}"
    def row(r):
        u, t = more(r); nm = r["comm"] or dname(r) + r["kind"]
        sub = B["line_btn"]("同社區下次開拍通知我", f'訂閱 {r["comm"]}', "sub-comm", "") if r["comm"] else B["line_btn"]("同區下次開拍通知我", f"訂閱 {district(r)}", "sub-area", "")
        facts = [ROUND.get(r["round"], r["round"]), f'{r["n"]} 人投標' if r["n"] else "", f'建坪 {r["ping"]:g} 坪' if r["ping"] else "", f'每坪約 {r["unit"]:g} 萬' if r["unit"] else "", r["dv"]]
        return (f'<div data-id="{e(r["id"])}"><h3>{e(nm)}</h3><p>{e(r["addr"])}</p><p class="w">得標 {wan(r["win"])}</p><p>底價 {wan(r["base"])}，{up(r)}</p>'
                f'<p>{e("｜".join(filter(None, facts)))}</p><p>{int(r["date"][5:7])}/{int(r["date"][8:])} 開標</p><div class="a"><a href="{u}">{e(t)}</a>{sub}</div></div>')
    def grid(xs): return '<div class="rs">' + "".join(row(r) for r in xs) + "</div>"
    weeks = sorted({week(r["date"]) for r in R}, reverse=True)
    cs = [c for c in CITIES if c[0] != "greater-taipei" and any(city(r) == c for r in R)]
    wl = "".join(f'<a href="/results/{w:%Y%m%d}">{wname(w)}（{sum(week(r["date"]) == w for r in R)}）</a>' for w in weeks)
    cl = "".join(f'<a href="/results/{c[0]}">{e(c[1])}得標記錄（{sum(city(r) == c for r in R)}）</a>' for c in cs)
    nav = f'<section class="box areas"><h2>每週得標記錄</h2>{wl}</section><section class="box areas"><h2>各縣市得標記錄</h2>{cl}</section>'
    def make(path, h1, xs, groups, span):
        one = sum(r["n"] == 1 for r in xs); places = "、".join(dict.fromkeys(r["city"] for r in xs))
        intro = f"{span}，{places}住宅類法拍屋得標 {len(xs)} 件，其中 {one} 件只有 1 人投標。列出每件的底價、得標價、投標人數、拍次與每坪單價。"
        ds = {district(r) for r in xs}
        near = [x for x in sorted(ITEMS, key=lambda x: (not B["has_cover"](x), B["date_key"](x))) if live(x) and B["area_of"](x) in ds][:6]
        end = (f'<section class="box"><h2>同社區下次開拍，通知我</h2><p>加 LINE@ 傳社區名，有新的拍賣公告就通知您。</p>' + B["line_btn"]("同社區下次開拍通知我", "訂閱 （社區名）", "sub-comm") + "</section>")
        note = ('<p class="note" style="text-align:left">資料來源：透明房訊整理的法院拍賣公告與開標結果。' + e(f"資料期間：{span}。") + "只列有建物完整產權的住宅類得標案，不含土地、持分、廠房、債權人承受；不是本團隊的代標案件。"
                "每坪單價＝得標價÷建坪總坪數（含公設，有車位的可能含車位）。金額、拍次、點交以法院公告正本為準。</p>")
        body = (CSS + B["AB_CSS"] + '<nav class="bc"><a href="/">首頁</a> › ' + (f'<a href="/results">得標記錄</a> › {e(h1)}' if path != "/results" else "得標記錄") + f'</nav><h1>{e(h1)}（{len(xs)}件）</h1><p>{e(intro)}</p>'
                + "".join(f"<h2>{e(t)}（{len(g)}件）</h2>" + grid(g) for t, g in groups if g) + note
                + (f'<h2>同區還在待拍的物件</h2><div class="grid">{"".join(card(x) for x in near)}</div>' if near else "") + end + nav + B["contact_box"]())
        last = max(r["date"] for r in xs)
        ld = [B["ORG"], {"@context": "https://schema.org", "@type": "CollectionPage", "name": h1, "url": SITE + path, "description": intro, "inLanguage": "zh-TW", "dateModified": last},
              {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + p} for i, (n, p) in enumerate([("首頁", "/"), ("得標記錄", "/results")] + ([(h1, path)] if path != "/results" else []))]}]
        B["write"](f"site{path}.html", page(f"{h1}｜底價、得標價、投標人數｜{NAME}", intro[:150], path, body, ld, SITE + "/og.jpg").replace("</body>", B["AB_JS"] + "</body>", 1))
        return path, 0.7, last
    by_city = lambda xs: [(c, [r for r in xs if r["city"] == c]) for c in sorted({r["city"] for r in xs}, key=lambda c: ({"台北市": 0, "新北市": 1, "桃園市": 2}.get(c, 3), c))]
    by_week = lambda xs: [(wname(w), [r for r in xs if week(r["date"]) == w]) for w in weeks]
    span = lambda ws: wname(ws[-1]).split("～")[0] + "～" + (ws[0] + datetime.timedelta(days=4)).strftime("%Y/%m/%d").replace("/0", "/")
    urls = []
    if not R: return urls
    for w in weeks:
        xs = [r for r in R if week(r["date"]) == w]; urls.append(make(f"/results/{w:%Y%m%d}", f"法拍屋得標記錄 {wname(w)}", xs, by_city(xs), wname(w)))
    for c in cs:
        xs = [r for r in R if city(r) == c]; ws = [w for w in weeks if any(week(r["date"]) == w for r in xs)]
        urls.append(make(f"/results/{c[0]}", f"{c[1]}法拍屋得標記錄", xs, by_week(xs), span(ws) if len(ws) > 1 else wname(ws[0])))
    xs = [r for r in R if week(r["date"]) == weeks[0]]
    urls.append(make("/results", "最新一週法拍屋得標記錄", xs, by_city(xs), wname(weeks[0])))
    print("得標記錄", len(R), "件；週頁", len(weeks), "縣市頁", len(cs))
    return urls


def comm_box(e, name, areas):
    xs = sorted(for_comm(name, areas), key=lambda r: r["date"], reverse=True)
    if not xs: return ""
    tr = "".join(f'<tr><td>{roc(r["date"])}</td><td>{e(r["addr"])}</td><td>{wan(r["base"])}</td><td><b>{wan(r["win"])}</b></td><td>{str(r["n"]) + " 人" if r["n"] else ""}</td></tr>' for r in xs)
    return (f'<section class="box"><h2>{e(name)}法拍得標記錄</h2><div style="overflow-x:auto"><table class="tbl"><tr><th>開標日</th><th>地址</th><th>底價</th><th>得標價</th><th>投標</th></tr>{tr}</table></div>'
            '<p class="note" style="text-align:left">資料來源：透明房訊整理的法院開標結果，以法院公告為準。<a href="/results">看每週得標記錄</a></p></section>')
