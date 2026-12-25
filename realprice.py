"""實價登錄比對：網站組與謄本清冊組合併成同一套（2026-12-04 Anna「兩套合併」）。
網站物件頁「比實登便宜多少」和產權健檢內部版都用這裡的 query()；
上架助手\\tools\\謄本清冊\\實登比對.py 只是轉接，規則都在這個檔。

資料：只用內政部實價登錄開放資料，兩個資料夾一起讀、用「編號」去重（不放進 repo）：
  CC 暫存區\\實價資料\\<期別>\\*.zip、CC 暫存區\\上架助手\\data\\實價登錄\\zip\\*.zip
本機沒有實價資料時（例如別台電腦重建）網站沿用上次的 data/realprice.json。

比較規則（兩套取較嚴的，保守）：
- 排除：備註有親友、員工、特殊關係、債權債務、瑕疵、凶、急買急賣、政府、法拍、持分、預售、增建等；非住家用；一筆交易多棟
- 型態：大樓（住宅大樓）、華廈、公寓、透天（只比透天厝，不比店面）、套房；網站的「大樓」= 住宅大樓＋華廈
- 樓層：本案一樓只跟一樓比；其他大樓公寓不拿一樓成交來比（一樓常是店面）
- 車位：有車位只跟有車位的比、每坪含車位；沒車位只跟沒車位的比
- 透天屋齡 30 年以上、有土地坪數：改比「土地每坪」（老透天價值在地）
- 坪數要相近（大樓公寓 ±50%、透天 ±30%）；土地每坪不限坪數
- 範圍由近到遠：同社區（同路段同門牌、門牌區間含本案，或同路段同完工年月）≥3 筆
  → 同路段、屋齡差 5 年內 ≥3 筆 → 同區、屋齡差 5 年內 ≥5 筆
- 取最近 30 筆的中位數
- 參考性高＝同社區、同路段，或非透天的同區；網站只用參考性高的
- 底價每坪比中位數低 5% 以上才算便宜；同社區以外低超過 40% 視為可能不同類，不寫
- 不便宜就不寫差額
"""
import csv, glob, io, json, os, re, statistics, zipfile

ROOT = r"C:\Users\user\Downloads\CC 暫存區"
ZIP_GLOBS = [os.path.join(ROOT, "實價資料", "*", "*.zip"), os.path.join(ROOT, "上架助手", "data", "實價登錄", "zip", "*.zip")]
OUT = "data/realprice.json"
SRC = "內政部不動產交易實價查詢服務網（實價登錄開放資料）"
LETTER = {"台北市": "a", "台中市": "b", "基隆市": "c", "台南市": "d", "高雄市": "e", "新北市": "f", "宜蘭縣": "g", "桃園市": "h",
          "嘉義市": "i", "新竹縣": "j", "苗栗縣": "k", "南投縣": "m", "彰化縣": "n", "新竹市": "o", "雲林縣": "p", "嘉義縣": "q",
          "屏東縣": "t", "花蓮縣": "u", "台東縣": "v"}
SKIP = re.compile("親友|員工|特殊|債權債務|瑕疵|凶|兇|非自然|身故|急買|急賣|政府|法拍|拍賣|持分|共有人|預售|毛胚|增建|頂樓加蓋|"
                  "未登記|地上權|公共設施保留地|二親等|股東")
TYPES = {"大樓": ("住宅大樓",), "華廈": ("華廈",), "大樓華廈": ("住宅大樓", "華廈"), "公寓": ("公寓",), "透天": ("透天厝",), "套房": ("套房",)}
FULL = str.maketrans("０１２３４５６７８９－～", "0123456789-~")
PING = 0.3025
CHEAP = 0.95
TIER_MIN = {"同社區": 3, "同路段": 3, "同區": 5}


def norm(s):
    return str(s or "").replace("臺", "台").translate(FULL).replace(" ", "")


def num(v):
    try: return float(str(v or 0).replace(",", ""))
    except ValueError: return 0.0


