"""每週法拍得標記錄（2026-12-07）：/results 一頁總表＋10 個社區結果（既有的已結束物件頁），不開薄頁
資料：上架助手/data/得標記錄/*.csv（透明房訊，weekly_results.py 產出）→ data/win_records.json 累積保留，舊的不刪。
- 「未列入原因」有字的不列；不放得標人、債務人、法院案號、投標人數（12/07 Anna）；不寫出價建議
- 點交只寫透明房訊「點交否」欄明寫的點交／不點交；「詳如備註」「部份點交」不顯示
- 配到已結束物件頁：完整地址（含樓層、之號、逗號）一字不差，而且開標日相同才算（漏洞 63：同棟不同戶不能混）
"""
import csv, datetime, glob, json, os, re

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "上架助手", "data", "得標記錄")
OUT = "data/win_records.json"
SURE = {"有點交": "點交", "依現況點交": "點交", "點交": "點交", "不點交": "不點交"}


ROUND = {"第四拍": "最後一拍"}   # 12/04、12/07 Anna：第四拍寫成最後一拍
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
                    "addr": r["地址"], "base": num(r["底價(萬)"]), "win": num(r["得標(萬)"]), "round": r["拍次"],
                    "ping": num(r["建坪"]), "unit": num(r["建坪單價(萬/坪)"]), "dv": SURE.get(d.get("deliver_raw", ""), "")}
    for r in R.values(): r.pop("n", None)
    out = sorted(R.values(), key=lambda r: (r["date"], r["id"]))
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    return out


def ukey(a): return re.sub(r"\s", "", str(a or "")).replace("臺", "台").replace("之", "-").replace("、", ",").replace("，", ",")
def roc(d): y, m, dd = (int(t) for t in d.split("-")); return f"{y - 1911}/{m}/{dd}"
def wan(v): return f"{v:,.2f}".rstrip("0").rstrip(".") + " 萬"
def up(r):
    d = round(r["win"] - r["base"], 2)
    return f"加價 {wan(d)}（{d / r['base'] * 100:.1f}%）" if d > 0 else "底價得標"
def district(r):
    m = re.match(r"(..)[縣市](.{1,3}?[區鄉鎮市])", r["addr"]); return m.group(1) + m.group(2) if m else ""
def dname(r): d = district(r); return d + "區" if d[2:] in ("平鎮", "前鎮", "左鎮") else d   # 網站舊區名沒有「區」，網址不改，只補顯示

R = []
def for_gone(k0, v):
    """已結束物件 → 得標記錄；門牌含樓層要完全相同，開標日也要相同"""
    k = ukey(v.get("full") or next((t.get("full") for t in SEEN.values() if t.get("twin") == k0 and t.get("date") == v.get("date")), ""))   # 舊紀錄沒存完整地址：用同一件的另一筆
    d = re.sub(r"/0", "/", v.get("date", ""))
    return next((r for r in R if len(k) >= 8 and ukey(r["addr"]) == k and roc(r["date"]) == d), None)
def for_comm(name, areas): return [r for r in R if r["comm"] == name and district(r) in areas]

import win_archive as WA
try: SEEN = json.load(open("data/seen.json", encoding="utf-8"))
except (FileNotFoundError, ValueError): SEEN = {}
try: PHOTO = json.load(open("data/win_photo.json", encoding="utf-8"))   # 逐張看過的實拍照 {HW: 網址}；海報、街景、司法院照不放
except (FileNotFoundError, ValueError): PHOTO = {}
try: HIST = json.load(open("data/win_hist.json", encoding="utf-8"))   # 透明房訊詳文的歷次拍賣（tools/win_parse.py）
except (FileNotFoundError, ValueError): HIST = {}
try: HIST.update(json.load(open("data/win_hist_extra.json", encoding="utf-8")))   # 12/08 人工補的歷次底價（win_parse 重跑不會蓋掉）
except (FileNotFoundError, ValueError): pass
RD, WI, PAGE = {}, {}, {}   # 歷次底價、最後一版資料、得標記錄 id → 已結束物件頁
def keep(items):
    PAGE.update({r["id"]: k for k, v in SEEN.items() if k.startswith("HW") and v.get("gone") and (r := for_gone(k, v))})
    a, b = WA.keep(items, set(PAGE.values())); RD.update(a); WI.update(b)

