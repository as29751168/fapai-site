# 2026-12-23 Anna「網站也參考透明房訊做法，直覺！」：資訊架構（大類選單＋子選單、開標資訊分頁、綜合查詢、知識庫）。
# 樣子、文字全部自己做，不抄版面；資料只用司法院與金服公告（fapai-site-build-tools/court_data，每日存檔），不連 104woo。
# 由 build.py exec 載入（在 landshare.py 之後）。
import glob as _g
_TB = os.path.join(os.path.dirname(os.path.abspath(".")), "fapai-site-build-tools", "court_data")

NAVG = [("找法拍屋", "/list", [("全部物件", "/list"), ("綜合查詢", "/search"), ("地圖", "/map"), ("比實登便宜", "/deals"), ("第三拍", "/round3"), ("點交物件", "/delivery"), ("降價更新", "/changes")]),
        ("開標資訊", "/schedule", [("投標總表", "/schedule"), ("開標結果", "/results"), ("近期拍定", "/sold"), ("提前停拍", "/stopped"), ("每日新增", "/daily")]),
        ("土地・持分", "/land", [("法拍土地", "/land"), ("法拍持分", "/share")]),
        ("法拍知識庫", "/learn", [("法拍小教室", "/learn"), ("知識問答", "/topic"), ("成交案例", "/cases"), ("代標流程", "/process"), ("機關連結", "/links")]),
        ("付費方案", "/subscribe", [("方案與價格", "/subscribe"), ("會員專區", "/member"), ("使用條款", "/terms")]),
        ("關於我們", "/about", [("認識我們", "/about"), ("服務與收費", "/fees")])]
def _navcat(path):
    p = (path or "/").split("?")[0]
    for i, (_, _, subs) in enumerate(NAVG):
        if any(p == u or (u != "/" and p.startswith(u + "/")) for _, u in subs): return i
    if p.startswith(("/h/", "/area", "/c/", "/budget", "/tag", "/urban")) or p in ("/new", "/b", "/pk"): return 0
    return -1
def topnav(path):
    k = _navcat(path)
    return '<nav class="nv" aria-label="主要選單">' + "".join(f'<a href="{u}"{" class=on aria-current=page" if i == k else ""}>{e(n)}</a>' for i, (n, u, _) in enumerate(NAVG)) + '</nav>'
def subnav(path):
    k = _navcat(path); p = (path or "/").split("?")[0]
    if k < 0: return ""
    return ('<nav class="sn" aria-label="' + e(NAVG[k][0]) + '"><div>' + "".join(f'<a href="{u}"{" class=on aria-current=page" if p == u else ""}>{e(n)}</a>' for n, u in NAVG[k][2]) + '</div></nav>')
NAV_CSS = ("header.top nav.nv a.on{background:#fff3d6;color:#7a4b00;border-radius:8px}"
           ".sn{background:#fffaf0;border-bottom:1px solid #eadfca}.sn div{max-width:1180px;margin:0 auto;display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;padding:8px 12px}"
           ".sn a{flex:0 0 auto;padding:8px 14px;border:1px solid #e3d4b5;border-radius:999px;background:#fff;color:#3b3b3b;text-decoration:none;font-size:15px;min-height:40px;display:flex;align-items:center}"
           ".sn a.on{background:#2f5d50;border-color:#2f5d50;color:#fff;font-weight:700}"
           ".ptab{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin:12px 0}.ptab a,.ptab button{font:inherit;padding:14px 6px;border:2px solid #e3d4b5;border-radius:12px;background:#fff;color:#333;text-align:center;cursor:pointer;text-decoration:none}"
           ".ptab .on{background:#2f5d50;border-color:#2f5d50;color:#fff}.ptab b{display:block;font-size:1.35rem}.ptab small{font-size:.85rem}"
           "@media(max-width:600px){.ptab{grid-template-columns:repeat(3,1fr)}.ptab b{font-size:1.15rem}}"
           ".ppane{display:none}.ppane.on{display:block}.ctab{width:100%;border-collapse:collapse;font-size:15px}.ctab th,.ctab td{border-bottom:1px solid #eee;padding:8px 6px;text-align:left;vertical-align:top}.ctab th{background:#f6f1e6}"
           ".sf{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px 14px}.sf label{display:flex;flex-direction:column;gap:4px;font-weight:700;font-size:15px}"
           ".sf select,.sf input{font:inherit;font-weight:400;padding:10px;border:1px solid #cfc3a8;border-radius:10px;min-height:44px;background:#fff}.sf .row{display:flex;gap:6px;align-items:center}.sf .row input{flex:1;min-width:0}"
           ".sf fieldset{border:1px solid #e3d4b5;border-radius:10px;padding:8px 10px}.sf fieldset label{flex-direction:row;font-weight:400;gap:6px;align-items:center;display:inline-flex;margin-right:12px;min-height:36px}"
           ".sbtn{font:inherit;font-size:18px;font-weight:700;padding:14px 28px;border:0;border-radius:12px;background:#2f5d50;color:#fff;cursor:pointer;min-width:200px}")

