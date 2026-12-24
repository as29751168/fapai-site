# 2026-12-23 Anna「網站也參考透明房訊做法，直覺！」：資訊架構（大類選單＋子選單、開標資訊分頁、綜合查詢、知識庫）。
# 樣子、文字全部自己做，不抄版面；資料只用司法院與金服公告（fapai-site-build-tools/court_data，每日存檔），不連 104woo。
# 由 build.py exec 載入（在 landshare.py 之後）。
import glob as _g
_TB = os.path.join(os.path.dirname(os.path.abspath(".")), "fapai-site-build-tools", "court_data")

NAVG = [("找法拍屋", "/list", [("全部物件", "/list"), ("綜合查詢", "/search"), ("地圖", "/map"), ("比實登便宜", "/deals"), ("第三拍", "/round3"), ("點交物件", "/delivery"), ("降價更新", "/changes")]),
        ("開標資訊", "/schedule", [("投標總表", "/schedule"), ("開標結果", "/results"), ("近期拍定", "/sold"), ("提前停拍", "/stopped"), ("每日新增", "/daily")]),
        ("App", "/app", [("土地・持分（App）", "/app"), ("註冊 App", "/app#reg")]),
        ("法拍知識庫", "/learn", [("法拍小教室", "/learn"), ("知識問答", "/topic"), ("成交案例", "/cases"), ("代標流程", "/process"), ("機關連結", "/links")]),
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
           ".ppane{display:none}.ppane.on{display:block}.ctab{width:100%;border-collapse:collapse;font-size:15px}.ctab th,.ctab td{border-bottom:1px solid #eee;padding:8px 6px;text-align:left;vertical-align:top}.ctab th{background:#f6f1e6}.ctab .ads{display:block;font-size:13px;color:#667}"
           "@media(max-width:640px){.ctab thead{display:none}.ctab,.ctab tbody{display:block}.ctab tr{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 6px;padding:10px 4px;border-bottom:1px solid #e3e3e3}.ctab td{display:block;border:0!important;padding:0!important;background:none!important;box-shadow:none!important;border-radius:0!important;min-height:0!important;width:auto!important;max-width:none!important;white-space:nowrap;font-size:16px!important;color:#445}.ctab td.ad{order:-1;flex:0 0 100%;font-size:17px;font-weight:700;color:#1d3b53;margin-bottom:2px;white-space:normal}.ctab td:not(.ad):not(:first-child)::before{content:'｜';color:#bbb;margin-right:4px}}"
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
    m = re.search(r"[（(][^（()）]*(整編|現門牌|旁|即)[^（()）]*[）)]", a)   # 12/25 Anna「太長要優化」：括號補充改小字另起一行
    main, sub = (a[:m.start()] + a[m.end():], m.group(0)) if m else (a, "")
    s = f'<a href="{u}">{e(main)}</a>' if u else e(main)
    return s + (f'<small class="ads">{e(sub)}</small>' if sub else "")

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
def _cd_of(r):
    """地址 → (縣市, 鄉鎮市區)；給投標總表選區域用"""
    a = (r.get("budadd") or "").replace("臺", "台")
    m = re.match(r"(..[縣市])(.{1,3}?[區鄉鎮市])", a)
    return (m.group(1), m.group(2)) if m else ((a[:3], "") if a[2:3] in ("縣", "市") else ("", ""))
def _ctable(rows, cols, limit=300, rattr=None):
    h = "".join(f"<th>{e(c)}</th>" for c, _ in cols)
    b = "".join("<tr" + (rattr(r) if rattr else "") + ">" + "".join(f'<td{" class=ad" if c == "地址" else ""} data-l="{e(c)}">{f(r)}</td>' for c, f in cols) + "</tr>" for r in rows[:limit])
    return f'<div style="overflow-x:auto"><table class="ctab"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>' + (f'<p class="note">只列前 {limit} 筆，共 {len(rows)} 筆。</p>' if len(rows) > limit else "")
_SRC = '<p class="note">資料來源：司法院法拍公告（每日存檔整理）。拍賣日期、底價、拍次以法院公告正本為準；門牌對到本站物件的可點進看詳細，其餘請看法院公告。</p>'

def _sched_filter(xs):
    """12/23 Anna「今日投標要能選區域」：縣市＋鄉鎮市區兩層選單，只在瀏覽器篩，不換頁"""
    cs = {}
    for _, r in xs:
        c, d = _cd_of(r)
        if c: cs.setdefault(c, set()).add(d)
    order = ["台北市", "新北市", "基隆市", "桃園市", "新竹市", "新竹縣", "苗栗縣", "台中市", "彰化縣", "南投縣", "雲林縣", "嘉義市", "嘉義縣", "台南市", "高雄市", "屏東縣", "宜蘭縣", "花蓮縣", "台東縣"]
    ks = sorted(cs, key=lambda c: (order.index(c) if c in order else 99, c))
    js = json.dumps({c: sorted(x for x in cs[c] if x) for c in ks}, ensure_ascii=False)
    return ('<div class="sflt" style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:10px 0;padding:10px;background:#f4f7f9;border-radius:10px">'
            '<b>選區域</b><select id="sfc" aria-label="縣市" style="font-size:16px;padding:6px"><option value="">全部縣市</option>'
            + "".join(f'<option>{e(c)}</option>' for c in ks) + '</select><select id="sfd" aria-label="鄉鎮市區" style="font-size:16px;padding:6px" disabled><option value="">全部鄉鎮市區</option></select>'
            f'<span id="sfn" style="color:#5b6875"></span></div><script>var SFD={js};</script>')
SCHED_JS = r"""<script>(function(){var c=document.getElementById("sfc"),d=document.getElementById("sfd"),n=document.getElementById("sfn");
function run(){var cv=c.value,dv=d.value,tot=0;document.querySelectorAll(".sday").forEach(function(s){var k=0;s.querySelectorAll("tbody tr").forEach(function(r){var ok=(!cv||r.dataset.c===cv)&&(!dv||r.dataset.d===dv);r.style.display=ok?"":"none";if(ok)k++});s.querySelector(".sn").textContent=k;s.style.display=k?"":"none";tot+=k;var a=document.querySelector('.ptab a[href="#d'+s.dataset.day+'"]');if(a){a.querySelector("b").textContent=k;a.style.display=k?"":"none"}});n.textContent=cv?("共 "+tot+" 筆"):"";try{sessionStorage.setItem("sf",cv+"|"+dv)}catch(e){}}
c.onchange=function(){d.innerHTML='<option value="">全部鄉鎮市區</option>'+(SFD[c.value]||[]).map(function(x){return"<option>"+x+"</option>"}).join("");d.disabled=!c.value;run()};d.onchange=run;
try{var v=(sessionStorage.getItem("sf")||"").split("|");if(v[0]&&SFD[v[0]]){c.value=v[0];c.onchange();if(v[1]){d.value=v[1];run()}}}catch(e){}})()</script>"""
def schedule_page():
    day, xs = schedule_data()
    by = {}
    for d, r in xs: by.setdefault(d, []).append(r)
    cnt = "".join(f'<a href="#d{d:%m%d}"><b>{len(v)}</b><small>{d.month}/{d.day}（{"一二三四五六日"[d.weekday()]}）</small></a>' for d, v in sorted(by.items()))
    _ra = lambda r: (lambda c: f' data-c="{e(c[0])}" data-d="{e(c[1])}"')(_cd_of(r))
    sec = "".join(f'<div class="sday" data-day="{d:%m%d}"><h2 class="sec" id="d{d:%m%d}">{d.month}/{d.day}（{"一二三四五六日"[d.weekday()]}）開標 <span class="sn">{len(v)}</span> 筆</h2>'
                  + _ctable(v, rattr=_ra, limit=2000, cols=[("法院", _crt), ("地址", _addr_cell), ("拍次", _round), ("底價", _price), ("點交", lambda r: e("見備註" if "備註" in (r.get("checkynstr") or "") else (r.get("checkynstr") or ""))), ("公告", lambda r: f'<a href="{_pdf(r.get("filenm"))}" target="_blank" rel="noopener">正本</a>' if r.get("filenm") else "")]) + '</div>' for d, v in sorted(by.items()))
    t = f"法拍投標總表｜未來 10 天開標 {len(xs)} 筆"
    body = (f'<nav class="bc"><a href="/">首頁</a> › 投標總表</nav><h1>法拍投標總表：未來 10 天 {len(xs)} 筆</h1>'
            f'<p>全台法院一般拍賣，依開標日排好。司法院 {_ymd(day)} 公告存檔。</p>' + _sched_filter(xs) + f'<div class="ptab">{cnt}</div>' + sec + SCHED_JS + _SRC + contact_box())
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
            '<p class="note" style="grid-column:1/-1">坪數是法院公告的建物坪數（未含公設）。土地、持分只在 <a href="/app">Tomin104 App</a>；拍定結果請看 <a href="/sold">近期拍定</a>。</p></form>'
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
            + f'<section class="box"><h2>土地・持分在 App</h2><p>法拍土地 {land_n:,} 筆、持分 {share_n:,} 筆，只放在 Tomin104 App。</p><p><a class="btn" href="/app">註冊 App</a></p></section>'
            + kb + contact_box())
    h = page(f"法拍屋查詢｜全台法拍地圖、得標價與實登比價｜{NAME}", "全台法拍屋查詢：投標總表、開標結果、提前停拍、每日新增，綜合查詢與實登比價。", "/v3", body, [ORG])
    return h.replace('content="index,follow,max-image-preview:large,max-snippet:-1"', 'content="noindex,follow"')


