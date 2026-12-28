# 2026-12-22 Anna「要做土地頁，持分也另外放」（營運總管轉達）：/land 法拍土地、/share 持分物件，和一般物件分開。
# 由 build.py exec 載入。資料：data/land_share.json（fapai-site-build-tools/land_share_make.py 由司法院＋金服公告產生）、data/court_sold_all.json（拍定結果）
# 規則：金額、拍次、點交以法院公告正本為準（每列附公告連結）；沒有照片就不放照片；不寫出價建議、保證字眼；距離車程不寫。
# 這兩區不進首頁和一般區頁的物件列表，只在區頁／縣市頁放入口連結。
try: _LS = json.load(open("data/land_share.json", encoding="utf-8"))
except Exception: _LS = {"land": [], "share": [], "land_sold": []}
try: _SOLDALL = json.load(open("data/court_sold_all.json", encoding="utf-8"))["items"]
except Exception: _SOLDALL = []

def _ls_share_sold():
    """拍定結果裡的房屋持分（不是全部拍賣的）"""
    b = {}
    for r in _SOLDALL: b.setdefault((r["crtid"], r["crm"], r["saledate"], r.get("batchno") or "", r.get("summinprc"), r.get("sumprice")), []).append(r)
    out = []
    for rs in b.values():
        bld = [r for r in rs if r.get("budadd")]
        if not bld or all(r.get("rrange") == "全部" for r in bld) or not rs[0].get("sumprice"): continue
        r0 = bld[0]; sd = r0["saledate"]
        out.append({"city": (r0.get("hsimun") or "").replace("臺", "台")[:2], "dist": (r0.get("ctmd") or "").strip(), "date": f"{int(sd[:3])}/{int(sd[3:5])}/{int(sd[5:])}", "dk": int(sd),
                    "addr": (r0.get("budadd") or "").replace("臺", "台"), "crm": r0["crm"], "round": r0.get("saleno") or "", "rr": r0.get("rrange") or "",
                    "base": rs[0]["summinprc"], "win": rs[0]["sumprice"], "pdf": "https://aomp109.judicial.gov.tw/judbp/wkw/WHD1A02/DO_VIEWPDF.htm?filenm=" + urllib.parse.quote(r0.get("filenm") or "") if r0.get("filenm") else ""})
    return sorted(out, key=lambda t: -t["dk"])

LS_KIND = {
    "land": {"base": "/land", "name": "法拍土地", "unit": "地坪",
             "lead": "法院與金服拍賣的土地標的（不含房屋），整理地段地號、面積、持分、底價與每坪底價。",
             "note": "土地要先查使用分區、能不能建築、有沒有道路出入；農地、林地有承受人資格限制。拍賣範圍若是持分，只買到應有部分，要和其他共有人協議或訴請分割才能單獨使用。"},
    "share": {"base": "/share", "name": "持分物件", "unit": "持有坪",
              "lead": "法院與金服拍賣的房屋「持分」（只賣一部分，例如 2 分之 1），和一般整間拍賣分開列出。",
              "note": "持分拍賣只賣應有部分，不是整間：拍定後仍和其他共有人共同持有，要協議或訴請分割才能單獨使用，其他共有人依法有優先承買權。點交情形每列照公告原文寫，多數持分案公告為不點交，投標前要看公告正本。"},
}