def _roc(s):
    try: s = str(s); return datetime.date(int(s[:-4]) + 1911, int(s[-4:-2]), int(s[-2:]))
    except Exception: return None
def _court_files():
    return sorted(_g.glob(os.path.join(_TB, "court_2*.json")))
def _court_rows(f):
    try: return json.load(open(f, encoding="utf-8"))["rows"]
    except Exception: return []
def _ckey(r): return (r.get("crtid"), r.get("crmyy"), r.get("crmid"), r.get("crmno"), r.get("saledate"), r.get("saleno"), r.get("budadd"))
def _pdf(fn): return ("https://aomp109.judicial.gov.tw/judbp/wkw/WHD1A02/DO_VIEWPDF.htm?filenm=" + urllib.parse.quote(fn)) if fn else ""
def _own_link(addr):
    """門牌對到本站物件就連本站詳情頁（CLAUDE.md：連結一律指向本站）"""
    k = _anorm(addr or "")
    return _OWN.get(k) if k else None
_OWN = {}
def _own_init(items):
    for x in items:
        k = _anorm(x.get("資訊", {}).get("完整地址") or x.get("地址", ""))
        if k: _OWN.setdefault(k, "/h/" + x["編號"])
_KIND = {1: "一般拍賣", 4: "公告應買", 5: "拍定"}
def _addr_cell(r):
    a = re.sub(r"\s+", "", r.get("budadd") or "")
    u = _own_link(a)
    return f'<a href="{u}">{e(a)}</a>' if u else e(a)

def schedule_data(days=10):
    fs = _court_files()
    if not fs: return None, []
    rows = [r for r in _court_rows(fs[-1]) if r.get("sale") == 1]
    td = _today(); seen = set(); xs = []
    for r in rows:
        d = _roc(r.get("saledate"))
        if not d or not (td <= d <= td + datetime.timedelta(days=days)): continue
        k = (r.get("crtid"), r.get("crmyy"), r.get("crmid"), r.get("crmno"), r.get("saledate"), r.get("saleno"), r.get("batchno"))
        if k in seen: continue
        seen.add(k); xs.append((d, r))
    return os.path.basename(fs[-1])[6:14], sorted(xs, key=lambda t: (t[0], t[1].get("crtnm") or ""))
def stopped_data():
    fs = sorted(_g.glob(os.path.join(_TB, "court_stop_2*.json")))
    if not fs: return None, []
    rows = _court_rows(fs[-1]); seen = set(); xs = []
    for r in rows:
        k = (r.get("crtid"), r.get("crmyy"), r.get("crmid"), r.get("crmno"), r.get("saleno"))
        if k in seen: continue
        seen.add(k); xs.append(r)
    return os.path.basename(fs[-1])[11:19], sorted(xs, key=lambda r: r.get("saledate") or "", reverse=True)
def daily_data():
    fs = _court_files()
    if len(fs) < 2: return None, []
    old = {_ckey(r) for r in _court_rows(fs[-2])}
    xs = [r for r in _court_rows(fs[-1]) if r.get("sale") in (1, 4) and _ckey(r) not in old]
    seen = set(); out = []
    for r in xs:
        k = (r.get("crtid"), r.get("crmyy"), r.get("crmid"), r.get("crmno"), r.get("saleno"), r.get("batchno"))
        if k in seen: continue
        seen.add(k); out.append(r)
    return os.path.basename(fs[-1])[6:14], out