# ---------- 12/23 接客版首頁（營運總管轉 GPT 接客評分：分流 25、雜亂 23 → 先接代標客人）----------
CB_URL = "https://paidang.as29751168.workers.dev/web/callback"
def hook_of(x):
    """每案自己的問法（GPT 第 1、10 項）：依公告的點交欄與拍別"""
    if is_ying(x): return "請幫我看這案的應買期限與條件"
    d = deliver_of(x); n = ((x.get("資訊") or {}).get("筆錄") or "")
    if re.search(r"點交情形→[^●]*部[分份]", n): return "請幫我確認這案哪些部分不點交"
    if d == "不點交": return "請幫我評估這案不點交要怎麼處理"
    return "請幫我確認這案的點交與投標準備"
def callback_form(case=""):
    """回電表單：只收案名、電話、方便時段 → 拍檔 Worker（D1 web_callback）→ 推給 Pitt、Anna"""
    return (f'<form class="cbf" data-u="{CB_URL}"><h3>留電話，請 Anna 回電談委託</h3>'
            f'<label>案名或地址<input name="case" value="{e(case)}" maxlength="80" placeholder="例：板橋民治街144巷4號3樓"></label>'
            '<label>電話<input name="tel" type="tel" inputmode="tel" required maxlength="20" placeholder="09xx-xxx-xxx"></label>'
            '<label>方便聯絡時段<select name="when"><option>都可以</option><option>上午</option><option>下午</option><option>晚上</option></select></label>'
            '<input name="hp" tabindex="-1" autocomplete="off" style="position:absolute;left:-9999px" aria-hidden="true">'
            '<button type="submit">送出，請 Anna 回電</button><p class="cbm" role="status"></p>'
            f'<p class="cbt">{e(COMPANY)}｜不動產經紀業｜代標服務費 2% 起，實際依案件報價</p>'
            '<small>只用來回電談這個案子，不會給其他人。先傳案名，我們先看公告、把待查的風險說清楚；想委託，再確認查證範圍與費用。</small></form>')