def _w2(n): return f"{int(n):,}元" if n < 10000 else wan(n)
def _ls_place(k, x): return x["city"] + x["dist"]
def _ls_stats(xs):
    if not xs: return None
    ps = sorted(x["base"] for x in xs); pp = sorted(x["base"] / 10000 / x["ping"] for x in xs if x["ping"] >= 1)
    dv = sum(1 for x in xs if x["deliver"].strip() == "點交"); nd = sum(1 for x in xs if "不點交" in x["deliver"])
    sh = sum(1 for x in xs if x["rr"]); yi = sum(1 for x in xs if x["ying"])
    return {"n": len(xs), "med": ps[len(ps) // 2], "lo": ps[0], "hi": ps[-1], "pp": round(pp[len(pp) // 2], 1) if pp else 0, "dv": dv, "nd": nd, "sh": sh, "yi": yi}
def _ls_table(k, xs, cap=300):
    U = LS_KIND[k]["unit"]
    def row(x):
        src = f'<a href="{e(x["pdf"])}" rel="nofollow noopener" target="_blank">{e(x["crm"])}</a>' if x["pdf"] else e(x["crm"])
        pp = f'{x["base"] / 10000 / x["ping"]:.1f} 萬' if x["ping"] >= 1 else "—"
        rd = "公告應買" if x["ying"] else (f'第{x["round"]}拍' if x["round"] else "")
        return (f'<tr><td>{e("應買中" if x["ying"] else x["date"])}</td><td>{e(rd)}</td><td>{e(x["addr"])}</td><td>{x["ping"]:g} 坪</td><td>{e(x["rr"] or "全部")}</td>'
                f'<td><b>{_w2(x["base"])}</b></td><td>{pp}</td><td>{e(x["deliver"] or "見公告")}</td><td class="src">{src}<br><span class="small">{e(x["src"])}</span></td></tr>')
    more = f'<p class="note">只列前 {cap} 件（依開標日），其餘請看各鄉鎮區頁。</p>' if len(xs) > cap else ""
    return ('<div class="tw"><table class="sold"><tr><th>開標日</th><th>拍次</th><th>' + ("地段地號／位置" if k == "land" else "地址") + f'</th><th>{U}</th><th>持分</th><th>底價</th><th>每坪底價</th><th>點交（公告原文）</th><th>公告正本</th></tr>'
            + "".join(row(x) for x in xs[:cap]) + "</table></div>" + more)
def _ls_sold_box(k, place, rows, n=15):
    if not rows: return ""
    w = sorted(t["win"] for t in rows); rt = sorted(t["win"] / t["base"] for t in rows if t["base"])
    tr = "".join(f'<tr><td>{e(t["date"])}</td><td>{e(t["addr"])}</td><td>第{e(str(t["round"]))}拍</td><td>{e(t.get("rr") or "全部")}</td><td>{wan(t["base"])}</td><td><b>{wan(t["win"])}</b></td><td>{round(t["win"] * 100 / t["base"]) if t["base"] else "—"}%</td><td class="src">' + (f'<a href="{e(t["pdf"])}" rel="nofollow noopener" target="_blank">{e(t["crm"])}</a>' if t["pdf"] else e(t["crm"])) + '</td></tr>' for t in rows[:n])
    return (f'<section class="box" id="sold"><h2>{e(place)}{LS_KIND[k]["name"]}近期得標價（法院拍定結果）</h2><p>法院拍定 <b>{len(rows)}</b> 件，得標價中位數 <b>{wan(w[len(w) // 2])}</b>' + (f'，約為底價的 <b>{round(rt[len(rt) // 2] * 100)}%</b>（中位數）' if rt else "") + '。</p>'
            f'<div class="tw"><table class="sold"><tr><th>拍定日</th><th>位置</th><th>拍次</th><th>持分</th><th>底價</th><th>得標價</th><th>為底價</th><th>法院公告</th></tr>{tr}</table></div>'
            '<p class="note">資料來源：司法院法拍屋公告查詢「拍定結果」。得標價不代表市場行情，也不是出價建議；以法院公告正本為準。</p></section>')

def _ls_lock(k, h1, xs, sold):
    """2026-12-23 Anna：土地、持分專業版（B 案一年 5,990／月 599，14 天試用）；免費只看件數和摘要，完整清單、同段拍定行情、使用分區、健檢、每週新案報告不放進公開 HTML"""
    soon = sum(1 for x in xs if not x["ying"] and x["dk"] and x["dk"] <= int(f"{_today().year - 1911}{_today():%m%d}") + 7)
    return (f'<section class="box lock"><h2>{e(h1)}完整清單（專業版）</h2><p>目前 <b>{len(xs)}</b> 件，其中 7 天內開標約 <b>{soon}</b> 件；近期法院拍定 <b>{len(sold)}</b> 件。</p>'
            '<ul><li>每件地段地號、面積、持分、底價、每坪底價、點交公告原文與公告正本</li><li>同段近一年拍定行情</li><li>使用分區與健檢燈號</li><li>每週新案報告</li></ul>'
            '<p><a class="btn" href="/subscribe">看專業版說明（即將開放）</a> <a class="btn line" href="https://lin.ee/Y2bGSIB" target="_blank" rel="noopener">先傳案號到 LINE@ 問</a></p>'
            '<p class="note">法拍屋查詢全部免費；專業版只針對土地與持分的完整資料。</p></section>'
            '<style>.lock{border:2px dashed #b8893b;background:#fffaf0}.lock ul{margin:6px 0 10px 18px}</style>')
def _ls_sold_rows(k):
    if k == "land": return [dict(t, city=t["city"], dist=t["dist"]) for t in _LS.get("land_sold", [])]
    return _ls_share_sold()

LS_CSS = '<style>.tw{overflow-x:auto;-webkit-overflow-scrolling:touch}.sold{width:100%;border-collapse:collapse;font-size:14px}.sold th,.sold td{padding:6px 8px;border-bottom:1px solid #e5e5e5;white-space:nowrap;text-align:left;vertical-align:top}.sold td:nth-child(3){white-space:normal;min-width:200px}.small{font-size:12px;color:#777}.warn{background:#fff6e5;border:1px solid #f0c36d;border-radius:8px;padding:10px 12px}</style>'

def _ls_page(k, place, xs, sold, sub=None, crumbs=()):
    K = LS_KIND[k]; st = _ls_stats(xs); nm = K["name"]
    path = K["base"] + ("/" + slug(place) if place != "全台" else "")
    h1 = f"{place}{nm}" if place != "全台" else f"全台{nm}"
    lead = (f"{h1}目前 {st['n']} 件，底價中位數約 {wan(st['med'])}" + (f"、每{K['unit']}底價中位數約 {st['pp']:g} 萬" if st["pp"] else "") + f"，資料每日更新（今日更新 {UPDATED[:10]}）。") if st else f"{h1}目前沒有待拍件。"
    rows = []
    if st:
        rows = [("件數", f"{st['n']} 件（公告應買 {st['yi']} 件）"), ("底價", f"{_w2(st['lo'])}～{wan(st['hi'])}，中位數 {wan(st['med'])}")]
        if st["pp"]: rows.append((f"每{K['unit']}底價", f"中位數約 {st['pp']:g} 萬"))
        rows += [("點交（公告原文）", f"點交 {st['dv']} 件、不點交 {st['nd']} 件、其他或見備註 {st['n'] - st['dv'] - st['nd']} 件")]
        if k == "land": rows.append(("持分標的", f"{st['sh']} 件（{round(st['sh'] * 100 / st['n'])}%）"))
    tbl = "".join(f"<tr><td>{e(a)}</td><td>{e(b)}</td></tr>" for a, b in rows)
    faq = [(f"{h1}去哪裡查？", f"本頁依法院與台灣金融資產服務公司拍賣公告，整理{place}{nm}的件數、底價與點交統計，每日更新（{UPDATED[:10]}）；每件的完整資料放在專業版。"),
           (f"{nm}要注意什麼？", K["note"])]
    if st: faq.insert(1, (f"{h1}底價大約多少？", f"目前 {st['n']} 件，底價 {_w2(st['lo'])}～{wan(st['hi'])}，中位數約 {wan(st['med'])}" + (f"，每{K['unit']}底價中位數約 {st['pp']:g} 萬" if st["pp"] else "") + "。底價會隨拍次遞減，實際以公告正本為準。"))
    if sold:
        w = sorted(t["win"] for t in sold); faq.append((f"{h1}最近得標價多少？", f"依司法院拍定結果，{place}{nm}近期拍定 {len(sold)} 件，得標價中位數約 {wan(w[len(w) // 2])}。各件列在本頁「近期得標價」。"))
    faq.append(("可以委託代標或先做產權調查嗎？", f"可以。{NAME}（黃先生 Pitt、林小姐 Anna）提供投標諮詢、產權調查與代標，代標服務費 2% 起，實際依案件報價。"))
    other = LS_KIND["share" if k == "land" else "land"]
    subl = (f'<section class="box areas"><h2>{e(place)}各區{nm}</h2>' + "".join(f'<a href="{K["base"]}/{slug(a)}">{e(a)}{nm}（{n}）</a>' for a, n in sub) + "</section>") if sub else ""
    bc = '<nav class="bc"><a href="/">首頁</a> › ' + "".join(f'<a href="{u}">{e(t)}</a> › ' for t, u in crumbs) + f'{e(h1)}</nav>'
    body = (LS_CSS + bc + f'<h1>{e(h1)}｜{st["n"] if st else 0}件・底價・持分・公告正本</h1><p class="lead"><strong>{e(lead)}</strong></p><p>{e(K["lead"])}</p>'
            + f'<p class="warn">{e(K["note"])}</p>'
            + (f'<section class="box"><h2>{e(h1)}統計</h2><table>{tbl}</table><p class="note">由 {e(NAME)}依司法院與金服拍賣公告整理；金額、拍次、點交以法院公告正本為準。</p></section>' if tbl else "")
            + subl + (f'<section class="box"><h2>{e(h1)}全部物件</h2>' + _land_cards(xs) + '</section>' + _ls_sold_box(k, place, sold) if k == "land" else _ls_lock(k, h1, xs, sold))
            + f'<section class="box areas"><h2>其他專區</h2><a href="/app">持分物件（App）</a><a href="/list">一般法拍屋（整間拍賣）</a><a href="/budget/500">500萬以下法拍屋</a></section>'
            + faq_html(faq) + f'<p class="note">整理：黃先生 Pitt、林小姐 Anna（{e(NAME)}）｜今日更新 {e(UPDATED[:10])}｜資料來源：司法院法拍屋公告查詢、台灣金融資產服務公司拍賣公告</p>' + contact_box())
    ld = [ORG, {"@context": "https://schema.org", "@type": "CollectionPage", "name": h1, "url": SITE + path, "description": lead[:150], "inLanguage": "zh-TW", "dateModified": UPDATED[:10]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "首頁", "item": SITE + "/"}] + [{"@type": "ListItem", "position": i + 2, "name": t, "item": SITE + u} for i, (t, u) in enumerate(crumbs)] + [{"@type": "ListItem", "position": len(crumbs) + 2, "name": h1, "item": SITE + path}]},
          faq_ld(faq)]
    h = page(f"{h1}｜{st['n'] if st else 0}件・底價持分・每日更新｜{NAME}", lead[:150], path, body, ld, SITE + "/og-tomin104.jpg")
    if not st or st["n"] < 3: h = h.replace("index,follow,max-image-preview:large,max-snippet:-1", "noindex,follow")
    return path, (st["n"] if st else 0), h