def parse_addr(addr):
    """門牌 → dict(縣市, 區, 路, 門, 號)；路含「段」、門＝巷弄＋號"""
    t = norm(addr)
    m = re.match(r"(.{2,3}?[市縣])(.{1,4}?[區鄉鎮市])(.*)", t)
    if not m: return None
    rest = re.sub(r"^.{1,5}?[里村](\d+鄰)?", "", m.group(3)) if re.search(r"[里村]", m.group(3)[:6]) else m.group(3)
    r = re.match(r"(.+?(?:路|街|大道|道)(?:[一二三四五六七八九十\d]+段)?)((?:\d+巷)?(?:\d+弄)?)(\d+)(?:[-之]\d+)?(?:~\d+)?號", rest)
    if not r:
        r2 = re.match(r"(.+?(?:路|街|大道|道)(?:[一二三四五六七八九十\d]+段)?)", rest)
        return dict(縣市=m.group(1), 區=m.group(2), 路=r2.group(1) if r2 else "", 門="", 號=None)
    return dict(縣市=m.group(1), 區=m.group(2), 路=r.group(1), 門=r.group(2) + r.group(3), 號=int(r.group(3)), 巷=r.group(2))


def roc_ym(s):
    s = norm(s).strip()
    if len(s) >= 6 and s[:-4].isdigit() and int(s[:-4]) > 0:
        return int(s[:-4]), int(s[-4:-2])
    return None


def age_of(s, now):
    ym = roc_ym(s)
    return None if not ym else now[0] - ym[0] + (now[1] - ym[1]) / 12


_CACHE = {}
def load(letter):
    if letter in _CACHE: return _CACHE[letter]
    seen, out = set(), []
    for z in sorted(sum((glob.glob(g) for g in ZIP_GLOBS), [])):
        try: f = zipfile.ZipFile(z)
        except zipfile.BadZipFile: continue
        with f:
            n = f"{letter}_lvr_land_a.csv"
            if n not in f.namelist(): continue
            for r in csv.DictReader(io.StringIO(f.read(n).decode("utf-8-sig"))):
                k = r.get("編號")
                if not k or (r.get("鄉鎮市區") or "").startswith("The ") or k in seen: continue
                seen.add(k); out.append(r)
    _CACHE[letter] = out
    return out


def has_data():
    return any(glob.glob(g) for g in ZIP_GLOBS)


def record(r, now):
    """一筆成交 → 明細（每坪：不含車位；含車位每坪；土地每坪）"""
    if "房地" not in (r.get("交易標的") or "") or SKIP.search(r.get("備註") or ""): return None
    m = re.search(r"建物(\d+)", r.get("交易筆棟數") or "")
    if not m or int(m.group(1)) != 1: return None
    tp, cp = num(r.get("總價元")), num(r.get("車位總價元"))
    ba, ca, la = num(r.get("建物移轉總面積平方公尺")), num(r.get("車位移轉總面積平方公尺")), num(r.get("土地移轉總面積平方公尺"))
    if tp <= 0 or ba - ca <= 3: return None
    mc = re.search(r"車位(\d+)", r.get("交易筆棟數") or "")
    car = bool(mc and int(mc.group(1)) > 0) or ca > 0
    ymd = norm(r.get("交易年月日")).strip()
    return dict(日期=f"{ymd[:-4]}/{ymd[-4:-2]}/{ymd[-2:]}" if len(ymd) >= 6 else ymd, ym=roc_ym(ymd), 門牌=norm(r.get("土地位置建物門牌")),
                型態=(r.get("建物型態") or "").split("(")[0], 樓層=r.get("移轉層次") or "", 總樓層=r.get("總樓層數") or "",
                屋齡=age_of(r.get("建築完成年月"), now), 完工=(norm(r.get("建築完成年月")) or "")[:5], 主要用途=r.get("主要用途") or "",
                有車位=car, 建坪=round(ba * PING, 2), 土地坪=round(la * PING, 2), 總價萬=round(tp / 1e4, 1),
                每坪萬=None if (car and cp == 0) else round((tp - cp) / 1e4 / ((ba - ca) * PING), 1),
                含車位每坪萬=round(tp / 1e4 / (ba * PING), 1),
                土地每坪萬=round(tp / 1e4 / (la * PING), 1) if la > 3 else None, 備註=r.get("備註") or "")


def _first_floor(x):
    return bool(re.match(r"^一層($|[,，])", x["樓層"]))