CB_CSS = (".cbf{background:#fff;border:1px solid #d9e6df;border-radius:14px;padding:16px;margin:14px 0;display:grid;gap:10px}.cbf h3{margin:0;font-size:18px;color:#1d3b53}"
          ".cbf label{display:grid;gap:4px;font-size:14px;color:#33424f}.cbf input,.cbf select{font-size:17px;padding:11px;border:1px solid #b9c9c0;border-radius:10px;min-width:0}"
          ".cbf button{font-size:17px;font-weight:800;padding:13px;border:0;border-radius:12px;background:#e8742a;color:#fff;cursor:pointer}.cbf small{color:#5b6875;font-size:12.5px}.cbm{margin:0;font-weight:700}.cbt{margin:0;font-size:13px;color:#1d3b53;background:#f1faf4;border-radius:8px;padding:6px 10px}")
CB_JS = ('<script>document.querySelectorAll("form.cbf").forEach(function(f){f.addEventListener("submit",function(ev){ev.preventDefault();var m=f.querySelector(".cbm"),b=f.querySelector("button");'
         'var d={case:f.case.value,tel:f.tel.value,when:f.when.value,hp:f.hp.value,page:location.pathname};b.disabled=true;m.textContent="送出中…";'
         'fetch(f.dataset.u,{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify(d)}).then(function(r){return r.json()}).then(function(j){'
         'if(j.ok){m.style.color="#1b7a3d";m.textContent="收到了！Anna 會在你選的時段回電。急的話直接打 0986-678-928。";f.tel.value=""}else{m.style.color="#b3261e";m.textContent=j.error||"沒送出，請改用 LINE 或電話";b.disabled=false}'
         '}).catch(function(){m.style.color="#b3261e";m.textContent="沒送出，請改用 LINE 或直接打 0986-678-928";b.disabled=false})})})</script>')