def landshare_pages():
    """2026-12-25 Anna「好！放」：恢復 /land，只放完整產權土地（持分土地、房屋持分仍只放 App，/share 轉 /app）。
    每件有詳情頁 /land/x/<id>，第一張放國土測繪中心空拍圖（site_land_aerial.py 產生，查不到地號就不放圖）。"""
    for _d in ("site/land", "site/share"): shutil.rmtree(_d, ignore_errors=True)
    for _f in ("site/land.html", "site/share.html"):
        if os.path.exists(_f): os.remove(_f)
    open("site/_redirects", "a", encoding="utf-8").write("/share /app 301\n/share/* /app 301\n")
    _LS["land"] = [x for x in _LS.get("land", []) if not x.get("rr")]
    urls = []; k = "land"; base = "/land"
    xs = _LS["land"]; sold = [t for t in _ls_sold_rows(k) if not t.get("rr")]
    for x in xs:
        _lh = _land_detail(x)
        if SEO_P0: _lh = _lh.replace("index,follow,max-image-preview:large,max-snippet:-1", "noindex,follow", 1)   # 12/27 Anna：個別土地頁 noindex,follow、移出 sitemap（客人照樣看得到）；縣市／區土地列表照舊收錄
        write(f"site/land/x/{x['id']}.html", _lh)
        if not SEO_P0: urls.append((f"/land/x/{x['id']}", 0.5))
    cities = {}; areas = {}
    for x in xs: cities.setdefault(x["city"], []).append(x); areas.setdefault(_ls_place(k, x), []).append(x)
    order = [c[1] for c in CITIES if len(c[2]) == 1]
    cs = sorted(cities, key=lambda c: (order.index(c) if c in order else 99, c))
    p, n, h = _ls_page(k, "全台", xs, sold, sub=[(c, len(cities[c])) for c in cs]); write(f"site{base}.html", h)
    if n >= 3: urls.append((base, 0.8))
    for c in cs:
        sub = sorted(((a, len(v)) for a, v in areas.items() if a[:2] == c and a != c), key=lambda t: -t[1])
        p, n, h = _ls_page(k, c, cities[c], [t for t in sold if t["city"] == c], sub=sub, crumbs=[("全台法拍土地", base)]); write(f"site{base}/{c}.html", h)
        if n >= 3: urls.append((p, 0.7))
    for a, v in areas.items():
        if a[:2] == a or not a[2:]: continue
        p, n, h = _ls_page(k, a, v, [t for t in sold if t["city"] + t["dist"] == a], crumbs=[("全台法拍土地", base), (a[:2] + "法拍土地", f"{base}/{slug(a[:2])}")]); write(f"site{base}/{a}.html", h)
        if n >= 3: urls.append((p, 0.6))
    return urls