def rounds(k, r):
    """歷次底價：拍次往上、底價往下、最後一筆和得標記錄同一場才列，對不起來的不列"""
    h = HIST.get(k) or []
    if h and h[-1][3] == "得標" and h[-1][1] == roc(r["date"]) and abs(h[-1][2] - r["base"]) <= 1: return h
    q = sorted(((int(n), d, p) for n, (d, p) in RD.get(k, {}).items()), reverse=True)
    if not q or WA.day(q[0][1]) != datetime.date.fromisoformat(r["date"]) or abs(q[0][2] - r["base"]) > 1: return []
    out = [(q[0][0], q[0][1], r["base"], "得標")]
    for n, d, p in q[1:]:
        if n != out[-1][0] - 1 or WA.day(d) >= WA.day(out[-1][1]) or p <= out[-1][2]: break
        out.append((n, d, p, ""))
    return out[::-1]

def detail(B, k, r):
    e, h = B["e"], ""
    q = rounds(k, r)
    if q: h += '<h2>歷次拍賣底價</h2><table class="tbl"><tr><th>拍次</th><th>開標日</th><th>底價</th><th>結果</th></tr>' + "".join(f'<tr><td>{"最後一拍" if n == 4 else "第" + "一二三四五六七八九"[n - 1] + "拍"}</td><td>{e(d)}</td><td>{wan(p)}</td><td>{e(z)}</td></tr>' for n, d, p, z in q) + "</table>"
    w = WI.get(k) or {}; inf = w.get("資訊") or {}
    if inf.get("總登記坪數") and inf.get("筆錄"):   # 實登比較：和待拍物件同一套規則，得標價真的比較便宜才寫
        import realprice
        x = {"編號": k, "類型": w["類型"], "區域": w["區域"], "地址": w["地址"], "價格": f'售{r["win"]}萬', "資訊": {**inf, "完整地址": r["addr"]}}
        try: c = realprice.site_compare(x, datetime.date.today().year - 1911)
        except Exception: c = None
        if c and c.get("cheaper") and B["haunt_status"](x)[0] != "pos" and not re.search(r"身亡|墜樓|自殺|往生|屍體", inf["筆錄"]):
            t = c["diff"] * c["ping"]; t = int(round(t, -1)) if t >= 100 else int(round(t)); ym = lambda s: f"{s[:3]}/{s[3:5]}"; land = "土地" if c["basis"] == "土地每坪" else ""
            h += (f'<h2>和附近實登相比</h2><p><b>得標價比附近實登便宜約 {t:,} 萬</b></p><p class="note" style="text-align:left">依{e(B["_TIER"][c["tier"]])}的內政部實價登錄 {c["n"]} 筆（{ym(c["from"])}～{ym(c["to"])} 成交）{land}每坪中位數換算，供參考。</p>')
    ok = (B["PLAIN_OK"].get(k) or {}).get("rows") or []
    door = ukey(r["addr"]).split("號")[0]
    twin = any(a != k and a.startswith("HW") and ukey(v.get("full")).split("號")[0] == door for a, v in SEEN.items())   # 同門牌有別戶：舊筆錄可能混到，不放
    if ok: h += "<h2>筆錄重點</h2><dl>" + "".join(f"<dt><b>{e(a)}</b></dt><dd>{e(b)}</dd>" for a, b in ok) + "</dl>"
    elif inf.get("筆錄") and not twin: h += f'<details><summary>看法院筆錄</summary>{B["notes_html"](B["_hide_pii"](inf["筆錄"]))}</details>'
    return h

