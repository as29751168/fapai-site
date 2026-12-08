"""收尾補強：整站產完之後跑一遍，把「缺分享圖、缺結構化資料」的頁面補齊。
2026-12-08 負責人同意這類小補強直接上線。只補缺的，已經有的不動；不改任何看得到的文字。
用法：build.py 最後會自動呼叫；也可以單獨跑 python polish.py
"""
import os, re, json, html

SITE = "https://tomin104.com"
OG = SITE + "/og.jpg"
_T = re.compile(r"<title>(.*?)</title>", re.S)
_D = re.compile(r'<meta name="description" content="(.*?)">', re.S)
_C = re.compile(r'<link rel="canonical" href="(.*?)">')
_CARD = '<meta name="twitter:card" content="summary">'

# 2026-12-08 負責人說「推」：標題結尾縮成自己的品牌「Pitt & Anna」（「104法拍網」是公司品牌，不單獨用，也不留在結尾佔字數）
_SUF = "｜Pitt &amp; Anna 104法拍網團隊"
_TT = re.compile(r'(<title>[^<]*?|<meta property="og:title" content="[^"]*?|<meta name="twitter:title" content="[^"]*?|<meta property="og:image:alt" content="[^"]*?)' + re.escape(_SUF) + r'(</title>|">)')

def short_title(h):
    return _TT.sub(lambda m: m.group(1) + "｜Pitt &amp; Anna" + m.group(2), h)

def polish_html(h):
    """回傳 (新內容, 補了分享圖嗎, 補了結構化資料嗎)"""
    if "<head" not in h or "</head>" not in h or 'http-equiv="refresh"' in h: return h, 0, 0
    h = short_title(h)
    t = _T.search(h)
    if not t: return h, 0, 0
    title = t.group(1).strip(); a = b = 0
    if 'property="og:image"' not in h and 'property="og:title"' in h:
        tag = (f'<meta property="og:image" content="{OG}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
               f'<meta property="og:image:alt" content="{title}"><meta name="twitter:card" content="summary_large_image">')
        h = h.replace(_CARD, tag, 1) if _CARD in h else h.replace("</head>", tag + "</head>", 1)
        a = 1
    c = _C.search(h)
    if "application/ld+json" not in h and c:
        d = _D.search(h)
        o = {"@context": "https://schema.org", "@type": "WebPage", "name": html.unescape(title), "url": html.unescape(c.group(1)), "inLanguage": "zh-Hant-TW",
             "isPartOf": {"@type": "WebSite", "name": "Pitt & Anna 104法拍網團隊", "url": SITE + "/"}, "publisher": {"@id": SITE + "/#org"}}
        if d: o["description"] = html.unescape(d.group(1))
        ld = '<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>"
        h = h.replace("</head>", ld + "</head>", 1); b = 1
    return h, a, b

def run(root="site"):
    na = nb = 0
    for dp, _, fs in os.walk(root):
        for f in fs:
            if not f.endswith(".html"): continue
            p = os.path.join(dp, f)
            try: h = open(p, encoding="utf-8").read()
            except Exception: continue
            n, a, b = polish_html(h)
            if n != h:
                open(p, "w", encoding="utf-8", newline="").write(n); na += a; nb += b
    print("收尾補強：補分享圖", na, "頁、補結構化資料", nb, "頁")
    return na, nb

if __name__ == "__main__":
    run()