_CITIES = ["台北市", "新北市", "桃園市", "新竹市", "新竹縣", "基隆市", "宜蘭縣", "苗栗縣", "台中市", "彰化縣", "南投縣", "雲林縣", "嘉義市", "嘉義縣", "台南市", "高雄市", "屏東縣", "花蓮縣", "台東縣"]
def sub_box():
    """訂閱區（GPT 第 9 項）：選地區、類型、預算 → 開 LINE@ 帶條件，送出後顯示訂了什麼"""
    sel = lambda n, opts: f'<select name="{n}">' + "".join(f"<option>{e(o)}</option>" for o in opts) + "</select>"
    return ('<section class="box subx" id="sub"><h2>還在找？有符合的新案，LINE 通知你</h2><form class="sbf">'
            + sel("c", _CITIES) + sel("t", ["不限類型", "大樓・華廈", "公寓", "透天", "店面"]) + sel("b", ["不限預算", "500 萬以下", "500～1000 萬", "1000～2000 萬", "2000 萬以上"])
            + f'<a class="btn line sbb" href="{e(LINKS["LINE"])}" target="_blank" rel="noopener">訂閱符合條件的新案</a></form>'
            '<p class="sbm" role="status">按下後會開 LINE@，訊息已幫你填好條件，按送出就完成；之後有新案才通知，隨時可以傳「取消通知」。</p></section>'
            '<script>(function(){var f=document.querySelector(".sbf");if(!f)return;var a=f.querySelector(".sbb");function u(){var t="預約通知\\n網站選的條件："+f.c.value+"｜"+f.t.value+"｜"+f.b.value;'
            f'a.href="{OA_URL}"+encodeURIComponent(t);a.dataset.t=t}}f.onchange=u;u();a.addEventListener("click",function(){{document.querySelector(".sbm").textContent="你訂閱的是："+f.c.value+"、"+f.t.value+"、"+f.b.value+"。在 LINE 按送出就完成。"}})}})()</script>')