def _door_hit(x, A):
    """同門牌、或成交門牌是區間（例：1~11號）且含本案門牌"""
    B = parse_addr(x["門牌"])
    if not B or B["路"] != A["路"] or A["號"] is None: return False
    if (B.get("巷") or "") != (A.get("巷") or ""): return False
    m = re.search(r"(\d+)~(\d+)號", x["門牌"])
    if m: return int(m.group(1)) <= A["號"] <= int(m.group(2))
    return B["號"] == A["號"]


def query(addr, typ, age=None, ping=None, car=False, first=False, land_ping=None, base_wan=None, now=(115, 12)):
    """回傳完整結果（明細、中位數、參考性、便宜與否）。查不到回 {"結果": "查不到", "原因": …}"""
    A = parse_addr(addr)
    if not A or not A["路"]: return {"結果": "查不到", "原因": "地址無法解析"}
    if not has_data(): return {"結果": "查不到", "原因": "實登資料未下載"}
    letter = LETTER.get(A["縣市"])
    if not letter: return {"結果": "查不到", "原因": f"開放資料沒有 {A['縣市']}"}
    want = TYPES.get(typ)
    if not want: return {"結果": "查不到", "原因": f"型態「{typ or '不明'}」不比"}
    land = typ == "透天" and (age or 0) >= 30 and bool(land_ping and land_ping > 3)
    key = "土地每坪萬" if land else ("含車位每坪萬" if car else "每坪萬")
    lo, hi = (0.7, 1.3) if typ == "透天" else (0.5, 1.5)
    base = []
    for r in load(letter):
        if r.get("鄉鎮市區") != A["區"] or not (r.get("建物型態") or "").startswith(want): continue
        x = record(r, now)
        if not x or not x.get(key): continue
        if not first and "住" not in x["主要用途"]: continue
        if not land and car != x["有車位"]: continue
        if typ != "透天":
            if first != _first_floor(x): continue
        if not land and ping and not (ping * lo <= x["建坪"] <= ping * hi): continue
        base.append(x)
    road = [x for x in base if A["路"] in x["門牌"]]
    same_door = [x for x in road if _door_hit(x, A)]
    built = {x["完工"] for x in same_door if x["完工"]}
    built = built if len(built) == 1 else set()
    near = (lambda x: age is None or x["屋齡"] is None or abs(x["屋齡"] - age) <= 5)
    sd = {id(x) for x in same_door}
    tiers = [("同社區", [x for x in road if id(x) in sd or (built and x["完工"] in built)]),
             ("同路段", [x for x in road if near(x)]),
             ("同區", [x for x in base if near(x)])]
    name, hit = None, []
    same_n = len(tiers[0][1])
    for n, xs in tiers:
        # 12/04 Anna（fapai-comps-pick-advantage）：大樓一律先用同棟／同社區，有 1 筆就用（舊成交可當優點），同社區沒資料才往外
        if len(xs) >= (1 if (n == "同社區" and typ == "大樓華廈") else TIER_MIN[n]):
            name, hit = n, xs
            break
    if not name:
        return {"結果": "查不到", "原因": f"{A['區']}{typ}{'一樓' if first else ''}近期可比較的交易不夠", "型態": typ}
    hit.sort(key=lambda x: x["ym"] or (0, 0), reverse=True)
    hit = hit[:30]
    yms = [x["ym"] for x in hit if x["ym"]]
    vals = [x[key] for x in hit]
    med = round(statistics.median(vals), 1)
    basis = {"土地每坪萬": "土地每坪", "含車位每坪萬": "含車位每坪", "每坪萬": "建物每坪"}[key]
    R = {"結果": "有", "出處": SRC, "層級": name, "型態": typ, "比較基準": basis, "有車位": bool(car and not land),
         "範圍": f"{A['縣市']}{A['區']}{A['路'] if name != '同區' else ''}｜{name}｜{typ}" + ("｜一樓" if first else "")
         + ("｜有車位" if car and not land else "") + (f"｜屋齡 {age:.0f}±5 年" if age is not None and name != "同社區" else ""),
         "期間": f"{min(yms)[0]}年{min(yms)[1]}月～{max(yms)[0]}年{max(yms)[1]}月" if yms else "",
         "起": "%03d%02d" % min(yms) if yms else "", "迄": "%03d%02d" % max(yms) if yms else "",
         "筆數": len(hit), "實登每坪萬": med, "每坪最低萬": min(vals), "每坪最高萬": max(vals), "明細": hit,
         "參考性": "高" if name in ("同社區", "同路段") or typ != "透天" else "低", "同社區筆數": same_n}
    div = land_ping if land else ping
    if base_wan and div:
        bp = round(base_wan / div, 1)
        R["底價每坪萬"], R["底價比實登"] = bp, round(bp / med, 2)
        R["便宜"] = bp <= med * CHEAP
        if R["便宜"] and name != "同社區" and bp < med * 0.6:
            R["便宜"], R["不寫原因"] = False, "差太多，可能不是同類物件"
        R["每坪便宜萬"] = round(med - bp, 1) if R["便宜"] else None   # 不便宜就不寫差額
    return R