def _ymd(s): return f"{s[:4]}/{s[4:6]}/{s[6:]}" if s and len(s) == 8 else (s or "")
def _rdate(s): d = _roc(s); return f"{d.year - 1911}/{d.month}/{d.day}" if d else ""
def _round(r): return "應買" if r.get("sale") == 4 else (f"第{r.get('saleno')}拍" if str(r.get("saleno") or "").isdigit() and int(r.get("saleno")) < 20 else "")
def _crt(r): return re.sub(r"臺灣|地方法院", "", r.get("crtnm") or "")
def _price(r):
    try: return wan(int(r.get("summinprc") or r.get("minprice") or 0))
    except Exception: return ""
def _ctable(rows, cols, limit=300):
    h = "".join(f"<th>{e(c)}</th>" for c, _ in cols)
    b = "".join("<tr>" + "".join(f"<td>{f(r)}</td>" for _, f in cols) + "</tr>" for r in rows[:limit])
    return f'<div style="overflow-x:auto"><table class="ctab"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>' + (f'<p class="note">只列前 {limit} 筆，共 {len(rows)} 筆。</p>' if len(rows) > limit else "")
_SRC = '<p class="note">資料來源：司法院法拍公告（每日存檔整理）。拍賣日期、底價、拍次以法院公告正本為準；門牌對到本站物件的可點進看詳細，其餘請看法院公告。</p>'

def schedule_page():
    day, xs = schedule_data()
    by = {}
    for d, r in xs: by.setdefault(d, []).append(r)
    cnt = "".join(f'<a href="#d{d:%m%d}"><b>{len(v)}</b><small>{d.month}/{d.day}（{"一二三四五六日"[d.weekday()]}）</small></a>' for d, v in sorted(by.items()))
    sec = "".join(f'<h2 class="sec" id="d{d:%m%d}">{d.month}/{d.day}（{"一二三四五六日"[d.weekday()]}）開標 {len(v)} 筆</h2>'
                  + _ctable(v, [("法院", _crt), ("地址", _addr_cell), ("拍次", _round), ("底價", _price), ("點交", lambda r: e(r.get("checkynstr") or "")), ("公告", lambda r: f'<a href="{_pdf(r.get("filenm"))}" target="_blank" rel="noopener">正本</a>' if r.get("filenm") else "")]) for d, v in sorted(by.items()))
    t = f"法拍投標總表｜未來 10 天開標 {len(xs)} 筆"
    body = (f'<nav class="bc"><a href="/">首頁</a> › 投標總表</nav><h1>法拍投標總表：未來 10 天 {len(xs)} 筆</h1>'
            f'<p>全台法院一般拍賣，依開標日排好。司法院 {_ymd(day)} 公告存檔。</p><div class="ptab">{cnt}</div>' + sec + _SRC + contact_box())
    return page(f"{t}｜{NAME}", f"全台法院未來 10 天開標的法拍屋 {len(xs)} 筆，依開標日、法院排好，附法院公告正本。", "/schedule", body, [ORG])
def stopped_page():
    day, xs = stopped_data()
    t = f"法拍提前停拍・停止應買｜{len(xs)} 筆"
    body = (f'<nav class="bc"><a href="/">首頁</a> › 開標資訊 › 提前停拍</nav><h1>提前停拍・停止應買（{len(xs)} 筆）</h1>'
            '<p>法院公告停止拍賣或停止應買的物件。常見原因是債務人清償、債權人撤回，或應買期間已有人聲明應買；實際原因要看停拍公告。</p>'
            + _ctable(xs, [("原定日期", lambda r: e(_rdate(r.get("saledate")))), ("法院", _crt), ("地址", _addr_cell), ("類別", lambda r: "停止應買" if r.get("sale") == 4 else "停止拍賣"),
                           ("停拍公告", lambda r: (lambda m: f'<a href="{_pdf(m[1])}" target="_blank" rel="noopener">正本</a>' if m else "")(re.search(r"停拍公告:(\S+)", r.get("rmk") or "")))])
            + f'<p class="note">司法院 {_ymd(day)} 查詢存檔。</p>' + _SRC + contact_box())
    return page(f"{t}｜{NAME}", f"法院公告停止拍賣、停止應買的法拍屋 {len(xs)} 筆，附停拍公告正本，每日更新。", "/stopped", body, [ORG])