def home_v3(items_n, land_n, share_n, sold_n):
    """首頁接客版預覽（/v3，noindex）：①代標首屏 ②五個入口 ③誰幫你・收費・案例 ④精選 3 件 ⑤訂閱 ⑥開始諮詢（回電表單）；開標資料收進各自頁面"""
    try:
        try: _use = json.load(open("../fapai-site-build-tools/court_data/use_check.json", encoding="utf-8"))
        except Exception: _use = {}
        # 12/23：deal_items 已排除開標前 2 天內（有效廣告期）、離島、差不到 50 萬的；首頁精選只挑公告正本查得到「住宅／住家」用途的（遠雄國都是一般事務所）
        pool = [x for x in deal_items() if live_photos(photos(x)) and photos(x)[0] in OG_DIMS and (_use.get(x["編號"]) or {}).get("res")]   # 12/23：首圖要確定讀得到（永和那張顯示「實拍照整理中」）
        pool.sort(key=lambda x: -(deal_of(x) or 0)); feat, seen_c = [], set()
        for x in pool:
            c = area_of(x)[:3]
            if c in seen_c: continue
            feat.append(x); seen_c.add(c)
            if len(feat) == 3: break
    except Exception: feat = []
    fc = "".join(f'<div class="fcw">{card(x)}' + line_btn(hook_of(x), "我想了解【" + _short_name(x) + "】，" + hook_of(x) + "。" + chr(10) + SITE + "/h/" + x["編號"], "v3feat", cls="btn line fcb", hint=" ") + "</div>" for x in feat)
    ask_msg = "我想了解法拍屋代標，請幫我看這間的公告和點交條件：" + chr(10) + "案名或地址："
    need = [("我有案子，想問代標", "已經看中一間，直接請我們看公告與風險", "#ask", "n1"), ("找自住法拍屋", "先選地區，只看點交的住家", "/list?j=點交", "n2"),
            ("找投資物件", "看底價比實價登錄便宜的物件", "/list?k=1", "n3"), ("土地・持分在 App", f"土地 {land_n:,} 筆、持分 {share_n:,} 筆，註冊 App 看", "/app", "n4"), ("先學法拍", "點交、保證金、流程一次看懂", "/learn", "n5")]
    css = ("<style>.v3h{background:#16303f;color:#fff;border-radius:18px;padding:22px 18px;margin:6px 0 16px}.v3h h1{font-size:clamp(1.45rem,5.4vw,2.2rem);line-height:1.3;margin:0 0 10px;color:#fff}"
           ".v3h p{margin:0 0 14px;line-height:1.7;color:#dbe7ee}.v3h .co{font-size:13px;color:#a9c0cc;margin:10px 0 0}.v3h .bt{display:flex;flex-wrap:wrap;gap:10px;align-items:flex-start}"
           ".v3h .btn{margin:0;font-size:17px;font-weight:800;padding:13px 16px;border-radius:12px;flex:1 1 140px;text-align:center}.v3h .lbh{display:none}.v3h .btn{white-space:nowrap}.v3h .sec{background:#e8742a;border:0;color:#fff}.v3h .co2{margin:10px 0 0}.v3h .co2 a{color:#fff;font-weight:700}"
           "@media(max-width:480px){.v3h{padding:16px 14px;margin-top:0}.v3h h1{font-size:1.35rem}.v3h p{margin:0 0 10px}}"
           ".need{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:0 0 18px}.need a{display:block;border:1px solid #d9e6df;border-radius:14px;padding:14px;background:#fff;text-decoration:none;color:#1d3b53}"
           ".need a b{display:block;font-size:17px;margin:0 0 4px}.need a span{font-size:13.5px;color:#5b6875}.need a.n1{background:#fff4ea;border-color:#e8742a}.need a.n1 b{color:#c4561a}"
           ".team .ph{float:left;width:56px;height:56px;border-radius:50%;background:#dfe8e3 url(/home/assets/pitt_anna.webp) no-repeat;background-size:210% auto;margin:0 10px 0 0}"
           ".team{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}.team div{background:#f7f9f8;border-radius:12px;padding:12px}.team b{font-size:16px}"
           ".fgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px}.fcw .fcb{display:block;text-align:center;margin:8px 0 0;font-weight:800}.fcw .lbh{display:none}"
           ".sbf{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px}.sbf select{font-size:16px;padding:11px;border:1px solid #b9c9c0;border-radius:10px}.sbf .btn{margin:0;text-align:center;font-weight:800}"
           ".dl{display:flex;flex-wrap:wrap;gap:8px}.dl a{border:1px solid #d9e6df;border-radius:999px;padding:8px 14px;text-decoration:none;font-size:14.5px}.st3{counter-reset:s;list-style:none;padding:0;margin:0 0 10px}"
           ".st3 li{counter-increment:s;padding:6px 0 6px 36px;position:relative;line-height:1.6}.st3 li:before{content:counter(s);position:absolute;left:0;top:5px;width:26px;height:26px;border-radius:50%;background:#2f5d50;color:#fff;text-align:center;line-height:26px;font-weight:800}"
           + CB_CSS + "</style>")
    body = (css + '<section class="v3h"><h1>法拍屋代標｜Pitt &amp; Anna 幫你查風險、算總成本</h1>'
            '<p>看公告、查點交、算總成本、投標到交屋過戶，一路陪你。</p><div class="bt">'
            + line_btn("LINE 傳案名", ask_msg, "v3hero", cls="btn line", hint=" ")
            + f'<a class="btn sec" href="#cb">請 Anna 回電</a></div><p class="bnd" style="margin:10px 0 0;color:#dbe6ec;font-size:14px;line-height:1.6">先傳案名，我們先看法院公告，告訴你有哪些風險要查；想委託再談查證範圍與費用。</p><p class="co2"><a href="#need">我還沒找到物件 →</a></p><p class="co">{e(COMPANY)}｜統一編號 22857204｜不動產經紀業</p></section>'
            '<h2 id="need" style="font-size:1.2rem;margin:0 0 10px">你現在是哪一種？</h2><div class="need">'
            + "".join(f'<a class="{c}" href="{u}"><b>{e(t)}</b><span>{e(s)}</span></a>' for t, s, u, c in need) + '</div>'
            '<section class="box"><h2>誰幫你看、怎麼收費</h2><div class="team">'
            '<div><span class="ph" role="img" aria-label="黃先生 Pitt" style="background-position:88% 18%"></span><b>黃先生 Pitt</b><br>產權、現場與投標<br><a href="tel:0918313888">0918-313-888</a></div>'
            '<div><span class="ph" role="img" aria-label="林小姐 Anna" style="background-position:16% 30%"></span><b>林小姐 Anna</b><br>委託說明、得標後點交協助<br><a href="tel:0986678928">0986-678-928</a></div>'
            f'<div><b>代標服務費</b><br>2% 起，實際依案件報價<br><a href="/fee">看代標收費與流程</a></div></div>'
            + cases_box() + '</section>'
            f'<section class="box"><h2>本週精選 3 件</h2><div class="fgrid">{fc}</div><p style="text-align:center;margin:12px 0 0"><a class="btn" href="/list">看全部 {items_n:,} 件法拍物件</a></p></section>'
            + sub_box()
            + '<section class="box" id="ask"><h2>開始諮詢：三步</h2><ol class="st3"><li>傳案名或地址給我們</li><li>我們先看法院公告，把要查的風險說清楚</li><li>想委託，再談查證範圍與費用</li></ol><div class="bt" style="display:flex;flex-wrap:wrap;gap:10px">'
            + line_btn("用 LINE 傳案名", ask_msg, "v3ask", cls="btn line", hint="開啟 LINE 後，確認訊息並送出") + '<a class="btn" href="tel:0986678928">打給 Anna</a></div>' + '<div id="cb"></div>' + callback_form() + '</section>'
            + f'<section class="box"><h2>開標資料</h2><div class="dl"><a href="/schedule">投標總表</a><a href="/sold">開標結果・近期拍定</a><a href="/stopped">提前停拍</a><a href="/daily">每日新增</a><a href="/search">綜合查詢</a><a href="/map">地圖找法拍屋</a><a href="/results">附近得標價</a></div></section>'
            + CB_JS + AB_JS)
    h = page(f"法拍屋代標｜Pitt & Anna 幫你查風險、算總成本｜{NAME}", f"法拍屋代標找 Pitt & Anna：傳案名先幫你看法院公告、點交與總成本，代標服務費 2% 起、實際依案件報價。{COMPANY}。", "/v3", body, [ORG])
    return h.replace('content="index,follow,max-image-preview:large,max-snippet:-1"', 'content="noindex,follow"')