try: _LAERIAL = json.load(open("data/land_aerial.json", encoding="utf-8"))
except Exception: _LAERIAL = {}
LAND_CAP = "航照：內政部國土測繪中心，紅框為地號約略位置，以地政機關資料為準"
def _land_img(x): return f"/rt/land/{x['id']}.jpg" if _LAERIAL.get(x["id"]) == "ok" and os.path.exists(f"site/rt/land/{x['id']}.jpg") else ""
try: _LZONE = json.load(open("data/land_zone.json", encoding="utf-8"))
except Exception: _LZONE = {}
def _lping(x): return round(x["sqm"] * 0.3025, 2) if x.get("sqm") else x["ping"]
def _lnos(x):
    """地號合併寫法：同段只寫一次段名，例「雞母嶺段土地公嶺小段148、149、150-3地號」"""
    g = {}
    for p in x.get("lands") or []:
        m = re.match(r"(.+?段(?:.+?小段)?)(\d.*)$", p)
        if m: g.setdefault(m[1], []).append(m[2])
    return "；".join(f"{k}{'、'.join(v)}地號" for k, v in g.items()) if g else re.sub(r"^\S+?\s", "", x["addr"])
def _land_title(x):
    """12/25 Anna：標題「縣市鄉鎮＋段名＋地號＋面積坪」"""
    n = _lnos(x)
    if len(n) > 40:
        cut = max(n.rfind("、", 0, 38), n.rfind("；", 0, 38)); n = (n[:cut] if cut > 0 else n[:38]).rstrip("、；") + "等" + str(len(x.get("lands") or [])) + "筆"   # 在頓號處截，不切斷地號
    return f'{x["city"]}{x["dist"]}{n}｜{_lping(x):g}坪'
def _lzone(x): return _LZONE.get(x["id"], "")
def _lwan(v): return f"{v / 10000:,.1f}".rstrip("0").rstrip(".") + " 萬" if v >= 10000 else f"{v:,} 元"   # 12/25 土地底價照正本到千元，不四捨五入成整萬
def _lunit(base, P):
    if P < 1: return ""
    u = base / P
    return f"約 {u / 10000:,.2f} 萬" if u >= 10000 else f"約 {round(u):,} 元"
def _land_cards(xs, cap=300):
    def card(x):
        im = _land_img(x); rd = "公告應買" if x["ying"] else (f'第{x["round"]}拍' if x["round"] else "")
        pp = ("每坪" + _lunit(x["base"], _lping(x))) if _lping(x) >= 1 else ""
        return (f'<a class="lcard" href="/land/x/{e(x["id"])}">' + (f'<img loading="lazy" src="{e(im)}" alt="{e(_land_title(x))} 空拍圖" width="720" height="450">' if im else '<div class="noimg">地號位置整理中</div>')
                + f'<div><p class="m">{e("應買中" if x["ying"] else x["date"] + " 開標")}｜{e(rd)}</p><h3>{e(_land_title(x))}</h3><p>底價 <b>{_lwan(x["base"])}</b>' + (f"｜{pp}" if pp else "") + f'</p><p class="m">面積 {_lping(x):g} 坪' + (f'｜{e(_lzone(x)[:24])}' if _lzone(x) else "") + f'</p><p class="m">點交：{e(x["deliver"] or "見公告")}</p></div></a>')
    more = f'<p class="note">只列前 {cap} 件（依開標日），其餘請看各縣市、鄉鎮區頁。</p>' if len(xs) > cap else ""
    return ('<style>.lgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:14px}.lcard{display:block;border:1px solid #ddd;border-radius:10px;overflow:hidden;color:inherit;text-decoration:none;background:#fff}.lcard img{width:100%;height:auto;display:block}.lcard>div{padding:10px 12px}.lcard h3{font-size:17px;margin:4px 0}.lcard .m{color:#555;font-size:16px;margin:2px 0}.lcard .noimg{aspect-ratio:16/10;background:#eef1f3;display:flex;align-items:center;justify-content:center;color:#666}</style>'
            + '<div class="lgrid">' + "".join(card(x) for x in xs[:cap]) + "</div>" + more + f'<p class="note">{LAND_CAP}。查不到地號的案子不放圖，不猜位置。</p>')