def daily_page():
    day, xs = daily_data()
    by = {}
    for r in xs: by.setdefault(_crt(r), []).append(r)
    t = f"每日新增法拍公告｜{len(xs)} 筆"
    body = (f'<nav class="bc"><a href="/">首頁</a> › 開標資訊 › 每日新增</nav><h1>今天新增的法拍公告（{len(xs)} 筆）</h1>'
            f'<p>司法院 {_ymd(day)} 的公告，和前一天比對後新出現的一般拍賣與公告應買。</p><div class="ptab">'
            + "".join(f'<a href="#c{i}"><b>{len(v)}</b><small>{e(c)}</small></a>' for i, (c, v) in enumerate(sorted(by.items(), key=lambda t: -len(t[1])))) + '</div>'
            + "".join(f'<h2 class="sec" id="c{i}">{e(c)}（{len(v)} 筆）</h2>' + _ctable(v, [("開標日", lambda r: e(_rdate(r.get("saledate")))), ("地址", _addr_cell), ("拍次", _round), ("底價", _price), ("公告", lambda r: f'<a href="{_pdf(r.get("filenm"))}" target="_blank" rel="noopener">正本</a>' if r.get("filenm") else "")]) for i, (c, v) in enumerate(sorted(by.items(), key=lambda t: -len(t[1]))))
            + _SRC + contact_box())
    return page(f"{t}｜{NAME}", f"今天全台法院新增的法拍公告 {len(xs)} 筆（一般拍賣與公告應買），依法院分組，附公告正本。", "/daily", body, [ORG])
LINKS_GOV = [("司法院 法拍屋公告查詢", "https://aomp109.judicial.gov.tw/judbp/wkw/WHD1A02/V2.htm", "全台法院拍賣公告、拍定結果、停拍公告"),
             ("台灣金融資產服務公司 拍賣公告", "https://www.tfasc.com.tw/", "金服代辦的法拍案件公告"),
             ("內政部 實價登錄", "https://lvr.land.moi.gov.tw/", "不動產成交行情"),
             ("全國土地使用分區查詢", "https://luz.tcd.gov.tw/web/", "土地使用分區"),
             ("司法院 書狀範例", "https://www.judicial.gov.tw/tw/lp-1408-1.html", "民事執行相關書狀範例")]
def links_page():
    body = ('<nav class="bc"><a href="/">首頁</a> › 法拍知識庫 › 機關連結</nav><h1>法拍常用機關連結</h1><p>都是政府或公營機構的官方網站，投標前用來查公告正本、行情與土地資料。</p><section class="box"><ul>'
            + "".join(f'<li><a href="{u}" target="_blank" rel="noopener">{e(n)}</a>：{e(d)}</li>' for n, u, d in LINKS_GOV) + '</ul></section>' + contact_box())
    return page(f"法拍常用機關連結｜司法院公告、金服、實價登錄｜{NAME}", "查法拍公告正本、金服公告、實價登錄與土地使用分區的官方網站連結。", "/links", body, [ORG])

