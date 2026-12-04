"""2026-12-04 Anna：物件頁「比實登便宜多少」。只在底價每坪明顯低於附近實價登錄時才寫，沒有便宜就不寫、也不標示。
資料：內政部實價登錄（本機 實價資料\\<期別>\\lvr_landcsv.zip，不放進 repo）。結果存 data/realprice.json（每件只存比較結果），
本機沒有實價資料時（例如別台電腦重建）沿用上次的 data/realprice.json。

比較規則（保守）：
- 只比住宅：大樓（住宅大樓／華廈）、公寓、透天；「一樓」「其它」類不比（店面行情差太多）
- 排除備註有親友、特殊關係、瑕疵、凶、急買急賣、政府、法拍、持分、預售；排除非住家用、一筆交易多棟
- 大樓、公寓不拿一樓成交來比（一樓常是店面）
- 物件有車位 → 只跟「有車位」的成交比，每坪都含車位；沒車位 → 只跟沒車位的比
- 比較範圍由近到遠：同社區（同路段同門牌號，或同路段同完工年月）≥3 筆 → 同路段同型態屋齡差 5 年內 ≥3 筆 → 同區同型態屋齡差 5 年內 ≥5 筆
- 坪數要相近（大樓公寓 ±50%，透天 ±30% 且只比同路段以內）；持分、未保存、工業不比
- 取中位數；底價每坪比中位數低 5% 以上才寫；同社區以外低超過 40% 視為可能不同類，不寫
"""
import csv, glob, io, json, os, re, statistics, zipfile

LVR_ROOT = r"C:\Users\user\Downloads\CC 暫存區\實價資料"
OUT = "data/realprice.json"
LETTER = {"台北": "a", "台中": "b", "基隆": "c", "台南": "d", "高雄": "e", "新北": "f", "宜蘭": "g", "桃園": "h", "嘉義市": "i", "新竹縣": "j",
          "苗栗": "k", "南投": "m", "彰化": "n", "新竹市": "o", "雲林": "p", "嘉義縣": "q", "屏東": "t", "花蓮": "u", "台東": "v"}
SKIP = re.compile("親友|員工|特殊|瑕疵|凶|兇|急買|急賣|政府|法拍|持分|預售|毛胚|附屬建物|增建|未登記")
FULL = str.maketrans("０１２３４５６７８９－", "0123456789-")
CN = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
MIN_N = {"同社區": 3, "同路段": 3, "同區": 5}
CHEAP = 0.95


def _norm(s):
    return str(s or "").replace("臺", "台").translate(FULL).replace("之", "-")


def _addr_key(addr):
    """門牌 → (區, 路段, 巷弄號)；路段含「段」"""
    t = _norm(addr)
    t = re.sub(r"^.*?[市縣]", "", t, count=1)
    m = re.match(r"(.{1,4}?[區鄉鎮市])(.+?(?:路|街|大道|道)(?:[一二三四五六七八九十\d]+段)?)((?:\d+巷)?(?:\d+弄)?)(\d+(?:-\d+)?)號", t)
    if not m: return None
    return m.group(1), m.group(2), m.group(3) + m.group(4)


def _city(full_addr):
    t = _norm(full_addr)
    if t.startswith("嘉義市"): return "嘉義市"
    if t.startswith("嘉義縣"): return "嘉義縣"
    if t.startswith("新竹市"): return "新竹市"
    if t.startswith("新竹縣"): return "新竹縣"
    return t[:2]


def _num(v):
    try: return float(v or 0)
    except ValueError: return 0.0


def _roc_age(ym, now_roc):
    ym = _norm(ym).zfill(7)
    return now_roc - int(ym[:3]) if ym[:3].isdigit() and int(ym[:3]) > 0 else None


_CACHE = {}
def _load(letter):
    if letter in _CACHE: return _CACHE[letter]
    seen, out = set(), []
    for z in sorted(glob.glob(os.path.join(LVR_ROOT, "*", "*.zip"))):
        with zipfile.ZipFile(z) as f:
            n = f"{letter}_lvr_land_a.csv"
            if n not in f.namelist(): continue
            for r in list(csv.DictReader(io.StringIO(f.read(n).decode("utf-8-sig"))))[1:]:
                if r.get("編號") in seen: continue
                seen.add(r.get("編號")); out.append(r)
    _CACHE[letter] = out
    return out


def _floor1(r):
    return (r.get("移轉層次") or "").startswith("一層")


def _park(r):
    m = re.search(r"車位(\d+)", r.get("交易筆棟數") or "")
    return bool(m and int(m.group(1)) > 0) or _num(r.get("車位移轉總面積平方公尺")) > 0