def _land_detail(x):
    t = _land_title(x); im = _land_img(x); rd = "公告應買" if x["ying"] else (f'第{x["round"]}拍' if x["round"] else "")
    pdf = f'<a href="{e(x["pdf"])}" rel="nofollow noopener" target="_blank">看公告正本</a>' if x["pdf"] else "見法院拍賣公告"
    P = _lping(x)
    rows = [("縣市鄉鎮", f'{x["city"]}{x["dist"]}'), ("地段地號", _lnos(x) + (f'（共 {len(x["lands"])} 筆）' if len(x.get("lands") or []) > 1 else "")),
            ("面積", (f'{x["sqm"]:,.2f} 平方公尺（約 {P:g} 坪）' if x.get("sqm") else f'約 {P:g} 坪')), ("權利範圍", "全部"),
            ("使用分區／使用地類別", (_lzone(x) + "（摘自公告正本，以地政機關資料為準）") if _lzone(x) else ""),
            ("拍次", rd), ("開標日", "公告應買中" if x["ying"] else x["date"]), ("總底價", _lwan(x["base"])), ("每坪底價", _lunit(x["base"], P)),
            ("點交（公告原文）", x["deliver"] or ""), ("拍賣法院", x.get("court") or ""), ("案號", x["crm"]), ("資料來源", x["src"] + "拍賣公告")]
    body = (f'<nav class="bc"><a href="/">首頁</a> › <a href="/land">全台法拍土地</a> › <a href="/land/{slug(x["city"])}">{e(x["city"])}法拍土地</a> › {e(t)}</nav><h1>{e(t)}｜法拍土地</h1>'
            + (f'<figure style="margin:0 0 12px"><img src="{e(im)}" alt="{e(t)} 空拍圖" width="720" height="450" style="width:100%;max-width:720px;height:auto;border-radius:8px"><figcaption class="note">{LAND_CAP}</figcaption></figure>' if im else "")
            + f'<section class="box"><h2>拍賣資料</h2>{kv([(a, b) for a, b in rows if b])}<p>{pdf}</p><p class="note">金額、拍次、點交以法院公告正本為準。</p></section>'
            + f'<p class="warn">{e(LS_KIND["land"]["note"])}</p>' + contact_box())
    h = page(f"{t}｜法拍土地 底價{_w2(x['base'])}｜{NAME}", f"{t} 法拍土地，{rd}，底價 {_w2(x['base'])}，{_lping(x):g} 坪。依法院拍賣公告整理，以公告正本為準。", f"/land/x/{x['id']}", body, [ORG], (SITE + im) if im else SITE + "/og-tomin104.jpg")
    return h

def _landshare_pages_old():
    urls = []
    for k in ("land", "share"):
        base = LS_KIND[k]["base"]; shutil.rmtree("site" + base, ignore_errors=True)
        xs = _LS.get(k, []); sold = _ls_sold_rows(k)
        cities = {}; areas = {}
        for x in xs: cities.setdefault(x["city"], []).append(x); areas.setdefault(_ls_place(k, x), []).append(x)
        order = [c[1] for c in CITIES if len(c[2]) == 1]
        cs = sorted(cities, key=lambda c: (order.index(c) if c in order else 99, c))
        p, n, h = _ls_page(k, "全台", xs, sold, sub=[(c, len(cities[c])) for c in cs]); write(f"site{base}.html", h)
        if n >= 3: urls.append((base, 0.8))
        for c in cs:
            sub = sorted(((a, len(v)) for a, v in areas.items() if a[:2] == c and a != c), key=lambda t: -t[1])
            p, n, h = _ls_page(k, c, cities[c], [t for t in sold if t["city"] == c], sub=sub, crumbs=[(f"全台{LS_KIND[k]['name']}", base)]); write(f"site{base}/{c}.html", h)
            if n >= 3: urls.append((p, 0.7))
        for a, v in areas.items():
            if a[:2] == a or not a[2:]: continue
            p, n, h = _ls_page(k, a, v, [t for t in sold if t["city"] + t["dist"] == a], crumbs=[(f"全台{LS_KIND[k]['name']}", base), (a[:2] + LS_KIND[k]["name"], f"{base}/{slug(a[:2])}")]); write(f"site{base}/{a}.html", h)
            if n >= 3: urls.append((p, 0.6))
    return urls

def landshare_links(place):
    """一般區頁／縣市頁的入口（不把土地、持分混進物件列表）"""
    out = []
    for k in ("land", "share"):
        n = sum(1 for x in _LS.get(k, []) if (x["city"] + x["dist"] == place or (len(place) == 2 and x["city"] == place)))
        if n: out.append(f'{LS_KIND[k]["name"]} {n} 筆')
    nl = sum(1 for x in _LS.get("land", []) if not x.get("rr") and (x["city"] + x["dist"] == place or (len(place) == 2 and x["city"] == place)))   # 12/25 完整產權土地回網站
    lk = (f'<p><a class="btn" href="/land/{slug(place)}">看{e(place)}法拍土地（{nl} 件，附空拍圖）</a></p>' if nl else "")
    return (f'<section class="box appbox"><h2>{e(place)}的法拍土地、持分</h2>{lk}<p>持分物件只放在 Tomin104 App 的「土地・持分專業版」。</p><p><a class="btn" href="/app">註冊 App，開放時第一個通知你</a></p></section>') if out else ""

# ---------- 2026-12-22 Anna「已經拍定的不要下架，仍然寫拍定的價格，保留近 3 個月」：/sold 近期拍定（90 天）----------
def sold_recent(days=90):
    out = []
    try: seen = json.load(open("data/seen.json", encoding="utf-8"))
    except Exception: seen = {}
    for k, sd in SOLD.items():
        if sd.get("status") not in ("拍定", "應買成交") or not k.startswith("HW"): continue
        v = seen.get(k) or {}; ds = sd.get("date") or v.get("date") or ""
        try:
            y, m, d = [int(t) for t in ds.split("/")]; dt = datetime.date(y + 1911, m, d)
        except Exception: continue
        if (_today() - dt).days > days: continue
        cw = court_win_for(v.get("full") or v.get("addr", ""), ds)
        win = sd.get("win") or (wan(cw["win"]) if cw else "")
        base = cw["base"] if cw else (v.get("price") or 0)
        out.append({"id": k, "dt": dt, "date": ds, "addr": re.sub(r"[【\[(（]?[凶兇]宅[】\])）]?", "", v.get("full") or v.get("addr", "")).split("｜")[0], "area": (v.get("area") or "").split("-")[0], "type": v.get("type", ""),
                    "round": (cw["round"] if cw else v.get("rd", "")), "base": base, "win": win, "wn": cw["win"] if cw else 0, "prev": v.get("old") or 0, "pct": round(cw["win"] * 100 / cw["base"]) if cw and cw["base"] else 0,
                    "pdf": "https://aomp109.judicial.gov.tw/judbp/wkw/WHD1A02/DO_VIEWPDF.htm?filenm=" + urllib.parse.quote(cw["pdf"]) if cw and cw["pdf"] else ""})
    return sorted(out, key=lambda t: t["dt"], reverse=True)