# ───── 12/23 營運總管轉 Anna：成交案例改成可以放很多件（每件一頁 /cases/編號、首頁信任區輪播最新 3 件）─────
def our_cases():
    try: return json.load(open("data/our_cases.json", encoding="utf-8"))["cases"]
    except Exception: return []
_CF = [("區域", "區域"), ("類型", "類型"), ("拍賣方式", "拍賣"), ("拍次", "拍次"), ("開標日", "開標日"), ("底價", "底價"), ("得標價", "得標價"), ("得標價出處", "得標價出處"),
       ("坪數", "坪數"), ("實價登錄（內政部）", "實登"), ("實登資料期間", "實登期間"), ("點交狀況", "點交")]
def _case_title(c): return f'{c["區域"][3:] or c["區域"]}{("・" + c["拍次"]) if c.get("拍次") else ""}{("得標 " + c["得標價"].replace(" 元", "")) if c.get("得標價") else ""}'
def case_card(c):
    return (f'<a class="ocase" href="/cases/{e(c["id"])}"><b>{e(_case_title(c))}</b><span>{e(c.get("點交", ""))}</span>'
            f'<small>{e(c.get("我們做了什麼", "")[:46])}…</small></a>')
CASE_CSS = ("<style>.ocs{display:flex;gap:10px;overflow-x:auto;scroll-snap-type:x mandatory;padding-bottom:4px}.ocase{flex:0 0 min(300px,86%);scroll-snap-align:start;display:block;border:1px solid #e3e8ec;border-radius:12px;padding:12px;background:#fff;color:#1d3b53;text-decoration:none}"
            ".ocase b{display:block;font-size:16px;margin-bottom:4px}.ocase span{display:block;color:#7a4b00;font-size:14px;margin-bottom:4px}.ocase small{color:#5b6875;line-height:1.6}</style>")