CSS = """<style>.rt{display:flex;gap:8px;margin:10px 0}.rt button{flex:1;min-height:44px;border:1px solid #12324f;border-radius:8px;background:#fff;color:#12324f;font-size:16px;font-weight:700}.rt button[aria-selected=true]{background:#12324f;color:#fff}
.rf{display:grid;grid-template-columns:1fr 1fr 1.1fr;gap:8px;margin:10px 0}.rf select{min-width:0;width:100%;min-height:44px;border:1px solid #c9c2b2;border-radius:8px;background:#fff;color:#12324f;font-size:16px;padding:0 6px}
.rs{display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:8px;margin:8px 0}.rs[hidden],.rs>[hidden],#rm[hidden],.rf[hidden]{display:none!important}
.rs>.r{border:1px solid #d9d3c5;border-radius:8px;background:#fff;color:#12324f;text-decoration:none;display:flex;gap:10px;padding:10px;align-items:center}.rs .p{position:relative;flex:0 0 84px;height:84px}.rs .p img{width:84px;height:84px;object-fit:cover;border-radius:6px}.rs .p i{position:absolute;left:0;top:0;background:#b3261e;color:#fff;font-style:normal;font-size:12px;font-weight:700;padding:2px 6px;border-radius:6px 0 6px 0}
.rs .t{min-width:0;flex:1;font-size:14px;line-height:1.5}.rs b{font-size:16px}.rs .w{font-size:17px;font-weight:800;color:#b3261e}.rs .t span{display:block}.rs .a{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.rs details.r{display:block}.rs summary{display:block;cursor:pointer;list-style:none}.rs summary::-webkit-details-marker{display:none}.rs .m{border-top:1px solid #e6e0d3;margin-top:8px;padding-top:6px;font-size:15px;line-height:1.7}.rs .m a{display:inline-flex;align-items:center;min-height:44px;margin-right:16px}
.rs .p+.t{font-size:13px}.rs .go{font-size:13px;color:#5b6875}#rm{display:block;width:100%;min-height:48px;border:1px solid #12324f;border-radius:8px;background:#fff;color:#12324f;font-size:16px;font-weight:700;margin:10px 0}</style>"""
JS = """<script>(function(){var d=document,g=d.getElementById("rw"),s=d.getElementById("rx"),c=d.getElementById("rc"),a=d.getElementById("ra"),o=d.getElementById("ro"),m=d.getElementById("rm"),f=d.querySelector(".rf"),n=d.getElementById("rn"),T=[].slice.call(d.querySelectorAll(".rt button")),R=[].slice.call(g.children),X=s?[].slice.call(s.children):[];
var q=new URLSearchParams(location.search),lim=+q.get("n")||10,tab=q.get("t")==="stop"&&s?1:0;
function D(){var v=a.value,k={};R.concat(X).forEach(function(e){if(!c.value||e.dataset.c===c.value)k[e.dataset.a]=1});a.innerHTML='<option value="">全部地區</option>';Object.keys(k).sort(function(x,y){return x.localeCompare(y,"zh-Hant")}).forEach(function(x){var p=d.createElement("option");p.value=x;p.textContent=c.value?x.slice(2):x;a.appendChild(p)});a.value=k[v]?v:""}
function go(save){var L=tab?X:R,w=L.filter(function(e){return(!c||!c.value||e.dataset.c===c.value)&&(!a||!a.value||e.dataset.a===a.value)}),k=o.value;
w.sort(function(x,y){return k==="d"?y.dataset.d.localeCompare(x.dataset.d):(+y.dataset[k]||0)-(+x.dataset[k]||0)});L.forEach(function(e){e.hidden=true});w.forEach(function(e,i){e.hidden=i>=lim;e.parentNode.appendChild(e)});
g.hidden=!!tab;if(s)s.hidden=!tab;m.hidden=w.length<=lim;m.textContent="看更多（還有 "+(w.length-lim)+" 件）";n.textContent=w.length?"共 "+w.length+" 件":"這個條件目前沒有資料";T.forEach(function(b,i){b.setAttribute("aria-selected",i===tab)});o.style.visibility=tab?"hidden":"";
{var u=new URLSearchParams();if(tab)u.set("t","stop");if(c&&c.value)u.set("c",c.value);if(a&&a.value)u.set("a",a.value);if(k!=="d")u.set("s",k);if(lim>10)u.set("n",lim);u=u.toString();if(save)history.replaceState(history.state,"",location.pathname+(u?"?"+u:""));var z=d.getElementById("shp");if(z)z.dataset.u=location.pathname+(u?"?"+u:"")}}
if(c){c.value=q.get("c")||"";D();a.value=q.get("a")||""}if(/^[wu]$/.test(q.get("s")||""))o.value=q.get("s");go(0);
var hid=decodeURIComponent(location.hash.slice(1)),he=hid&&R.filter(function(e){return e.dataset.id===hid})[0];if(he){lim=R.length;go(0);if(he.tagName==="DETAILS")he.open=true;he.style.outline="3px solid #e2553b";he.style.scrollMarginTop="130px";[300,1200,2200].forEach(function(t){setTimeout(function(){he.scrollIntoView({block:"start"})},t)})}
if(c){c.onchange=function(){D();lim=10;go(1)};a.onchange=function(){lim=10;go(1)}}o.onchange=function(){lim=10;go(1)};m.onclick=function(){lim+=10;go(1)};T.forEach(function(b,i){b.onclick=function(){tab=i;lim=10;go(1)}})})()</script>"""

