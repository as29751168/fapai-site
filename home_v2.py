"""tomin104 首頁（2026-11-27 Anna 說「推」上線；原本是 v2 預覽）
- 主角 Pitt & Anna（Q 版）＋透明房訊實拍照；第一屏雙北桃園 3～14 天內開標倒數（開標前 2 天不打廣告、要留時間看房）
- 本人頁 /team/pitt、/team/anna，含 Person 結構化資料
- 舊首頁由 build.py 備份在 /home-old（不收錄）"""
import json, re, os, datetime, html, urllib.parse
SITE = "https://tomin104.com"
LINE = "https://lin.ee/Y2bGSIB"
YT = "https://youtube.com/@anna-n9999"
FB = "https://www.facebook.com/share/1CnLq9vuJd/?mibextid=wwXIfr"
e = lambda s: html.escape(str(s or ""), quote=True)
TW = ("台北", "新北", "桃園")

def build(D, P, write, TODAY, OLD_LD=(), PHOTOS=None, TIER=None, SHP="", CLICK_JS="", VIDEOS=None, VIDEOS_KNOW=(), YT_CSS="", YT_JS="", yt_card=None, WHY="", COVER=lambda u: u, DEALS=(), DEAL_NOTE="", CITY_URL={}, AREAS=(), CNAME=None, NEW=(), CUT=(), WAIT=None):
    OLD_LD = list(OLD_LD)

    def open_date(x):
        m = re.fullmatch(r"(\d+)/(\d+)/(\d+)", (x.get("資訊") or {}).get("開標日期", ""))
        return datetime.date(int(m[1]) + 1911, int(m[2]), int(m[3])) if m else None
    try: RT = json.load(open("data/retouch.json", encoding="utf-8"))
    except FileNotFoundError: RT = {}
    try: SCORE = json.load(open("data/photo_score.json", encoding="utf-8"))
    except FileNotFoundError: SCORE = {}
    # 12/07：照片順序和全站共用（build.py photos／photo_tier）；海報、街景、平面圖不當首頁封面
    def _src(u): return urllib.parse.unquote(u.replace("https://www.104woo.com.tw/", ""))
    def _t(x, u):
        v = P.get(x["編號"][2:], []) or []; v = [v] if isinstance(v, str) else v
        return -1 if "/rt/" in u else TIER(_src(u), v)
    def real_photo(x): return [u for u in PHOTOS(x) if _t(x, u) < 4]
    def cover_bad(x):
        u = real_photo(x)
        return bool(u) and _t(x, u[0]) >= 2
    def price(x): return re.sub(r"^售", "", x.get("價格", ""))
    def name(x):
        a = (x.get("資訊") or {}).get("完整地址") or x["地址"]
        return re.sub(r"^(台北市|新北市|桃園市)", "", a)

    soon = []
    for x in D["104"]:
        d = open_date(x)
        if x["區域"][:2] in TW and d and 3 <= (d - TODAY).days <= 14 and real_photo(x):   # 11/27 營運總管：開標前 2 天不打廣告，且要留時間看房
            soon.append((d, x))
    soon.sort(key=lambda t: (cover_bad(t[1]), t[0], TW.index(t[1]["區域"][:2])))   # 12/05 Anna：封面難看的卡片排到後面
    cnt = {c: sum(1 for _, x in soon if x["區域"][:2] == c) for c in TW}


    def card(d, x):
        inf = x.get("資訊") or {}
        n = (d - TODAY).days
        left = "今天開標" if n == 0 else f"還有 <b>{n}</b> 天"
        ph = real_photo(x)
        per = inf.get("每坪單價", "")
        rd = inf.get("拍次", "")
        dj = "點交" if "點交" in (inf.get("點交情形") or inf.get("筆錄", "")[:200]) and "不點交" not in (inf.get("筆錄", "")[:200]) else ""
        q = urllib.parse.quote(f"我想問這間同社區的實登行情：{name(x)}\n{SITE}/h/{x['編號']}")
        return (f'<article class="tk" data-c="{e(x["區域"][:2])}">'
                f'<a class="tk-img" href="/h/{e(x["編號"])}"><img loading="lazy" decoding="async" src="{e(COVER(ph[0]))}" alt="{e(name(x))} 實拍照">'
                f'<span class="tk-left">{left}</span></a>'
                f'<div class="tk-body"><p class="tk-date">{d.month}/{d.day}（{"一二三四五六日"[d.weekday()]}）開標'
                + (f'<span class="tk-rd">第{e(rd)}拍</span>' if rd else "") + '</p>'
                f'<h3><a href="/h/{e(x["編號"])}">{e(name(x))}</a></h3>'
                f'<p class="tk-meta">{e(x["區域"].replace("-", "｜"))}｜{e(inf.get("總登記坪數") or x.get("格局坪數", ""))}</p>'
                f'<div class="tk-price"><div><small>底價</small><b>{e(price(x))}</b></div>'
                + (f'<div><small>每坪</small><b class="sm">{e(per.replace("萬/坪", " 萬"))}</b></div>' if per else "") + '</div>'
                '<p class="tk-see">想投標請先到現場看房</p>'
                f'<a class="tk-ask" href="{LINE}" data-q="{q}" onclick="try{{navigator.clipboard.writeText(decodeURIComponent(this.dataset.q))}}catch(e){{}}" target="_blank" rel="noopener">問同社區實登差價 →</a>'
                '</div></article>')

    TOP = ('<header class="hd"><div class="wrap hd-in"><a class="logo" aria-label="Tomin104 法拍網 Pitt&amp;Anna，回首頁" href="/"><img src="/home/assets/pitt_anna.webp" alt="" width="44" height="44">'
           '<span><b>Tomin104 法拍網</b><small>Pitt&amp;Anna</small></span></a>'
           '<nav aria-label="主要選單"><a href="/deals">比實登便宜</a><a href="/list">找物件</a><a href="/map">地圖找法拍屋</a><a href="/#countdown">3～14 天內開標</a><a href="/learn">法拍小教室</a><a href="/topic">常見問題</a><a href="/fees">收費</a><a href="/about">認識我們</a></nav>'
           f'<a class="hd-line" href="{LINE}" target="_blank" rel="noopener">LINE@ 問物件</a></div></header>')
    FOOT = ('<footer class="ft"><div class="wrap"><p><b>Tomin104 法拍網 Pitt&amp;Anna</b>｜你的法拍購屋夥伴</p>'
            '<p>黃先生 Pitt <a href="tel:0918313888">0918-313-888</a>　林小姐 Anna <a href="tel:0986678928">0986-678-928</a>　'
            f'<a href="{LINE}" target="_blank" rel="noopener">LINE @tomin104</a>　<a href="{YT}" target="_blank" rel="noopener">YouTube</a>　<a href="{FB}" target="_blank" rel="noopener">粉絲專頁</a>　<a href="https://www.google.com/maps?cid=1592309115334733364" target="_blank" rel="noopener">Google 商家</a></p>'
            '<p class="ft-s">經紀業：財欣不動產管理顧問有限公司｜拍次、底價、開標日來源：司法院與金服法拍公告；照片與坪數整理：透明房訊；拍賣條件以法院公告為準，遇停拍、撤回、拍定即失效。</p>'
            '<p><a href="/privacy" style="display:inline-block;padding:10px 2px">隱私權說明</a></p></div></footer>')
    CSS = """
    *{box-sizing:border-box}body{margin:0;font-family:"Noto Sans TC","Microsoft JhengHei",sans-serif;color:#18222d;background:#fff;line-height:1.6}
    a{color:inherit}.wrap{max-width:1180px;margin:0 auto;padding:0 20px}
    .hand{font-family:"LXGW WenKai TC","Noto Sans TC",sans-serif;font-weight:700;font-synthesis:none;-webkit-font-smoothing:antialiased;transform:none;letter-spacing:0}   /* 12/22 Anna：手機 Safari 標題字形扭曲 → 關掉瀏覽器自己合成粗體 */
    .hd{position:sticky;top:0;z-index:9;background:#fff;border-bottom:3px solid #12324f}
    .hd-in{display:flex;align-items:center;gap:18px;min-height:64px}.logo{display:flex;align-items:center;gap:10px;text-decoration:none}
    .logo img{border-radius:50%;object-fit:cover;object-position:50% 20%;background:#dbe9f7}.logo b{display:block;font-size:19px;color:#12324f;line-height:1.1}.logo small{color:#5b6875;font-size:12px}
    .hd nav{display:flex;gap:18px;margin-left:auto}.hd nav a{text-decoration:none;font-weight:700;font-size:15px}.hd nav a:hover{color:#e2553b}
    .hd-line{background:#05803c;color:#fff;text-decoration:none;font-weight:700;border-radius:999px;padding:8px 16px;font-size:15px;white-space:nowrap}
    .hero{background:#12324f;color:#fff;padding:26px 0 30px}
    .hero-top{display:flex;align-items:flex-end;gap:22px;flex-wrap:wrap}
    .hero-who{display:flex;align-items:center;gap:14px}.hero-who img{width:96px;height:96px;border-radius:18px;object-fit:cover;object-position:50% 15%;background:#dbe9f7;border:3px solid #ffd84d}
    .hero h1{margin:0;font-size:34px;line-height:1.25}.hero h1 mark{background:linear-gradient(transparent 58%,#ffd84d 58%);color:inherit;padding:0 2px}
    .maplink{display:block;margin-top:16px;background:#ffd84d;color:#12324f;text-decoration:none;font-weight:700;font-size:17px;text-align:center;border-radius:12px;padding:12px 14px}.maplink:hover{background:#ffe27a}
    .hero-sub{margin:6px 0 0;color:#c8d6e5;font-size:15px}
    .hero-k{margin-left:auto;display:flex;gap:10px}.hero-k a{background:#fff;color:#12324f;text-decoration:none;border-radius:12px;padding:8px 14px;text-align:center;font-weight:700;min-width:84px}
    .hero-k a b{display:block;font-size:24px;color:#e2553b;line-height:1.1}.hero-k a small{font-size:12px;color:#5b6875}
    .cd-head{display:flex;align-items:center;gap:12px;margin:22px 0 12px;flex-wrap:wrap}.cd-head h2{margin:0;font-size:22px}
    .cd-head h2 span{background:#ffd84d;color:#12324f;border-radius:6px;padding:0 8px;margin-right:6px}
    .chips{display:flex;gap:8px;margin-left:auto}.chips button{border:2px solid #fff;background:transparent;color:#fff;border-radius:999px;padding:4px 14px;font-size:15px;font-weight:700;cursor:pointer}
    .chips button[aria-pressed=true]{background:#ffd84d;border-color:#ffd84d;color:#12324f}
    .board{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}.tk{min-width:0}
    .tk{background:#fff;color:#18222d;border-radius:14px;overflow:hidden;display:flex;flex-direction:column}
    .tk-img{position:relative;display:block;aspect-ratio:4/3;background:#e7edf3}.tk-img img{width:100%;height:100%;object-fit:cover;display:block}
    .tk-left{position:absolute;left:10px;top:10px;background:#c43f22;color:#fff;border-radius:8px;padding:3px 10px;font-weight:700;font-size:14px}.tk-left b{font-size:20px}
    .tk-body{padding:10px 14px 12px;display:flex;flex-direction:column;flex:1}
    .tk-date{margin:0;color:#c43f22;font-weight:700;font-size:14px}.tk-rd{white-space:nowrap;margin-left:8px;background:#eef3f8;color:#12324f;border-radius:6px;padding:0 6px;font-size:12px}
    .tk h3{margin:4px 0 2px;font-size:16px;line-height:1.4}.tk h3 a{text-decoration:none}.tk-meta{margin:0;color:#5b6875;font-size:13px}
    .tk-price{display:flex;gap:16px;margin:8px 0 6px;align-items:baseline}.tk-price small{display:block;color:#5b6875;font-size:12px}.tk-price b{font-size:22px;color:#12324f}.tk-price b.sm{font-size:16px}
    .tk-see{margin:0 0 6px;font-size:13px;font-weight:700;color:#12324f;background:#fff6c7;border-radius:6px;padding:3px 8px;margin-top:auto}.tk-ask{font-size:13px;font-weight:700;color:#05703a;text-decoration:none;border-top:1px dashed #cfd8e1;padding-top:8px}
    .more{text-align:center;margin:18px 0 0}.more a{display:inline-block;background:#ffd84d;color:#12324f;font-weight:700;text-decoration:none;border-radius:999px;padding:10px 22px}
    .sec{padding:40px 0}.sec h2{font-size:26px;margin:0 0 6px}.sec .lead{color:#5b6875;margin:0 0 20px}
    .duo{display:grid;grid-template-columns:320px 1fr;gap:28px;align-items:center}
    .duo img{width:100%;border-radius:20px;background:#dbe9f7}
    .ppl{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:14px}
    .pp{border:2px solid #12324f;border-radius:14px;padding:14px 16px;text-decoration:none;display:block}.pp b{font-size:18px}.pp p{margin:4px 0 0;font-size:14px;color:#3d4955}
    .pp .tel{display:inline-block;margin-top:6px;font-weight:700;color:#c43f22}
    .notes{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
    .note{background:#fff6c7;border-radius:4px;padding:18px 18px 16px;box-shadow:0 6px 14px rgba(18,50,79,.12);text-decoration:none;position:relative;transform:rotate(-1deg)}
    .note:nth-child(2){transform:rotate(1deg);background:#e3f4ff}.note:nth-child(3){background:#ffe6de}
    .note:before{content:"";position:absolute;top:-10px;left:50%;width:70px;height:20px;margin-left:-35px;background:rgba(255,255,255,.7);border:1px solid rgba(0,0,0,.06)}
    .note h3{margin:0 0 6px;font-size:21px}.note p{margin:0;font-size:15px;color:#3d4955}.note span{display:block;margin-top:10px;font-weight:700;color:#12324f}
    .cities{display:flex;flex-wrap:wrap;gap:10px}.cities a{border:2px solid #12324f;border-radius:999px;padding:6px 14px;text-decoration:none;font-weight:700}.cities a b{color:#c43f22;margin-left:4px}
    .cities a.hot{background:#12324f;color:#fff}.cities a.hot b{color:#ffd84d}
    .ask{background:#f2f6fa}.ask-in{display:flex;gap:20px;align-items:center;flex-wrap:wrap}.ask-in h2{margin:0}
    .btn-line{background:#05803c;color:#fff;text-decoration:none;font-weight:700;border-radius:999px;padding:12px 24px;font-size:17px}
    .ft{background:#12324f;color:#c8d6e5;padding:24px 0 96px;font-size:14px}.cta{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:1px solid #ddd;padding:8px 12px;display:flex;gap:8px;z-index:9}.cta a{flex:1;text-align:center;padding:12px;border-radius:8px;font-size:16px;color:#fff;text-decoration:none;font-weight:700}.cta .l{background:#05a14b}.cta .t{background:#12324f}@media(min-width:901px){.cta{display:none}.ft{padding-bottom:24px}}.ft a{color:#fff}.ft b{color:#fff}.ft-s{font-size:12px;opacity:.85}
    .pv{background:#e2553b;color:#fff;text-align:center;font-size:13px;padding:4px}
    .hd .hd-in{max-width:1340px;gap:14px}.hd nav{gap:14px}.hd nav a,.logo b,.hd-line{white-space:nowrap}
    @media(max-width:1320px){.hd .hd-in{flex-wrap:wrap;row-gap:6px;padding-top:6px}.hd nav{order:3;width:100%;margin:0;overflow-x:auto;scrollbar-width:none;padding:0 0 8px}.hd nav::-webkit-scrollbar{display:none}.hd-line{margin-left:auto}}
    @media(max-width:900px){.board{grid-template-columns:repeat(2,minmax(0,1fr))}.duo{grid-template-columns:1fr}.duo img{max-width:260px;margin:0 auto;display:block}.notes{grid-template-columns:1fr}.hd-in{flex-wrap:wrap;row-gap:6px;padding-top:6px}.hd nav{order:3;width:100%;margin:0;overflow-x:auto;scrollbar-width:none;gap:8px;padding:0 0 6px}.hd nav::-webkit-scrollbar{display:none}.hd nav a{flex:0 0 auto;border:1px solid #c9d3dc;border-radius:999px;padding:5px 12px;font-size:14px}.hd-line{margin-left:auto}.hero-k{margin-left:0}}
    @media(max-width:520px){.board{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.chips button{white-space:nowrap;padding:3px 10px;font-size:14px}.hero-sub{font-size:13px}.hero{padding:16px 0 22px}.hero-k a b{font-size:20px}.cd-head{margin:14px 0 10px}.tk-left{font-size:12px;padding:2px 7px}.tk-left b{font-size:16px}.tk-meta{font-size:12px}.tk-date{font-size:12px}.hero-k a{min-width:0;flex:1}.hero-k{width:100%}.tk h3{font-size:14px}.tk-price b{font-size:18px}.tk-price{gap:10px}.tk-body{padding:8px 10px 10px}.tk-ask{font-size:12px}.tk-see{font-size:12px;padding:2px 6px}
    .hero h1{font-size:26px}.hero-who img{width:72px;height:72px}.chips{margin-left:0}.ppl{grid-template-columns:1fr}.logo small{display:none}}
    /* 2026-11-28 長輩好讀好按（unslop 健檢第 1 步）：手機改單欄大卡、最小 14px、按鈕至少 44px */
    @media(max-width:520px){.board{grid-template-columns:1fr;gap:16px}.tk h3{font-size:18px}.tk-meta,.tk-date{font-size:15px}.tk-rd{font-size:14px;padding:1px 8px}.tk-left{font-size:14px;padding:4px 10px}.tk-left b{font-size:18px}.tk-price{gap:20px}.tk-price b{font-size:26px}.tk-price b.sm{font-size:18px}.tk-price small{font-size:14px}.tk-see{font-size:14px;padding:6px 10px}.tk-ask{font-size:15px;display:flex;align-items:center;min-height:44px}.tk-body{padding:14px 16px 16px}.chips{flex-wrap:wrap;overflow:visible;gap:8px}.chips button{min-height:44px;font-size:16px;padding:0 16px}.hero-sub{font-size:15px}.hero-k a small{font-size:14px}}
    """
    HEAD = lambda title, desc, ld, path="/": (f'<!doctype html><html lang="zh-Hant-TW"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{SITE}{path}"><meta property="og:locale" content="zh_TW"><meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{SITE}{path}"><meta property="og:image" content="{SITE}/og-tomin104.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image"><link rel="icon" href="/home/assets/favicon.svg" type="image/svg+xml"><meta name="theme-color" content="#12324f"><meta name="robots" content="index,follow,max-image-preview:large">'
            '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;700&display=swap" rel="stylesheet" media="(min-width:900px)"><!--HAND-->'
            f'<style>{CSS}</style>' + "".join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>' for j in ld) + '<link rel="alternate" type="application/rss+xml" title="最新法拍物件｜Tomin104 法拍網 Pitt&amp;Anna" href="https://tomin104.com/feed.xml"></head><body>'
            )

    # 2026-12-07 Anna 要學 OSE 的引導技巧：先說出客人的煩惱 → 答案 → 真實數字 → 放心 → 三步開始 → 只請他做一件小事。文字、數字都是自己的
    def q(tag, h, p, u, l): return f'<a class="gq" href="{u}"><span class="gt">{tag}</span><h3>{h}</h3><p>{p}</p><b>{l} →</b></a>'
    try: hist, win = json.load(open("data/win_hist.json", encoding="utf-8"))["HW178840"], next(w for w in json.load(open("data/win_records.json", encoding="utf-8")) if w["comm"] == "秀山莊" and w["date"] == "2026-11-26")
    except (FileNotFoundError, KeyError, StopIteration): hist, win = [], None
    proof = ""
    def more_cases():
        if not WAIT or not (WAIT[0] or WAIT[1]): return ""
        A, Bs, early, tot = WAIT; n = lambda v: f"{v:,.1f}".rstrip("0").rstrip("."); zh = "一二三四五"
        h = ('<style>.gh{font-size:21px;margin:26px 0 4px;color:#ffd84d}.gp{font-size:16px;color:#c8d6e5;margin:0 0 6px;max-width:44em}.gl{list-style:none;margin:0 0 6px;padding:0;max-width:680px}.gl a{display:block;padding:12px 0;border-bottom:1px solid #3a5672;color:#fff;text-decoration:none;font-size:16px;line-height:1.6}.gl b{display:block;font-size:18px}.gl em{font-style:normal;font-weight:700;color:#ffd84d}.gs .g1{background:#05803c;color:#fff}</style>')
        try: WC = json.load(open("data/wait_cases.json", encoding="utf-8"))
        except (FileNotFoundError, ValueError): WC = None
        go = '<i class="gv">看這間 →</i>'
        h += '<style>.gv{display:inline-block;margin-top:6px;font-style:normal;font-weight:700;color:#12324f;background:#ffd84d;border-radius:999px;padding:4px 14px;font-size:15px}</style>'
        if WC:
            A = A4 = []
            h += ('<h3 class="gh">應買時沒買，第四拍反而買更貴</h3><p class="gp">第三拍流標後，可以用第三拍底價應買。這幾間當時沒有人買，等到第四拍，得標價比應買價還高。</p><ul class="gl">' + "".join(
                f'<li><a href="{e(u)}"><b>{e(nm)}｜{e(d)}</b>應買價（第三拍底價）{n(a)} 萬，第四拍得標 <em>{n(w)} 萬</em>，多了 {n(w - a)} 萬（{e(dt)}）<br>{go}</a></li>' for nm, d, a, w, dt, u in WC["ying"]) + '</ul>'
                '<h3 class="gh">等到下一拍，不一定比較便宜</h3><p class="gp">流標降價後才有人標，得標價反而比前一拍的底價還高。</p><ul class="gl">' + "".join(
                f'<li><a href="{e(u)}"><b>{e(nm)}｜{e(d)}</b>第{p}拍底價 {n(a)} 萬沒人標，第{q}拍得標 <em>{n(w)} 萬</em>，多了 {n(w - a)} 萬（{e(dt)}）<br>{go}</a></li>' for nm, d, p, q, a, w, dt, u in WC["next"]) + '</ul>')
        else: A4 = [t for t in A if t[3] == 4]; A = [t for t in A if t[3] != 4]
        if A4:
            h += ('<h3 class="gh">應買時沒買，第四拍反而買更貴</h3><p class="gp">第三拍流標後，法院會公告應買，可以用第三拍底價買。這幾間當時沒有人買，等到第四拍，得標價比應買價還高。</p><ul class="gl">' + "".join(
                f'<li><a href="/h/{e(k)}"><b>{e(nm)}｜{e(d)}</b>應買價（第三拍底價）{n(hh[-2][2])} 萬，第四拍得標 <em>{n(w)} 萬</em>，多了 {n(w - hh[-2][2])} 萬（{e(dt)}）</a></li>' for k, nm, d, r, dt, hh, w in A4) + '</ul>')
        if A:
            h += '<h3 class="gh">等到下一拍，不一定比較便宜</h3><p class="gp">流標降價後才有人標，得標價反而比前一拍的底價還高。</p><ul class="gl">' + "".join(
                f'<li><a href="/h/{e(k)}"><b>{e(nm)}｜{e(d)}</b>第{zh[r - 2]}拍底價 {n(hh[-2][2])} 萬沒人標，第{zh[r - 1]}拍得標 <em>{n(w)} 萬</em>，多了 {n(w - hh[-2][2])} 萬（{e(dt)}）</a></li>' for k, nm, d, r, dt, hh, w in A) + '</ul>'
        if Bs:
            h += ('<h3 class="gh">也不是每間都等得到第三拍</h3><p class="gp">' + (f'最近 {tot} 筆得標紀錄，有 {early} 筆在第一拍或第二拍就被標走。' if tot >= 30 and early else "這幾間在第一拍或第二拍就被標走。") + '</p><ul class="gl">' + "".join(
                f'<li><a href="/h/{e(k)}"><b>{e(nm)}｜{e(d)}</b>第{zh[r - 1]}拍就有人標走，得標 <em>{n(w)} 萬</em>（{e(dt)}）<br>{go}</a></li>' for k, nm, d, r, dt, hh, w in Bs) + '</ul>')
        return h + ('<p class="gr" style="font-size:19px;margin-top:20px">有喜歡的，不用等到第三拍。</p><p class="gp">把案名傳給我們，先幫你看公告、算總成本，評估這一拍適不適合進場。</p>'
                    f'<p class="ga"><a class="g1" href="{LINE}" target="_blank" rel="noopener">傳案名，請我們評估</a></p>')
    if win and len(hist) == 3:
        top = hist[0][2]; n = lambda v: f"{v:,.1f}".rstrip("0").rstrip(".")
        bar = lambda t, v, z, c="": f'<div class="gb {c}"><span>{t}</span><i style="width:{v / top * 100:.0f}%"></i><b>{n(v)} 萬</b><em>{z}</em></div>'
        proof = (f'<section class="sec gs"><div class="wrap"><span class="gt">真實開標結果</span><h2 class="hand">同一間房，每一拍差多少？</h2><p class="lead">淡水秀山莊 3 樓，流標兩次，第三拍有人標走。</p><div class="gch">'
                 + "".join(bar(f"第{'一二三'[i]}拍底價", h[2], "流標" if h[3] == "流標" else "這一拍賣出") for i, h in enumerate(hist)) + bar("得標價", win["win"], "115/11/26", "on")
                 + f'</div><p class="gr" style="line-height:1.5">第二拍 {n(hist[1][2])} 萬沒人買，第三拍 {n(win["win"])} 萬才標走，比第二拍底價多 <b>{n(win["win"] - hist[1][2])} 萬</b></p><p class="ga" style="margin:6px 0 0"><a class="g2" href="/h/HW178840">看這間 →</a></p>'
                 + more_cases() + '<p class="ga"><a class="g2" href="/results">查其他社區標多少 →</a></p></div></section>')
    ck = lambda t: f"<li>{t}</li>"
    step = lambda i, t, p: f'<li><i>{i}</i><div><h3>{t}</h3><p>{p}</p></div></li>'
    fq = lambda a, b: f"<details><summary>{a}</summary><p>{b}</p></details>"
    guide = ("""<style>.gt{display:inline-block;background:#e3eef8;color:#12324f;font-weight:700;font-size:14px;border-radius:6px;padding:2px 10px;margin-bottom:8px}.gqs{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.gq{display:block;border:2px solid #12324f;border-radius:14px;padding:16px;text-decoration:none;background:#fff}.gq h3{margin:0 0 6px;font-size:20px;line-height:1.4;color:#12324f}.gq p{margin:0 0 8px;font-size:16px;color:#3d4955}.gq b{color:#12324f;font-size:16px}
.gs{background:#12324f;color:#fff}.gs .lead{color:#c8d6e5}.gs .gt{background:#ffd84d}.gch{max-width:680px}.gb{display:grid;grid-template-columns:96px 1fr;align-items:center;gap:2px 10px;margin:0 0 14px;font-size:16px}.gb span{grid-row:1/3}.gb i{height:16px;border-radius:4px;background:#7f9bb4}.gb b{font-size:18px}.gb em{font-style:normal;font-weight:400;font-size:14px;color:#c8d6e5;grid-column:2;margin-top:-4px}.gb.on i{background:#ffd84d}.gb.on b{color:#ffd84d;font-size:22px}
.gr{font-size:20px;margin:6px 0}.gr b{font-size:30px;color:#ffd84d}.gn{font-size:14px;color:#c8d6e5;margin:0 0 14px;max-width:44em}.ga{margin:14px 0 0;display:flex;flex-wrap:wrap;gap:10px}.g1,.g2{display:inline-flex;align-items:center;min-height:48px;border-radius:999px;padding:0 22px;font-size:17px;font-weight:700;text-decoration:none}.g1{background:#05803c;color:#fff}.g2{border:2px solid currentColor}
.gck{list-style:none;margin:0 0 18px;padding:0}.gck li{position:relative;padding:6px 0 6px 34px;font-size:17px}.gck li:before{content:"✓";position:absolute;left:0;top:7px;width:24px;height:24px;border-radius:50%;background:#12324f;color:#fff;font-size:14px;font-weight:700;text-align:center;line-height:24px}
.gst{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.gst li{display:flex;gap:12px;background:#fff;border:1px solid #cfd8e1;border-radius:14px;padding:16px}.gst i{flex:0 0 32px;height:32px;border-radius:50%;background:#12324f;color:#fff;font-style:normal;font-weight:700;text-align:center;line-height:32px}.gst h3{margin:2px 0 4px;font-size:19px}.gst p{margin:0;font-size:16px;color:#3d4955}
.gf details{border-bottom:1px solid #cfd8e1}.gf summary{cursor:pointer;min-height:48px;padding:12px 0;font-size:17px;font-weight:700;color:#12324f}.gf details p{margin:0 0 14px;font-size:16px;color:#3d4955}.gw>summary{cursor:pointer;min-height:48px;padding:12px 20px;max-width:1180px;margin:0 auto;font-size:17px;font-weight:700;color:#12324f}.gw .sec{padding-top:8px}
@media(max-width:900px){.gqs,.gst{grid-template-columns:1fr}.ytw{display:flex!important;overflow-x:auto;scroll-snap-type:x mandatory}.ytw>div{flex:0 0 84%;scroll-snap-align:start}}@media(max-width:520px){.board:not(.all) .tk:nth-of-type(n+6){display:none!important}}@media(min-width:521px){#tkmore{display:none}}#tkmore{display:block;width:100%;min-height:48px;margin-top:14px;border:2px solid #fff;border-radius:999px;background:transparent;color:#fff;font-size:17px;font-weight:700}</style>"""
      '<section class="sec"><div class="wrap"><h2 class="hand">想買法拍，你卡在哪一題？</h2><p class="lead">點你最擔心的那一題，先看答案。</p><div class="gqs">'
      + q("點交", "裡面還有人住，買了拿得到房子嗎？", "差在法院幫不幫你交屋。公告寫「如備註」，不等於不點交。", "/learn/delivery-or-not", "看怎麼分辨")
      + q("資金", "除了底價，還要準備多少錢？", "還有保證金、尾款、稅費、代書費，投標前就要算好。", "/learn/auction-costs-after-winning", "看要準備哪些錢")
      + q("時機", "現在標，還是等下一拍？", "等下去底價通常會再降，也可能先被別人標走。", "/learn/auction-rounds", "看每一拍差在哪")
      + '</div></div></section>' + proof +
      '<section class="sec"><div class="wrap duo"><img src="/home/assets/pitt_anna.webp" alt="Pitt 與 Anna（Q 版）"><div><span class="gt">我們是 Pitt &amp; Anna</span><h2 class="hand">你選喜歡的，我們來查</h2><ul class="gck">'
      + ck("投標前：公告、筆錄、產權逐條看，風險先講清楚") + ck("出價前：總共要準備多少錢，一次算給你看") + ck("得標後：點交、過戶，一路處理到交屋") +
      '</ul><div class="ppl"><a class="pp" href="/team/pitt"><b>黃先生 Pitt</b><p>產權調查、現場勘查、標價評估</p><span class="tel">0918-313-888</span></a>'
      '<a class="pp" href="/team/anna"><b>林小姐 Anna</b><p>投標諮詢、委託流程、點交與交屋協助</p><span class="tel">0986-678-928</span></a></div></div></div></section>'
      '<section class="sec" style="background:#fbfaf3"><div class="wrap"><h2 class="hand">怎麼開始？傳一個案名就好</h2><p class="lead">先問這間，再決定要不要委託。</p><ol class="gst">'
      + step(1, "傳案名或地址", "看到喜歡的，貼到 LINE@ 給我們。") + step(2, "我們回你風險重點", "點交、產權、屋況，公告寫了什麼，用白話講。") + step(3, "你再決定", "想標再談委託；覺得不適合，就繼續看別間。") +
      f'</ol><p class="ga"><a class="g1" href="{LINE}" target="_blank" rel="noopener">傳案名問這間</a><a class="g2" href="/list">我先看物件</a></p></div></section>'
      '<section class="sec"><div class="wrap gf"><h2 class="hand">決定之前，大家會先問</h2>'
      + fq("找你們代標要多少錢？", '服務費 2% 起，實際依案件報價，開立正式發票。<a href="/fees">看收費說明</a>') + fq("你們是合法公司嗎？", '是。財欣不動產管理顧問有限公司，統一編號 22857204；透明房訊品牌深耕法拍逾 40 年。<a href="/about">認識我們</a>')
      + fq("委託你們就一定標得到嗎？", "不保證。我們負責查風險、算成本、協助投標，最後由開標結果決定。") + fq("不點交的房子你們處理嗎？", '可以處理。每件狀況不同，要先看公告和現場。<a href="/cases">看成交案例</a>')
      + '</div></section>' + f'<details class="gw"><summary>看更多找我們的理由</summary>{WHY}</details>')

    city_cnt = {}
    for x in D["104"]:
        if x["區域"][:2] in ("金門", "澎湖", "連江"): continue   # 11/25 起離島不放
        if globals().get("IS_WAIT") and not IS_WAIT(x): continue   # 12/25：首頁件數跟「目前待標」同一套算法
        city_cnt[x["區域"][:2]] = city_cnt.get(x["區域"][:2], 0) + 1
    cities = sorted(city_cnt.items(), key=lambda t: ({"台北": 0, "新北": 1, "桃園": 2}.get(t[0], 3), -t[1]))
    total = sum(city_cnt.values())
    board = "".join(card(d, x) for d, x in soon[:12])
    vids, seen = [], set()
    for x in sorted([x for x in D["104"] if (VIDEOS or {}).get(x["編號"]) and open_date(x) and open_date(x) >= TODAY], key=open_date):
        for v, t in VIDEOS[x["編號"]]:
            # 12/25：影片標題寫的開標日已過（舊拍次的片）不放首頁，改找同案較新的片
            _m = re.search(r"(\d{1,2})/(\d{1,2})開標", t)
            if _m:
                try:
                    _vd = datetime.date(TODAY.year, int(_m.group(1)), int(_m.group(2)))
                    if _vd < TODAY and (TODAY - _vd).days < 200: continue
                except ValueError: pass
            if v not in seen: seen.add(v); vids.append((v, t)); break
    for v, t in VIDEOS_KNOW:
        _tk = re.split(r"[｜|]", t)[0].strip()   # 12/25：同一支知識片重複上傳（標題只差品牌名）只放一次
        if v not in seen and _tk not in seen: seen.add(v); seen.add(_tk); vids.append((v, t))
    vids = vids[:6]
    vsec = ('<section class="sec"><div class="wrap"><h2 class="hand">看 Pitt &amp; Anna 講法拍</h2><p class="lead">我們自己做的案件解說與法拍知識影片。'
            f'更多影片在 <a href="{YT}" target="_blank" rel="noopener">YouTube「我的法拍屋最新情報」</a></p>'
            + YT_CSS + '<div class="ytw">' + "".join(yt_card(v, t) for v, t in vids) + '</div></div></section>' + YT_JS) if vids and yt_card else ""

    ORG = {"@context": "https://schema.org", "@type": "RealEstateAgent", "@id": SITE + "/#organization", "legalName": "財欣不動產管理顧問有限公司", "name": "Tomin104 法拍網 Pitt&Anna", "url": SITE,
           "telephone": "+886-986-678-928", "parentOrganization": {"@type": "Organization", "name": "財欣不動產管理顧問有限公司"},
           "employee": [{"@type": "Person", "name": "Pitt", "url": f"{SITE}/team/pitt"}, {"@type": "Person", "name": "Anna", "url": f"{SITE}/team/anna"}],
           "sameAs": [YT, FB, "https://www.google.com/maps?cid=1592309115334733364"]}
    # 2026-12-02 SEO：全站只留一個品牌實體——有 build.py 傳來的 RealEstateAgent（@id /#org）就用它，避免首頁和內頁變成兩個不同的公司
    _org = [n for n in OLD_LD if n.get("@type") == "RealEstateAgent"]
    if _org: ORG = _org[0]; OLD_LD = [n for n in OLD_LD if n is not ORG]
    # 2026-12-08 第一眼就給理由：比附近實登便宜最多的 6 間（雙北桃園優先、要有合格照片）
    def drow(i, v, x):
        inf = x.get("資訊") or {}; d = open_date(x)
        sub = "｜".join(filter(None, [x["區域"].split("-")[0], ("第%s拍" % inf["拍次"]) if inf.get("拍次") else "公告應買", f"{d.month}/{d.day} 開標" if d else ""]))
        return (f'<a class="dr" href="/h/{e(x["編號"])}"><img {"" if i < 2 else "loading=lazy "}decoding="async" src="{e(COVER(real_photo(x)[0]))}" alt="{e(CNAME(x))} 法拍屋照片" width="112" height="84">'
                f'<div><h3>{e(CNAME(x))}</h3><p>{e(sub)}</p><p>底價 <b>{e(price(x))}</b></p><strong>比附近實登便宜約 {v:,} 萬</strong></div></a>')
    good = [(v, x) for v, x in DEALS if x["區域"][:2] in TW and real_photo(x) and not cover_bad(x)][:6]
    dsec = ("""<style>.drs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}.dr{display:flex;gap:12px;background:#fff;color:#18222d;border-radius:12px;padding:10px;text-decoration:none;min-width:0}.dr img{flex:0 0 112px;width:112px;height:84px;object-fit:cover;border-radius:8px;background:#e7edf3}.dr div{min-width:0}.dr h3{margin:0;font-size:16px;line-height:1.35}.dr p{margin:2px 0 0;font-size:14px;color:#4a5763}.dr p b{font-size:17px;color:#12324f}.dr strong{display:inline-block;margin-top:4px;background:#fdecea;color:#a3221a;border-radius:6px;padding:2px 8px;font-size:15px}.dnote{font-size:14px;color:#c8d6e5;margin:10px 0 0}
.nl{display:grid;grid-template-columns:1fr 1fr;gap:24px}.nl ul{list-style:none;margin:0;padding:0}.nl li a{display:flex;justify-content:space-between;gap:12px;min-height:48px;align-items:center;border-bottom:1px solid #cfd8e1;text-decoration:none;font-size:16px}.nl li span{min-width:0;overflow-wrap:anywhere}.nl li b{white-space:nowrap;color:#c43f22}.ar{display:flex;flex-wrap:wrap;gap:8px}.ar a{display:inline-flex;align-items:center;min-height:44px;border:1px solid #9fb0bf;border-radius:8px;padding:0 12px;text-decoration:none;font-size:15px}
@media(max-width:900px){.drs,.nl{grid-template-columns:1fr}}@media(max-width:520px){.hero h1{font-size:23px}}</style>"""
        f'<div class="cd-head"><h2 class="hand"><span>排行</span>比附近實登便宜最多</h2></div><div class="drs">' + "".join(drow(i, v, x) for i, (v, x) in enumerate(good)) + '</div>'
        f'<p class="dnote">用內政部同社區、同路段實登換算，底價不是成交價，以法院公告正本為準。</p><p class="more"><a id="dall" href="/deals">看全部 {len(DEALS)} 間便宜排行 →</a></p>') if len(good) >= 3 else ""
    # 2026-12-25 Anna「直接推」：排行下面加一排本週主打，照 data/home_pins.json 華經理首頁順序；只放有實拍照、開標日還沒到的
    psec = ""
    try:
        _bid = {x["編號"]: x for x in D["104"]}; _pk = []
        for h in json.load(open("data/home_pins.json", encoding="utf-8")).get("pins", []):
            x = _bid.get(h); d = open_date(x) if x else None
            if x and d and (d - TODAY).days >= 0 and real_photo(x) and not cover_bad(x) and "停拍" not in (x.get("狀態") or ""): _pk.append((d, x))
        if len(_pk) >= 3:
            psec = (f'<div class="cd-head"><h2 class="hand"><span>主打</span>本週主打</h2></div><div class="board all">' + "".join(card(d, x) for d, x in _pk[:12]) + '</div>')
    except Exception as _ex: print("首頁主打略過：", _ex)
    nli = lambda xs: "".join(f'<li><a href="/h/{e(x["編號"])}"><span>{e(x["區域"][:2])}{e(CNAME(x))}</span><b>{e(price(x))}</b></a></li>' for x in xs)
    tw1 = lambda xs: sorted(xs, key=lambda x: TW.index(x["區域"][:2]) if x["區域"][:2] in TW else 3)[:8]
    # 12/23 Anna「精選沒看到」：首頁放本週精選。分數讀選案評分唯一主程式 pick_score.py 的 評分_日期.json；只挑住宅、開標前 2 天內不放、要有實拍照
    fsec = ""
    try:
        import glob as _gb
        _sf = sorted(_gb.glob("../上架助手/data/拍況/評分_*.json"))[-1]
        _byid = {x["編號"]: x for x in D["104"]}; _fe = []
        for it in sorted(json.load(open(_sf, encoding="utf-8"))["items"], key=lambda r: -(r.get("分數") or 0)):
            x = _byid.get(it.get("HW")); d = open_date(x) if x else None
            if not x or it.get("排除") or (it.get("分數") or 0) < 6 or not d or (d - TODAY).days < 3 or not real_photo(x): continue
            if x.get("類型") not in ("大樓", "公寓", "透天", "一樓") or x.get("來源") == "國產署": continue
            _fe.append((d, x))
            if len(_fe) == 6: break
        if _fe:
            fsec = ('<section class="sec"><div class="wrap"><h2 class="hand">本週精選</h2><p class="lead">照我們的選案評分挑出來的住宅：拍次、點交、屋齡、和實價登錄比較，分數高的先放（開標前 2 天內不列）。</p>'
                    '<div class="board all">' + "".join(card(d, x) for d, x in _fe) + '</div></div></section>')
    except Exception as _ex: print("首頁精選略過：", _ex)
    nsec = ('<section class="sec" style="background:#f2f6fa"><div class="wrap nl">' + (f'<div><h2 class="hand">本週新上架法拍屋</h2><ul>{nli(tw1(NEW))}</ul><p class="ga"><a class="g2" href="/new">看全部新上架</a></p></div>' if NEW else "")
            + (f'<div><h2 class="hand">剛降價的法拍屋</h2><ul>{nli(tw1(CUT))}</ul><p class="ga"><a class="g2" href="/changes">看全部降價</a></p></div>' if CUT else "") + '</div></section>') if NEW or CUT else ""
    asec = ('<section class="sec"><div class="wrap"><h2 class="hand">雙北、桃園各區法拍屋</h2><div class="ar">' + "".join(f'<a href="{e(u)}">{e(a)}法拍屋（{n}）</a>' for a, u, n in AREAS) + '</div></div></section>') if AREAS else ""
    total = sum(city_cnt.values())
    home = (HEAD("法拍屋查詢與代標｜比實登便宜多少一眼看｜Tomin104 法拍網 Pitt&Anna", f"全台 {total} 間法拍屋，每天更新。哪一間底價比附近實登便宜、第幾拍、幾號開標、點不點交，一眼看懂。台北、新北、桃園法拍屋代標找 Pitt & Anna。", [ORG] + OLD_LD)
      + TOP +
      '<section class="hero" id="countdown"><div class="wrap">'
      '<div class="hero-top"><div class="hero-who"><img src="/home/assets/pitt_anna.webp" alt="Pitt 與 Anna（Q 版）">'
      '<div><h1 class="hand">法拍屋<mark>便宜多少</mark>一眼看</h1><p class="hero-sub">你的法拍購屋夥伴 Pitt &amp; Anna｜看懂公告、算清總成本、陪你到點交</p></div></div>'
      f'<div class="hero-k"><a href="/list?c=台北"><b>{city_cnt.get("台北", 0)}</b><small>台北</small></a><a href="/list?c=新北"><b>{city_cnt.get("新北", 0)}</b><small>新北</small></a><a href="/list?c=桃園"><b>{city_cnt.get("桃園", 0)}</b><small>桃園</small></a></div></div>'
      + dsec + psec +
      f'<a class="maplink" href="/map">打開地圖，在地圖上找全台法拍屋 →</a>'
      f'<div class="cd-head"><h2 class="hand"><span>倒數</span>雙北桃園 3～14 天內開標</h2>'
      f'<div class="chips" role="group" aria-label="選縣市"><button aria-pressed="true" data-c="">全部 {len(soon)}</button>'
      + "".join(f'<button aria-pressed="false" data-c="{c}">{c} {cnt[c]}</button>' for c in TW) + '</div></div>'
      f'<div class="board" id="board">{board}</div>'
      '<button type="button" id="tkmore" onclick="document.getElementById(&quot;board&quot;).classList.add(&quot;all&quot;);this.remove()">再看更多 3～14 天內開標</button>'
      f'<p class="more"><a id="soonall" data-n="{len(soon)}" href="/list?c={",".join(TW)}&d=3-14&ph=1">看全部雙北桃園 3～14 天內開標 →</a></p><p class="more"><a href="/results">法拍得標價查詢：最近標多少錢 →</a></p>'
      + '<div style="text-align:center">' + SHP.replace("%T%", f"台北、新北、桃園 3～14 天內開標法拍 {len(soon)} 件｜Tomin104 法拍網 Pitt&amp;Anna").replace("%U%", "/list?c=" + ",".join(TW) + f"&amp;d=3-14&amp;ph=1&amp;n={len(soon)}" + (f"&amp;f={soon[0][1]['編號']}" if soon else "")) + '</div>'
      '</div></section>'
      + fsec + nsec + guide + vsec +
      f'<section class="sec"><div class="wrap"><h2 class="hand">各縣市找物件</h2><p class="lead">全台 {total} 件，依司法院與金服法拍公告更新。</p><div class="cities">'
      + "".join(f'<a class="{"hot" if c in TW else ""}" href="{CITY_URL.get(c) or "/list?c=" + e(c)}">{e(c)}法拍屋<b>{n}</b></a>' for c, n in cities) + '</div></div></section>' + asec +
      f'<section class="sec ask"><div class="wrap ask-in"><h2 class="hand">看到喜歡的？傳案名給我們</h2><a class="btn-line" href="{LINE}" target="_blank" rel="noopener">加入 LINE@ 問物件</a>'
      '<span>或直接打給 Anna <a href="tel:0986678928"><b>0986-678-928</b></a></span></div></section>'
      + FOOT + '<div class="cta"><a class="l" href="https://lin.ee/Y2bGSIB" target="_blank" rel="noopener">LINE@ 問物件</a><a class="t" href="tel:0918313888">打電話</a></div>' +
      '<script>document.querySelectorAll(".chips button").forEach(function(b){b.onclick=function(){var c=b.dataset.c;document.getElementById("board").classList.add("all");var tm=document.getElementById("tkmore");if(tm)tm.remove();'
      'document.querySelectorAll(".chips button").forEach(function(x){x.setAttribute("aria-pressed",x===b)});'
      'document.querySelectorAll("#board .tk").forEach(function(t){t.style.display=(!c||t.dataset.c===c)?"":"none"});'
      # 12/05 Anna：選了新北，「看全部」要跟著變成新北
      'var da=document.getElementById("dall");if(da)da.href="/deals"+(c?"#"+encodeURIComponent(c):"");var m=document.getElementById("soonall");if(m){m.textContent="看全部"+(c?c+" ":"雙北桃園 ")+"3～14 天內開標 →";m.href="/list?c="+encodeURIComponent(c||"台北,新北,桃園").replace(/%2C/g,",")+"&d=3-14&ph=1";var z=document.getElementById("shp"),q=b.textContent.match(/[0-9]+/)[0],t=document.querySelector("#board .tk[data-c=\\""+c+"\\"] a[href^=\\"/h/\\"]")||document.querySelector("#board a[href^=\\"/h/\\"]");if(z){z.dataset.t=(c||"台北、新北、桃園")+" 3～14 天內開標法拍 "+q+" 件｜Tomin104 法拍網 Pitt&Anna";z.dataset.u="/list?c="+encodeURIComponent(c||"台北,新北,桃園").replace(/%2C/g,",")+"&d=3-14&ph=1&n="+q+(t?"&f="+t.getAttribute("href").split("/").pop():"")}}}})</script></body></html>')
    # 倒數板放 12 件；篩選縣市時要有該縣市的件，所以板子另外補齊每縣市至少 4 件
    extra = []
    for c in TW:
        have = [x for d, x in soon[:12] if x["區域"][:2] == c]
        extra += [card(d, x) for d, x in soon[12:] if x["區域"][:2] == c][:max(0, 4 - len(have))]
    home = home.replace(f'<div class="board" id="board">{board}</div>', f'<div class="board" id="board">{board}' + "".join(extra).replace('<article class="tk"', '<article class="tk" style="display:none" data-x="1"') + '</div>')
    home = home.replace('if(!c||t.dataset.c===c)', 'if(!c||t.dataset.c===c)')
    home = home.replace('t.style.display=(!c||t.dataset.c===c)?"":"none"', 't.style.display=((!c&&!t.dataset.x)||t.dataset.c===c)?"":"none"')
    # 12/08 手寫字型只抓標題用到的字（原本整套中文字型，手機要處理近 20 秒）
    hw = "".join(sorted(set(re.sub(r"<[^>]+>|&amp;|\s", "", "".join(re.findall(r'class="hand"[^>]*>(.*?)</h[1-3]>', home, re.S))) + "&")))
    home = home.replace("<!--HAND-->", f'<link rel="stylesheet" media="print" onload="this.media=&quot;all&quot;" href="https://fonts.googleapis.com/css2?family=LXGW+WenKai+TC:wght@700&amp;display=swap&amp;text={urllib.parse.quote(hw)}">', 1)
    write("site/index.html", home.replace("</body>", CLICK_JS + "</body>", 1))

    PEOPLE = {
     "pitt": {"n": "Pitt", "zh": "黃先生", "tel": "0918-313-888", "t": "+886-918-313-888",
              "do": ["產權調查：謄本、筆錄、使用情形先看清楚", "現場勘查：周邊環境、社區狀況", "標價評估：底價、行情與總成本一起算"],
              "say": "法拍不是越便宜越好，要先知道買到的是什麼。看不懂的地方，交給我們拆。"},
     "anna": {"n": "Anna", "zh": "林小姐", "tel": "0986-678-928", "t": "+886-986-678-928",
              "do": ["投標諮詢：哪件適合你、要準備多少錢", "委託與投標流程：一步一步說清楚", "點交與交屋協助：得標後一路陪你"],
              "say": "你只要決定喜不喜歡，其他流程我們陪你走。先傳案名給我，我幫你看。"},
    }
    for k, p in PEOPLE.items():
        other = "anna" if k == "pitt" else "pitt"
        ld = [{"@context": "https://schema.org", "@type": "Person", "name": p["n"], "alternateName": p["zh"] + " " + p["n"],
               "jobTitle": "法拍代標顧問", "telephone": p["t"], "url": f"{SITE}/team/{k}", "image": f"{SITE}/home/assets/pitt_anna.webp",
               "worksFor": {"@type": "RealEstateAgent", "name": "Tomin104 法拍網 Pitt&Anna", "url": SITE,
                            "parentOrganization": {"@type": "Organization", "name": "財欣不動產管理顧問有限公司"}},
               "knowsAbout": ["法拍屋", "法院拍賣", "點交", "代標", "投標保證金"], "areaServed": "台灣", "sameAs": [YT, FB, "https://www.google.com/maps?cid=1592309115334733364"]},
              {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                  {"@type": "ListItem", "position": 1, "name": "首頁", "item": SITE + "/"},
                  {"@type": "ListItem", "position": 2, "name": f'{p["zh"]} {p["n"]}', "item": f"{SITE}/team/{k}"}]}]
        pg = (HEAD(f'{p["zh"]} {p["n"]}｜法拍代標顧問｜Tomin104 法拍網 Pitt&Anna', f'{p["zh"]} {p["n"]}，Tomin104 法拍網 Pitt&Anna法拍代標顧問。' + "、".join(d.split("：")[0] for d in p["do"]) + f'。電話 {p["tel"]}。', ld, f"/team/{k}")
          + TOP + '<section class="sec"><div class="wrap duo"><img src="/home/assets/pitt_anna.webp" alt="Pitt 與 Anna（Q 版）">'
          f'<div><p style="margin:0 0 6px"><a href="/" onclick="if(document.referrer.indexOf(location.host)>-1&&history.length>1){{history.back();return false}}" style="display:inline-block;padding:7px 14px 7px 10px;border:1px solid #c9c2b2;border-radius:999px;color:#1d3b53;text-decoration:none;background:#fff">‹ 回上頁</a></p><p style="margin:0;color:#5b6875">首頁 › 認識我們</p><h1 class="hand" style="font-size:34px;margin:4px 0">{p["zh"]} {p["n"]}</h1>'
          f'<p class="lead">法拍代標顧問｜Tomin104 法拍網 Pitt&amp;Anna（夫妻雙人顧問）</p>'
          f'<p style="font-size:18px;background:#fff6c7;padding:12px 16px;border-radius:6px" class="hand">「{e(p["say"])}」</p>'
          '<h2 style="font-size:20px;margin:18px 0 6px">我負責</h2><ul>' + "".join(f"<li>{e(d)}</li>" for d in p["do"]) + '</ul>'
          f'<p><a class="btn-line" href="{LINE}" target="_blank" rel="noopener">LINE@ 問物件</a>　<a href="tel:{p["tel"].replace("-", "")}"><b>{p["tel"]}</b></a></p>'
          f'<p>服務範圍：全台（金門、澎湖、連江除外）｜品牌：透明房訊品牌深耕法拍逾 40 年</p>'
          f'<p>看我們的法拍影片：<a href="{YT}" target="_blank" rel="noopener">YouTube「我的法拍屋最新情報」</a>｜另一位顧問：<a href="/team/{other}">{PEOPLE[other]["zh"]} {PEOPLE[other]["n"]}</a></p>'
          '</div></div></section>' + FOOT + '<div class="cta"><a class="l" href="https://lin.ee/Y2bGSIB" target="_blank" rel="noopener">LINE@ 問物件</a><a class="t" href="tel:0918313888">打電話</a></div>' + '</body></html>')
        write(f"site/team/{k}.html", pg.replace("</body>", CLICK_JS + "</body>", 1))
    print("新首頁 3～14 天內開標雙北桃園（有實拍照）", len(soon), cnt)
    return len(soon)