def sold_page():
    xs = sold_recent(); hw = [t for t in xs if t["win"]]
    pc = sorted(t["pct"] for t in xs if t["pct"])
    lead = f"近 3 個月法院拍定的法拍屋 {len(xs)} 件，其中 {len(hw)} 件已查到得標價" + (f"，得標價約為底價的 {pc[len(pc) // 2]}%（中位數）" if pc else "") + f"。每日更新（{UPDATED[:10]}）。"
    cities = sorted({t["area"][:2] for t in xs if t["area"]})
    tr = "".join(f'<tr data-c="{e(t["area"][:2])}"><td>{e(t["date"])}</td><td><a href="/h/{t["id"]}">{e(t["addr"])}</a><div class="small">{e(t["area"])} {e(t["type"])}</div></td><td>{e("第" + str(t["round"]) + "拍" if t["round"] else "")}</td>'
                 f'<td>{wan(t["base"]) if t["base"] else "—"}</td><td><b>{e(t["win"] or "待法院公告")}</b></td><td>{(("+" if t["wn"] >= t["base"] else "−") + wan(abs(t["wn"] - t["base"])) + f'（{t["pct"] - 100:+d}%）') if t["wn"] and t["base"] else "—"}</td><td>{(("+" if t["wn"] >= t["prev"] else "−") + wan(abs(t["wn"] - t["prev"])) + f'（{round((t["wn"] - t["prev"]) * 100 / t["prev"]):+d}%）') if t["wn"] and t["prev"] else "—"}</td><td class="src">' + (f'<a href="{e(t["pdf"])}" rel="nofollow noopener" target="_blank">公告正本</a>' if t["pdf"] else "") + "</td></tr>" for t in xs)
    sel = '<p><label>縣市 <select id="sc" onchange="var v=this.value;document.querySelectorAll(\'#stb tr[data-c]\').forEach(function(r){r.style.display=!v||r.dataset.c===v?\'\':\'none\'})"><option value="">全部</option>' + "".join(f"<option>{e(c)}</option>" for c in cities) + "</select></label></p>"
    faq = [("法拍屋拍定後得標價去哪裡查？", f"本頁列出近 3 個月法院拍定的法拍屋，得標價來自司法院法拍屋公告查詢「拍定結果」，每件附公告正本連結；還沒公告的寫「待法院公告」，公告出來當天更新。"),
           ("得標價比底價高很多正常嗎？", "熱門地段常有多人投標，得標價高於底價很常見；本頁「為底價」欄是得標價除以該拍底價。得標價不代表市場行情，也不是出價建議。"),
           ("我想參考同社區得標價再投標，可以幫忙嗎？", f"可以。{NAME}（黃先生 Pitt、林小姐 Anna）提供投標諮詢與代標，代標服務費 2% 起，實際依案件報價。")]
    body = (LS_CSS + '<nav class="bc"><a href="/">首頁</a> › 近期拍定</nav>' + f'<h1>近期拍定法拍屋得標價｜近 3 個月 {len(xs)} 件</h1><p class="lead"><strong>{e(lead)}</strong></p>'
            + sel + '<div class="tw"><table class="sold" id="stb"><tr><th>拍定日</th><th>地址</th><th>拍次</th><th>底價</th><th>得標價</th><th>比底價加價</th><th>比上一拍底價</th><th>法院公告</th></tr>' + tr + "</table></div>"
            + '<p class="note">資料來源：司法院法拍屋公告查詢「拍定結果」與本站開標紀錄；金額、拍次、點交以法院公告正本為準。拍定後若撤銷或另有裁定，以法院公告為準。</p>'
            + faq_html(faq) + contact_box())
    ld = [ORG, {"@context": "https://schema.org", "@type": "CollectionPage", "name": "近期拍定法拍屋得標價", "url": SITE + "/sold", "dateModified": UPDATED[:10], "inLanguage": "zh-TW"}, faq_ld(faq)]
    return page(f"近期拍定法拍屋得標價｜近 3 個月 {len(xs)} 件・每日更新｜{NAME}", lead[:150], "/sold", body, ld, SITE + "/og-tomin104.jpg"), len(xs), len(hw)

# ---------- 2026-12-22 營運總管轉 Anna「學樹懶首頁一進來就是查詢」：首頁 B 版（/b，預覽給 Anna 比，不收錄）----------
HB_TABS = ('<nav class="hbt"><a class="on" href="/b">法拍屋</a><a href="/app">土地・持分（App）</a><a href="/sold">近期拍定</a><a href="#fav" id="hbfav">♥ 我的收藏</a></nav>'
           '<style>.hbt{display:flex;gap:6px;overflow-x:auto;margin:0 0 12px;scrollbar-width:none}.hbt a{flex:0 0 auto;padding:8px 14px;border-radius:999px;border:2px solid #fff;color:#fff;font-weight:700;text-decoration:none;font-size:15px}.hbt a.on{background:#ffd84d;border-color:#ffd84d;color:#12324f}'
           '.hbmap{margin:0 0 16px;border-radius:14px;overflow:hidden;box-shadow:0 2px 12px rgba(18,50,79,.12)}.hbmap iframe{display:block;width:100%;height:420px;border:0}@media(max-width:640px){.hbmap iframe{height:340px}}'
           '#hbn{position:fixed;left:8px;right:8px;bottom:64px;z-index:60;background:#12324f;color:#fff;border-radius:14px;padding:12px 40px 12px 14px;box-shadow:0 6px 20px rgba(0,0,0,.25);font-size:15px;line-height:1.5}#hbn a{color:#ffd84d;font-weight:700}#hbn button{position:absolute;right:6px;top:6px;width:32px;height:32px;border:0;background:transparent;color:#fff;font-size:20px;cursor:pointer}'
           '@media(min-width:700px){#hbn{left:auto;right:20px;width:380px;bottom:24px}}</style>')