def cases_box(n=3):
    cs = our_cases()[::-1][:n]
    if not cs: return ""
    return (CASE_CSS + f'<h3 style="margin:16px 0 6px">真實代標案例（{len(our_cases())} 件）</h3><div class="ocs">' + "".join(case_card(c) for c in cs) + '</div>'
            '<p style="margin:6px 0 0;font-size:13px;color:#5b6875">每件法拍屋條件不同，過去成交不代表未來結果。<a href="/cases">看全部成交案例</a></p>')
def case_page(c):
    rows = [(k, c.get(f, "")) for k, f in _CF if c.get(f)]
    t = f'代標成交案例：{_case_title(c)}'
    body = (f'<nav class="bc"><a href="/">首頁</a> › <a href="/cases">成交案例</a> › {e(_case_title(c))}</nav><h1>{e(t)}</h1>'
            f'<section class="box"><h2>我們做了什麼</h2><p style="line-height:1.8">{e(c.get("我們做了什麼", ""))}</p></section>'
            '<section class="box"><h2>拍賣紀錄</h2>' + kv(rows) + '<p class="note">金額、拍次、點交以法院或金服公告正本為準；實價登錄來源為內政部不動產交易實價查詢服務網。不寫社區名、得標人與投標人數。每件法拍屋條件不同，過去成交不代表未來結果。</p></section>'
            + contact_box())
    return page(f"{t}｜{NAME}", f"{NAME}真實代標成交案例：{_case_title(c)}，{c.get('點交', '')}。看我們當時查了什麼、怎麼處理。", f"/cases/{c['id']}", body,
                [ORG, {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "首頁", "item": SITE + "/"}, {"@type": "ListItem", "position": 2, "name": "成交案例", "item": SITE + "/cases"}, {"@type": "ListItem", "position": 3, "name": _case_title(c)}]}])
