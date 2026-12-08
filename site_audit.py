"""官網巡檢：掃 site/ 產出一份數字（每天輕量看、每週一出報告用）。
用法：python site_audit.py            印出摘要
      python site_audit.py out.json   另存完整結果
只讀不寫 site/。"""
import os, re, sys, json, urllib.parse, collections

def audit(root="site"):
    pages = {}
    for dp, _, fs in os.walk(root):
        for f in fs:
            if f.endswith(".html"):
                p = os.path.join(dp, f); pages["/" + os.path.relpath(p, root).replace(os.sep, "/")] = open(p, encoding="utf-8", errors="replace").read()
    files = set()
    for dp, _, fs in os.walk(root):
        for f in fs: files.add("/" + os.path.relpath(os.path.join(dp, f), root).replace(os.sep, "/"))
    red = set()
    if os.path.exists(root + "/_redirects"):
        for l in open(root + "/_redirects", encoding="utf-8"):
            if l.strip() and not l.startswith("#"): red.add(urllib.parse.unquote(l.split()[0]))
    sm = set(re.findall(r"<loc>https://tomin104\.com(.*?)</loc>", open(root + "/sitemap.xml", encoding="utf-8").read())) if os.path.exists(root + "/sitemap.xml") else set()
    sm = {urllib.parse.unquote(u) or "/" for u in sm}
    def exists(u):
        u = urllib.parse.unquote(u.split("#")[0].split("?")[0])
        if not u or u == "/": return True
        return u in files or u + ".html" in files or u.rstrip("/") + "/index.html" in files or u in red or u.rstrip("/") in red or u.startswith(("/api/", "/cdn-cgi/"))
    R = collections.OrderedDict(); idx = {}
    for u, h in pages.items():
        if 'http-equiv="refresh"' in h: continue
        if re.search(r'<meta name="robots" content="[^"]*noindex', h): continue
        idx[u] = h
    sec = collections.Counter((u.split("/")[1] if u.count("/") > 1 else "(根目錄)") for u in idx)
    def lack(test): return sorted(u for u, h in idx.items() if not test(h))
    title = {u: (re.search(r"<title>(.*?)</title>", h, re.S) or [0, ""])[1] for u, h in idx.items()}
    dup = [t for t, n in collections.Counter(title.values()).items() if n > 1 and t]
    bad = collections.Counter()
    for u, h in idx.items():
        hh = re.sub(r"<script.*?</script>", "", h, flags=re.S)
        for l in set(re.findall(r'href="(/[^"#?]*)', hh)):
            if not l.startswith("//") and not exists(l): bad[l] += 1
    noalt = 0; imgs = 0
    for h in idx.values():
        for m in re.findall(r"<img\b[^>]*>", h):
            if "pitt_anna.webp" in m: continue   # 頁首小頭像是裝飾，連結本身有說明文字
            imgs += 1
            if not re.search(r'alt="[^"]+', m): noalt += 1
    def clean(u): return (u[:-5] if u.endswith(".html") else u).replace("/index", "") or "/"
    notsm = sorted(clean(u) for u in idx if clean(u) not in sm and clean(u) not in ("/404",))
    R["總頁數"] = len(pages); R["可收錄頁數"] = len(idx); R["各區可收錄"] = dict(sec.most_common())
    R["缺標題"] = lack(lambda h: re.search(r"<title>\S", h)); R["缺摘要"] = lack(lambda h: '<meta name="description" content="' in h)
    R["缺標準網址"] = lack(lambda h: 'rel="canonical"' in h); R["重複標題"] = dup
    R["缺分享圖"] = lack(lambda h: 'property="og:image"' in h); R["缺結構化資料"] = lack(lambda h: "application/ld+json" in h)
    R["壞連結"] = dict(bad.most_common(50)); R["內容圖片數"] = imgs; R["內容圖片缺替代文字"] = noalt
    R["sitemap 網址數"] = len(sm); R["可收錄但不在 sitemap"] = notsm
    R["sitemap 裡找不到頁面"] = sorted(u for u in sm if not exists(u))
    R["有常見問答標記的頁數"] = sum(1 for h in idx.values() if '"FAQPage"' in h)
    R["llms.txt"] = os.path.exists(root + "/llms.txt"); R["robots.txt"] = os.path.exists(root + "/robots.txt")
    return R

if __name__ == "__main__":
    R = audit()
    for k, v in R.items():
        print(f"{k}：{len(v) if isinstance(v, (list, dict)) and k != '各區可收錄' else v}")
    if len(sys.argv) > 1: json.dump(R, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