HB_JS = ('<script>(function(){var f=document.getElementById("hbfav");if(f)f.onclick=function(e){e.preventDefault();document.body.classList.toggle("onlyfav");f.classList.toggle("on")};'
         'var t=new Date(Date.now()+8*3600e3).toISOString().slice(0,10);try{if(localStorage.getItem("hbn")===t)return}catch(e){}'
         'setTimeout(function(){var b=document.createElement("div");b.id="hbn";b.innerHTML=\'看中哪一件？傳「案名」到 LINE@ <b>@tomin104</b>，我們免費幫你看。<br><a href="https://lin.ee/Y2bGSIB" target="_blank" rel="noopener">加 LINE@ 問物件 →</a><button type="button" aria-label="關閉">×</button>\';'
         'b.querySelector("button").onclick=function(){b.remove()};document.body.appendChild(b);try{localStorage.setItem("hbn",t)}catch(e){}},4000)})()</script>')
def home_b():
    h = index_page(True)
    h = h.replace('<section class="lv-hero">', '<section class="lv-hero">' + HB_TABS, 1)
    h = h.replace('<div class="grid" id="g">', '<div class="hbmap"><iframe src="/map" title="法拍地圖" loading="lazy"></iframe></div><div class="grid" id="g">', 1)
    h = re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex,follow">', h, count=1)
    return h.replace("</body>", HB_JS + "</body>", 1)

# 12/23 營運總管：/b 整頁 1.7MB 太大 → 第一屏只放 30 件，其餘放 /b-rest.html，頁面載入後再抓，抓完才啟動篩選（篩選、記憶位置照常）
B_LAZY_JS = ("\n};(function(){function go(){try{window.L2GO()}catch(e){}}fetch('/b-rest').then(function(r){return r.text()}).then(function(t){var g=document.getElementById('g'),n0=g.children.length;g.insertAdjacentHTML('beforeend',t);"
             "var K='fav104',fav=[];try{fav=JSON.parse(localStorage.getItem(K)||'[]')}catch(e){}[].slice.call(g.children,n0).forEach(function(c){c.classList.add('in');var cv=c.querySelector('.cv');if(!cv)return;var id=c.getAttribute('href').split('/').pop().replace('.html','');"
             "var b=document.createElement('button');b.type='button';b.className='fv';b.setAttribute('aria-label','收藏');var on=fav.indexOf(id)>-1;c.classList.toggle('isfav',on);b.textContent=on?'♥':'♡';if(on)b.classList.add('on');"
             "b.onclick=function(e){e.preventDefault();e.stopPropagation();var a=[];try{a=JSON.parse(localStorage.getItem(K)||'[]')}catch(x){}var i=a.indexOf(id);if(i>-1)a.splice(i,1);else a.push(id);try{localStorage.setItem(K,JSON.stringify(a))}catch(x){}var o=i<0;c.classList.toggle('isfav',o);b.textContent=o?'♥':'♡';b.classList.toggle('on',o)};cv.appendChild(b)})})"
             ".catch(function(){}).then(go)})();</script>")
def b_split(h):
    """回傳 (/b 頁, /b-rest.html 內容)"""
    J = "".join(card(x, big=True) for x in sorted(ITEMS, key=lambda x: not has_cover(x)))
    first = "".join(card(x, big=True) for x in sorted(ITEMS, key=lambda x: not has_cover(x))[:30])
    if J not in h: return h, ""
    rest = J[len(first):]
    h = h.replace(J, first, 1)
    a = "<script>(function(){var d=document,$=function(i){return d.getElementById(i)},g=$('g');if(!g)return;"
    if a not in h: return h, ""
    i = h.index(a); j = h.index("\n})();</script>", i)
    h = h[:i] + "<script>window.L2GO=function(){var d=document,$=function(i){return d.getElementById(i)},g=$('g');if(!g)return;" + h[i + len(a):j] + B_LAZY_JS + h[j + len("\n})();</script>"):]
    return h, rest

# ---------- 2026-12-23 Anna 定價 B 案：專業版說明頁（金流未申請，付款鈕顯示「即將開放」）＋使用條款（禁止抓取）----------
REFUND = [("免費試用", "新訂閱前 14 天免費試用，試用期內取消一律不收費。"),
          ("開通後不適用 7 天解除權", "本服務為線上數位內容，付款後立即開通；依「通訊交易解除權合理例外情事適用準則」第 2 條第 5 款，開通後不適用 7 天解除權（付款時須另外勾選同意）。"),
          ("扣款後不退已付期間", "正式扣款後，已付的期間費用不退。可隨時取消，取消後用到當期結束，下一期不再扣款。"),
          ("全額退費的情形", "重複扣款、系統錯誤，或本公司無法提供服務時，全額退費。"),
          ("App 內購買", "在 App 內購買者，退費依 Apple 或 Google 規定，向該平台申請。"),
          ("聯絡方式", "退費與取消請傳 LINE@ @tomin104。")]