COURTS = {"台北市": "台北市", "新北市": "新北市", "新北法院": "新北市", "桃園法院": "桃園市"}
def stopped():
    """近 8 天停拍、撤回（透明房訊公開開標清單，scrape.py 每天更新）；沒寫清楚門牌或縣市的不列，持分、土地、廠房不列"""
    try: J = json.load(open("data/results.json", encoding="utf-8"))["items"]
    except (FileNotFoundError, ValueError, KeyError): return []
    out, seen = [], set()
    for x in J:
        c = COURTS.get(x.get("court", ""))
        if x["status"] not in ("停拍", "撤回") or not c or "號" not in x["addr"] or "地號" in x["addr"] or re.search(r"持分|凶|兇", x["addr"]) or x["type"] not in ("大樓", "公寓", "透天", "一樓", "套房", "華廈"): continue
        a = c + re.sub(r"[（(].*$", "", x["addr"])
        if a in seen: continue
        seen.add(a); y, m, d = x["date"].split("/")
        out.append({"city": c, "addr": a, "st": x["status"], "date": f"{int(y) + 1911}-{m}-{d}", "round": x["round"], "base": x["base"], "kind": x["type"]})
    return sorted(out, key=lambda r: r["date"], reverse=True)

def pages(B):
    e, page, card, SITE, NAME, slug = B["e"], B["page"], B["card"], B["SITE"], B["NAME"], B["slug"]
    ITEMS, CITIES, live = B["ITEMS"], B["CITIES"], B["live"]
    G = B["community_groups"]()
    areas = {B["area_of"](x) for x in ITEMS if live(x)}
    def more(r):
        k = f'{r["city"][:2]}-{B["_safe"](r["comm"])}' if r["comm"] else ""
        g = G.get(k)
        if g and any(B["area_of"](x) == district(r) for x in g["cur"]): return f"/c/{slug(k)}", f'看{r["comm"]}待拍物件'
        if district(r) in areas: return f"/area/{slug(district(r))}", f"看{dname(r)}待拍物件"
        c = next(c for c in CITIES if c[0] != "greater-taipei" and r["city"][:2] in c[2]); return "/" + c[0], f"看{c[3]}"
    def row(r):
        k = PAGE.get(r["id"]); nm = r["comm"] or dname(r)[2:] + r["kind"]; md = f'{int(r["date"][5:7])}/{int(r["date"][8:])}'
        at = f'class="r" data-id="{e(r["id"])}" data-c="{e(r["city"][:2])}" data-a="{e(dname(r))}" data-d="{r["date"]}" data-w="{r["win"]}" data-u="{round(r["win"] - r["base"], 2)}"'
        txt = (f'<div class="t"><span class="a"><b>{e(nm)}</b>　{e(r["addr"][3:])}</span><span><span class="w" style="display:inline">得標 {wan(r["win"])}</span>' + (f'　每坪約 {r["unit"]:g} 萬' if r["unit"] else "") + "</span>"
               f'<span>底價 {wan(r["base"])}，{up(r)}</span><span class="go">{e(ROUND.get(r["round"], r["round"]))}｜{md} 開標' + (f'｜{r["ping"]:g} 坪' if r["ping"] else "") + "</span></div>")
        ph = f'<div class="p"><img loading="lazy" src="{e(PHOTO[k])}" alt="{e(nm)}法拍屋外觀" onerror="this.parentNode.remove()"><i>已得標</i></div>' if k in PHOTO else ""
        if k: return f'<a {at} href="/h/{k}">{ph}{txt}</a>'
        u, t = more(r)
        sub = B["line_btn"]("下次開拍通知我", f'訂閱 {r["comm"] or district(r)}', "sub-comm" if r["comm"] else "sub-area", "", hint=" ")
        return (f'<details {at}><summary>{txt}</summary><div class="m">{e(r["addr"])}<br>{e(r["kind"])}' + (f'｜{e(r["dv"])}' if r["dv"] else "") + f'<br><a href="{u}">{e(t)}</a>{sub}</div></details>')
    def make(path, h1, title, xs, st, crumb=""):
        xs = sorted(xs, key=lambda r: (r["date"], r["id"]), reverse=True); span = f'{roc(xs[-1]["date"])}～{roc(xs[0]["date"])}'
        hub = path == "/results"; order = sorted({r["city"] for r in xs}, key=lambda c: ({"台北市": 0, "新北市": 1, "桃園市": 2}.get(c, 3), c))
        intro = f'{"、".join(order) if hub else dname(xs[0])}近期法拍屋得標 {len(xs)} 件（{span} 開標），可以查底價、得標價、加價多少、拍次、坪數和每坪單價，每週更新。'
        ds = {district(r) for r in xs}
        near = [x for x in sorted(ITEMS, key=lambda x: (not B["has_cover"](x), B["date_key"](x))) if live(x) and B["area_of"](x) in ds][:6]
        tabs = '<div class="rt" role="tablist"><button type="button" role="tab" aria-selected="true">得標</button><button type="button" role="tab" aria-selected="false">停拍、撤回</button></div>' if st else ""
        ctl = ('<div class="rf">' + ('<select id="rc" aria-label="縣市"><option value="">全部縣市</option>' + "".join(f'<option value="{c[:2]}">{c}</option>' for c in order) + '</select><select id="ra" aria-label="行政區"><option value="">全部地區</option></select>' if hub else "")
               + '<select id="ro" aria-label="排序"><option value="d">日期新到舊</option><option value="w">得標價高到低</option><option value="u">加價多到少</option></select></div><p id="rn" aria-live="polite" style="margin:4px 0"></p>')
        sx = ('<div class="rs" id="rx" hidden>' + "".join(f'<div class="r" data-c="{r["city"][:2]}" data-a="{e(dname(r))}" data-d="{r["date"]}"><div class="t"><span class="a"><b>{r["st"]}</b>　{e(r["addr"][3:])}</span><span>{e(r["kind"])}｜第{"一二三四五六七八九"[int(r["round"][0]) - 1] if r["round"][:1].isdigit() else ""}拍｜底價 {e(r["base"])}</span>'
              f'<span class="go">原定 {roc(r["date"])} 開標</span></div></div>' for r in st) + "</div>") if st else ""
        note = ('<p class="note" style="text-align:left">資料來源：透明房訊整理的法院拍賣公告與開標結果。' + e(f"資料期間：{span}") + "，各縣市收錄的週數不同。只列有建物完整產權的住宅類得標案，不含土地、持分、廠房、債權人承受；不是本團隊的代標案件。"
                "每坪單價＝得標價÷建坪總坪數（含公設，有車位的可能含車位）。停拍、撤回是近 8 天的公告，之後可能再拍。金額、拍次、點交以法院公告正本為準。</p>")
        end = '<section class="box"><h2>同社區下次開拍，通知我</h2><p>加 LINE@ 傳社區名，有新的拍賣公告就通知您。</p>' + B["line_btn"]("下次開拍通知我", "訂閱 " + ("（社區名）" if hub else district(xs[0])), "sub-comm") + "</section>"
        body = (CSS + B["AB_CSS"] + '<nav class="bc"><a href="/">首頁</a> › ' + (e(h1) if hub else f'<a href="/results">法拍屋得標價查詢</a> › {e(h1)}') + f'</nav><h1>{e(h1)}（{len(xs)}件）</h1>' + tabs + ctl + '<div class="rs" id="rw">' + "".join(row(r) for r in xs) + "</div>" + sx
                + '<button type="button" id="rm" hidden>看更多</button>' + f"<p>{e(intro)}</p>" + note + (top_box(e, "社區得標結果") if hub else "") + (DL() if hub else "")
                + (f'<h2>同區還在待拍的物件</h2><div class="grid">{"".join(card(x) for x in near)}</div>' if near else "") + end + B["contact_box"]())
        ld = [B["ORG"], {"@context": "https://schema.org", "@type": "CollectionPage", "name": h1, "url": SITE + path, "description": intro, "inLanguage": "zh-TW", "dateModified": xs[0]["date"]},
              {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + p} for i, (n, p) in enumerate([("首頁", "/"), ("法拍屋得標價查詢", "/results")] + ([] if hub else [(h1, path)]))]}]
        B["write"](f"site{path}.html", page(f"{title}｜{NAME}", intro[:150], path, body, ld, SITE + "/og-tomin104.jpg").replace("</body>", JS + B["AB_JS"] + "</body>", 1))
        return path, 0.8 if hub else 0.6, xs[0]["date"]
    if not R: return []
    by = {}
    for r in R: by.setdefault(district(r), []).append(r)
    big = {d: v for d, v in by.items() if d and len(v) >= 5}   # 5 件以上才開區頁
    def DL(): return '<section class="box areas"><h2>各區得標價</h2>' + "".join(f'<a href="/results/{slug(d)}">{e(dname(v[0]))}（{len(v)}）</a>' for d, v in sorted(big.items(), key=lambda t: -len(t[1]))) + "</section>" if big else ""
    urls = [make("/results", "法拍屋得標價查詢", "法拍屋得標價查詢｜台北、新北、桃園法拍成交行情", R, stopped())]
    for d, v in big.items(): urls.append(make(f"/results/{d}", f"{dname(v[0])[2:]}法拍屋得標價", f"{dname(v[0])[2:]}法拍屋得標價｜近期成交行情", v, []))
    print("得標行情", len(R), "件；可點進物件頁", len(PAGE), "；區頁", len(big), "；停拍撤回", len(stopped()))
    return [("/" + "/".join(slug(t) for t in u[0].strip("/").split("/")), *u[1:]) for u in urls]