def _clean(r):
    if "房地" not in (r.get("交易標的") or ""): return False
    if SKIP.search(r.get("備註") or ""): return False
    if "住" not in (r.get("主要用途") or ""): return False
    m = re.search(r"建物(\d+)", r.get("交易筆棟數") or "")
    if not m or int(m.group(1)) != 1: return False
    return _num(r.get("總價元")) > 0 and _num(r.get("建物移轉總面積平方公尺")) > 5


def _unit(r):
    return _num(r["總價元"]) / (_num(r["建物移轉總面積平方公尺"]) * 0.3025) / 10000


TYPE = {"大樓": ("住宅大樓", "華廈"), "公寓": ("公寓",), "透天": ("透天厝",)}


def compare(x, now_roc):
    inf = x.get("資訊") or {}
    kinds = TYPE.get(x.get("類型", ""))
    if not kinds: return None
    if re.search(r"持分|未保存|工業|廠房", x.get("地址", "") + (inf.get("筆錄") or "")): return None
    full = inf.get("完整地址") or ""
    city = _city(full)
    letter = LETTER.get(city)
    key = _addr_key(full)
    try:
        price = float(re.sub(r"[^\d.]", "", x.get("價格", "")))
        ping = float(re.sub(r"[^\d.]", "", inf.get("總登記坪數", "")))
    except ValueError: return None
    if not (letter and key and price > 0 and ping > 3): return None
    m_age = re.search(r"(\d+)", inf.get("屋齡", ""))
    age = int(m_age.group(1)) if m_age else None
    parts = sum(_num(inf.get(k)) for k in ("主建物", "附屬建物", "公共設施"))
    has_park = (parts > 0 and ping - parts > 2) or ("車位" in (inf.get("筆錄") or "") and parts == 0)
    dist, road, door = key
    rows = []
    for r in _load(letter):
        if r.get("鄉鎮市區") != dist or not (r.get("建物型態") or "").startswith(kinds) or not _clean(r): continue
        if x.get("類型") != "透天" and _floor1(r): continue
        if _park(r) != has_park: continue
        k2 = _addr_key(r.get("土地位置建物門牌"))
        if not k2: continue
        a2 = _num(r["建物移轉總面積平方公尺"]) * 0.3025
        lo, hi = (0.7, 1.3) if x.get("類型") == "透天" else (0.5, 1.5)
        if not (ping * lo <= a2 <= ping * hi): continue
        rows.append((r, k2, _roc_age(r.get("建築完成年月"), now_roc)))
    my_built = None
    tiers = []
    same_door = [t for t in rows if t[1][1] == road and t[1][2] == door]
    if same_door:   # 同門牌的完工年月 → 同路段同完工年月視為同社區
        bs = {(t[0].get("建築完成年月") or "")[:5] for t in same_door if t[0].get("建築完成年月")}
        my_built = bs if len(bs) == 1 else None
    comm = [t for t in rows if t[1][1] == road and (t[1][2] == door or (my_built and (t[0].get("建築完成年月") or "")[:5] in my_built))]
    tiers.append(("同社區", comm))
    near_age = (lambda a: a is not None and age is not None and abs(a - age) <= 5)
    tiers.append(("同路段", [t for t in rows if t[1][1] == road and near_age(t[2])]))
    if x.get("類型") != "透天": tiers.append(("同區", [t for t in rows if near_age(t[2])]))
    for name, ts in tiers:
        if len(ts) < MIN_N[name]: continue
        units = sorted(_unit(t[0]) for t in ts)
        med = statistics.median(units)
        mine = price / ping
        if mine > med * CHEAP: return {"tier": name, "n": len(ts), "cheaper": False}
        if name != "同社區" and mine < med * 0.6: return {"tier": name, "n": len(ts), "cheaper": False, "skip": "差太多，可能不是同類物件"}
        dates = sorted(_norm(t[0].get("交易年月日")) for t in ts)
        return {"tier": name, "n": len(ts), "cheaper": True, "unit": round(mine, 1), "med": round(med, 1),
                "diff": round(med - mine, 1), "pct": round((1 - mine / med) * 100), "park": has_park,
                "from": dates[0][:5], "to": dates[-1][:5]}
    return None


def build_all(items, now_roc):
    if not glob.glob(os.path.join(LVR_ROOT, "*", "*.zip")):
        try: return json.load(open(OUT, encoding="utf-8"))
        except Exception: return {}
    res = {}
    for x in items:
        try: c = compare(x, now_roc)
        except Exception: c = None
        if c: res[x["編號"]] = c
    json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    return res