PLANS = [("法拍屋 VIP", "3,990", "399", ["投標總表、開標結果、每日新案完整清單", "拍定得標價完整歷史（免費會員看近 1 年）", "比實登便宜的完整明細與出處", "新案通知不限條件數"]),
         ("土地・持分專業版", "5,990", "599", ["法拍土地、持分物件完整清單，每件附法院公告正本", "同段近一年法院拍定行情", "使用分區、健檢燈號", "每週新案報告"]),
         ("全方位", "7,990", "799", ["法拍屋 VIP 全部內容", "土地・持分專業版全部內容", "一個帳號兩邊都能看"])]
def subscribe_page():
    faq = [("付費方案有哪些？", "法拍屋 VIP 一年 NT$3,990 或月繳 NT$399；土地・持分專業版一年 NT$5,990 或月繳 NT$599；全方位一年 NT$7,990 或月繳 NT$799。新訂閱前 14 天免費試用。法拍屋列表、地圖、篩選與物件公開資料維持免費。"),
           ("會自動續訂嗎？", "會。年繳每年、月繳每月在到期日自動續訂並扣款；可隨時取消，取消後用到當期結束，下一期不再扣款。"),
           ("怎麼取消？", "登入後在「我的帳號」按取消訂閱，或傳訊息到 LINE@ @tomin104 由我們協助取消。"),
           ("可以退費嗎？", "14 天試用期內取消一律不收費。正式扣款後已付的期間費用不退；重複扣款、系統錯誤或我們無法提供服務時全額退費。App 內購買依 Apple 或 Google 規定向平台申請。")]
    cards = "".join(f'<div class="plan"><h3>{e(n)}</h3><p class="pr"><b>NT${y}</b>／年<br><span>或 NT${m}／月</span></p><ul>' + "".join(f"<li>{e(t)}</li>" for t in fs) + '</ul>'
                    '<p class="agree"><label><input type="checkbox" disabled> 我了解本服務付款後立即開通，依通訊交易解除權合理例外情事適用準則第 2 條第 5 款，開通後不適用 7 天解除權。</label></p>'
                    '<p class="small">正式扣款後已付期間費用不退；可隨時取消，用到當期結束後不再扣款。</p>'
                    '<button class="btn" type="button" disabled style="opacity:.6;cursor:not-allowed;width:100%">即將開放</button></div>' for n, y, m, fs in PLANS)
    body = ('<style>.plans{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}.plan{border:2px solid #e6dcc8;border-radius:14px;padding:16px;background:#fffdf7}.plan h3{margin:.2em 0}.pr b{font-size:1.6em}.pr span{color:#666}.plan ul{padding-left:1.2em}.agree{font-size:.92em;background:#fff6dd;padding:8px;border-radius:8px}.small{font-size:.9em;color:#555}</style>'
            '<nav class="bc"><a href="/">首頁</a> › 付費方案</nav><h1>Tomin104 付費方案</h1>'
            '<p class="lead"><strong>法拍屋列表、地圖、篩選與物件公開資料都免費。付費方案給要看完整清單與明細的人，新訂閱前 14 天免費試用。</strong></p>'
            '<section class="box"><h2>三個方案</h2><div class="plans">' + cards + '</div>'
            '<p><a class="btn line" href="https://lin.ee/Y2bGSIB" target="_blank" rel="noopener">開放時通知我（LINE@）</a></p></section>'
            '<section class="box"><h2>取消與退費</h2><ol>' + "".join(f"<li><b>{e(a)}</b>：{e(b)}</li>" for a, b in REFUND) + '</ol></section>'
            '<section class="box"><h2>使用規則</h2><p>付費資料僅供訂閱者本人查閱，一個帳號最多 2 台裝置同時登入，不提供匯出與整批下載。禁止以程式抓取、轉載或商業再利用，詳見 <a href="/terms">使用條款</a>。</p></section>'
            + faq_html(faq) + contact_box())
    return page(f"付費方案｜法拍屋 VIP、土地持分專業版、全方位｜{NAME}", "法拍屋 VIP 一年 3,990 元、土地・持分專業版 5,990 元、全方位 7,990 元，皆可月繳，前 14 天免費試用；法拍屋公開資料全部免費。", "/subscribe", body, [ORG, faq_ld(faq)])

def terms_page():
    body = ('<nav class="bc"><a href="/">首頁</a> › 使用條款</nav><h1>使用條款</h1>'
            '<section class="box"><h2>一、資料來源與正確性</h2><p>本站物件資料整理自司法院法拍公告、台灣金融資產服務公司拍賣公告與內政部實價登錄；金額、拍次、點交以法院公告正本為準。本站內容不構成出價建議。</p></section>'
            '<section class="box"><h2>二、禁止抓取與轉載</h2><p>本站內容（含整理後的清單、統計、行情與專業版資料）受著作權法保護。未經 ' + e(COMPANY) + ' 書面同意，禁止以程式、爬蟲或其他自動化方式大量擷取，禁止轉載、重製、散布或作商業再利用。</p></section>'
            '<section class="box"><h2>三、付費帳號</h2><p>付費帳號僅限訂閱者本人使用，同時最多 2 台裝置登入，不得出借、分享或轉售。資料可能含帳號識別資訊，用於追查外流。</p></section>'
            '<section class="box"><h2>四、違規處理</h2><p>違反本條款者，本公司得立即停權、不予退費，並依法追究民事與刑事責任。</p></section>'
            '<section class="box"><h2>五、付費、取消與退費</h2><ol>' + "".join(f"<li><b>{e(x)}</b>：{e(y)}</li>" for x, y in REFUND) + '</ol></section>'
            '<section class="box"><h2>六、隱私</h2><p>個人資料處理方式見 <a href="/privacy">隱私權政策</a>。</p></section>' + contact_box())
    return page(f"使用條款｜{NAME}", "Tomin104 法拍網使用條款：資料來源、禁止抓取與轉載、專業版帳號規則與違規處理。", "/terms", body, [ORG])