# 第一批 10 個社區得標結果：雙北桃園、有社區名、有既有物件頁，依加價多少排（12/07 Anna：不用投標人數）
TOP = ["HW200085", "HW186717", "HW196259", "HW197942", "HW196277", "HW200251", "HW178840", "HW186708", "HW194459", "HW182923"]
def top_name(r): return f'{r["comm"]}法拍得標價｜{wan(r["win"])}（{roc(r["date"])}）'
def tops(city=""): return [(k, r) for k in TOP if SEEN.get(k, {}).get("gone") and (r := for_gone(k, SEEN[k])) and (not city or r["city"][:2] == city)]
def top_box(e, title, city="", hub=False, skip=""):
    t = [(k, r) for k, r in tops(city) if k != skip]
    return f'<section class="box areas"><h2>{e(title)}</h2>' + "".join(f'<a href="/h/{k}">{e(r["comm"])}得標 {wan(r["win"])}</a>' for k, r in t) + ('<a href="/results">法拍得標價查詢</a>' if hub else "") + "</section>" if t else ""
def lead(r):
    return (f'{r["comm"]}（{r["addr"]}）在 {roc(r["date"])} {ROUND.get(r["round"], r["round"])}以 {wan(r["win"])}得標。底價 {wan(r["base"])}，{up(r)}；建坪 {r["ping"]:g} 坪，得標價每坪約 {r["unit"]:g} 萬。')


def comm_box(e, name, areas):
    xs = sorted(for_comm(name, areas), key=lambda r: r["date"], reverse=True)
    if not xs: return ""
    tr = "".join(f'<tr><td>{roc(r["date"])}</td><td>{e(r["addr"])}</td><td>{wan(r["base"])}</td><td><b>{wan(r["win"])}</b></td><td>{up(r)}</td></tr>' for r in xs)
    return (f'<section class="box"><h2>{e(name)}法拍得標記錄</h2><div style="overflow-x:auto"><table class="tbl"><tr><th>開標日</th><th>地址</th><th>底價</th><th>得標價</th><th>和底價比</th></tr>{tr}</table></div>'
            '<p class="note" style="text-align:left">資料來源：透明房訊整理的法院開標結果，以法院公告為準。<a href="/results">法拍得標價查詢</a></p></section>')