def search_form(action="/list"):
    _O = "台北 新北 基隆 桃園 新竹 苗栗 台中 彰化 南投 雲林 嘉義 台南 高雄 屏東 宜蘭 花蓮 台東".split()
    cities = sorted({area_of(x)[:2] for x in ITEMS}, key=lambda c: (_O.index(c) if c in _O else 99, c))
    types = ["大樓", "華廈", "公寓", "透天", "店面", "其他"]
    op = lambda xs: "".join(f'<option value="{e(v)}">{e(n)}</option>' for v, n in xs)
    return (f'<form class="sf" action="{action}" method="get" onsubmit="return sfGo(this)">'
            '<label>關鍵字<input name="q" placeholder="地址、路名、社區、案號" enterkeyhint="search"></label>'
            '<label>縣市<select name="c"><option value="">全台</option>' + op([(c, c) for c in cities]) + '</select></label>'
            '<label>類型<select name="y"><option value="">不限</option>' + op([(t, t) for t in types]) + '</select></label>'
            '<label>拍次・狀態<select name="r"><option value="">不限</option><option value="1">第一拍</option><option value="2">第二拍</option><option value="3">第三拍</option><option value="4">最後一拍（第四拍以後）</option><option value="9">公告應買</option></select></label>'
            '<label>點交<select name="j"><option value="">不限</option><option value="點交">點交</option><option value="不點交">不點交</option></select></label>'
            '<label>投標日期<span class="row"><input type="date" name="d1" aria-label="從"><span>～</span><input type="date" name="d2" aria-label="到"></span></label>'
            '<label>底價（萬）<span class="row"><input type="number" name="p1" min="0" inputmode="numeric" placeholder="最低"><span>～</span><input type="number" name="p2" min="0" inputmode="numeric" placeholder="最高"></span></label>'
            '<label>坪數<span class="row"><input type="number" name="z1" min="0" inputmode="numeric" placeholder="最小"><span>～</span><input type="number" name="z2" min="0" inputmode="numeric" placeholder="最大"></span></label>'
            '<fieldset><legend>其他條件</legend><label><input type="checkbox" name="k" value="1">比附近實登便宜</label><label><input type="checkbox" name="ph" value="1">有實拍照</label></fieldset>'
            '<label>排序<select name="s"><option value="">開標日近到遠</option><option value="pa">底價低到高</option><option value="pd">底價高到低</option></select></label>'
            '<div style="grid-column:1/-1;text-align:center"><button class="sbtn" type="submit">開始查詢</button></div>'
            '<p class="note" style="grid-column:1/-1">坪數是法院公告的建物坪數（未含公設）。土地、持分請到 <a href="/land">法拍土地</a>、<a href="/share">法拍持分</a>；拍定結果請看 <a href="/sold">近期拍定</a>。</p></form>'
            '<script>function sfGo(f){var q=new URLSearchParams();function v(n){var x=f.elements[n];return x?(x.type==="checkbox"?(x.checked?x.value:""):x.value.trim()):""}'
            '["q","c","y","r","j","s","k","ph"].forEach(function(n){var x=v(n);if(x)q.set(n,x)});'
            'function rg(a,b,k){var A=v(a),B=v(b);if(A||B)q.set(k,(A||"0")+"-"+(B||"99999"))}rg("p1","p2","p");rg("z1","z2","z");'
            'var t=new Date();t.setHours(0,0,0,0);function dd(n){var x=v(n);if(!x)return "";return Math.round((new Date(x+"T00:00:00")-t)/864e5)}var a=dd("d1"),b=dd("d2");if(a!==""||b!=="")q.set("d",(a===""?0:a)+"-"+(b===""?3650:b));'
            'location.href=f.action+(q.toString()?"?"+q.toString():"");return false}</script>')
def search_page():
    body = ('<nav class="bc"><a href="/">首頁</a> › 找法拍屋 › 綜合查詢</nav><h1>法拍屋綜合查詢</h1><p>條件可以只填一兩個，按「開始查詢」就會列出符合的物件。</p>'
            '<section class="box">' + search_form() + '</section>' + contact_box())
    return page(f"法拍屋綜合查詢｜縣市、類型、拍次、點交、底價、坪數一次查｜{NAME}", "用縣市、類型、拍次、點交、投標日期、底價、坪數、比實登便宜等條件查全台法拍屋。", "/search", body, [ORG])