def cases_page():
    cs = our_cases()[::-1]
    os.makedirs("site/cases", exist_ok=True)
    for c in cs:
        write(f"site/cases/{c['id']}.html", case_page(c))
        try: globals()["urls"].append((f"/cases/{c['id']}", 0.5))
        except Exception: pass
    body = (f'<nav class="bc"><a href="/">首頁</a> › 成交案例</nav><h1>代標成交案例（{len(cs)} 件）</h1>'
            '<p>只放我們真實代標成交的案子，每件寫拍賣紀錄和我們做了什麼；不寫社區名、得標人、投標人數，也不寫獲利。之後成交的會陸續整理上來。</p>'
            + CASE_CSS + '<section class="box"><div class="ocs" style="flex-wrap:wrap;overflow:visible">' + "".join(case_card(c) for c in cs) + '</div></section>' + contact_box())
    return page(f"代標成交案例｜{NAME}", f"{NAME}真實代標成交案例 {len(cs)} 件：拍賣紀錄、點交狀況與我們做了什麼。", "/cases", body, [ORG])


# ---------- 2026-12-23 Anna「土地和持分不是放在我的網站」「你這邊還要引導註冊App」----------
APP_MSG = "我要註冊 Tomin104 App（土地・持分），開放時請通知我。想看的縣市："
def app_page(land_n, share_n):
    href = OA_URL + urllib.parse.quote(APP_MSG)
    faq = [("網站為什麼沒有土地和持分？", "法拍土地和持分物件只放在 Tomin104 App 的「土地・持分專業版」，網站只放一般法拍屋。"),
           ("App 什麼時候可以下載？", "App 正在準備上架 App Store 與 Google Play。先在 LINE@ 登記，開放當天我們第一個通知你。"),
           ("要收費嗎？", "法拍屋查詢免費；土地・持分專業版一年 NT$5,990 或月繳 NT$599，新訂閱前 14 天免費試用，詳見付費方案。"),
           ("持分、土地有什麼要注意？", "持分買到的是共有的一部分，通常不點交，使用要和其他共有人協調；土地要看使用分區與地上物。條件以法院公告正本為準。")]
    body = ('<nav class="bc"><a href="/">首頁</a> › Tomin104 App</nav><h1>法拍土地、持分在 Tomin104 App</h1>'
            f'<p class="lead"><strong>網站只放一般法拍屋。法拍土地（目前 {land_n:,} 筆）和持分（目前 {share_n:,} 筆）放在 Tomin104 App 的「土地・持分專業版」。</strong></p>'
            '<section class="box" id="reg"><h2>先註冊，開放第一個通知你</h2><ol><li>按下面按鈕開啟 LINE</li><li>確認訊息，補上你想看的縣市</li><li>送出就完成登記</li></ol>'
            f'<p><a class="btn line" href="{href}" target="_blank" rel="noopener">開啟 LINE 註冊 App</a></p><p class="small">開啟 LINE 後，確認訊息並送出。App 開放當天會在 LINE@ @tomin104 通知你。</p></section>'
            '<section class="box"><h2>App 會有什麼</h2><ul><li>法拍土地、持分：縣市／區分類、法院公告資料、近期得標價</li><li>收藏物件，降價、流標、新公告時通知你</li><li>一般法拍屋查詢一樣免費</li></ul></section>'
            + faq_html(faq) + contact_box())
    return page(f"Tomin104 App｜法拍土地、持分專業版｜{NAME}", f"法拍土地 {land_n:,} 筆、持分 {share_n:,} 筆只放在 Tomin104 App，先用 LINE 註冊，開放第一個通知你；法拍屋查詢免費。", "/app", body, [ORG, faq_ld(faq)])