# ---------------- 網站物件頁 ----------------
SITE_TYPE = {"大樓": "大樓華廈", "公寓": "公寓", "透天": "透天"}


def site_compare(x, now_roc):
    inf = x.get("資訊") or {}
    typ = SITE_TYPE.get(x.get("類型", ""))
    if not typ: return None
    if re.search(r"持分|未保存|工業|廠房", x.get("地址", "") + (inf.get("筆錄") or "")): return None
    try:
        price = float(re.sub(r"[^\d.]", "", x.get("價格", "")))
        ping = float(re.sub(r"[^\d.]", "", inf.get("總登記坪數", "")))
    except ValueError: return None
    if not (price > 0 and ping > 3): return None
    m = re.search(r"([\d.]+)", inf.get("屋齡", ""))
    age = float(m.group(1)) if m else None
    try: land_ping = float(re.sub(r"[^\d.]", "", inf.get("土地登記總坪數", "")) or 0)
    except ValueError: land_ping = 0
    parts = sum(num(inf.get(k)) for k in ("主建物", "附屬建物", "公共設施"))
    car = (parts > 0 and ping - parts > 2) or ("車位" in (inf.get("筆錄") or "") and parts == 0)
    full = inf.get("完整地址") or x.get("地址", "")
    first = typ != "透天" and bool(re.search(r"號(1|一)樓$", norm(full)))
    R = query(full, typ, age=age, ping=ping, car=car, first=first, land_ping=land_ping, base_wan=price, now=(now_roc, 12))
    if R.get("結果") != "有" or R.get("參考性") != "高" or "便宜" not in R: return None
    out = {"tier": R["層級"], "n": R["筆數"], "cheaper": R["便宜"], "same_n": R.get("同社區筆數", 0)}
    if R.get("不寫原因"): out["skip"] = R["不寫原因"]
    if R["便宜"]:
        out.update(unit=R["底價每坪萬"], med=R["實登每坪萬"], diff=R["每坪便宜萬"], pct=round((1 - R["底價每坪萬"] / R["實登每坪萬"]) * 100),
                   park=R["有車位"], basis=R["比較基準"], ping=round(land_ping if R["比較基準"] == "土地每坪" else ping, 2),
                   **{"from": R["起"], "to": R["迄"]})
        # 12/25 行銷長／營運總管：1～2 筆不寫中位數，逐筆列；太舊（超過 3 年）、特殊交易（親友、含增建…）要註記
        key = {"土地每坪": "土地每坪萬", "含車位每坪": "含車位每坪萬", "建物每坪": "每坪萬"}[R["比較基準"]]
        hit = R.get("明細") or []
        if R["筆數"] <= 2: out["few"] = [{"ym": "%03d/%02d" % x["ym"] if x.get("ym") else "", "unit": x.get(key)} for x in hit]
        flags = []
        cut = (now_roc - 3) * 12 + 12
        if hit and all(x.get("ym") and x["ym"][0] * 12 + x["ym"][1] < cut for x in hit): flags.append("成交超過 3 年")
        if any(re.search(r"親友|員工|特殊關係|二親等|關係人|增建|加蓋|頂加|瑕疵|凶宅|毛胚|債權債務|急買急賣|含裝潢", x.get("備註") or "") for x in hit): flags.append("含特殊交易（親友、增建等）")
        if flags: out["flags"] = flags
    return out


def build_all(items, now_roc):
    if not has_data():
        try: return json.load(open(OUT, encoding="utf-8"))
        except Exception: return {}
    res = {}
    for x in items:
        try: c = site_compare(x, now_roc)
        except Exception: c = None
        if c: res[x["編號"]] = c
    json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    return res