def home_v3(items_n, land_n, share_n, sold_n):
    """首頁新版預覽（/v3，noindex）：大搜尋＋開標資訊五個分頁（標售、開標結果、提前停拍、投標總表、每日新增）＋綜合查詢＋知識庫"""
    sday, sch = schedule_data(); tday, stp = stopped_data(); dday, new = daily_data()
    try: sold = sold_recent(90)
    except Exception: sold = []
    try: grid_cards = "".join(card(x) for x in ph_first([x for x in ITEMS if "待標" in x.get("狀態", "") or is_ying(x)])[:8])
    except Exception: grid_cards = ""
    tabs = [("標售案件", items_n, "件", "p1"), ("開標結果", len(sold), "件拍定", "p2"), ("提前停拍", len(stp), "筆", "p3"), ("投標總表", len(sch), "筆・10天", "p4"), ("每日新增", len(new), "筆", "p5")]
    tb = '<div class="ptab" role="tablist">' + "".join(f'<button type="button" role="tab" data-p="{p}"{" class=on" if i == 0 else ""}><b>{n:,}</b><small>{e(t)}<br>{e(u)}</small></button>' for i, (t, n, u, p) in enumerate(tabs)) + '</div>'
    p1 = f'<div class="ppane on" id="p1"><div class="grid">{grid_cards}</div><p style="text-align:center"><a class="btn" href="/list">看全部 {items_n:,} 件</a></p></div>'
    p2 = ('<div class="ppane" id="p2">' + _ctable(sold[:15], [("拍定日", lambda t: e(t["date"])), ("地址", lambda t: f'<a href="/h/{t["id"]}">{e(t["addr"])}</a>'), ("得標價", lambda t: e(t["win"] or "待法院公告"))], 15)
          + '<p style="text-align:center"><a class="btn" href="/sold">看近期拍定</a> <a class="btn" href="/results">查附近得標價</a></p></div>')
    p3 = ('<div class="ppane" id="p3">' + _ctable(stp[:15], [("原定日期", lambda r: e(_rdate(r.get("saledate")))), ("地址", _addr_cell), ("類別", lambda r: "停止應買" if r.get("sale") == 4 else "停止拍賣")], 15)
          + '<p style="text-align:center"><a class="btn" href="/stopped">看全部提前停拍</a></p></div>')
    p4 = ('<div class="ppane" id="p4">' + _ctable([r for _, r in sch][:15], [("開標日", lambda r: e(_rdate(r.get("saledate")))), ("法院", _crt), ("地址", _addr_cell), ("拍次", _round)], 15)
          + '<p style="text-align:center"><a class="btn" href="/schedule">看投標總表</a></p></div>')
    p5 = ('<div class="ppane" id="p5">' + _ctable(new[:15], [("法院", _crt), ("地址", _addr_cell), ("拍次", _round), ("開標日", lambda r: e(_rdate(r.get("saledate"))))], 15)
          + '<p style="text-align:center"><a class="btn" href="/daily">看今天全部新增</a></p></div>')
    js = ('<script>(function(){var b=document.querySelectorAll(".ptab button");b.forEach(function(x){x.onclick=function(){b.forEach(function(y){y.classList.toggle("on",y===x)});'
          'document.querySelectorAll(".ppane").forEach(function(p){p.classList.toggle("on",p.id===x.dataset.p)})}})})()</script>')
    try: arts = sorted(glob.glob("learn/*.html"))
    except Exception: arts = []
    kb = '<section class="box"><h2>法拍知識庫</h2><ul>' + "".join(f'<li><a href="/learn/{os.path.basename(a)[:-5]}">{e(LEARN_TITLES.get(os.path.basename(a)[:-5], os.path.basename(a)[:-5]))}</a></li>' for a in arts[:8]) + '</ul><p><a class="btn" href="/learn">看全部文章</a></p></section>' if arts and "LEARN_TITLES" in globals() else '<section class="box"><h2>法拍知識庫</h2><p><a class="btn" href="/learn">法拍小教室</a> <a class="btn" href="/topic">知識問答</a> <a class="btn" href="/cases">成交案例</a> <a class="btn" href="/links">機關連結</a></p></section>'
    body = ('<h1 style="font-size:1.6rem">全台法拍屋查詢・開標資訊</h1>'
            '<form action="/list" method="get" style="display:flex;gap:8px;margin:10px 0"><input name="q" placeholder="打地址、路名、社區或案號" style="flex:1;font-size:18px;padding:14px;border:2px solid #2f5d50;border-radius:12px;min-width:0" enterkeyhint="search"><button class="sbtn" style="min-width:0" type="submit">查詢</button></form>'
            + tb + p1 + p2 + p3 + p4 + p5 + js
            + f'<section class="box"><h2>綜合查詢</h2>{search_form()}</section>'
            + f'<section class="box"><h2>土地・持分</h2><p><a class="btn" href="/land">法拍土地 {land_n:,} 筆</a> <a class="btn" href="/share">法拍持分 {share_n:,} 筆</a></p></section>'
            + kb + contact_box())
    h = page(f"法拍屋查詢｜全台法拍地圖、得標價與實登比價｜{NAME}", "全台法拍屋查詢：投標總表、開標結果、提前停拍、每日新增，綜合查詢與實登比價。", "/v3", body, [ORG])
    return h.replace('content="index,follow,max-image-preview:large,max-snippet:-1"', 'content="noindex,follow"')
