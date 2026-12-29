"""由 site/data.json + site/photos.json 產生全站靜態頁面（SEO / AI 搜尋友善）
輸出：index.html、h/<編號>.html、area/<地區>.html、sitemap.xml、robots.txt、llms.txt
"""
import html, json, os, re, shutil, time, urllib.parse, datetime

SITE = "https://tomin104.com"          # 網站正式網址
NAME = "Tomin104 法拍網 Pitt&Anna"   # 2026-12-16 使用者定案品牌名稱（舊名 Pitt & Anna 104法拍網團隊 放 alternateName，搜尋舊名仍找得到）
PHONE_A, PHONE_P = "0986-678-928", "0918-313-888"
LINKS = {
    "LINE": "https://lin.ee/Y2bGSIB",
    "粉絲專頁": "https://www.facebook.com/share/1CnLq9vuJd/?mibextid=wwXIfr",
    "YouTube": "https://youtube.com/@anna-n9999?si=laOYfE2Bm2VMPYDa",
    "LINE 社群": "https://line.me/ti/g2/6-QeB1Co7tP6e-Qhln_j0swFD4q0ZIFqdSmUDQ?utm_source=invitation&utm_medium=link_copy&utm_campaign=default",
}
# 2026-11-19 Anna「全部照改」：對外統一 Tomin104 法拍網 Pitt&Anna、財欣全名；不放公司總機、土城地址（統一對外資料_20261119.md）
TEAM = NAME
COMPANY = "財欣不動產管理顧問有限公司"
SLOGAN = "你的法拍購屋夥伴"
INTRO = "Tomin104 法拍網 Pitt&Anna，你的法拍購屋夥伴。透明房訊品牌深耕法拍逾 40 年，全台都有服務：投標諮詢、全程代標、點交協助，從看懂公告、評估總成本，到得標後續一路陪你。"
PHOTO_BASE = "https://www.104woo.com.tw/"

D = json.load(open("site/data.json", encoding="utf-8"))

# 2026-11-19 筆錄遮個資：法院沒遮的姓名（債務人朱○、第三人張○○…）與電話，產生頁面前一律隱去，連 data.json 一起寫回
_SUR = "陳林黃張李王吳劉蔡楊許鄭謝洪郭邱曾廖賴徐周葉蘇莊呂江何蕭羅高潘簡朱鍾游彭詹胡施沈余盧梁趙顏柯翁魏孫戴范方宋鄧杜傅侯曹薛丁卓阮馬董温溫唐藍石蔣古紀姚連馮歐程湯黎田康姜白汪鄒尤巫鐘涂龔嚴韓袁金童陸夏柳凃邵錢伍倪于譚駱熊任甘秦顧毛章史官萬俞雷粘饒闕凌崔尹孔辛武辜陶段龍韋葛池孟褚殷麥賀賈莫文管關向包丘梅華裴利全樊房佘花安左魯塗穆鮑蒲郝谷成邢"
_ROLE = r"(債務人|債權人|所有權人|所有人|承租人|出租人|占有人|佔有人|占用人|佔用人|使用人|現住人|居住人|第三人|關係人|代理人|管理人|屋主|房客|配偶|之子|之女|之妻|之夫|之父|之母|兒子|女兒|胞弟|胞兄|胞姊|胞妹|姓名|即)"
_PNAME = re.compile(_ROLE + r"(?!陳報|陳述|陳明|陳稱|陳情|管理|代理|何人|方形|全體)([" + _SUR + r"](?:(?![不未均皆])[一-鿿]){1,2}?)(?=在場|到場|不在場|未在場|均不在|未到場|稱|陳稱|陳述|表示|說明|答稱|自稱|供稱|指稱|自行|居住|使用|占用|佔用|承租|及|、|，|,|。|等人|之|（|\(|君|先生|小姐|女士|現|\d|自住|自用|自己|所有|名下|一人|夫妻|全家|與|於|向|已|仍|尚|目前|則|並|亦|在)")
_PPHONE = re.compile(r"(?<![\d,])0(?:9\d{2}[-\s]?\d{3}[-\s]?\d{3}|\d{1,2}[-)）\s]?\d{3,4}[-\s]?\d{4})(?![\d,號])")
# 2026-12-08 品管查到兩筆漏遮：姓名前面不是「債務人、承租人」這類稱謂，而是「現由某某占用」「向某某承租」。補一條：介詞＋姓名＋占用／承租／居住…
_PNAME2 = re.compile(r"(現由|改由|仍由|均由|係由|由|向|與|租予|租與|出租予|出租與|借予|借與|交由)(?!孫子|孫女)([" + _SUR + r"](?:(?![不未均皆])[一-鿿]){1,2}?)(?<![市縣區鄉鎮村里局處所會院行社司府部署人方])(?=占用|佔用|占有|佔有|承租|居住|使用|簽訂|訂立|訂有|借用|借住|收取)")
# 2026-12-16 使用者圈出：金服公告的「投標地點…洽詢電話：(」電話遮掉後剩半個括號，對客人沒用，整段拿掉；「2多戶合拍」這類提醒保留。法院總機的空括號也拿掉
_BIDAT = re.compile(r"[，,、]?[ \t]*投標地點[：:][^\n]*")
def _drop_bid(t):
    t = _BIDAT.sub("", t)
    t = re.sub(r"[(（]+電話已隱去[)）][^()（）\n，。]{0,10}[)）]?", "", t)
    t = re.sub(r"\n[ \t]*[◎●※][ \t]*(?=\n|$)", "", "\n" + t)[1:]; return re.sub(r"[◎]+[ \t]*(?=\n|$)", "", t)
def _hide_pii(t):
    t = _PNAME2.sub(lambda m: m.group(1) + "（姓名已隱去）", t)
    t = _PNAME.sub(lambda m: m.group(0) if re.search(r"先|小姐|女士", m.group(2)) else m.group(1) + "（姓名已隱去）", t)
    return _drop_bid(_PPHONE.sub("（電話已隱去）", t))
# 2026-11-19：舊資料的「格局坪數」是建坪（不含公設），有總登記坪數就改用總坪數，跟買屋網、HO 一致
_area_n = 0
for _x in D.get("104", []):
    _t = (_x.get("資訊") or {}).get("總登記坪數", "")
    if _x.get("來源") == "透明房訊" and _t and _x.get("格局坪數") != _t: _x["格局坪數"] = _t; _area_n += 1
# 2026-11-27：透明房訊案名是第一拍刊登時打的「底價1,336萬元」，換拍次後沒改（富旺天際寫 1336 萬，實際第三拍 1069 萬）。
# 案名裡的底價跟現在售價差 1 萬以上就改成現在售價；只差四捨五入的保留公告小數。案名不寫拍次（CLAUDE.md），有就拿掉
_name_n = 0
for _x in D.get("104", []):
    _a = _x.get("地址") or ""; _p = re.search(r"[\d.]+", (_x.get("價格") or "").replace(",", ""))
    _m = re.search(r"底價([\d,.]+)萬元?", _a)
    if _m and _p and abs(float(_m.group(1).replace(",", "")) - float(_p.group(0))) >= 1:
        _a = _a[:_m.start()] + f"底價{float(_p.group(0)):g}萬" + _a[_m.end():]
    _a = re.sub(r"[｜|]?\s*第?[一二三四五六1-6]拍\s*", lambda m: "｜" if m.group(0).startswith(("｜", "|")) else "", _a).replace("｜｜", "｜")
    if _a != _x.get("地址"): _x["地址"] = _a; _name_n += 1
# 2026-11-28 社群組回報：透明房訊遇到電腦打不出的字會寫成組字「（吉吉）」＝喆、「（又又）」＝雙，或直接打成「？」。
# 社區名原本遇到括號就截掉，「華園天喆」變「華園天」、「麗寶雙璽」變「麗寶」；地址的「？」也直接上了標題。組字先還原，「？」用同一筆案名裡寫對的字補回
_ZUZI = {"（吉吉）": "喆", "（又又）": "雙"}
def _fixchar(t, ref):
    for _k, _v in _ZUZI.items(): t = t.replace(_k, _v)
    def _rp(m):
        mm = re.search(re.escape(m.group(1)) + r"([一-鿿])" + re.escape(m.group(2)), ref)
        return m.group(1) + mm.group(1) + m.group(2) if mm else m.group(0)
    return re.sub(r"([一-鿿]{0,2})[？?]([一-鿿]{1,2})", _rp, t)
for _x in D.get("104", []):
    _inf = _x.get("資訊") or {}
    _ref = _fixchar(_x.get("地址") or "", "") + " " + (_inf.get("完整地址") or "")
    _ch = False
    for _o, _f in ((_x, "地址"), (_inf, "完整地址"), (_inf, "社區/大樓")):
        if _o.get(_f) and ("？" in _o[_f] or "?" in _o[_f] or "（" in _o[_f]):
            _n = _fixchar(_o[_f], _ref)
            if _n != _o[_f]: _o[_f] = _n; _ch = True
    # 12/16：換拍次後案名還留著上一拍的尾巴（遠雄國都已是第3拍 1/12 開標，案名仍寫「待下公告」）。和目前狀態、日期不合的尾巴就拿掉
    _d = re.findall(r"\d+", _inf.get("開標日期") or ""); _ing = (_x.get("狀態") or "").startswith("待標")
    def _tail(m):
        if not _ing: return m[0]
        if re.search("待|流標|停拍|應買", m[1]): return ""
        k = re.match(r"(\d+)/(\d+)", m[1]); return "" if k and len(_d) > 2 and (int(k[1]), int(k[2])) != (int(_d[1]), int(_d[2])) else m[0]
    _n = re.sub(r"\s*[｜|]\s*(流標[^｜|\s]*|待下?[^｜|\s]{0,3}公告|停拍[^｜|\s]*|\d+/\d+(?:應買截止|開標))(?=$|[｜|\s])", _tail, _x.get("地址") or "").strip()
    if _n != _x.get("地址"): _x["地址"] = _n; _ch = True
    if _ch: _name_n += 1
_area_n += _name_n
if _name_n: print("案名舊底價改寫:", _name_n, "件")
_pii_n = 0
for _x in D.get("104", []):
    _inf = _x.get("資訊") or {}
    if _inf.get("筆錄") and "\n鄰近資訊\n法拍物件\n" in _inf["筆錄"]:
        _inf["筆錄"] = _inf["筆錄"].split("\n鄰近資訊\n法拍物件\n")[0].rstrip()
    if "投標地點" in (_inf.get("案號") or ""): _inf["案號"] = re.sub(r"(字第\d+號).*", r"\1", _inf["案號"], flags=re.S)   # 12/16：案號欄混進投標地點
    if _inf.get("筆錄"):
        _new = _hide_pii(_inf["筆錄"])
        if _new != _inf["筆錄"]: _inf["筆錄"] = _new; _pii_n += 1
if _pii_n or _area_n:
    json.dump(D, open("site/data.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("筆錄遮個資:", _pii_n, "筆")
try: TITLE_OV = {k: v for k, v in json.load(open("data/title_override.json", encoding="utf-8")).items() if k.startswith("HW") and v}
except Exception: TITLE_OV = {}
# 2026-12-24 營運總管（Anna 主打水立方）：單案覆寫，只在建站時套用、不寫回 data.json（拿掉覆寫就還原）
# - data/title_override.json {編號: 案名}：強打案用，只寫地址＋核對過的特色，不寫拍次
# - data/notes_fix.json {編號: 筆錄}：同案多戶套錯別戶筆錄時，依法院公告正本更正（12/07 前透明房訊抓取留下的）
for _fn, _apply in (("data/title_override.json", lambda x, v: x.__setitem__("地址", v)),
                    ("data/notes_fix.json", lambda x, v: x.setdefault("資訊", {}).__setitem__("筆錄", _hide_pii(v)))):
    try: _ov = {k: v for k, v in json.load(open(_fn, encoding="utf-8")).items() if k.startswith("HW") and v}
    except Exception: _ov = {}
    for _x in D["104"]:
        if _x["編號"] in _ov: _apply(_x, _ov[_x["編號"]])
# 2026-12-25 Anna 看預覽說可以（水立方）：data/page_override.json {編號: {h1, desc_head, fields}}
# h1＝整條大標（標題後面自動接站名）；desc_head＝搜尋摘要開頭換掉「社區名法拍屋，地址，類型坪數，」；fields＝資訊欄更正（值空字串＝刪掉該欄）
try: PAGE_OV = {k: v for k, v in json.load(open("data/page_override.json", encoding="utf-8")).items() if k.startswith(("HW", "KF")) and isinstance(v, dict)}
except Exception: PAGE_OV = {}
for _x in D["104"]:
    for _k, _v in (PAGE_OV.get(_x["編號"], {}).get("fields") or {}).items():
        if _v: _x.setdefault("資訊", {})[_k] = _v
        else: (_x.get("資訊") or {}).pop(_k, None)
# 2026-12-07 Anna：卡片標題寫 2,404.1 萬、下面又寫 2405 萬。透明房訊的售價欄進位成整數，案名裡是公告的小數（差 1 萬內＝同一個底價）
# → 頁面一律用公告小數、案名不再重複寫底價。只改顯示：data.json、status.json 維持來源數字（阿發比對用，不會誤報「底價變動」）
PRICE_SRC = {}
for _x in D.get("104", []):
    _m = re.search(r"[｜|]?\s*底價([\d,.]+)萬元?", _x.get("地址") or ""); _p = re.search(r"[\d.]+", (_x.get("價格") or "").replace(",", ""))
    if not _m: continue
    _n = _m.group(1).replace(",", "").rstrip(".")
    if _p and 0 < abs(float(_n) - float(_p.group(0))) < 1:
        PRICE_SRC[_x["編號"]] = _x["價格"]; _x["價格"] = f"售{float(_n):g}萬"
    _x["地址"] = (_x["地址"][:_m.start()] + _x["地址"][_m.end():]).strip()
# 2026-11-18 Anna：開標日已過卻還寫「待標」的不能照舊顯示（HO 快照沒更新拍次）；改標「開標日期已過・待確認」並排到最後
_TODAY = datetime.date.today()
# 2026-12-07：公告應買沒有開標日，不能寫「第3拍、開標日期」（149 件把應買截止日當開標日）。data.json 留原拍次，頁面改顯示「公告應買｜截止日」
for _x in D["104"]:
    _i = _x.get("資訊") or {}; _m = re.fullmatch(r"(\d+)/(\d+)/(\d+)", _i.get("應買截止", ""))
    if not _m: continue
    if datetime.date(int(_m[1]) + 1911, int(_m[2]), int(_m[3])) < _TODAY:   # 應買期已過：等下一次更新確認
        # 12/25：ying_track 查過應買期滿的，頁面寫「應買期滿・待法院公告」，並保留截止日（標已過）
        try: _YT0 = _YT0
        except NameError:
            try: _YT0 = json.load(open("data/ying_track.json", encoding="utf-8"))
            except Exception: _YT0 = {}
        _i["應買已截止"] = _i.pop("應買截止"); _i["銷售狀態"] = "待確認"
        _x["狀態"] = "應買期滿・待法院公告" if _YT0.get(_x.get("編號"), {}).get("狀態") == "應買期滿" else "應買期限已過・待確認"; continue
    _i["_原拍次"] = _i.pop("拍次", ""); _x["地址"] = re.sub(r"[｜|]\s*\d+/\d+開標\s*$", "", _x["地址"])
for _x in D["104"]:
    _i = _x.get("資訊") or {}
    _m = re.fullmatch(r"(\d+)/(\d+)/(\d+)", _i.get("開標日期", ""))
    if not _m or _i.get("銷售狀態") not in ("待標中", "待標"): continue
    try: _d = datetime.date(int(_m[1]) + 1911, int(_m[2]), int(_m[3]))
    except ValueError: continue
    if _d < _TODAY:
        _i["銷售狀態"] = "待確認"; _x["狀態"] = "開標日期已過・待確認"
# 2026-11-26 Anna：流標照樣宣傳，寫「下一拍預估八折＋實際依法院公告為準」，不寫開標日（只有拍定、停拍、撤回才是下架頁）
def _est80(s):
    m = re.search(r"([\d.,]+)\s*萬", str(s or ""))
    return f"{float(m[1].replace(',', '')) * 0.8:,.1f}".rstrip("0").rstrip(".") + "萬" if m else ""
for _x in D["104"]:
    _i = _x.get("資訊") or {}
    if _i.get("銷售狀態") != "流標" and not _x.get("狀態", "").startswith("流標"): continue
    if _i.get("開標日期"): _i["上次開標日期"] = _i.pop("開標日期")
    _i["銷售狀態"] = "流標"
    if _i.get("拍次") == "4":   # 2026-12-25 明日學：第四拍是最後一拍，流標後沒有下一拍，不寫八折預估
        _x["狀態"] = "第四拍流標・後續依法院公告"; _x["_flow"] = re.sub(r"^售", "", _x.get("價格", "")); _x["_last4"] = 1
    elif _i.get("拍次") == "3":   # 第三拍流標先進公告應買（以第三拍底價），不是直接八折
        _x["狀態"] = "第三拍流標・可能公告應買"; _x["_flow"] = re.sub(r"^售", "", _x.get("價格", "")); _x["_ying3"] = 1
    else:
        _x["狀態"] = "流標・下一拍預估八折"; _x["_flow"] = _est80(_x.get("價格"))
def is_flow(x): return bool(x.get("_flow"))
def _age(x):
    """屋齡（年）；預售屋視為 0；查無則回傳 None"""
    v = (x.get("資訊") or {}).get("屋齡", "")
    if "預售" in v: return 0.0
    m = re.match(r"[\d.]+", v)
    return float(m[0]) if m else None
# 屋齡 10 年內的新房子排最前面（由新到舊）；其餘維持台北、新北、桃園的順序
def _order(x):
    if x.get("資訊", {}).get("銷售狀態") in ("待確認", "開標結果待法院公告"): return (2, 0, 0)   # 開標日期已過、待確認／待法院公告者排最後（12/25 Anna：不可放著像還在刊登）
    a = _age(x)
    return (0, a, 0) if a is not None and a <= 10 else (1, 0, {"台北": 0, "新北": 1, "桃園": 2}.get(x["區域"][:2], 3))
EXCL_CITY = ("金門", "澎湖", "連江")   # 2026-11-25 Anna：金門、澎湖都不用放
EXCL_IDS = {x["編號"] for x in D["104"] if x.get("區域", "")[:2] in EXCL_CITY}
ITEMS = sorted([x for x in D["104"] if x["編號"] not in EXCL_IDS], key=_order)
# 12/28 最終驗收規格（只在預覽 SEO_P0=1）：司法院坪數重算／待核實、跨來源重複合併、拍定狀態防呆；不回寫 data.json，證據在 data/seo_fix_report.json
DUP_MAP = {}
if os.environ.get("SEO_P0", "1") == "1":
    import seo_fix as _SF
    DUP_MAP = _SF.apply(D["104"])["dup"]
    ITEMS = sorted([x for x in D["104"] if x["編號"] not in EXCL_IDS and x["編號"] not in DUP_MAP], key=_order)
UPDATED = D["更新時間"]
LAZY_GAL = os.environ.get("LAZY_GAL", "1") == "1"   # 12/26 相簿滑到才下載：Anna 看過預覽同意上正式站，預設開（設 LAZY_GAL=0 可關）
try:
    P = json.load(open("site/photos.json", encoding="utf-8"))
except Exception:
    P = {}

# 2026-11-26 #30：FB 第一次抓圖是非同步的，沒寫尺寸會變無圖字卡；讀照片前 64KB 取得寬高，存 data/og_dims.json，之後只查新照片
try:
    OG_DIMS = json.load(open("data/og_dims.json", encoding="utf-8"))
except Exception:
    OG_DIMS = {}
OG_NEW = [0]
def _jpeg_wh(b):
    if b[:4] == bytes([0x89, 0x50, 0x4E, 0x47]): return int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")
    if b[:3] == b"GIF": return int.from_bytes(b[6:8], "little"), int.from_bytes(b[8:10], "little")
    if b[:2] != bytes([0xFF, 0xD8]): return None
    i = 2
    while i + 9 < len(b):
        if b[i] != 0xFF: i += 1; continue
        m = b[i + 1]
        if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            return int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big")
        if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7: i += 2; continue
        i += 2 + int.from_bytes(b[i + 2:i + 4], "big")
    return None
def _fetch_wh(url):
    try:
        import urllib.request
        rq = urllib.request.Request(url, headers={"Range": "bytes=0-131071", "User-Agent": "Mozilla/5.0"})
        return url, _jpeg_wh(urllib.request.urlopen(rq, timeout=10).read(131072))
    except Exception:
        return url, None
OG_TRIED = set()
def og_prefetch(urls):
    """新照片一次並行查完（16 條），查不到的這次就不寫尺寸"""
    left = int(os.environ.get("OG_CAP", "150")) - OG_NEW[0]   # 12/05：整次建置合計最多查 150 張（之前每次缺圖都再開一批，一次查了 862 張）
    todo = [u for u in dict.fromkeys(urls) if u and u not in OG_DIMS and u not in OG_TRIED][:max(0, left)]   # 12/05 漏洞 58：透明房訊擋 IP → 單線、每次建置最多查 150 張，剩下的下次再查
    if not todo: return
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(1) as ex:
        for u, wh in ex.map(lambda u: (time.sleep(0.3), _fetch_wh(u))[1], todo):
            OG_TRIED.add(u); OG_NEW[0] += 1
            if wh: OG_DIMS[u] = list(wh)
def og_dims(url):
    if url not in OG_DIMS and url not in OG_TRIED:
        og_prefetch([(photos(x) or [None])[0] for x in D["104"]] + [url])
    return OG_DIMS.get(url)
def og_pick(ph):
    """分享圖用前 4 張裡第一張還讀得到的實拍照（照片失效就換下一張）；全部失效改用本站封面圖，FB 不會變無圖字卡"""
    for u in ph[:4]:
        if _is_street(u) or u in NOT_REAL: continue   # 2026-12-05：分享圖不用街景
        if og_dims(u): return u
    return SITE + "/og-tomin104.jpg"
PHOTO_DEAD = []
def live_photos(ph):
    """第一張讀得到就照原樣（個別失效由瀏覽器移除）；第一張失效就逐張檢查，只留還讀得到的透明房訊照片"""
    if not ph or og_dims(ph[0]): return ph
    og_prefetch(ph)
    return [u for u in ph if u in OG_DIMS or u not in OG_TRIED]   # 12/07：查詢額度用完、還沒查的照片要保留，只拿掉確定失效的
NOPHOTO = '<div class="noimg">實拍照整理中，歡迎 LINE@ 詢問</div>'
NOIMG_CARD = '<div class="noimg">實拍照整理中</div>'
# 2026-11-28 Anna「很零亂」：清單裡沒照片的案排到最後，有照片的先看
def ph_first(xs): return sorted(xs, key=lambda x: not live_photos(photos(x)))
GAL_FB = "var g=this.parentNode;this.remove();if(g&&!g.querySelector('img'))g.outerHTML='<div class=noimg>實拍照整理中，歡迎 LINE@ 詢問</div>'"

def e(s): return html.escape(str(s if s is not None else ""), quote=True)
def _cut(t, n=150):
    """12/28 第 17、24 項：摘要不從句子中間切斷；超過 n 字就退到最後一個句號／分號，找不到才在逗號處收"""
    t = (t or "").strip()
    if len(t) <= n: return t
    s = t[:n]; i = max(s.rfind("。"), s.rfind("；"))
    if i >= n * 0.4: return s[:i + 1].rstrip("；") + ("" if s[i] == "。" else "。")
    i = s.rfind("，")
    return (s[:i] if i >= n * 0.4 else s.rstrip("，、；")) + "。"
def jd(o): return json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
# 2026-11-27 營運總管交辦：第一張是舊價海報或別戶海報就跳過，改用下一張透明房訊照片（清單在 data/poster_skip.json，海報重做後移除）
try:
    POSTER_SKIP = {k: set(v.get("skip", [])) for k, v in json.load(open("data/poster_skip.json", encoding="utf-8")).items() if k.startswith("HW")}
except Exception:
    POSTER_SKIP = {}
# 2026-12-06：GPT 精修照（data/retouch.json，檔案在 site/rt/）排最前面，當封面與分享圖；尺寸直接寫進 OG_DIMS，不用再去抓
try: RETOUCH = json.load(open("data/retouch.json", encoding="utf-8"))
except FileNotFoundError: RETOUCH = {}
def _rt(hw):
    out = []
    for r in RETOUCH.get(hw, []):
        u = SITE + "/" + r["p"]; out.append(u)
        try: OG_DIMS[u] = [r["w"], r["h"]]
        except NameError: pass
    return out
# 2026-12-24 營運總管轉 Anna：單案附註（gal＝照片下方一行、price＝價格下方一行），檔案 data/site_notes.json
try: SITE_NOTES = {k: v for k, v in json.load(open("data/site_notes.json", encoding="utf-8")).items() if k.startswith(("HW", "CT", "KF", "NP"))}   # 12/25：法院補進的案也可放照片出處附註
except Exception: SITE_NOTES = {}
try: _OGD = json.load(open("data/og_dims.json", encoding="utf-8"))
except Exception: _OGD = {}
def _bad_shape(p):
    d = _OGD.get(PHOTO_BASE + urllib.parse.quote(p, safe="/")) or _OGD.get(PHOTO_BASE + p)
    if not d or not d[1]: return 0
    r = d[0] / d[1]
    return 1 if r < 0.9 or r > 2.2 or d[0] < 300 else 0
def photos(x):
    v = P.get(x["編號"][2:], [])
    if isinstance(v, str): v = [v]
    sk = POSTER_SKIP.get(x["編號"])
    if sk: v = [p for p in v if p not in sk] or v   # 全部被跳過就保留原樣，不讓頁面沒照片
    # 12/16：我們帳號上傳的第一張、還沒看過圖的，多半是舊價海報（光復南路 5,865 萬那張）；3 張以上就先藏起來，看過圖再放回
    if len(v) >= 3 and v[0].startswith("Media/0986678928/") and "poster" not in (PHOTO_SCORE.get(v[0]) or {}) and v[0].rsplit("/", 1)[-1] not in _pb.get("ok", []): v = v[1:]
    v = sorted([p for p in v if not _old_poster(p)], key=lambda p: (photo_tier(p, v), _bad_shape(p)))   # 2026-12-22 Anna「封面照跑版」：同一等級裡，直式、太扁、太小的照片往後排，不當封面   # 2026-12-07 卡片、物件頁、分享圖、比較頁同一套順序：精修 → 合格 → 未檢查 → 有箭頭／遮蓋／太暗 → 海報 → 街景
    o = P.get(x["編號"][2:]); o = o if isinstance(o, list) else v
    NOT_REAL.update(PHOTO_BASE + urllib.parse.quote(p, safe="/") for p in v if photo_tier(p, o) in (4, 5))
    WEAK.update(PHOTO_BASE + urllib.parse.quote(p, safe="/") for p in v if photo_tier(p, o) in (2, 3))
    return _rt(x["編號"]) + [(SITE + p if p.startswith("/") else PHOTO_BASE + urllib.parse.quote(p, safe="/")) for p in v]
try: PHOTO_SCORE = json.load(open("data/photo_score.json", encoding="utf-8"))
except FileNotFoundError: PHOTO_SCORE = {}
try: PHOTO_BLOCK = set(json.load(open("data/photo_block.json", encoding="utf-8")).get("files", []))
except FileNotFoundError: PHOTO_BLOCK = set()
# 2026-12-08：看過圖、確定是舊海報的（舊價格、「已查封・無法看室內」），整站都不放；人工名單在 photo_block.json 的 poster（是海報）、ok（誤判，是實拍）
try: _pb = json.load(open("data/photo_block.json", encoding="utf-8"))
except FileNotFoundError: _pb = {}
for _p in [*PHOTO_SCORE]:
    if _p.rsplit("/", 1)[-1] in _pb.get("ok", []): PHOTO_SCORE[_p]["poster"] = 0
    if _p.rsplit("/", 1)[-1] in _pb.get("poster", []): PHOTO_SCORE[_p]["poster"] = 1
def _old_poster(p): s = PHOTO_SCORE.get(p) or {}; return p.rsplit("/", 1)[-1] in _pb.get("poster", []) or bool(s.get("poster")) and not s.get("plan")
def _is_street(p):
    p = urllib.parse.unquote(p)
    return "wwwphoto/street/" in p or p.startswith("street/") or p.rsplit("/", 1)[-1] in PHOTO_BLOCK
WEAK = set()
NOT_REAL = set()   # 海報、平面圖：不當卡片封面與分享圖（12/07 Anna：舊海報價格是錯的；「已查封・無法看室內」空白圖不當首圖）
def has_cover(x):
    ph = photos(x); return bool(ph) and ph[0] not in NOT_REAL and not _is_street(ph[0])
def photo_tier(p, v):
    """照片順序。海報＝photo_score.py 看圖判斷；還沒檢查的，3 張以上且是我們帳號上傳的第一張也當海報（亞悅只有 2 張實拍，不能當）"""
    sc = PHOTO_SCORE.get(p) or {}
    if _is_street(p): return 6
    if p.lower().endswith(".gif"): return 5   # 平面圖、成果圖
    if sc.get("poster") or ("poster" not in sc and len(v) >= 3 and p == v[0] and p.startswith("Media/0986678928/")): return 4
    if sc.get("lum", 120) < 60: return 3
    return 2 if sc.get("bad") else 0 if sc.get("v") else 1
def real_first(ph): return ph
for _p, _s in PHOTO_SCORE.items():   # 檢查過的照片已知尺寸，不用再連透明房訊查
    if _s.get("w"): OG_DIMS.setdefault(PHOTO_BASE + urllib.parse.quote(_p, safe="/"), [_s["w"], _s["h"]])
def is_ying(x):
    """公告應買（一買）：沒有開標日，先買先贏（2026-11-18 Anna）"""
    return bool(x.get("資訊", {}).get("應買截止"))
def ying_end(x): return f'應買截止 {x["資訊"]["應買截止"]}'
def is_stop(x): return "停拍" in (x.get("狀態") or "")
def is_opened(x): return x.get("狀態") == "開標結果待法院公告" or (x.get("資訊") or {}).get("銷售狀態") in ("待確認", "開標結果待法院公告")
def dep_wan(x):
    """保證金（萬）：只在公告正本某一標的最低價額＝本站底價時才有；流標、應買、停拍、已開標不寫"""
    if is_flow(x) or is_ying(x) or is_stop(x) or is_opened(x): return 0
    d = NPT.info(x, price_num(x.get("價格", ""))).get("dep")
    return round(d / 10000, 1) if d else 0
def st_label(x):
    """12/23 營運總管（Anna）：狀態字統一：（流標）、（停拍）、（應買中 MM/DD 截止）；拍定在結案頁寫（拍定 XXX 萬）"""
    st = x.get("狀態", "") or ""
    if is_ying(x):
        n = re.findall(r"\d+", (x.get("資訊") or {}).get("應買截止", ""))
        return f"（應買中 {int(n[1]):02d}/{int(n[2]):02d} 截止）" if len(n) >= 3 else "（應買中）"
    for k, lab in (("流標", "（流標）"), ("停拍", "（停拍）"), ("撤回", "（撤回）")):
        if k in st:
            rest = re.sub(r"^(第.拍)?" + k + r"[・，,]?", "", st).strip("・ （）()")
            return lab + (rest if rest and rest != "待下一拍公告" else "待下一拍公告" if k == "流標" else rest)
    return st
OPEN_ST = ("待標", "公告應買")
YING = "公告應買｜先買先贏"
# 2026-12-23 Anna「是否被應買走你也要寫程式追蹤，像巧克力已經被買走」：ying_track.py 每天比對司法院／金服應買公告，公告已下架的標出來（結果以法院公告為準）
try: YT = json.load(open("data/ying_track.json", encoding="utf-8"))
except Exception: YT = {}
def ying_gone(x): return YT.get(x.get("編號"), {}).get("狀態") == "應買期滿"
def ying_tag(x): return "應買期滿・待法院公告" if ying_gone(x) else YING
# 照片載入失敗時自動換下一張，全部失敗就換成「照片請洽業務」（2026-11-18 Anna：卡片不可出現問號破圖）
IMG_FB = ("var a=(this.dataset.alt||'').split('|').filter(Boolean);if(a.length){this.src=a.shift();this.dataset.alt=a.join('|')}"
          "else{this.onerror=null;var d=document.createElement('div');d.className='noimg';d.textContent='實拍照整理中';this.replaceWith(d)}")
# 2026-12-08 速度：封面用 720px 小圖（/t/，由 tools/cover_make.py 從透明房訊原檔縮小，不改內容）；還沒做好的先用原圖，並記到 data/cover_need.json
COVER_NEED = []
def cover_file(u): return "t/" + re.sub(r"[^0-9A-Za-z._-]", "_", u.split("104woo.com.tw/")[-1]) + ".webp"
COVER_WEBP = os.environ.get("COVER_WEBP", "1") == "1"   # 12/26 Anna 同意上線：精修封面改用 WebP（rt_webp.py 產生，每日流程先轉）
def cover_src(u):
    if COVER_WEBP and u.startswith(SITE + "/rt/") and u.lower().endswith(".jpg"):
        w = u[len(SITE) + 1:-4] + ".webp"
        return "/" + w if os.path.exists("site/" + w) else u
    if "104woo.com.tw/" not in u: return u
    f = cover_file(u); ok = os.path.exists("site/" + f)
    if ok: WRITTEN_T.add(f)
    elif u not in COVER_NEED: COVER_NEED.append(u)
    return "/" + f if ok else u
WRITTEN_T = set()
def img_fb(ph):
    return f' data-alt="{e("|".join(ph[1:4]))}" onerror="{e(IMG_FB)}"'
def car_gap(inf):
    """2026-11-30：總登記坪數比「主建物＋附屬＋公設」多 1 坪以上，而且筆錄提到車位 → 總坪數可能含車位，回傳差額坪數；否則 0"""
    try:
        t = float(re.match(r"[\d.]+", inf.get("總登記坪數") or "").group())
        s = sum(float(inf[k]) for k in ("主建物", "附屬建物", "公共設施"))
    except (AttributeError, KeyError, ValueError, TypeError): return 0
    return round(t - s, 2) if t - s >= 1 and "車位" in (inf.get("筆錄") or "") else 0

def land_unit(x):
    """2026-11-29：透天才算「底價÷土地坪數」，用頁面上顯示的底價，兩個數字都有才寫"""
    if x.get("類型") != "透天": return ""
    m = re.fullmatch(r"[\d.]+", (x.get("資訊") or {}).get("土地登記總坪數") or "")
    pv = price_num(re.sub(r"^售", "", x.get("價格") or ""))
    return f"{pv / 10000 / float(m.group()):.2f}萬/坪" if m and float(m.group()) > 0 and pv else ""

def price_num(s):
    m = re.search(r"([\d.,]+)\s*(億|萬)?", str(s or ""))
    if not m: return 0
    n = float(m.group(1).replace(",", ""))
    return int(n * (100000000 if m.group(2) == "億" else 10000 if m.group(2) == "萬" else 1))
def area_of(x): return x["區域"].split("-")[0]
def title_of(x):
    t = re.sub(r"^[^【]*?(?=【)", "", x["地址"]) if False else x["地址"]
    return t
def slug(s): return urllib.parse.quote(s)
def round_of(x):
    r = x.get("資訊", {}).get("拍次", "")
    return int(r) if r.isdigit() else 0
def _rb(x): return 0 if (SEO_P0 and is_ying(x)) else round_of(x)   # 12/28 第 15 項：拍次統計不把公告應買算進第三拍以上（各模組同一定義）
def date_key(x):
    m = re.fullmatch(r"(\d+)/(\d+)/(\d+)", x.get("資訊", {}).get("開標日期", ""))
    return int(m.group(1)) * 10000 + int(m.group(2)) * 100 + int(m.group(3)) if m else 99999999
def deliver_of(x):
    """12/26 Anna：點交欄分清楚「點交／部分點交／不點交」；欄位寫「如備註」時讀備註第 1 點，寫得明確才判定，模糊的回「其他」（頁面顯示看筆錄）"""
    t = x.get("資訊", {}).get("筆錄", "")
    m = re.search(r"點交情形→([^●\n]+)", t)
    v = m.group(1).strip().lstrip(".") if m else ""
    if re.match(r"部[分份]點交", v): return "部分點交"
    if v.startswith("不點交"): return "不點交"
    if re.match(r"(有|依現況|按現狀|均按現狀)?點交", v): return "點交"
    if not v: return ""
    if re.match(r"(如|詳如|請看|詳)", v):
        seg = t[m.end():]; seg = re.split(r"\s2[‧.、．]", seg, 1)[0][:400]   # 備註第 1 點
        neg = len(re.findall(r"不(予)?點交", seg)); pos = len(re.findall(r"(?<!不)(?<!不予)(拍定後|本件|，|。|^)\s*(應予|予以|依法)?(依現況|按現狀|依現狀|按現況)?點交", seg))
        if pos and neg: return "部分點交"
        if pos: return "點交"
        if neg: return "不點交"
    return "其他"

def first_price(x):
    ln = x.get("資訊", {}).get("拍賣紀錄", "").split("\n")[0]
    if not re.match(r"第\s*(1|一)\s*拍", ln): return 0   # 2026-11-25 Anna：降幅算不出來就不顯示（只有本次拍次時會誤算成 0%）
    m = re.search(r"底標價[：:]\s*([\d.,]+)\s*(億|萬)?", ln)
    return price_num(m.group(1) + (m.group(2) or "")) if m else 0

def upcoming(days=7):
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).date()
    out = []
    for x in ITEMS:
        m = re.fullmatch(r"(\d+)/(\d+)/(\d+)", x.get("資訊", {}).get("開標日期", ""))
        if not m: continue
        try: d = datetime.date(int(m.group(1)) + 1911, int(m.group(2)), int(m.group(3)))
        except ValueError: continue
        if 0 <= (d - today).days <= days: out.append((d, x))
    return [x for d, x in sorted(out, key=lambda t: t[0])]

SPEC_ORDER = ["案號", "總登記坪數", "每坪單價"]
DETAIL_KEYS = ["銷售狀態", "格局", "社區/大樓", "屋齡", "車位", "座向", "所在樓層", "總樓層", "構造", "管理費", "管委會", "中庭", "電梯", "邊間", "增建", "是否凶宅", "無障礙環境", "法拍件", "拍次", "開標日期"]
SIZE_KEYS = ["主建物", "附屬建物", "公共設施", "停車位", "未登記增建", "公告坪數", "土地登記總坪數", "總坪數"]

CSS = """.crx{background:#8a8f94}.crs>.crb .crp+.crp{margin-top:6px;border-top:0;padding-top:0}.note{color:#777;font-size:.85rem;text-align:center;margin:4px 0 14px}.cr{position:relative;margin:6px 0 4px}.crt{display:flex;gap:12px;overflow-x:auto;scroll-snap-type:x mandatory;-webkit-overflow-scrolling:touch;scrollbar-width:none;padding:2px}.crt::-webkit-scrollbar{display:none}.crs{flex:0 0 88%;max-width:420px;scroll-snap-align:center;border:1px solid #d9b8a8;border-radius:14px;overflow:hidden;background:#fff;color:#222;text-decoration:none;display:block}.crh{background:#cf8570;color:#fff;text-align:center;padding:8px;font-size:1rem;letter-spacing:.03em}.cri{position:relative;aspect-ratio:4/3;background:#eee}.cri img{width:100%;height:100%;object-fit:cover;display:block}.cri .noimg{display:flex;align-items:center;justify-content:center;height:100%;color:#999}.crtg{position:absolute;right:10px;bottom:10px;background:#fff;color:#b5502f;font-weight:700;border-radius:8px;padding:5px 12px;font-size:.95rem}.crb{padding:12px 16px 14px}.crct{color:#b5654a;font-size:.92rem}.crn{font-weight:700;font-size:1.05rem;margin:6px 0 10px;min-height:2.9em;line-height:1.45}.crp{display:flex;justify-content:space-between;align-items:baseline;border-top:1px solid #e3cfc4;padding-top:10px}.crp span{color:#b5654a;font-weight:700}.crp b{font-size:1.4rem}.crdots{display:flex;justify-content:center;gap:9px;margin:12px 0 4px}.crdots i{width:11px;height:11px;border-radius:50%;background:#efd8cf;display:block}.crdots i.on{background:#a4442d}.crmw{text-align:center;margin:10px 0 18px}.crmore{display:inline-flex;align-items:center;justify-content:center;width:104px;height:104px;border:1px solid #cf8570;border-radius:50%;color:#cf8570;text-decoration:none;font-family:Georgia,serif;font-size:1.3rem}
body{-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}input,textarea,select{-webkit-user-select:text;user-select:text}img{-webkit-user-drag:none;user-drag:none}
*{box-sizing:border-box}body{margin:0;font-family:"Noto Sans TC","Microsoft JhengHei",sans-serif;color:#222;background:#f6f6f4;line-height:1.6}
a{color:#1f3a4d}header.top{background:#1f3a4d;color:#fff;padding:14px 16px}header.top a{color:#fff;text-decoration:none;font-weight:700;font-size:18px}
header.top small{display:block;opacity:.8;font-weight:400;font-size:13px}
main{max-width:1100px;margin:0 auto;padding:16px}.goback{display:inline-block;margin:0 0 10px;padding:7px 14px 7px 10px;border:1px solid #c9c2b2;border-radius:999px;color:#1d3b53;font-size:15px;text-decoration:none;background:#fff}.goback:active{background:#f3efe6}.toast{position:fixed;left:50%;bottom:92px;transform:translateX(-50%);background:#1d3b53;color:#fff;padding:10px 16px;border-radius:8px;font-size:15px;z-index:20;max-width:90%;text-align:center}nav.bc{font-size:13px;color:#666;margin-bottom:10px}nav.bc a{color:#666}
h1{font-size:22px;line-height:1.4;margin:6px 0}h2{font-size:18px;margin:0 0 10px}
.box{background:#fff;border:1px solid #e2e2de;border-radius:8px;padding:16px;margin-bottom:16px}
.tag{display:inline-block;font-size:12px;padding:1px 8px;border-radius:10px;background:#e8eef2;color:#1f3a4d;margin-right:6px}
.price{font-size:28px;font-weight:700;color:#b3261e;margin:6px 0}.price s{font-size:15px;font-weight:400;color:#999;margin-right:8px}
.gate .card.lk{filter:blur(7px);pointer-events:none;user-select:none}.gb{display:flex;flex-wrap:wrap;gap:10px;align-items:center;background:#f3f8f4;border:1px solid #cfe5d4;border-radius:10px;padding:12px 14px;margin:10px 0}.gb span{color:#555;font-size:14px}table{width:100%;border-collapse:collapse;font-size:15px}td,th{padding:8px 6px;border-bottom:1px solid #eee;text-align:left;vertical-align:top}td:first-child,th{color:#666;width:120px;font-weight:400}
.gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:8px}.gal img{width:100%;height:170px;object-fit:contain;border-radius:6px;background:#e8eef2;display:block}.gal img:first-child{grid-column:1/-1;height:auto;max-height:none;object-fit:contain}
.noimg{height:160px;background:#e8eef2;color:#50616d;display:flex;align-items:center;justify-content:center;border-radius:6px}
.notes{white-space:pre-line}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.card{background:#fff;border:1px solid #e2e2de;border-radius:8px;overflow:hidden;text-decoration:none;color:inherit;display:block}
.card img,.card .noimg{width:100%;height:160px;object-fit:cover;display:block;border-radius:0}.card .b{padding:10px 12px}.card h3{margin:0 0 4px;font-size:15px;line-height:1.4}
.card .m{font-size:13px;color:#666}.card .p{margin-top:6px;font-size:17px;font-weight:700;color:#b3261e}.card .p s{font-size:13px;font-weight:400;color:#999;margin-right:6px}
.bar{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}#n{scroll-margin-top:70px}.bar input,.bar select{padding:9px 10px;border:1px solid #ccc;border-radius:6px;font-size:16px;background:#fff}.bar input{flex:1;min-width:180px}
.btn{display:inline-block;margin:6px 8px 0 0;padding:9px 15px;border-radius:6px;background:#1f3a4d;color:#fff!important;text-decoration:none;font-size:14px}.btn.line{background:#05803c}
.cd{margin:8px 0 0;color:var(--muted,#637581);font-size:15px}.cd b{display:inline-block;margin-left:10px;background:#9c3b32;color:#fff;border-radius:2px;padding:2px 10px;font-size:14px;font-weight:600}.cv{position:relative}.rd{position:absolute;left:8px;top:8px;background:#b3261e;color:#fff;padding:2px 10px;border-radius:12px;font-size:13px;font-weight:700}.rd.n{background:#1f3a4d}
.bar button{padding:9px 14px;border:1px solid #1f3a4d;background:#fff;color:#1f3a4d;border-radius:6px;font-size:15px;cursor:pointer}
.cta{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:1px solid #ddd;padding:8px 12px;display:flex;gap:8px;z-index:9}.cta a,.cta button{flex:1;text-align:center;padding:12px;border-radius:8px;font-size:16px;border:0;color:#fff;text-decoration:none;cursor:pointer;font-family:inherit}.cta .l{background:#05a14b}.cta .t{background:#1f3a4d}.cta .sh{flex:0 0 72px;background:#fff;color:#1f3a4d;border:2px solid #1f3a4d}
.hero{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0}.hero a{padding:10px 16px;border-radius:8px;color:#fff;text-decoration:none;font-size:15px;background:#1f3a4d}.hero a.l{background:#05a14b}.hero a.f{background:#1877f2}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0;align-items:center}.chips button{padding:8px 14px;border:1px solid #1f3a4d;background:#fff;color:#1f3a4d;border-radius:20px;font-size:15px;cursor:pointer;font-family:inherit}.chips button.on{background:#1f3a4d;color:#fff}
.hd{max-width:1100px;margin:0 auto;padding:10px 16px;display:flex;align-items:center;gap:14px}header.top{background:#fff;border-bottom:1px solid #e6e2d8;position:sticky;top:0;z-index:20;color:#222;padding:0}
header.top a.logo{font-family:"Noto Serif TC","Songti TC",serif;font-weight:700;font-size:19px;color:#1f3a4d;letter-spacing:1px}.logo i{color:#b8893b;font-style:normal}
.hd nav{margin-left:auto;display:flex;gap:16px;font-size:14px}.hd nav a{color:#1f3a4d;text-decoration:none;font-weight:400;font-size:14px}header.top a.tel{background:#1f3a4d;color:#fff;padding:7px 14px;border-radius:20px;font-size:14px;font-weight:400;white-space:nowrap}
.hero2{position:relative;background:linear-gradient(160deg,#16303f,#1f3a4d 55%,#2c5068);color:#fff;overflow:hidden}.hero2 .sky{position:absolute;left:0;bottom:0;width:100%;height:100%}
.hin{position:relative;max-width:1100px;margin:0 auto;padding:52px 16px 40px;text-align:center}.eyebrow{letter-spacing:3px;color:#d9b97a;font-size:13px;margin:0}
.hero2 h1{font-family:"Noto Serif TC","Songti TC",serif;font-size:34px;margin:10px 0 6px;color:#fff;letter-spacing:1px}.sub{font-size:17px;opacity:.92;margin:0 0 18px}
.cta2 a{display:inline-block;margin:4px;padding:12px 24px;border-radius:30px;text-decoration:none;font-size:16px;color:#fff}.cta2 .b1{background:#b8893b}.cta2 .b2{background:#05a14b}
.stats{display:flex;justify-content:center;gap:24px;flex-wrap:wrap;margin:22px 0 12px;font-size:14px}.stats b{color:#d9b97a;font-size:21px;margin-right:4px}
.qk button{margin:4px;padding:8px 18px;border-radius:20px;border:1px solid rgba(255,255,255,.55);background:rgba(255,255,255,.08);color:#fff;font-size:15px;cursor:pointer;font-family:inherit}
h2.sec{font-family:"Noto Serif TC","Songti TC",serif;text-align:center;font-size:21px;color:#b8893b;border:1px solid #b8893b;padding:10px;margin:30px 0 16px;border-radius:2px;background:#fff}
.tbl td,.tbl th{padding:12px 6px}.tbl td:nth-child(1),.tbl td:nth-child(2),.tbl th:nth-child(1),.tbl th:nth-child(2){white-space:nowrap}.tbl th{font-weight:700;color:#b8893b;width:auto}.tbl td:first-child{color:#222;width:auto}.tbl a{color:#1f3a4d;text-decoration:none;border-bottom:1px dotted #1f3a4d}
.fab{position:fixed;right:12px;bottom:16px;display:flex;flex-direction:column;gap:10px;z-index:15}.fab a{width:52px;height:52px;border-radius:14px;background:#111;display:flex;align-items:center;justify-content:center;color:#fff;text-decoration:none;font-weight:700;font-size:13px;box-shadow:0 3px 10px rgba(0,0,0,.25)}.fab a.l{background:#05a14b}
.ch{background:#1f3a4d;color:#fff;text-align:center;padding:7px;font-size:14px;font-family:"Noto Serif TC","Songti TC",serif}.rd2{position:absolute;right:10px;bottom:10px;background:#fff;color:#b3261e;padding:4px 12px;border-radius:8px;font-weight:700;font-size:14px;box-shadow:0 1px 4px rgba(0,0,0,.2)}.rd{display:none}
.card .b h3{font-family:"Noto Serif TC","Songti TC",serif;font-size:16px;margin:4px 0 10px;min-height:44px}.card .pr{display:flex;justify-content:flex-start;gap:14px;align-items:baseline;border-top:1px solid #e6e2d8;padding-top:8px;color:#b8893b}.card .pr b{font-family:"Noto Serif TC","Songti TC",serif;font-size:20px;color:#222}.card .pr s{font-size:13px;color:#999;margin-right:6px;font-weight:400}
.card .noimg{display:flex}
.card{transition:transform .15s,box-shadow .15s}.card:hover{transform:translateY(-2px);box-shadow:0 6px 16px rgba(0,0,0,.09)}
.areas a{display:inline-block;margin:3px 6px 3px 0;font-size:14px}footer{text-align:center;color:#888;font-size:13px;padding:24px}
details{border-bottom:1px solid #eee;padding:8px 0}summary{cursor:pointer;font-weight:700}
.lg{background:#18a999;color:#fff!important;padding:7px 14px;border-radius:20px;font-size:14px;text-decoration:none;white-space:nowrap}.mb{background:none;border:1px solid #1f3a4d;color:#1f3a4d;border-radius:8px;font-size:20px;line-height:1;padding:5px 10px;cursor:pointer}
#dr{position:fixed;inset:0;z-index:60;display:none}#dr.on{display:block}#dr .bk{position:absolute;inset:0;background:rgba(0,0,0,.5)}#dr .pn{position:absolute;right:0;top:0;bottom:0;width:78%;max-width:320px;background:#1a7f8a;color:#fff;padding:20px 22px;overflow:auto}#dr .pn a{display:block;color:#fff;text-decoration:none;font-size:18px;padding:14px 0;border-bottom:1px solid rgba(255,255,255,.2)}#dr .x{background:none;border:0;color:#fff;font-size:28px;float:right;cursor:pointer}
.mf label{display:block;margin:10px 0 4px;font-weight:700}.mf input,.mf select,.mf textarea{width:100%;box-sizing:border-box;padding:10px;border:1px solid #ccc;border-radius:6px;font-size:16px}
.hin .tm{display:block;margin:0 auto 6px;height:230px;width:auto;border-radius:18px;box-shadow:0 8px 24px rgba(0,0,0,.35)}
@media(min-width:900px){.hin{text-align:left;padding-right:380px;min-height:420px}.hin .tm{position:absolute;right:24px;top:24px;height:380px;margin:0}.cta2,.stats,.qk{justify-content:flex-start}}
.team{display:flex;gap:18px;align-items:center;flex-wrap:wrap}.team img{width:230px;max-width:100%;height:auto;border-radius:16px}.team ol{flex:1;min-width:230px;margin:0;padding-left:20px}.team li{margin:6px 0}
@media(max-width:640px){header.top a.logo{font-size:16px;letter-spacing:0;white-space:nowrap}header.top a.tel{display:none}.hd{gap:10px}.fab{right:10px;bottom:12px;gap:8px}.fab a{width:44px;height:44px;border-radius:12px;font-size:12px}.fab svg{width:22px;height:22px}body{padding-bottom:70px}}
@media(max-width:640px){h1{font-size:19px}.hero2 h1{font-size:26px}.hd nav{display:none}.hd{justify-content:space-between}.hin{padding:40px 14px 30px}.tbl .rt{display:none}}
/* ===== 新版外觀：沿用新首頁的深藍、香檳金、襯線標題 ===== */
:root{--navy:#18354b;--navy-deep:#112a3e;--ink:#233e50;--muted:#637581;--gold:#a78b5c;--gold-light:#d9c39c;--paper:#f8f7f3;--tint:#edf2f4;--line:#dce3e5}
html{scroll-behavior:smooth;scroll-padding-top:90px}
body{background:#fff;color:var(--ink);-webkit-font-smoothing:antialiased}
a{color:var(--navy)}
main{max-width:1200px;padding:28px 24px 40px}
h1,h2,h3{font-family:"Noto Serif TC","Songti TC","PMingLiU",serif;color:var(--navy);letter-spacing:.04em}
h1{font-size:30px;line-height:1.5}h2{font-size:22px}
.lh{margin:8px 0 6px}.ls{color:var(--muted);font-size:15px;margin:0 0 18px}
header.top{border-bottom:1px solid #edf0f1;background:#fffffff5;backdrop-filter:blur(14px)}
.hd{max-width:1200px;padding:0 24px;height:78px;gap:22px}
header.top a.logo{font-size:21px;letter-spacing:.13em;color:var(--navy)}.logo i{color:var(--gold)}
.hd nav{gap:28px}.hd nav a{font-size:14px;color:var(--ink);letter-spacing:.03em}.hd nav a:hover{color:var(--gold)}
header.top a.tel{background:transparent;color:var(--navy);border:1px solid #bfaa87;border-radius:3px;padding:9px 16px}
.lg{background:var(--gold-light);color:var(--navy)!important;border-radius:3px;padding:10px 16px;font-weight:650}
.mb{border:1px solid var(--line);border-radius:3px;color:var(--navy)}
.box{border:1px solid var(--line);border-radius:3px;box-shadow:none;padding:22px}
.tag{background:var(--tint);color:var(--navy);border-radius:2px}
.price{color:var(--navy);font-family:"Noto Serif TC","Songti TC",serif}
h2.sec{font-size:26px;text-align:left;color:var(--navy);border:0;background:none;padding:0;margin:44px 0 18px}
.chips{gap:8px;margin:14px 0}.chips button{border:1px solid #c9d4d9;border-radius:3px;color:var(--navy);padding:9px 16px;min-height:44px;transition:background .15s,color .15s}.chips button:hover{background:var(--tint)}.chips button.on{background:var(--navy);border-color:var(--navy);color:#fff}
.bar{gap:10px;margin:14px 0 8px}.bar input,.bar select{border:1px solid #cfd9de;border-radius:3px;min-height:46px;color:var(--ink)}.bar input:focus,.bar select:focus{outline:0;border-color:var(--gold)}
.bar button{border:1px solid #aebcc5;border-radius:3px;color:var(--navy);min-height:46px;padding:0 18px;transition:background .15s}.bar button:hover{background:var(--tint)}.bar #go{background:var(--navy);border-color:var(--navy);color:#fff}
#n{color:var(--muted);font-size:14px;margin:14px 0 14px}
.grid{grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:22px}
.card{border:1px solid var(--line);border-radius:3px;box-shadow:none;content-visibility:auto;contain-intrinsic-size:auto 380px;transition:transform .2s ease,box-shadow .2s ease,border-color .2s}
.card:hover{transform:translateY(-3px);box-shadow:0 10px 26px rgba(24,53,75,.10);border-color:#c9b995}
.ch{background:var(--paper);color:var(--navy);border-bottom:1px solid var(--line);font-family:inherit;font-size:13px;letter-spacing:.06em;padding:9px 10px}
.rd2{background:var(--navy);color:#fff;border-radius:2px;box-shadow:none;font-size:13px;letter-spacing:.05em;padding:4px 10px}
.card .b{padding:14px 16px 16px}.card .m{color:var(--muted);font-size:13px}.card .b h3{font-size:16px;line-height:1.55;letter-spacing:.03em}
.card .pr{border-top:1px solid var(--line);color:#7a6036}.card .pr b{color:var(--navy);font-size:21px}
.btn{border-radius:3px;background:var(--navy)}.btn.line{background:var(--gold-light);color:var(--navy)!important}
.gb{background:var(--paper);border:1px solid var(--line);border-radius:3px}.gb .btn.line{margin:0}
.cta{border-top:1px solid var(--line)}.cta a,.cta button{border-radius:3px}.cta .l{background:var(--gold-light);color:var(--navy)}.cta .t{background:var(--navy)}
.fab a{background:var(--navy);border-radius:3px;box-shadow:0 4px 14px rgba(17,42,62,.22)}.fab a.l{background:var(--gold-light);color:var(--navy)}.fab svg{fill:#fff}
#dr .pn{background:var(--navy)}
summary{font-weight:550}details{border-bottom:1px solid var(--line)}
footer{background:var(--navy-deep);color:#9fb0bb;text-align:left;padding:30px 24px;font-size:12px;line-height:1.9}
.areas a{color:var(--navy);border-bottom:1px solid #d9c9a8;text-decoration:none;margin-right:12px}
@media(max-width:640px){main{padding:20px 16px 32px}.hd{padding:0 16px;height:68px}header.top a.logo{font-size:17px;letter-spacing:.06em}h1{font-size:24px}.grid{grid-template-columns:1fr;gap:16px}.bar input,.bar select,.bar button{font-size:16px}.chips button{font-size:15px}footer{padding:26px 16px 90px}}
header.top a.lg{font-size:14px;font-weight:650;letter-spacing:.03em}
.tg{border-radius:2px!important;font-size:12px!important;letter-spacing:.04em}.tg.l{background:#7a6036!important}.tg.r{background:#9c3b32!important}
@media(max-width:640px){.bar{display:grid;grid-template-columns:1fr 1fr;gap:10px}.bar #q,.bar #go{grid-column:1/-1}.bar select,.bar button{width:100%;min-width:0}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}.card{transition:none}}
/* 2026-11-28 學 DNSchool：閱讀排版（行高 1.75、字距、標題左側色條、段落間距）＋平板寬度頁首不再擠成直排 */
@media(max-width:1180px){.hd nav{display:none}.hd{justify-content:space-between}header.top a.logo{white-space:nowrap}}
@media(max-width:760px){header.top a.tel{display:none}}
.box h2{border-left:4px solid var(--navy);padding:1px 0 1px 14px;margin:0 0 20px;line-height:1.45}
.box p,.notes p{color:#3a4c58;line-height:1.8;letter-spacing:.02em;max-width:44em}
.box>p{margin:0 0 14px}
.notes.nrd{white-space:normal}.notes p{margin:0 0 14px}.notes p b{color:var(--navy)}
.notes .nh{font-weight:700;color:var(--navy);background:var(--paper);border-left:3px solid var(--gold);padding:8px 14px;margin:4px 0 16px}
.btn,.cta a,.cta button,.fab a,.goback,.lg,.tel{transition:transform .12s ease}.btn:active,.cta a:active,.cta button:active,.fab a:active,.goback:active,.lg:active,.tel:active{transform:scale(.97)}@media(prefers-reduced-motion:reduce){.btn:active,.cta a:active,.cta button:active,.fab a:active,.goback:active{transform:none}}
@media(max-width:640px){.box{padding:20px 18px}.box p,.notes p{font-size:16px;line-height:1.85}}
/* 2026-11-28 長輩好讀好按（unslop 健檢第 1 步）：手機最小 14px、按鈕至少 44px */
.fv{width:44px!important;height:44px!important;font-size:20px!important;line-height:44px!important}
.calc input,main select,main input{min-height:44px;font-size:16px}
summary{padding:10px 0;line-height:1.5}
main p a[href^="tel:"],footer a[href^="tel:"]{display:inline-block;padding:10px 2px}footer a[href^="tel:"]{color:#fff}
nav.bc{font-size:14px}nav.bc a{display:inline-block;padding:10px 0}
@media(max-width:640px){.card .m,.ch,.rd2{font-size:14px}.card .b h3{font-size:17px}.note{font-size:13px}}
@media(max-width:640px){.card .tg,.cv .tg,.tg.l,.tg.r{font-size:14px!important;padding:3px 8px!important}}
.mb{min-width:44px;min-height:44px}.areas a{display:inline-block;padding:10px 0}@media(max-width:640px){.tag{font-size:14px;padding:3px 8px}label{font-size:14px}}
/* 2026-11-29 手機頁首太寬，右邊 ☰ 被切掉、整頁可以左右滑：縮字距與按鈕寬度，☰ 維持 44px 好按 */
@media(min-width:769px) and (max-width:1180px){header.top .hd{gap:10px;padding:0 12px}header.top nav.nv{display:flex;flex:1 1 0;min-width:0;gap:12px;overflow-x:auto;scrollbar-width:none;white-space:nowrap}header.top nav.nv a{flex:0 0 auto;font-size:13.5px;letter-spacing:0}header.top a.hl{flex:0 0 auto}}@media(max-width:420px){.hd{padding:0 12px;gap:8px}header.top a.logo{font-size:15px;letter-spacing:0}header.top a.lg{padding:8px 10px;font-size:13px;letter-spacing:0}.mb{min-width:44px;min-height:44px;padding:0 10px}}.logo2{display:flex;align-items:center;gap:10px;text-decoration:none;flex:0 0 auto}.logo2 img{border-radius:50%;object-fit:cover;object-position:50% 20%;background:#dbe9f7}.logo2 b{display:block;font-size:18px;color:#12324f;line-height:1.1}.logo2 small{color:#5b6875;font-size:12px}header.top{border-bottom:3px solid #12324f}header.top .nv{display:flex;gap:16px;margin-left:auto}header.top .nv a{text-decoration:none;font-weight:700;font-size:15px;color:#12324f;white-space:nowrap}header.top .nv a:hover{color:#e2553b}a.hl{background:#05803c;color:#fff!important;text-decoration:none;font-weight:700;border-radius:999px;padding:8px 16px;font-size:15px;white-space:nowrap}@media(max-width:900px){header.top .hd{flex-wrap:wrap;row-gap:6px;height:auto!important;max-height:none!important}header.top .nv{display:flex;order:3;width:100%;margin:0;overflow-x:auto;scrollbar-width:none;gap:8px;padding:0 0 4px}header.top .nv::-webkit-scrollbar{display:none}header.top .nv a{flex:0 0 auto;border:1px solid #c9d3dc;border-radius:999px;padding:5px 12px;font-size:14px}a.hl{margin-left:auto}}.cta .l,body .cta .l{background:#05a14b;color:#fff}.cta .t,body .cta .t{background:#12324f;color:#fff}a.btn.line,.btn.line{background:#05803c;color:#fff!important}footer{padding-bottom:90px}@media(min-width:901px){.cta:not(:has(.sh)){display:none}body:not(:has(.cta .sh)) footer{padding-bottom:16px}}"""

ORG = {
    "@context": "https://schema.org", "@type": "RealEstateAgent", "@id": SITE + "/#org",
    "name": NAME, "alternateName": ["Tomin104", "Tomin104 法拍網", "Pitt & Anna 104法拍網團隊"], "legalName": COMPANY, "slogan": SLOGAN, "url": SITE + "/",
    "telephone": ["+886-918-313-888", "+886-986-678-928"],
    # 2026-12-02 SEO 專案：品牌實體補齊（地址照 Google 商家檔案已公開的桃園地址；服務區域寫到縣市；sameAs 改正式網址）
    "address": {"@type": "PostalAddress", "streetAddress": "莊敬路一段346號4樓", "addressLocality": "桃園區", "addressRegion": "桃園市", "postalCode": "330", "addressCountry": "TW"},
    "areaServed": [{"@type": "City", "name": c} for c in ["台北市", "新北市", "桃園市", "新竹縣", "新竹市", "基隆市", "台中市", "台南市", "高雄市"]] + [{"@type": "Country", "name": "台灣"}],
    "openingHours": "Mo-Su 09:00-22:00",
    "sameAs": ["https://www.facebook.com/profile.php?id=100091336673204", "https://www.youtube.com/@anna-n9999", "https://lin.ee/Y2bGSIB", "https://www.google.com/maps?cid=1592309115334733364"],
    "employee": [{"@type": "Person", "name": "黃先生 Pitt", "jobTitle": "法拍代標顧問", "telephone": "+886-918-313-888", "worksFor": {"@id": SITE + "/#org"}}, {"@type": "Person", "name": "林小姐 Anna", "alternateName": "林宸妍", "jobTitle": "法拍代標顧問", "telephone": "+886-986-678-928", "worksFor": {"@id": SITE + "/#org"}, "sameAs": ["https://www.threads.com/@as29751168", "https://www.youtube.com/@anna-n9999"]}],
    "makesOffer": [{"@type": "Offer", "name": "全程代標", "description": "代標服務費 2% 起，實際依案件報價"}],
    "knowsAbout": ["法拍屋", "法拍屋代標", "投標諮詢", "法拍屋點交"],
    # 2026-11-25 AI SEO：聯絡方式與公司全名給 AI 讀得到
    "contactPoint": [{"@type": "ContactPoint", "contactType": "customer service", "name": "LINE@", "url": LINKS["LINE"], "availableLanguage": "zh-TW", "areaServed": "TW"},
                     {"@type": "ContactPoint", "contactType": "sales", "name": "黃先生 Pitt", "telephone": "+886-918-313-888", "availableLanguage": "zh-TW"},
                     {"@type": "ContactPoint", "contactType": "sales", "name": "林小姐 Anna", "telephone": "+886-986-678-928", "availableLanguage": "zh-TW"}],
    "parentOrganization": {"@type": "Organization", "name": COMPANY},
}

# ---------- 2026-11-25 自動 FAQ：題目只從公告欄位帶出，查不到的題目不出 ----------
def faq_html(faq, title="常見問題"):
    return (f'<section class="box" id="faq"><h2>{e(title)}</h2>' + "".join(f"<details open><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq) + "</section>") if faq else ""

def faq_ld(faq):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}

def item_faq(x):
    inf = x.get("資訊", {}); notes = inf.get("筆錄", "")
    name = community_of(x) or inf.get("完整地址") or x["地址"]
    price = re.sub(r"^售", "", x.get("價格", ""))
    q = []
    m = re.search(r"點交情形→([^●\n]+)", notes)
    if m:
        q.append((f"{name}法拍屋點交嗎？", f"法院筆錄記載點交情形：{m.group(1).strip()[:80]}。實際以法院公告為準，投標前建議再確認。"))
    if inf.get("拍次") and price:
        if is_flow(x) and x.get("_flow"): q.append((f"{name}是第幾拍？底價多少？", f"第{inf['拍次']}拍底價 {price} 已流標，下一拍預估約 {x['_flow']}（站方八折估算，非法院公告；下一拍日期與底價以法院公告為準）。"))
        else: q.append((f"{name}是第幾拍？底價多少？", f"目前是第{inf['拍次']}拍，底價 {price}" + (f"，開標日期 {inf['開標日期']}" if inf.get("開標日期") and not is_stop(x) else "，目前停拍，等法院新公告" if is_stop(x) else "") + "。"))
    elif price and is_ying(x):
        q.append((f"{name}現在可以買嗎？", f"目前是公告應買，應買價 {price}，截止日 {inf['應買截止']}（民國年）。應買期間向法院申請承買，先買先贏；條件與期限依法院公告。"))
    elif price:
        q.append((f"{name}底價多少？", f"目前底價 {price}。"))
    if inf.get("每坪單價"):
        q.append((f"{name}每坪多少？", f"以底價換算約每坪 {inf['每坪單價']}" + (f"（總登記坪數 {inf['總登記坪數']}）" if inf.get("總登記坪數") else "") + "。"))
    if inf.get("開標日期"):
        q.append((f"{name}什麼時候開標？", f"開標日期是 {inf['開標日期']}（民國年）" + (f"，由{inf['案號'].split()[0]}拍賣" if inf.get("案號") and "院" in inf["案號"].split()[0] else "") + "。日期可能因停拍或延期變動，以法院公告為準。"))
    if inf.get("屋齡"):
        q.append((f"{name}屋齡幾年？", f"屋齡約 {inf['屋齡']}。"))
    if inf.get("案號"):
        q.append((f"{name}的案號是多少？", f"案號 {inf['案號']}，詳細內容以法院公告為準。"))
    if q:
        q.append(("可以委託代標嗎？", f"可以。{NAME}提供投標諮詢、全程代標、得標後點交處理，LINE@ {LINKS['LINE']} 或電話 {PHONE_P}（Pitt）、{PHONE_A}（Anna）。"))
    return q

def list_faq(label, xs):
    """集合頁 FAQ：件數、底價範圍、拍次、點交、最近開標，全部由資料算出"""
    if not xs: return []
    t = _today(); today = (t.year - 1911) * 10000 + t.month * 100 + t.day
    ps = sorted(p for p in (price_num(x["價格"]) for x in xs) if p > 0)
    up = sorted((x for x in xs if today <= date_key(x) < 99999999), key=date_key)
    r3 = sum(1 for x in xs if round_of(x) >= 3); dv = sum(1 for x in xs if deliver_of(x) == "點交")
    if SEO_P0:
        _w = [x for x in xs if x.get("狀態", "").startswith(OPEN_ST)]; _t = len(xs) - len(_w)
        ps = sorted(p for p in (price_num(x["價格"]) for x in _w) if p > 0)
        up = sorted((x for x in _w if today <= date_key(x) < 99999999), key=date_key)
        r3 = sum(1 for x in _w if _rb(x) >= 3); dv = sum(1 for x in _w if deliver_of(x) == "點交")
        _a = (f"目前有 {len(_w)} 件可投標法拍物件" if _w else "目前沒有可投標的法拍物件") + (f"；另 {_t} 件流標、停拍或開標結果待法院公告，追蹤中、等待下一拍公告" if _t else "")
        q = [(f"{label}目前有幾件？", f"{_a}（資料更新 {UPDATED}）。")]
        if ps: q.append((f"{label}底價大概多少？", f"可投標物件底價從 {wan(ps[0])} 到 {wan(ps[-1])}，中間值約 {wan(ps[len(ps)//2])}。"))
        if up: q.append((f"{label}最近什麼時候開標？", f"最近一場是 {up[0]['資訊']['開標日期']}（{up[0]['地址']}）。"))
        if r3: q.append((f"{label}有第三拍以上的物件嗎？", f"有 {r3} 件第三拍以上，底價通常比第一拍低，但仍要先查清點交與占用。"))
        if dv: q.append((f"{label}有點交的物件嗎？", f"可投標物件中，法院筆錄記載點交的有 {dv} 件，各件點交情形請看物件頁的法院筆錄。"))
        q.append(("可以委託代標嗎？", f"可以。{NAME}全台都有服務，LINE@ {LINKS['LINE']} 或電話 {PHONE_P}（Pitt）、{PHONE_A}（Anna）。"))
        return q
    q = [(f"{label}目前有幾件？", f"目前有 {len(xs)} 件待標法拍物件（資料更新 {UPDATED}）。")]
    if ps: q.append((f"{label}底價大概多少？", f"底價從 {wan(ps[0])} 到 {wan(ps[-1])}，中間值約 {wan(ps[len(ps)//2])}。"))
    if up: q.append((f"{label}最近什麼時候開標？", f"最近一場是 {up[0]['資訊']['開標日期']}（{up[0]['地址']}）。"))
    if r3: q.append((f"{label}有第三拍以上的物件嗎？", f"有 {r3} 件第三拍以上，底價通常比第一拍低，但仍要先查清點交與占用。"))
    if dv: q.append((f"{label}有點交的物件嗎？", f"法院筆錄記載點交的有 {dv} 件，各件點交情形請看物件頁的法院筆錄。"))
    q.append(("可以委託代標嗎？", f"可以。{NAME}全台都有服務，LINE@ {LINKS['LINE']} 或電話 {PHONE_P}（Pitt）、{PHONE_A}（Anna）。"))
    return q

_MOD = {}
def _mod_all():
    """每件物件的「資料真的變動日」：拍次、底價、狀態、筆錄任何一項變了才換成今天；第一次建檔沿用新增日／異動日"""
    if _MOD: return _MOD
    import hashlib
    try: old = json.load(open("data/lastmod.json", encoding="utf-8"))
    except Exception: old = {}
    today = UPDATED[:10]
    for x in ITEMS:
        fp = hashlib.sha1(json.dumps([round_of(x), x.get("價格", ""), x.get("狀態", ""), (x.get("資訊") or {}).get("筆錄", "")], ensure_ascii=False).encode("utf-8")).hexdigest()[:16]
        o = old.get(x["編號"]) or {}
        if o.get("fp") == fp: d = o.get("d") or today
        elif o: d = today
        else: d = lastmod(x) or today
        _MOD[x["編號"]] = {"fp": fp, "d": d}
    keep = {k: v for k, v in old.items() if k not in _MOD}   # 下架的保留，重新上架時不會被當成新變動
    json.dump({**keep, **_MOD}, open("data/lastmod.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    return _MOD
def _mod(x): return (_mod_all().get(x["編號"]) or {}).get("d") or UPDATED[:10]
def _modmax(xs): return max((_mod(x) for x in xs), default="") or UPDATED[:10]

def collection_page(path, h1, intro, xs, groups=None, crumb=None):
    """自動集合頁：導言、物件卡、FAQ、CollectionPage／ItemList／FAQPage 結構化資料"""
    faq = list_faq(h1, xs)
    if groups:
        cards = "".join(f'<h2>{e(g)}（{len(gx)}件）</h2><div class="grid">{"".join(card(x) for x in ph_first(gx))}</div>' for g, gx in groups if gx)
    else:
        cards = f'<div class="grid">{"".join(card(x) for x in ph_first(xs))}</div>'
    mp = {"/new": "new", "/round3": "round3", "/delivery": "delivery"}.get(path)
    body = (f'<nav class="bc"><a href="/">首頁</a> › {e(crumb or h1)}</nav><h1>{e(h1)}（{len(xs)}件）</h1><p>{e(intro)}</p>' + (f'<p><a class="btn" href="/map#{mp}">在地圖上看這些物件</a></p>' if mp else "") + cards + faq_html(faq) + contact_box())
    ld = [ORG, {"@context": "https://schema.org", "@type": "CollectionPage", "name": h1, "url": SITE + path, "description": intro[:150], "inLanguage": "zh-TW", "dateModified": _modmax(xs)},
          {"@context": "https://schema.org", "@type": "ItemList", "name": h1, "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f'{SITE}/h/{x["編號"]}', "name": x["地址"]} for i, x in enumerate(xs[:100])]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "首頁", "item": SITE + "/"}, {"@type": "ListItem", "position": 2, "name": crumb or h1, "item": SITE + path}]}]
    if faq: ld.append(faq_ld(faq))
    return page(f"{h1}｜{len(xs)}件｜{NAME}", intro[:150], path, body, ld, SITE + "/og-tomin104.jpg")


# ---------- 2026-11-25 標籤集合頁（91APP 模組 1）：從欄位自動貼標，3 件以上才收錄 ----------
def live(x):
    """時效：開標日已過的不放進集合頁、FAQ、推薦（公告應買沒有開標日，保留）"""
    t = _today(); tk = (t.year - 1911) * 10000 + t.month * 100 + t.day
    dk = date_key(x)
    return is_ying(x) or dk == 99999999 or dk >= tk

# 2026-11-26 第 2 段：總價帶細分（法拍多在千萬以下）、拍次逐拍、三拍點交、熱門精選
PRICE_BANDS = [("u500", "500萬以下", 0, 5000000), ("500-1000", "500～1000萬", 5000000, 10000000), ("1000-2000", "1000～2000萬", 10000000, 20000000), ("2000-3000", "2000～3000萬", 20000000, 30000000), ("o3000", "3000萬以上", 30000000, 10 ** 12)]
def item_tags(x):
    """回傳 [(標籤代碼, 標籤名稱)]：類型、總價帶、拍次、點交、三拍點交、屋齡15年內、熱門精選"""
    tg = []
    for ts, tn, tk in TYPES:
        if tk in (x.get("類型") or ""): tg.append((ts, tn)); break
    p = price_num(x["價格"])
    for code, name, lo, hi in PRICE_BANDS:
        if p and lo <= p < hi: tg.append((code, name)); break
    r = 0 if is_ying(x) else round_of(x)
    if r == 1: tg.append(("round1", "第一拍"))
    if r == 2: tg.append(("round2", "第二拍"))
    if r >= 3: tg.append(("round3", "第三拍以上"))
    if deliver_of(x) == "點交": tg.append(("delivery", "點交"))
    if r >= 3 and deliver_of(x) == "點交": tg.append(("round3-delivery", "第三拍點交"))
    a = _age(x)
    if a is not None and a <= 15: tg.append(("age15", "屋齡15年內"))
    if x["編號"] in FEATURED_IDS(): tg.append(("hot", "熱門精選"))
    return tg

_FEAT_CACHE = []
def FEATURED_IDS():
    """熱門精選＝首頁與地圖「本週精選」同一套規則（10 年內新屋、開標日未過、未撤回）"""
    if not _FEAT_CACHE: _FEAT_CACHE.append({x["編號"] for x in featured_items()})
    return _FEAT_CACHE[0]

TAG_ORDER = ["hot", "round3-delivery", "round3", "delivery", "round2", "round1", "age15", "u500", "500-1000", "1000-2000", "2000-3000", "o3000"]
_TAG_CACHE = {}
def tag_groups():
    """{(地點, 代碼, 名稱): [物件]}，地點＝行政區或縣市全名"""
    if not _TAG_CACHE:
        for x in ITEMS:
            if not live(x): continue
            for code, name in item_tags(x):
                _TAG_CACHE.setdefault((area_of(x), code, name), []).append(x)
                _TAG_CACHE.setdefault((_CITY_FULL.get(x["區域"][:2], x["區域"][:2]), code, name), []).append(x)
    return _TAG_CACHE

def tag_links(place, title=None):
    """區域頁／縣市頁的「依條件找」入口：只列 3 件以上（有收錄）的標籤頁"""
    ks = [(k, len(v)) for k, v in tag_groups().items() if k[0] == place and len(v) >= 3]
    rank = {c: i for i, c in enumerate(TAG_ORDER)}
    ks.sort(key=lambda t: (rank.get(t[0][1], 50), t[0][1]))
    if not ks: return ""
    return (f'<section class="box areas"><h2>{e(title or "依條件找" + place + "法拍屋")}</h2>'
            + "".join(f'<a href="/tag/{slug(place)}/{k[1]}">{e(place + k[2])}（{n}）</a>' for k, n in ks) + "</section>")

def tag_pages():
    """行政區×標籤、縣市×標籤 兩層。回傳 [(路徑, 件數)]，3 件以下 noindex、不進 sitemap"""
    shutil.rmtree("site/tag", ignore_errors=True)
    groups = tag_groups()
    out = []
    for (place, code, name), xs in sorted(groups.items()):
        xs = sorted(xs, key=lambda x: (-min(round_of(x), 4), date_key(x)))
        h1 = f"{place}{name}法拍屋"
        path = f"/tag/{slug(place)}/{code}"
        rule = {"hot": "熱門精選是 10 年內新屋、開標日未過的物件，和首頁本週精選同一套規則。", "round3-delivery": "第三拍以上而且法院筆錄記載點交。", "age15": "屋齡以建物登記資料推算。"}.get(code, "")
        intro = f"{place}目前符合「{name}」的待標法拍物件共 {len(xs)} 件，依拍次與開標日排序。拍次、底價與開標日依司法院與金服法拍公告更新（{UPDATED}）；底價與日期以法院公告為準。{rule}"
        h = collection_page(path, h1, intro, xs, crumb=h1)
        sib = tag_links(place, "其他條件的" + place + "法拍屋")
        h = h.replace('<section class="box" id="contact">', sib + '<section class="box" id="contact">', 1) if sib else h
        h = h.replace("index,follow,max-image-preview:large,max-snippet:-1", "noindex,follow")
        write(f"site/tag/{place}/{code}.html", h)
        out.append((path, len(xs), place, name))
    write("site/tag.html", tag_index(out).replace("index,follow,max-image-preview:large,max-snippet:-1", "noindex,follow"))
    return out

def tag_index(out):
    """/tag 總索引：縣市層的標籤頁（3 件以上）"""
    cities = [c for c in _CITY_FULL.values() if any(t[2] == c and t[1] >= 3 for t in out)]
    body = ('<nav class="bc"><a href="/">首頁</a> › 依條件找法拍屋</nav><h1>依條件找法拍屋</h1>'
            f'<p>依縣市、類型、總價帶、拍次、點交、屋齡與熱門精選整理的待標法拍物件，拍次、底價與開標日依司法院與金服法拍公告更新（{UPDATED}）；3 件以上才單獨成頁，底價與日期以法院公告為準。</p>'
            + "".join(tag_links(c, c) for c in cities) + contact_box())
    return page(f"依條件找法拍屋｜縣市・類型・總價・拍次・點交｜{NAME}", "依縣市、類型、總價帶、拍次、點交、屋齡15年內與熱門精選整理的待標法拍屋，每日更新。", "/tag", body, [ORG], SITE + "/og-tomin104.jpg")


# ---------- 2026-11-25 法拍知識主題群（91APP 模組 2）----------
# 答案只用：上架助手\tools\拍檔常見問答.md（11/09 使用者確認的回答方向、Anna 定稿）與本站已上線 FAQ。
# 沒定過的題目放在 部門建議\tomin104_知識主題群_草稿給Anna審_20261125.md，Anna 審過才加進來。
TOPICS = [
    ("delivery", "點交與不點交", "點交是法拍屋最先要看的一項：法院會不會協助交屋，決定得標後要多花多少時間與心力。",
     [("什麼是法拍屋的點交與不點交？", "點交是法院會協助把房屋交給得標人；不點交就要自己處理交屋和現住人的問題。每一件都要看法院公告與筆錄。"),
      ("不點交的法拍屋可以買嗎？", "不能一概而論。不點交要自行處理占用與交屋，風險與時間都比較難估，投標前要先看清楚公告與筆錄，再評估要不要標、標多少。"),
      ("法拍屋得標後多久能交屋？", "點交物件走司法程序，一般約 4 至 6 個月，有狀況會順延；不點交物件則取決於與占用人的協商，時間較難預估。"),
      ("點交要找誰協助？費用多少？", "可以委託我們處理，代標服務費 2% 起，實際依案件報價。")],
     ["delivery-or-not", "why-not-delivered", "how-long-to-move-in"], [("/delivery", "點交法拍屋")]),
    ("deposit", "保證金與要準備的錢", "投標前要先準備保證金，得標後尾款期限很短，還有稅費與修繕要一起算。",
     [("投標要準備多少保證金？", "保證金約為法院底價的兩成，實際金額以法院公告為準，通常以銀行本票開立。"),
      ("保證金不夠或忘記附本票會怎樣？", "保證金未繳足、未附本票，或本票、印章有瑕疵，投標會被判為無效。投標前請逐項核對拍賣公告。"),
      ("得標後要在多久內繳尾款？", "得標後通常需在 7 天內繳清價金。需要貸款或代墊尾款，請在投標前先告知。"),
      ("除了底價還要準備哪些錢？", "還有稅費、代書費與修繕等費用要一起算。把案號給我們，可以幫你列出要準備的錢。")],
     ["how-to-bid", "deposit-invalid", "auction-costs-after-winning"], []),
    ("rounds", "拍次、八折與公告應買", "法拍屋每流標一次，下一拍底價通常再降，第三拍之後是公告應買。",
     [("法拍屋的拍次是什麼意思？", "拍次是法院拍賣的次數。第一拍無人應買（流標）後，法院通常會減價再拍，實際底價與日期以法院公告為準。"),
      ("下一拍底價是多少？", "下一拍還沒公告前，只能用八折估算，而且是「預估，非法院公告」；法院公告出來後，以公告底價為準。"),
      ("第三拍沒人標，會有第四拍嗎？", "第三拍流標會先進「公告應買」，不是直接第四拍。會不會走到那一步沒人能保證，好房也常在第三拍就被標走。"),
      ("什麼是公告應買？", "第三拍如果沒有人出價，法院會公告三個月，這段期間內任何人都可以用第三拍的底價直接向法院申請購買，不用跟別人競標。三個月內都沒人應買，債權人可以再聲請重新鑑價後拍賣。")],
     ["auction-rounds"], [("/round3", "第三拍法拍屋・最後底價")]),
    ("priority", "優先購買權", "有優先購買權的人可以用得標價把房子買走，投標前要先知道這件誰有權利。",
     [("什麼是優先購買權？", "有優先購買權的人，可以用得標價把房子買走，要等法院確認，所以資金要先備好。"),
      ("被優先購買權人買走，保證金怎麼辦？", "如果被買走，保證金會退還，時間依法院通知。"),
      ("怎麼知道誰有優先購買權？", "要看法院公告與筆錄。把地址或案號給我們，可以幫你核對。")],
     ["co-owned-share-auction"], []),
    ("haunted", "凶宅怎麼查", "法拍屋是不是凶宅，先看法院筆錄，再向管委會確認。",
     [("法拍屋會不會是凶宅？", "我們會看法院公告與筆錄有沒有記載，也會查公開資料。但要說清楚，查不到不代表一定沒有。"),
      ("物件頁哪裡看得到這些資訊？", "每件物件頁都附法院筆錄全文，點交、使用情形與相關記載一律以筆錄原文為準。")],
     [], []),
    ("proxy", "代標流程與費用", "從看懂公告、評估總成本、投標到點交，可以全程委託。",
     [("可以委託代標嗎？", "可以。Tomin104 法拍網 Pitt&Anna全台都有服務，提供投標諮詢、全程代標、得標後點交處理。"),
      ("代標服務費怎麼算？", "2% 起，實際依案件報價。不含代書費、契稅、規費、貸款手續費。"),
      ("法拍屋可以看屋嗎？", "一般法拍屋查封後無法入內參觀，可依建物平面圖推斷格局，或參考同棟樓上樓下。我們會用法院筆錄和公開資料幫你評估。"),],
     ["proxy-bid-process", "what-is-foreclosure-auction"], [("/fees", "服務與收費")]),
]

def topic_page(t):
    code, name, lead, faq, learns, cols = t
    lt = {k: v for k, v, *_ in LEARN}
    links = "".join(f'<a href="/learn/{k}">{e(lt.get(k, k))}</a>' for k in learns if k in lt) + "".join(f'<a href="{u}">{e(n)}</a>' for u, n in cols)
    others = "".join(f'<a href="/topic/{o[0]}">{e(o[1])}</a>' for o in TOPICS if o[0] != code)
    body = (f'<nav class="bc"><a href="/">首頁</a> › <a href="/topic">法拍知識</a> › {e(name)}</nav><h1>法拍屋{e(name)}｜常見問題</h1><p>{e(lead)}</p>'
            + faq_html(faq, f"{name}常見問題") + (f'<section class="box areas"><h2>延伸閱讀</h2>{links}</section>' if links else "")
            + f'<section class="box areas"><h2>其他法拍知識</h2>{others}</section>'
            + f'<p class="note">{e(NAME)}整理。實際內容以法院公告為準。</p>' + contact_box())
    ld = [ORG, faq_ld(faq), {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "首頁", "item": SITE + "/"}, {"@type": "ListItem", "position": 2, "name": "法拍知識", "item": SITE + "/topic"},
        {"@type": "ListItem", "position": 3, "name": name, "item": f"{SITE}/topic/{code}"}]}]
    return page(f"法拍屋{name}常見問題｜{NAME}", lead, f"/topic/{code}", body, ld)

def topic_index():
    lis = "".join(f'<li><a href="/topic/{t[0]}">{e(t[1])}</a>：{e(t[2])}</li>' for t in TOPICS)
    body = f'<nav class="bc"><a href="/">首頁</a> › 法拍知識</nav><h1>法拍知識主題｜常見問題整理</h1><ul class="soon">{lis}</ul>' + contact_box()
    ld = [ORG, {"@context": "https://schema.org", "@type": "CollectionPage", "name": "法拍知識主題", "url": SITE + "/topic", "inLanguage": "zh-TW"}]
    return page(f"法拍知識主題｜{NAME}", "點交、保證金、拍次與公告應買、優先購買權、凶宅、代標費用等法拍屋常見問題整理。", "/topic", body, ld)


# ---------- 2026-11-25 E-E-A-T（91APP 模組 6）：成交案例頁 ----------
# 寫法照 Anna 11/12 確認：寫「樹林一間」「得標 590 萬」，不寫社區名、案號、得標人；818 萬是成交價，不是淨賺；不暗示保證獲利。
CASES = [
    {"title": "樹林一間：金服第三拍得標 590 萬", "area": "新北市樹林區", "rows": [
        ("拍賣方式", "金融資產服務公司拍賣（金服案），第三拍"), ("得標價", "590.1 萬元"),
        ("總坪數", "15.33 坪（約每坪 38.5 萬元）"), ("點交情形", "查封筆錄記載拍賣後不點交"),
        ("之後的實價登錄", "818 萬元（成交價，不是獲利）")],
     "note": "每件法拍屋條件不同，過去成交不代表未來結果；投標前要先查清產權、占用與點交情形。"},
]

# 2026-11-28 Anna「成交案例要刷一排」：自家案例不能編（廣告要真實），改把透明房訊公開開標清單裡真實的「拍定」排成一排，
# 清楚標明是法院公開結果、不是本團隊代標；去掉持分、土地、凶宅字樣與無門牌的
def recent_sold_row(n=10):
    xs = []
    for f in ("data/results.json",):
        try: xs += json.load(open(f, encoding="utf-8")).get("items", [])
        except Exception: pass
    xs = [x for x in xs if x.get("status") == "拍定" and not x.get("land") and re.search(r"[路街道段]", x.get("addr", "")) and not re.search(r"持分|凶|土地", x.get("addr", "") + x.get("type", ""))]
    xs.sort(key=lambda x: [int(v) for v in re.findall(r"\d+", x.get("date", "0/0/0"))[:3]], reverse=True)
    if not xs: return ""
    cards = "".join(f'<div class="sold"><b>{e(re.sub(r"(\d+號).*", r"\1", x["addr"]))}</b><span>{e("｜".join(filter(None, [x.get("type",""), "第" + x.get("round","").replace("拍","") + "拍", x.get("deliver","")])))}</span><span>底價 <strong>{e(x.get("base",""))}</strong></span><small>{e(x.get("date",""))} 拍定</small></div>' for x in xs[:n])
    return ('<section class="box"><h2>近期法院拍定結果</h2><p class="note" style="text-align:left">以下是法院公開開標結果中已「拍定」的物件（資料來源：透明房訊公開開標清單），不是本團隊代標的案例；樓層門牌只寫到號。</p>'
            '<div class="soldrow">' + cards + '</div></section>'
            '<style>.soldrow{display:flex;gap:10px;overflow-x:auto;scroll-snap-type:x mandatory;padding:4px 2px 10px}.sold{flex:0 0 220px;scroll-snap-align:start;border:1px solid #d9d4c7;border-radius:8px;padding:12px;display:flex;flex-direction:column;gap:4px;background:#fff}.sold b{color:#1d3b53;font-size:15px}.sold span{font-size:14px;color:#444}.sold strong{color:#1d3b53;font-size:17px}.sold small{color:#888}</style>')

def cases_page():
    secs = "".join(f'<section class="box"><h2>{e(c["title"])}</h2>' + kv(c["rows"]) + f'<p class="note">{e(c["note"])}</p></section>' for c in CASES)
    body = ('<nav class="bc"><a href="/">首頁</a> › 代標成交案例</nav><h1>代標成交案例｜Tomin104 法拍網 Pitt&Anna</h1>'
            f'<p>以下是 {e(NAME)} 協助客戶投標的真實案例，只寫拍賣紀錄與公開的實價登錄，不公開社區名、案號與客戶身分。</p>'
            + secs + recent_sold_row() + '<section class="box areas"><h2>延伸閱讀</h2><a href="/about">關於我們</a><a href="/fees">服務與收費</a><a href="/topic/proxy">代標流程與費用</a></section>' + contact_box())
    ld = [ORG, {"@context": "https://schema.org", "@type": "CollectionPage", "name": "代標成交案例", "url": SITE + "/cases", "inLanguage": "zh-TW", "publisher": {"@id": SITE + "/#org"}},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "首頁", "item": SITE + "/"}, {"@type": "ListItem", "position": 2, "name": "代標成交案例", "item": SITE + "/cases"}]}]
    return page(f"代標成交案例｜{NAME}", "Tomin104 法拍網 Pitt&Anna代標成交案例：樹林一間金服第三拍得標 590 萬，只寫拍賣紀錄與公開實價登錄。", "/cases", body, ld)

def _twn_first(x):   # 雙北先，桃園次之，其他縣市接著
    return {"台北": 0, "新北": 1, "桃園": 2}.get(x["區域"][:2], 3)

def week_new_page():
    xs = sorted([x for x in new_items() if live(x)], key=lambda x: (x.get("新增日", ""), ), reverse=True)
    days = sorted({x.get("新增日", "") for x in xs}, reverse=True)
    groups = []
    for d in days:
        dx = sorted([x for x in xs if x.get("新增日", "") == d], key=lambda x: (_twn_first(x), area_of(x), date_key(x)))
        tw = [x for x in dx if _twn_first(x) <= 1]; ot = [x for x in dx if _twn_first(x) > 1]
        groups += [(f"{d} 新增・雙北", tw), (f"{d} 新增・其他縣市", ot)]
    xs = [x for _, gx in groups for x in gx]
    tw_n = sum(1 for x in xs if _twn_first(x) <= 1)
    intro = f"最近 7 天新上架的法拍物件共 {len(xs)} 件，其中雙北 {tw_n} 件。依新增日期分區，雙北排前面，其他縣市接著列。最近更新 {UPDATED}，拍次與底價以法院公告為準。"
    return collection_page("/new", "本週新增法拍屋", intro, xs, groups)

def round3_page():
    xs = sorted([x for x in ITEMS if round_of(x) >= 3 and not is_ying(x) and live(x)], key=lambda x: (_twn_first(x), date_key(x)))
    intro = (f"第三拍以上的法拍物件共 {len(xs)} 件。第三拍通常是這次公告的最後一次底價機會，流標後可能進入應買公告或重新評估。"
             f"依縣市與開標日排序，雙北在前（{UPDATED}）。底價與日期以法院公告為準。")
    groups = [(c, [x for x in xs if x["區域"][:2] == c]) for c in dict.fromkeys(x["區域"][:2] for x in xs)]
    return collection_page("/round3", "第三拍法拍屋・最後底價", intro, xs, [(f"{c}法拍屋第三拍", gx) for c, gx in groups])

def delivery_page():
    xs = sorted([x for x in ITEMS if deliver_of(x) == "點交" and live(x)], key=lambda x: (_twn_first(x), date_key(x)))
    intro = f"法院筆錄記載「點交」的法拍物件共 {len(xs)} 件。點交是拍定後由法院協助交屋，比不點交單純，但仍要看筆錄有無例外。依縣市排序，雙北在前（{UPDATED}）。"
    groups = [(c, [x for x in xs if x["區域"][:2] == c]) for c in dict.fromkeys(x["區域"][:2] for x in xs)]
    return collection_page("/delivery", "點交法拍屋", intro, xs, [(f"{c}點交法拍屋", gx) for c, gx in groups])

# 2026-11-25 站內轉換：LINE@ 按鈕點擊次數記到 /api/click（KV LEADS，c: 開頭）
# 2026-12-02 營運總管：排除內部測試。網址帶 ?test（或開過內部地圖 /i/map）的裝置會記 cookie t104_test=1，之後這台裝置的點擊、utm 造訪都不記
#   要解除：網址帶 ?test=0。/map 的「LINE 問這間」(#aline) 也算 LINE@
TEST_JS = 'var q=location.search;if(/[?&]test=0(&|$)/.test(q))document.cookie="t104_test=;path=/;max-age=0";else if(/[?&]test(=|&|$)/.test(q))document.cookie="t104_test=1;path=/;max-age=31536000;samesite=lax";'
CLICK_JS = ('<script>(function(){' + TEST_JS + 'if(/(^|; )t104_test=1/.test(document.cookie))return;var S="";function s(t){try{navigator.sendBeacon("/api/click",JSON.stringify({p:location.pathname,t:t,s:S}))}catch(e){}}'
            # 2026-12-22 Anna「要看到哪一個案件有被瀏覽、是被搜尋到的」：物件頁瀏覽另記來源（搜尋引擎／LINE／FB／AI…）與新舊訪客（第一方 cookie t104_vid，隨機碼、不含個資）
            'var R="直接",rf=document.referrer,ua=navigator.userAgent,u0="";try{u0=sessionStorage.getItem("tm_src")||""}catch(e){}'
            'if(rf){var rh="";try{rh=new URL(rf).hostname}catch(e){}R=rh===location.hostname?"站內":/google\\./.test(rh)?"google":/bing\\./.test(rh)?"bing":/yahoo\\./.test(rh)?"yahoo":/(^|\\.)line\\.me$|lin\\.ee/.test(rh)?"line":/facebook|fb\\.com|fb\\.me/.test(rh)?"fb":/instagram/.test(rh)?"ig":/threads/.test(rh)?"threads":/youtube|youtu\\.be/.test(rh)?"youtube":/chatgpt|openai|perplexity|gemini|copilot|claude/.test(rh)?"ai":"其他"}'
            'else if(/ Line\\//.test(ua))R="line";else if(/FBAN|FBAV|Instagram/.test(ua))R="fb";if(u0&&R!=="google")R="utm:"+u0;'
            'var NV=!/(^|; )t104_vid=/.test(document.cookie);if(NV)document.cookie="t104_vid="+Math.random().toString(36).slice(2,12)+";path=/;max-age=31536000;samesite=lax";'
            'function sv(){try{navigator.sendBeacon("/api/click",JSON.stringify({p:location.pathname,t:"view",r:R,nv:NV?1:0}))}catch(e){}}'
            'if(/^\\/h\\/H[WH]\\d+/.test(location.pathname)){try{var vk="v"+location.pathname;if(!sessionStorage.getItem(vk)){sessionStorage.setItem(vk,1);sv()}}catch(e){sv()}}'
            'document.addEventListener("click",function(ev){var a=ev.target.closest&&ev.target.closest("a,button");if(!a)return;'
            'var h=a.getAttribute("href")||"";S=(a.dataset&&a.dataset.src)||"";if(a.dataset&&a.dataset.ck)s("check");else if(h.indexOf("lin.ee")>-1||h.indexOf("oaMessage")>-1||a.id==="aline")s("line@");else if(a.id==="ask")s("ask");else if(h.indexOf("line-login")>-1)s("login")},true)})()</script>')

# 2026-12-05 Anna「首頁還是沒有返回鍵，使用方式很不流暢」：全站流暢度修正（不改版面）
# ①返回時回到原本捲動位置 ②首頁縣市篩選記在網址（?c=），返回後還在 ③首頁從站內來時顯示「‹ 回上頁」
# ④手機往下捲時頁首自動收起、往上捲就出現（頁首＋底部固定列原本佔畫面約 20%） ⑤地圖頁補 LINE@ 按鈕
UX_JS = ('<script>(function(){var k="sy:"+location.pathname+location.search,d=document;'
    'try{if("scrollRestoration" in history)history.scrollRestoration="manual"}catch(e){}'
    'addEventListener("pagehide",function(){try{sessionStorage.setItem("sy:"+location.pathname+location.search,scrollY)}catch(e){}});'
    'var ch=d.querySelectorAll(".chips button[data-c]");if(ch.length){var q=new URLSearchParams(location.search).get("c");'
    'ch.forEach(function(b){var o=b.onclick;b.onclick=function(){o&&o.call(b);var c=b.dataset.c;try{history.replaceState(history.state,"",c?"?c="+encodeURIComponent(c):location.pathname);k="sy:"+location.pathname+location.search;sessionStorage.setItem("hc:"+location.pathname,c)}catch(e){}}});'
    # 12/05 Anna「要有記憶」：重新打開同一頁也記得上次選的縣市（同一次瀏覽內）
    'if(q==null){try{q=sessionStorage.getItem("hc:"+location.pathname)}catch(e){}}if(q)ch.forEach(function(b){if(b.dataset.c===q)b.onclick()})}'
    'var nt=(performance.getEntriesByType&&performance.getEntriesByType("navigation")[0]||{}).type;try{var rb=sessionStorage.getItem("rb");if(rb&&rb===location.pathname+location.search){nt="back_forward"}sessionStorage.removeItem("rb")}catch(e){}'
    # 12/05 Anna「回上頁要回到瀏覽的畫面，不是重新」：列表頁（/list、縣市、區）的搜尋與篩選條件也記住，返回時原樣還原再捲回原位
    'var LF=["q","c","a","y","r","j","pr","s"],lk="lf:"+location.pathname+location.search,g0=d.getElementById("g");'
    'if(g0&&d.getElementById("c")){addEventListener("pagehide",function(){var o={};LF.forEach(function(i){var e=d.getElementById(i);if(e)o[i]=e.value});try{sessionStorage.setItem(lk,JSON.stringify(o))}catch(e){}});'
    'if(nt==="back_forward"||nt==="reload"){try{var o=JSON.parse(sessionStorage.getItem(lk)||"null");if(o)LF.forEach(function(i){var e=d.getElementById(i);if(e&&o[i]!=null&&e.value!==o[i]){e.value=o[i];e.dispatchEvent(new Event("input"))}})}catch(e){}}}'
    # 展開過的項目（details）也記住；返回或重新整理都還原
    'var dk2="dt:"+location.pathname,dts=d.querySelectorAll("details");addEventListener("pagehide",function(){var o=[];dts.forEach(function(x,i){if(x.open)o.push(i)});try{sessionStorage.setItem(dk2,o.join(","))}catch(e){}});'
    'if(nt==="back_forward"||nt==="reload"){try{(sessionStorage.getItem(dk2)||"").split(",").forEach(function(i){if(i!==""&&dts[+i])dts[+i].open=true})}catch(e){}}'
    # 12/22 Anna「看到第 15 件，點進去按完分享，回來也要從第 15 件開始」：記住點的是哪一件（不只捲動高度），回來時把那一件捲回原本的位置；清單是程式後載入的也等它出現（最多 6 秒）
    'd.addEventListener("click",function(ev){var a=ev.target.closest&&ev.target.closest("a[href]");if(!a||a.host!==location.host||!/^\\/(h|c|area|tag|budget)\\//.test(a.pathname))return;try{sessionStorage.setItem("ac:"+location.pathname+location.search,JSON.stringify({p:a.pathname,t:Math.round(a.getBoundingClientRect().top),y:scrollY}))}catch(e){}},true);'
    'if(nt==="back_forward"||nt==="reload"){var y=+(sessionStorage.getItem(k)||0),ac=null;try{ac=JSON.parse(sessionStorage.getItem("ac:"+location.pathname+location.search)||"null")}catch(e){}'
    'if(ac&&!(y>0))y=ac.y||0;var n=0,ok=0,t=setInterval(function(){var el=ac&&d.querySelector("a[href=\\""+ac.p+"\\"],a[href=\\""+ac.p+".html\\"]"),ty=el?el.getBoundingClientRect().top+scrollY-ac.t:y;if(ty>0)scrollTo(0,ty);ok=Math.abs(scrollY-ty)<5&&(el||!ac)?ok+1:0;if(ok>=3||++n>60)clearInterval(t)},100);'
    'addEventListener("touchstart",function(){n=99},{once:true,passive:true});addEventListener("wheel",function(){n=99},{once:true,passive:true})}'
    # 12/05 Anna「一樣沒有返回鍵」：每一頁（含首頁）頁首左上角固定「‹ 返回」（44px、和 Logo 同一列）；站內有上一頁就回上一頁，否則回麵包屑上一層／首頁
    'var hv=[];try{hv=JSON.parse(sessionStorage.getItem("hv")||"[]")}catch(e){}var cp=location.pathname+location.search;if(nt==="back_forward"){var hi=hv.lastIndexOf(cp);if(hi>-1)hv=hv.slice(0,hi+1)}else if(hv[hv.length-1]!==cp)hv.push(cp);hv=hv.slice(-30);try{sessionStorage.setItem("hv",JSON.stringify(hv))}catch(e){}'
    'function gb(){var r=d.referrer;if(((r&&r.indexOf(location.host)>-1)||hv.length>1)&&history.length>1){history.back();return false}var b=d.querySelectorAll("nav.bc a");if(b.length){var u=b[b.length-1];if(hv.length>1){var pv=hv[hv.length-2];if(pv.split("?")[0]===u.pathname||pv.split("?")[0]===u.pathname+".html")u={href:pv}}try{sessionStorage.setItem("rb",u.href.replace(/^https?:\\/\\/[^\\/]+/,""))}catch(e){}location.href=u.href;return false}if(!/^\/(index\.html)?$/.test(location.pathname)){location.href="/"}else if(history.length>1){history.back()}else{scrollTo({top:0,behavior:"smooth"})}return false}'
    # 12/23 Anna「返回鍵沒反應」：同頁錨點（#ask、#tools、這間你可能想先問…）點了會多一格歷史，返回只在同頁捲動像沒反應；改成捲過去但不多記一格
    'd.addEventListener("click",function(ev){var a=ev.target.closest&&ev.target.closest("a[href^=\\"#\\"]");if(!a||ev.defaultPrevented)return;var h=a.getAttribute("href");if(h.length<2)return;var t=d.getElementById(decodeURIComponent(h.slice(1)));if(!t)return;ev.preventDefault();t.scrollIntoView({behavior:"smooth",block:"start"});try{history.replaceState(history.state,"",h)}catch(e){}});'
    'var hr=null;["header.top .hd","header.hd .hd-in","header .hd-in","header .wrap","header"].some(function(q){return hr=d.querySelector(q)});var bb=d.createElement("a");bb.href="/";bb.className="hbk";bb.setAttribute("aria-label","返回上一頁");bb.textContent="‹ 返回";bb.onclick=gb;'
    'var bs=d.createElement("style");bs.textContent=".hbk{order:-1;flex:0 0 auto;display:inline-flex;align-items:center;min-height:44px;min-width:44px;padding:0 12px;margin-right:4px;border:1.5px solid #1d3b53;border-radius:999px;color:#1d3b53!important;background:#fff;font-size:15px!important;font-weight:700;text-decoration:none;white-space:nowrap;box-sizing:border-box}.hbk:active{background:#f3efe6}main>.goback{display:none!important}.hbk-fix{position:fixed;left:10px;top:10px;z-index:40;box-shadow:0 2px 8px rgba(0,0,0,.15)}@media(max-width:420px){.hbk{padding:0 10px;margin-right:0}header .logo span,header .logo2 span{display:none}header .hd-in,header.top .hd{gap:8px!important}}";d.head.appendChild(bs);'
    'if(hr&&hr.tagName!=="HEADER"){hr.insertBefore(bb,hr.firstChild)}else if(hr){hr.insertBefore(bb,hr.firstChild);hr.style.display=hr.style.display||""}else{bb.classList.add("hbk-fix");d.body.appendChild(bb)}'
    'if(/^\/map(\.html)?$/.test(location.pathname)&&!d.querySelector("a[href*=\\"lin.ee\\"]")){var l=d.createElement("a");l.href="https://lin.ee/Y2bGSIB";l.target="_blank";l.rel="noopener";l.textContent="LINE@ 問物件";'
    'l.style.cssText="position:fixed;right:12px;bottom:72px;z-index:30;background:#05a14b;color:#fff;border-radius:999px;padding:10px 16px;font-size:15px;font-weight:700;text-decoration:none;box-shadow:0 2px 8px rgba(0,0,0,.2)";d.body.appendChild(l)}'
    'var h=d.querySelector("header.top,header.hd");if(h&&matchMedia("(max-width:768px)").matches){var st=d.createElement("style");'
    # 12/05 Anna：手機頁首壓成一行（返回｜小頭像｜LINE@），分類鈕列在第二行，往下捲就收起
    'st.textContent="header.top,header.hd{transition:transform .25s ease}.hd-hide{transform:translateY(-100%)}'
    'header.top .hd,header.hd .hd-in{flex-wrap:wrap;row-gap:4px;padding-top:6px;padding-bottom:6px;min-height:0}header .logo img,header .logo2 img{width:34px!important;height:34px!important}'
    'header .hd-line,header.top a.hl{margin-left:auto;padding:8px 12px!important;font-size:14px!important;min-height:40px;display:inline-flex;align-items:center}'
    'header.hd nav,header.top nav.nv{order:5;flex:1 0 100%;display:flex;flex-wrap:nowrap;overflow-x:auto;gap:6px;margin:0;scrollbar-width:none}header.hd nav a,header.top nav.nv a{flex:0 0 auto;padding:6px 10px!important;font-size:13px!important;min-height:34px}'
    'header.sc nav,header.top.sc nav.nv{display:none!important}";d.head.appendChild(st);var ly=scrollY;'
    'addEventListener("scroll",function(){var y=scrollY;h.classList.toggle("sc",y>40);if(y>ly+8&&y>120)h.classList.add("hd-hide");else if(y<ly-8||y<120)h.classList.remove("hd-hide");ly=y},{passive:true})}'
    # 12/05 Anna 看預覽：底部 LINE@／電話列壓到卡片照片 → 手機縮成約 44px、往下捲收起、停下或往上捲才出現；首頁頂部 LINE@ 看得到時先不顯示
    'var cta=d.querySelector(".cta");if(cta&&matchMedia("(max-width:768px)").matches){var cs=d.createElement("style");'
    'cs.textContent=".cta{padding:4px 8px!important;gap:6px!important;transition:transform .25s ease}.cta a,.cta button{padding:7px 6px!important;font-size:14px!important;line-height:1.4!important}.cta-hide{transform:translateY(110%)}";d.head.appendChild(cs);'
    'var top=d.querySelector("header a[href*=\\"lin.ee\\"],.hero a[href*=\\"lin.ee\\"],.hd a[href*=\\"lin.ee\\"]"),topVis=false,cy=scrollY,tm;'
    'function upd(hide){cta.classList.toggle("cta-hide",hide||topVis)}'
    'if(top&&"IntersectionObserver" in window){new IntersectionObserver(function(es){topVis=es[0].isIntersecting;upd(false)}).observe(top)}'
    'addEventListener("scroll",function(){var y=scrollY;if(y>cy+6)upd(true);else if(y<cy-6)upd(false);cy=y;clearTimeout(tm);tm=setTimeout(function(){upd(false)},500)},{passive:true})}'
    '})()</script>')
# 2026-12-06 Anna 傳 591：「能夠定位」「進去可以選哪」「有這導覽」→ 首頁、列表左上「📍縣市 ▾」選縣市（當前定位／熱門／北中南東分組＋件數）；
# 第一次進站問定位（座標只在手機上換算最近縣市，不送到伺服器）→「您目前位置在『新北』，要看新北的法拍屋嗎？」；再來是兩步新手導覽
_CC = {}
for _x in D["104"]:
    _c = _x.get("區域", "")[:2]
    if _c and _c not in ("金門", "澎湖", "連江"): _CC[_c] = _CC.get(_c, 0) + 1
GEO_JS = ('<script>(function(){var d=document,P=location.pathname;if(!/^\\/(index\\.html|list(\\.html)?)?$/.test(P))return;'
  'var CNT=' + json.dumps(_CC, ensure_ascii=False) + ',G=[["北部",["台北","新北","基隆","桃園","新竹","宜蘭"]],["中部",["苗栗","台中","彰化","南投","雲林"]],["南部",["嘉義","台南","高雄","屏東"]],["東部",["花蓮","台東"]]],HOT=["台北","新北","桃園","台中","台南","高雄"],'
  'XY={"台北":[25.04,121.56],"新北":[25.01,121.46],"基隆":[25.13,121.74],"桃園":[24.99,121.3],"新竹":[24.8,120.97],"宜蘭":[24.75,121.75],"苗栗":[24.56,120.82],"台中":[24.15,120.67],"彰化":[24.08,120.54],"南投":[23.91,120.68],"雲林":[23.71,120.43],"嘉義":[23.48,120.45],"台南":[23,120.21],"高雄":[22.63,120.3],"屏東":[22.67,120.49],"花蓮":[23.99,121.6],"台東":[22.76,121.14]};'
  'var SH0=location.search.length>1;'   # 12/07 打開別人分享的清單（網址帶條件）不跳定位詢問與導覽
  'function L(k,v){try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v)}catch(e){return null}}'
  'var st=d.createElement("style");st.textContent=".cpill{display:inline-flex;align-items:center;gap:2px;min-height:40px;padding:0 10px;border:1.5px solid #1d3b53;border-radius:999px;background:#fff;color:#1d3b53;font:700 14px/1 \\"Noto Sans TC\\",sans-serif;white-space:nowrap;cursor:pointer}'
  '#cpk{position:fixed;inset:0;z-index:80;background:#fff;overflow:auto;font-family:\\"Noto Sans TC\\",sans-serif}#cpk[hidden]{display:none}#cpk .hd3{position:sticky;top:0;background:#f3f3f3;text-align:center;font-size:18px;padding:14px;font-weight:700}#cpk .x{position:absolute;left:8px;top:6px;width:44px;height:44px;border:0;background:none;font-size:26px}'
  '#cpk h4{color:#888;font-weight:400;margin:18px 16px 8px;font-size:15px}#cpk .gd{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:0 16px}#cpk .gd button{min-height:46px;border:0;background:#f4f4f4;font-size:16px;border-radius:4px}#cpk .gd button.on{background:#1d3b53;color:#fff}'
  '#cpk ul{list-style:none;margin:0 16px;padding:0}#cpk li button{width:100%;text-align:left;min-height:52px;border:0;border-bottom:1px solid #eee;background:none;font-size:17px;display:flex;justify-content:space-between;align-items:center}#cpk li small{color:#888}'
  '.gdlg{position:fixed;inset:0;z-index:85;background:rgba(0,0,0,.45);display:flex;align-items:center;justify-content:center}.gdlg .bx{background:#fff;border-radius:16px;width:min(340px,88%);text-align:center;overflow:hidden}.gdlg p{margin:0;padding:22px 18px;font-size:16px;line-height:1.6}.gdlg b{display:block;font-size:18px;margin-bottom:6px}'
  '.gdlg .bt{display:flex;border-top:1px solid #eee}.gdlg .bt button{flex:1;min-height:52px;border:0;background:#fff;font-size:17px}.gdlg .bt button+button{border-left:1px solid #eee;color:#e67e22;font-weight:700}'
  '.gtour{position:fixed;inset:0;z-index:84;pointer-events:auto}.gtour .hl{position:absolute;border-radius:12px;box-shadow:0 0 0 9999px rgba(0,0,0,.6);transition:all .3s}.gtour .tbx{position:fixed;left:16px;right:16px;text-align:center}.gtour .tp{color:#fff;margin-bottom:14px;font:700 20px/1.5 \\"Noto Sans TC\\",sans-serif;text-shadow:0 1px 3px #000}.gtour .tp small{display:block;font-size:15px;font-weight:400}'
  '.gtour .ok{min-height:48px;padding:0 34px;border:2px solid #fff;border-radius:999px;background:transparent;color:#fff;font-size:18px}";d.head.appendChild(st);'
  'function cur(){var q=new URLSearchParams(location.search).get("c");return (q&&q.indexOf(",")<0)?q:(L("city104")||"")}'
  'function go(c){L("city104",c);if(/^\\/(index\\.html)?$/.test(P)){var b=d.querySelector(".chips button[data-c=\\""+c+"\\"]");if(b){b.onclick();var bd=d.getElementById("board");if(bd)bd.scrollIntoView({behavior:"smooth",block:"start"});pill.textContent="📍"+c+" ▾";return}location.href="/list?c="+encodeURIComponent(c)}else{location.href="/list?c="+encodeURIComponent(c)}}'
  'var pill=d.createElement("button");pill.type="button";pill.className="cpill";pill.setAttribute("aria-label","選擇縣市");pill.textContent="📍"+(cur()||"全台")+" ▾";'
  'var hr=d.querySelector("header.hd .hd-in,header.top .hd");if(hr){var bk=hr.querySelector(".hbk");bk?bk.after(pill):hr.insertBefore(pill,hr.firstChild)}'
  'var pk=d.createElement("div");pk.id="cpk";pk.hidden=true;pk.setAttribute("role","dialog");pk.setAttribute("aria-label","選擇縣市");'
  'function btn(c,on){return "<button type=\\"button\\" data-c=\\""+c+"\\""+(on?" class=\\"on\\"":"")+">"+c+"</button>"}'
  'pk.innerHTML="<div class=\\"hd3\\"><button class=\\"x\\" type=\\"button\\" aria-label=\\"關閉\\">‹</button>選擇縣市</div><h4>當前定位縣市</h4><div class=\\"gd\\" id=\\"cloc\\"><button type=\\"button\\" data-loc=\\"1\\">📍 按這裡定位</button></div><h4>熱門縣市</h4><div class=\\"gd\\">"+HOT.map(function(c){return btn(c,c===cur())}).join("")+"</div>"'
  '+G.map(function(g){return "<h4>"+g[0]+"縣市</h4><ul>"+g[1].filter(function(c){return CNT[c]}).map(function(c){return "<li><button type=\\"button\\" data-c=\\""+c+"\\"><span>"+c+"</span><small>"+CNT[c]+" 件</small></button></li>"}).join("")+"</ul>"}).join("")'
  '+"<h4>全部</h4><ul><li><button type=\\"button\\" data-c=\\"\\"><span>全台</span><small>不分縣市</small></button></li></ul><div style=\\"height:40px\\"></div>";d.body.appendChild(pk);'
  'function near(cb,fail){if(!navigator.geolocation){fail&&fail();return}navigator.geolocation.getCurrentPosition(function(p){var la=p.coords.latitude,ln=p.coords.longitude,b="",m=1e9;for(var k in XY){var dd=Math.pow(XY[k][0]-la,2)+Math.pow((XY[k][1]-ln)*0.92,2);if(dd<m){m=dd;b=k}}L("geo104",b);cb(b)},function(){fail&&fail()},{timeout:8000,maximumAge:864e5})}'
  'function setLoc(c){d.getElementById("cloc").innerHTML=c?btn(c,c===cur()):"<button type=\\"button\\" data-loc=\\"1\\">📍 按這裡定位</button>"}if(L("geo104"))setLoc(L("geo104"));'
  'pill.onclick=function(){pk.hidden=false;d.body.style.overflow="hidden"};function close(){pk.hidden=true;d.body.style.overflow=""}pk.querySelector(".x").onclick=close;'
  'pk.addEventListener("click",function(ev){var t=ev.target.closest("button");if(!t)return;if(t.dataset.loc){t.textContent="定位中…";near(setLoc,function(){t.textContent="無法定位，請直接選縣市"});return}if(t.dataset.c!==undefined&&!t.classList.contains("x")){close();var c=t.dataset.c;if(!c){L("city104","");location.href="/list";return}go(c)}});'
  # 第一次進站：問定位 → 切換對話框 → 新手導覽
  'function dlg(c){var w=d.createElement("div");w.className="gdlg";w.innerHTML="<div class=\\"bx\\"><p><b>提示</b>您目前位置在「"+c+"」，要看"+c+"的法拍屋嗎？</p><div class=\\"bt\\"><button type=\\"button\\">選擇縣市</button><button type=\\"button\\">切換</button></div></div>";d.body.appendChild(w);'
  'var bs=w.querySelectorAll(".bt button");bs[0].onclick=function(){w.remove();pill.onclick();tourLater()};bs[1].onclick=function(){w.remove();go(c);tourLater()}}'
  'function tour(){if(L("tour104")||SH0)return;L("tour104","1");var steps=[[pill,"點這裡切換縣市","看你附近的法拍屋，也可以按定位自動找"],[d.getElementById("board")||d.getElementById("g"),"這裡是快開標的物件","點進去看照片、底價、點交；按 ♡ 收藏、按 PK 比較"]].filter(function(s){return s[0]});'
  'if(!steps.length)return;var w=d.createElement("div");w.className="gtour";w.innerHTML="<div class=\\"hl\\"></div><div class=\\"tbx\\"><div class=\\"tp\\"></div><button type=\\"button\\" class=\\"ok\\">下一步</button></div>";d.body.appendChild(w);var i=0;'
  'function show(){var e=steps[i][0];e.scrollIntoView({block:"center"});setTimeout(function(){var r=e.getBoundingClientRect(),h=Math.min(r.height,innerHeight*0.45),hl=w.querySelector(".hl");hl.style.left=(r.left-6)+"px";hl.style.top=(r.top-6)+"px";hl.style.width=(r.width+12)+"px";hl.style.height=(h+12)+"px";'
  'var bx=w.querySelector(".tbx"),below=(r.top+h/2)<innerHeight/2;bx.style.top=below?"auto":"24px";bx.style.bottom=below?"32px":"auto";w.querySelector(".tp").innerHTML=steps[i][1]+"<small>"+steps[i][2]+"</small>";w.querySelector(".ok").textContent=i<steps.length-1?"下一步":"知道了"},250)}'
  'var y0=scrollY;w.querySelector(".ok").onclick=function(){i++;if(i>=steps.length){w.remove();scrollTo(0,y0)}else show()};show()}'
  'function tourLater(){setTimeout(tour,700)}'
  # 學 591 研究：先用自己的說明框問，按「好」才跳手機的定位權限；拒絕或失敗就照常顯示全部（座標只在手機上算，不送出）
  'function ask(){var w=d.createElement("div");w.className="gdlg";w.innerHTML="<div class=\\"bx\\"><p><b>找你附近的法拍屋？</b>用手機定位找出你所在的縣市，位置只在你的手機上計算，不會傳出去。</p><div class=\\"bt\\"><button type=\\"button\\">先不要</button><button type=\\"button\\">好</button></div></div>";d.body.appendChild(w);'
  'var bs=w.querySelectorAll(".bt button");bs[0].onclick=function(){w.remove();tourLater()};bs[1].onclick=function(){w.remove();near(function(c){if(c&&c!==cur())dlg(c);else tourLater()},tourLater)}}'
  'var PV=+(L("pv104")||0)+1;L("pv104",String(PV));if(PV<3||(performance.getEntriesByType("navigation")[0]||{}).type==="back_forward")return;if(!L("geoAsk104")&&!SH0&&!cur()){L("geoAsk104","1");setTimeout(ask,1500)}else if(!L("tour104"))setTimeout(tour,1500)'
  '})()</script>')
CLICK_JS = CLICK_JS + UX_JS + GEO_JS

# 12/23 GPT 85 分清單第 1 項：不放通用 LINE@ 按鈕，全部帶案名＋問題、直接開 LINE 對話預填
HLQ_JS = r'''<script>document.addEventListener("DOMContentLoaded",function(){var O="https://line.me/R/oaMessage/%40tomin104/?";var h=document.querySelector("main h1"),d=/^\/h\//.test(location.pathname),n=h?h.textContent.replace(/｜\d+\/\d+(開標|應買截止)$/,"").trim():"";var m=d&&n?"我想了解【"+n+"】，請幫我看公告和點交條件。\n"+location.href.split("?")[0]:"我想了解法拍屋代標，請幫我看公告和點交條件。";document.querySelectorAll("a[href*=\"lin.ee/Y2bGSIB\"]:not(.lb)").forEach(function(a){a.href=O+encodeURIComponent(m);if(a.id=="hlq"&&d)a.textContent="問這案"})})</script>'''
FAB = ('<div class="cta"><a class="l" href="https://lin.ee/Y2bGSIB" target="_blank" rel="noopener">傳案名問我們</a><a class="t" href="tel:0986678928">打給 Anna</a></div>')   # 12/23 GPT 第三輪：不放通用「LINE@ 問物件」   # 2026-12-04 Anna：統一底部按鈕，不再用會蓋內文的浮動按鈕

def contact_box():
    btn = "".join(f'<a class="btn{" line" if k=="LINE" else ""}" href="{e(v)}" target="_blank" rel="noopener">{e(k)}</a>' for k, v in LINKS.items())
    return f'''<section class="box" id="contact"><h2>聯絡我們</h2>
<p><b>黃先生 Pitt</b>　<a href="tel:0918313888">{PHONE_P}</a><br><b>林小姐 Anna</b>　<a href="tel:0986678928">{PHONE_A}</a></p>
<p><a class="btn line" href="{e(LINKS["LINE"])}" target="_blank" rel="noopener">傳案名問我們</a>　開啟 LINE 後，確認訊息並送出</p>
<p><b>{e(TEAM)}</b>｜{e(SLOGAN)}<br>全台都有服務：投標諮詢、全程代標、得標後點交處理<br>{e(COMPANY)}</p><div>{btn}</div></section>'''

# 2026-11-28 Anna「每一個面要要回上頁」：首頁以外每頁左上加「‹ 回上頁」；從站內來就回上一頁，直接進來就回麵包屑上一層
def notes_html(t):
    """2026-11-28 學 DNSchool 排版：筆錄一點一段、●標題做成小標，不再整片擠在一起（文字原樣，不改內容）"""
    out = []
    for ln in str(t).splitlines():
        ln = ln.strip()
        if not ln: continue
        if ln.startswith("●"):
            out.append(f'<p class="nh">{e(ln.strip("● "))}</p>')
        else:
            out.append("<p>" + re.sub(r"^(\d{1,2}[・．.、‧·])", r"<b>\1</b>", e(ln)) + "</p>")
    return "".join(out)

BACK = ('<a class="goback" href="/" onclick="var r=document.referrer;if(r&&r.indexOf(location.host)>-1&&history.length>1){history.back();return false}var b=document.querySelectorAll(&quot;nav.bc a&quot;);if(b.length){location.href=b[b.length-1].href;return false}">‹ 回上頁</a>')

# 2026-11-29 Anna：物件頁的「回上頁」改到底部固定列的最右邊（跟著畫面走），和 LINE 加入詢問、打電話（黃先生 Pitt）放一起；上方的回上頁拿掉
_BACK_ON = re.search(r'onclick="([^"]*)"', BACK).group(1)
CTA_BACK = f'<a class="bk" href="/" onclick="{_BACK_ON}" aria-label="回上頁">‹ 回上頁</a>'
CTA_BACK_CSS = ("main>.goback{display:none}"
                "body .cta{gap:6px;padding:8px 10px}"
                "body .cta a,body .cta button{display:flex;align-items:center;justify-content:center;min-height:48px;padding:0 6px;white-space:nowrap;font-size:16px}"
                "body .cta .sh,body .cta .bk{flex:0 0 62px}"
                "body .cta .bk{background:#fff;color:var(--navy);border:2px solid var(--navy)}"
                "@media(max-width:420px){body .cta a,body .cta button{font-size:15px}body .cta .sh,body .cta .bk{flex:0 0 56px}}")

GEN_MSG = "我想了解法拍屋代標，請幫我看公告和點交條件。"
def page(*a, **k):
    """12/23 GPT 第三輪：預填連結建站時就寫進 HTML（搜尋引擎、LINE 內建瀏覽器、JS 沒跑都一樣），JS 只當備援"""
    return _page(*a, **k).replace('href="https://lin.ee/Y2bGSIB"', 'href="' + OA_URL + urllib.parse.quote(GEN_MSG) + '"')
def _page(title, desc, path, body, jsonld=None, image=None, extra_head="", pre="", fab=True, image_alt=None):
    url = SITE + path
    ld = "".join(f'<script type="application/ld+json">{jd(o)}</script>' for o in (jsonld or []))
    wh = ((1200, 630) if image == SITE + "/og-tomin104.jpg" else og_dims(image)) if image else None
    og_img = (f'<meta property="og:image" content="{e(image)}">' + (f'<meta property="og:image:width" content="{wh[0]}"><meta property="og:image:height" content="{wh[1]}">' if wh else "")
              + f'<meta property="og:image:alt" content="{e((image_alt if image != SITE + "/og-tomin104.jpg" else None) or title)}"><meta name="twitter:card" content="summary_large_image">') if image else '<meta name="twitter:card" content="summary">'
    return f'''<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}"><meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1">
<meta property="og:type" content="website"><meta property="og:site_name" content="{e(NAME)}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(url)}"><meta property="og:locale" content="zh_TW">{og_img}
<link rel="alternate" type="text/plain" href="{SITE}/llms.txt" title="llms.txt"><link rel="alternate" type="application/rss+xml" title="最新法拍物件｜Tomin104 法拍網 Pitt&amp;Anna" href="{SITE}/feed.xml">{extra_head}
<style>{CSS}{NAV_CSS}</style>{ld}</head><body>
<header class="top"><div class="hd"><a class="logo2" aria-label="回首頁" href="/"><img src="/home/assets/pitt_anna.webp" alt="" width="40" height="40"><span><b>Tomin104 法拍網</b><small>Pitt&amp;Anna</small></span></a>{topnav(path)}<a class="hl" id="hlq" href="https://lin.ee/Y2bGSIB" target="_blank" rel="noopener">傳案名問我們</a>{HLQ_JS}</div></header>{subnav(path)}
{pre}<main>{"" if path in ("/", "/list") else BACK}{body}</main>
<footer>© {e(TEAM)}｜{e(COMPANY)}｜林小姐 Anna <a href="tel:0986678928">0986-678-928</a>｜黃先生 Pitt <a href="tel:0918313888">0918-313-888</a><br>拍次、底價、開標日來源：司法院與金服法拍公告；照片與坪數整理：透明房訊。更新 {e(UPDATED)}，實際拍賣內容請以法院公告為準。<br><a href="https://www.google.com/maps?cid=1592309115334733364" rel="noopener" style="display:inline-block;padding:10px 2px;font-size:14px;color:#fff">Google 商家（地圖、評論）</a>｜<a href="/privacy" style="display:inline-block;padding:10px 2px;font-size:14px;color:#fff">隱私權說明</a></footer>{FAB if fab else ""}<script src="/ui.js?v=1226" defer></script>{CLICK_JS}</body></html>'''

DRAWER = ('<div id="dr"><div class="bk"></div><div class="pn"><button class="x" type="button" id="dx">×</button><div style="clear:both"></div>'
          '<a href="/">首頁</a><a href="/list">物件列表</a><a href="/map">地圖找法拍屋</a><a href="/deals">比實登便宜排行</a><a href="/new">本週新增</a><a href="/round3">第三拍・最後底價</a><a href="/delivery">點交物件</a><a href="/results">法拍得標價查詢</a><a href="/list#areas">各區法拍屋</a><a href="https://lin.ee/Y2bGSIB" target="_blank" rel="noopener">LINE@ 問物件</a><a href="/member#ask">委託代標留言</a><a href="/fees">服務與收費</a><a href="/#faq">常見問題</a><a href="/learn">法拍小教室</a><a href="/topic">法拍知識問答</a><a href="/cases">成交案例</a>'
          f'<a href="{LINKS["LINE 社群"]}" target="_blank" rel="noopener">加入 LINE 社群</a><a href="{LINKS["粉絲專頁"]}" target="_blank" rel="noopener">粉絲專頁</a></div></div>'
          '<script>(function(){var d=document.getElementById("dr");function t(v){d.classList.toggle("on",v)}document.getElementById("mb").onclick=function(){t(true)};document.getElementById("dx").onclick=function(){t(false)};d.querySelector(".bk").onclick=function(){t(false)};d.querySelectorAll("a").forEach(function(a){a.addEventListener("click",function(){t(false)})})})()</script>')

GATE_JS = ""   # 2026-11-25 LINE 登入停用，列表不再遮住第 13 筆以後

def member_page():
    body = ('<h1>會員專區・委託代標留言</h1>'
            '<section class="box"><h2>會員登入／註冊</h2><p>會員可收藏物件、接收每週新案通知與降價提醒。請用 LINE 加入官方好友，我們為您建立會員資料，並用 LINE 推送新案與降價提醒。</p>'
            f'<p><a class="btn line" href="{e(LINKS["LINE"])}" target="_blank" rel="noopener">LINE@ 問物件</a><a class="btn line" href="{e(LINKS["LINE 社群"])}" target="_blank" rel="noopener">加入 LINE 社群</a> <a class="btn" href="tel:0918313888">電話洽詢 黃先生 Pitt</a></p></section>'
            '<section class="box" id="ask"><h2>委託代標・物件諮詢留言</h2><p>留下需求，我們會盡快與您聯絡。</p><form class="mf" id="mf">'
            '<label>姓名</label><input id="mn" required autocomplete="name"><label>聯絡電話</label><input id="mp" type="tel" required autocomplete="tel">'
            '<label>想了解的物件（案號／地址，可留空）</label><input id="mo"><label>需求</label><select id="mt"><option>委託代標</option><option>產權調查／不點交處理</option><option>貸款諮詢</option><option>其他</option></select>'
            '<label>預算區間／其他說明</label><textarea id="mm" rows="4"></textarea><p><button class="btn line" type="submit" style="border:0;cursor:pointer">送出並開啟 LINE</button></p></form></section>'
            f'<script>document.getElementById("mf").onsubmit=function(ev){{ev.preventDefault();var g=function(i){{return document.getElementById(i).value}};var t="【委託留言】\\n姓名："+g("mn")+"\\n電話："+g("mp")+"\\n物件："+g("mo")+"\\n需求："+g("mt")+"\\n說明："+g("mm");alert("開啟 LINE 後，確認訊息並送出，我們會盡快回覆您。");window.open({jd(OA_URL)}+encodeURIComponent(t),"_blank")}}</script>')
    return page("會員登入・委託代標留言｜" + NAME, "透明房訊會員專區與法拍屋委託代標留言，專人回覆。", "/member", body)

def _ping(x):
    """12/05 列表坪數篩選用：總登記坪數，沒有就用格局坪數，取不到回空字串"""
    m = re.search(r"[\d.]+", (x.get("資訊") or {}).get("總登記坪數") or x.get("格局坪數") or "")
    return m.group() if m else ""
def card_name(x):
    """2026-12-07 Anna：卡片標題太長又重複 → 社區名｜行政區＋門牌（坪數、價格卡片上各寫一次）"""
    a = (x.get("資訊") or {}).get("完整地址") or x["地址"]
    a = re.sub(r"^..[縣市](?=..?.?[市區鄉鎮])", "", a); c = community_of(x)
    return f"{c}｜{a}" if c else a
def card_photos(x):
    """卡片照片（含自動輪播）：不放海報、平面圖、街景；有合格照片就不放箭頭、太暗的（12/07 Anna：封面跑版）"""
    v = [u for u in photos(x) if u not in NOT_REAL and not _is_street(u)]
    return [u for u in v if u not in WEAK] or v
def card(x, big=False):
    ph = card_photos(x)
    inf = x.get("資訊", {})
    r = round_of(x)
    dv = deliver_of(x)
    badge = f'<span class="rd2">{e("｜".join(filter(None, [ying_tag(x) if is_ying(x) else ("第%d拍" % r) if r else "拍次洽詢", dv])))}</span>'
    ph = [u for u in live_photos(ph) if u not in NOT_REAL]   # 2026-11-28 Anna 截圖：透明房訊刪圖的案不要出現灰框「照片請洽業務」
    img = f'<img loading="lazy" decoding="async" src="{e(cover_src(ph[0]))}" alt="{e(x["地址"])} 法拍屋照片"{img_fb(ph[:1] + ph)}>' if ph else NOIMG_CARD
    # 2026-12-02 Anna「照片畫面要放大、要有動態瀏覽」：全部物件頁的卡片照片可左右滑、會自動換下一張（最多 6 張，只用透明房訊照片）
    more = [u[len(PHOTO_BASE):] if u.startswith(PHOTO_BASE) else u for u in ph[1:6]] if big else []
    if more: img = f'<div class="sw">{img}</div><span class="swn">1/{len(more) + 1}</span>'
    price = re.sub(r"^售", "", x["價格"])
    old = f'<s>{e(re.sub(r"^售", "", x["原價"]))}</s>' if x["原價"] else ""
    top = "｜".join(filter(None, [st_label(x) if is_ying(x) else "" if is_stop(x) else inf.get("開標日期", ""), "" if is_ying(x) else st_label(x), "新上架" if _within(x.get("新增日", "")) else "", "降價" if _within(x.get("異動日", "")) and x.get("降價前", 0) else ""]))
    text = f'{inf.get("完整地址","")} {x["地址"]} {x["區域"]} {x["類型"]} {inf.get("案號","")}'
    return (f'<a class="card" href="/h/{e(x["編號"])}" data-t="{e(text)}" data-c="{e(area_of(x)[:2])}" data-a="{e(area_of(x))}" data-y="{e(x["類型"])}" data-p="{price_num(x["價格"])}" data-r="{9 if is_ying(x) else r}" data-d="{99999999 if is_stop(x) else date_key(x)}" data-z="{_ping(x)}"{(' data-g="%g"' % _age(x)) if _age(x) is not None else ""} data-j="{e(dv)}" data-f="{first_price(x)}" data-k="{deal_of(x) or 0}"{"" if has_cover(x) else " data-n"}>'
            f'<div class="ch">{e(top)}</div><div class="cv"' + (f' data-ph="{e("|".join(more))}"' if more else '') + f'>{img}{badge}</div>'
            f'<div class="b"><div class="m">{e(x["類型"])}｜{e(x["格局坪數"])}{("｜屋齡 %g 年" % _age(x)) if _age(x) else ""}</div><h3>{e(card_name(x))}</h3>'
            + ((f'<div class="pr"><span>第四拍流標</span><b>{e(x["_flow"])}</b></div><div class="m">最後一拍・後續依法院公告為準</div></div></a>' if x.get("_last4") else f'<div class="pr"><span>可能公告應買</span><b>{e(x["_flow"])}</b></div><div class="m">第三拍流標・實際依法院公告為準</div></div></a>' if x.get("_ying3") else
                f'<div class="pr"><span>下一拍預估（八折）</span><b>{e(x["_flow"])}</b></div><div class="m"><b style="color:#b3261e">站方預估，非法院公告</b>・上一拍底價 {e(price)}</div></div></a>') if is_flow(x) else
               f'<div class="pr"><span>底價</span><b>{old}{e(price)}</b></div>' + (f'<div class="m">保證金 {dep_wan(x):g} 萬（依法院公告）</div>' if dep_wan(x) else "") + (f'<div style="background:#fdecea;color:#a3221a;font-weight:700;border-radius:8px;padding:4px 8px;margin-top:6px;font-size:15px">比附近實登便宜約 {deal_of(x):,} 萬</div>' if deal_of(x) >= 50 else "") + '</div></a>'))

def kv(rows):
    rows = [(k, v) for k, v in rows if v]
    return "<table>" + "".join(f"<tr><td>{e(k)}</td><td>{e(v)}</td></tr>" for k, v in rows) + "</table>" if rows else ""

_HAUNT_W = re.compile(r"非自然死亡|凶宅|兇宅|自殺|他殺|命案")

def _haunt_lines(notes):
    """筆錄中提到非自然死亡等字眼的「整句」（法院制式說明常寫『並無發生非自然死亡』，只截片段會誤導）。"""
    out = []
    for s in re.split(r"[。●\n]", notes or ""):
        s = s.strip()
        if _HAUNT_W.search(s) and s not in out:
            out.append(s[:160] + ("…" if len(s) > 160 else ""))
    return out[:2]

# 2026-11-24：否定句、制式提醒不算有記載。只有「曾有人自殺身亡」「疑似凶宅」這種明確肯定的句子才算
_HAUNT_NEG = re.compile(r"並無|查無|未查|未發生|未有|無發生|未曾發生|未發現|未曾|沒有|不曾|非屬|是否|有無|尚無|均無|否認|未表示|未查報|並不清楚|無從|如有|請投標人|應自行查明|自行查明|已儘量|使用情形欄|無上開|無上列|非凶宅|非兇宅|(?<![非])無[^，；]{0,40}(非自然死亡|凶宅|兇宅|自殺|他殺|命案)")
_HAUNT_POS = re.compile(r"(曾|發生|疑似|確有|係|屬|為)[^，；]{0,10}(凶宅|兇宅|自殺|他殺|命案|非自然死亡)|自殺身亡|死亡事故")

def _haunt_positive(notes):
    """筆錄裡「肯定」提到非自然死亡等事件的句子；全是否定句或制式提醒就回傳空清單"""
    out = []
    for s in _haunt_lines_all(notes):
        for c in re.split(r"[，；]", s):   # 逐小句判斷：小句有明確肯定字眼、且同一小句沒有否定或制式提醒，才算
            if _HAUNT_W.search(c) and _HAUNT_POS.search(c) and not _HAUNT_NEG.search(c): out.append(s); break
    return out

def _haunt_lines_all(notes):
    out = []
    for s in re.split(r"[。●\n]", notes or ""):
        s = s.strip()
        if _HAUNT_W.search(s) and s not in out: out.append(s)
    return out

def verify_box(addr, notes):
    """凶宅與點交查證：只寫筆錄裡有的字，查不到就照實說查不到。"""
    m = re.search(r"點交情形→([^●\n]+)", notes or "")
    dv = m.group(1).strip()[:120] if m else ""
    pos = _haunt_positive(notes)   # 2026-11-25 Anna：只有筆錄肯定記載才顯示這一列；否定句（載明無）不算
    rows = [("點交", f"法院筆錄記載：{dv}" if dv else "筆錄未載明點交情形，以法院拍賣公告為準。")]
    if pos: rows.append(("非自然死亡", "筆錄原文：" + "／".join(s[:160] for s in pos[:2])))
    rows.append(("查證依據", f"法院筆錄與拍賣公告（資料更新 {UPDATED}）；以法院最新公告為準。"))
    return (f'<section class="box" id="verify"><h2>{e(addr)}{"凶宅與點交查證" if pos else "點交查證"}</h2>' + kv(rows)
            + '</section>')   # 11/24 Anna：拿掉台灣凶宅網等外站連結

def map_query(x):
    """給 Google 地圖的乾淨地址：縣市＋行政區＋路名門牌（到「號」為止）。案名裡的「法拍屋｜坪數｜底價」、社區名都不送，避免比對到同名商家"""
    q = (x.get("資訊") or {}).get("完整地址") or ""
    if not q:
        a = re.sub(r"【[^】]*】", "", x.get("地址") or "").strip()
        a = a.split()[-1] if a.split() else a
        a = a.split("｜")[-1]
        area = area_of(x); c2, dist = area[:2], area[2:]
        city = {"新竹": "新竹市" if dist.endswith("區") else "新竹縣", "嘉義": "嘉義市" if dist.endswith("區") else "嘉義縣"}.get(c2) or _CITY_FULL.get(c2, c2)
        a = re.sub(r"^.{1,3}?[市縣](?=.{1,3}?[區鄉鎮市])", "", a)
        if dist and a.startswith(dist): a = a[len(dist):]
        q = city + dist + a
    m = re.match(r"(.*?\d+(?:[-之]\d+)?號)", q)
    return m.group(1) if m else q

def countdown(x):
    if (is_ying(x) and ying_gone(x)) or (x.get("資訊") or {}).get("應買已截止"):
        return '<p class="cd"><b>應買期間已過・等法院下一步公告</b>　可能再排下一拍，實際結果以法院公告為準；想知道最新狀況請傳 LINE@ 問我們。</p>'
    if is_ying(x):
        return '<p class="cd"><b>公告應買・先買先贏</b>　' + e(ying_end(x)) + '（期限與條件依法院公告）</p>'
    if is_stop(x):
        return '<p class="cd"><b>目前停拍，等法院新公告</b>　恢復拍賣的日期與底價以法院公告為準；想知道最新狀況請傳 LINE@ 問我們。</p>'
    od = _open_date(x)
    if not od: return ""
    return (f'<p class="cd" data-open="{od}">開標日期 {e(x["資訊"].get("開標日期", ""))}</p>'
            '<script>(function(){var p=document.querySelector(".cd");if(!p)return;var n=Math.ceil((new Date(p.dataset.open+"T00:00:00+08:00")-Date.now())/864e5);'
            'var t=n>1?"還有 "+n+" 天開標":n===1?"明天開標":n===0?"今天開標":"";if(t)p.innerHTML+="<b>"+t+"</b>"})()</script>')

def city_of(x):
    """物件所屬的縣市專區（CITIES 的一筆）；沒有專區時回傳 None"""
    return next((c for c in CITIES if c[0] != "greater-taipei" and area_of(x)[:2] in c[2]), None)

def community_of(x):
    """社區名：只用來源資料的「社區/大樓」欄（去掉括號裡的建商名）；不從案名的【】猜，那裡常是「頂加」「一樓」「捷運站」"""
    v = re.sub(r"[（(].*$", "", ((x.get("資訊") or {}).get("社區/大樓") or "")).strip()
    return v if len(v) >= 2 and v not in ("無社區", "不詳") else ""

def _comm(x): return community_of(x)
def _safe(s): return re.sub(r'[\\/:*?"<>|\s#%&.]', "", s or "")
def comm_key(x):
    c = community_of(x)
    return f"{area_of(x)[:2]}-{_safe(c)}" if c else ""

_CG = None
def community_groups():
    """社區頁的資料：同縣市同社區的現有物件＋近半年下架的；合計 2 件以上才做頁面，避免內容太薄"""
    global _CG
    if _CG is not None: return _CG
    g = {}
    for x in ITEMS:
        c = community_of(x)
        if c: g.setdefault(comm_key(x), {"name": c, "city": area_of(x)[:2], "cur": [], "past": []})["cur"].append(x)
    try: seen = json.load(open("data/seen.json", encoding="utf-8"))
    except Exception: seen = {}
    cur_ids = {x["編號"] for x in ITEMS}
    for k, v in seen.items():
        if not k.startswith("HW"): continue   # 2026-12-04：HH 是 House-Info 上華國峰的刊登，社區頁不列（CLAUDE.md 只能用透明房訊資料；其案名含「凶宅」）
        if k in cur_ids or not v.get("gone") or not v.get("addr") or v.get("twin") in cur_ids: continue
        try:
            if (_today() - datetime.date.fromisoformat(v["gone"])).days > 180: continue
        except ValueError: continue
        city = v.get("area", "")[:2]
        if v.get("comm"):
            g.setdefault(f"{city}-{_safe(v['comm'])}", {"name": v["comm"], "city": city, "cur": [], "past": []})["past"].append((k, v)); continue
        for grp in g.values():   # 舊紀錄沒存社區名：案名裡有寫到同縣市的社區名才算
            if grp["city"] == city and len(grp["name"]) >= 3 and grp["name"] in v["addr"]: grp["past"].append((k, v)); break
    _CG = {k: v for k, v in g.items() if k and (len(v["cur"]) + len(v["past"]) >= 2 or (v["cur"] or v["past"]) and os.path.exists(f"site/c/{k}.html"))}   # 2026-12-04：拿掉 HH 後，原本就有的社區頁只要還有 1 筆透明房訊紀錄就保留
    return _CG

def comm_links(pred, title):
    """某縣市或行政區裡有社區頁的社區連結"""
    gs = [(k, v) for k, v in community_groups().items() if pred(v)]
    if not gs: return ""
    gs.sort(key=lambda t: (-len(t[1]["cur"]), t[1]["name"]))
    return (f'<section class="box areas"><h2>{e(title)}</h2>' + "".join(f'<a href="/c/{slug(k)}">{e(v["name"])}法拍屋（{len(v["cur"])}）</a>' for k, v in gs[:40]) + '</section>')

def community_page(key, g):
    name, cur, past = g["name"], g["cur"], g["past"]
    cur = sorted(cur, key=date_key)
    areas = sorted({area_of(x) for x in cur} | {v.get("area", "").split("-")[0] for _, v in past if v.get("area")})
    a0 = areas[0] if areas else g["city"]
    t = _today(); today = (t.year - 1911) * 10000 + t.month * 100 + t.day
    md = lambda x: "/".join(str(int(v)) for v in x["資訊"]["開標日期"].split("/")[1:])
    w = [x for x in cur if x.get("狀態", "").startswith(OPEN_ST)] if SEO_P0 else cur   # 12/28 第 14 項：流標、停拍、結果待公告不算可投標
    trk = [x for x in cur if x not in w] if SEO_P0 else []
    up = [x for x in w if today <= date_key(x) < 99999999]
    ps = sorted(p for p in (price_num(x["價格"]) for x in w) if p > 0)
    if cur and SEO_P0 and not w:
        title = f"{name}法拍屋｜{a0}{len(trk)}件追蹤中・等待下一拍公告｜{NAME}"
        intro = (f"{name}（{a0}）目前沒有可投標的法拍物件；{len(trk)} 件流標、停拍或開標結果待法院公告，列為追蹤中，等待法院下一次公告"
                 + (f"；近半年另有 {len(past)} 件已下架（拍定、停拍或撤回）" if past else "") + f"。資料每日更新（{UPDATED}），拍次與底價以法院最新公告為準。")
    elif cur:
        title = f"{name}法拍屋｜{a0}{len(w) if SEO_P0 else len(cur)}件{'可投標' if SEO_P0 else ''}" + (f"・最近{md(up[0])}開標" if up else "") + f"｜{NAME}"
        intro = (f"{name}（{a0}）目前有 {len(w) if SEO_P0 else len(cur)} 件{'可投標的' if SEO_P0 else ''}法拍物件" + (f"，底價 {wan(ps[0])}～{wan(ps[-1])}" if ps else "") + (f"，最近一場 {md(up[0])} 開標" if up else "")
                 + (f"；另 {len(trk)} 件流標、停拍或結果待公告，列為追蹤中" if trk else "")
                 + (f"；近半年另有 {len(past)} 件已下架（拍定、停拍或撤回）" if past else "") + f"。資料每日更新（{UPDATED}），拍次與底價以法院最新公告為準。")
    else:
        title = f"{name}法拍屋｜{a0}近期拍賣紀錄｜{NAME}"
        intro = f"{name}（{a0}）目前沒有待拍的法拍物件；近半年有 {len(past)} 件已下架（拍定、停拍或撤回，實際結果以法院公告為準）。有新的拍賣公告時本頁會自動更新（{UPDATED}）。"
    vrows = ""
    for x in cur:
        inf = x.get("資訊", {}); notes = inf.get("筆錄", "")
        m = re.search(r"點交情形→([^●\n]+)", notes); h = _haunt_lines(notes)
        vrows += (f'<tr><td><a href="/h/{e(x["編號"])}">{e(inf.get("完整地址") or x["地址"])}</a></td><td>{e(("第%d拍" % round_of(x)) if round_of(x) else "")} {e(inf.get("開標日期", ""))}</td>'
                  f'<td>{e(re.sub(r"^售", "", x["價格"]))}</td><td>{e(m.group(1).strip()[:60] if m else "筆錄未載明")}</td><td>{e(("筆錄原文：" + "／".join(h)) if h else ("法院筆錄未提到非自然死亡" if notes else "沒有筆錄資料"))}</td></tr>')
    vsec = ""   # 2026-11-25 Anna：不另外整理凶宅、點交判斷，以物件頁的法院筆錄全文為準
    prow = "".join(f'<tr><td>{e(v.get("gone", ""))}</td><td><a href="/h/{e(k)}">{e(v.get("addr", ""))}</a></td><td>{e(("第%s拍" % v["rd"]) if v.get("rd") else "")}</td><td>{e(re.sub(r"^售", "", v.get("ptxt", "")))}</td></tr>'
                   for k, v in sorted(past, key=lambda t: t[1].get("gone", ""), reverse=True))
    psec = (f'<section class="box"><h2>{e(name)}近半年已下架的法拍物件</h2><div style="overflow-x:auto"><table class="tbl"><tr><th>下架日期</th><th>物件</th><th>最後拍次</th><th>最後底價</th></tr>{prow}</table></div>'
            '<p class="note">下架可能是拍定、停拍或撤回，實際結果請以法院公告為準。</p></section>') if past else ""
    cc = next((c for c in CITIES if c[0] != "greater-taipei" and g["city"] in c[2]), None)
    links = "".join(f'<a href="/area/{slug(a)}">{e(a)}法拍屋</a>' for a in areas) + (f'<a href="/{cc[0]}">{e(cc[3])}</a>' if cc else "")
    body = (f'<nav class="bc"><a href="/">首頁</a> › ' + (f'<a href="/{cc[0]}">{e(cc[3])}</a> › ' if cc else "") + f'{e(name)}法拍屋</nav>'
            f'<h1>{e(name)}法拍屋｜{e(a0)}（{(f"{len(w)}件可投標" if w else f"{len(trk)}件追蹤中") if SEO_P0 else f"{len(cur)}件"}）</h1><p>{e(intro)}</p>'
            + (f'<h2>{e(name)}法拍物件</h2><div class="grid">{"".join(card(x) for x in ph_first(cur))}</div>' if cur else "") + RES.comm_box(e, name, areas) + vsec + recent_sold_box(f"{name}近期拍定", keys={k for k, _ in past}) + psec
            + faq_html(list_faq(name + "法拍屋", cur)) + f'<section class="box areas"><h2>附近法拍屋</h2>{links}</section>' + contact_box())
    desc = _cut(intro, 150) if SEO_P0 else intro[:150]
    ld = [ORG, {"@context": "https://schema.org", "@type": "CollectionPage", "name": f"{name}法拍屋", "url": f"{SITE}/c/{slug(key)}", "description": desc, "inLanguage": "zh-TW", "dateModified": _modmax(cur)},
          {"@context": "https://schema.org", "@type": "ItemList", "name": f"{name}法拍屋", "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f'{SITE}/h/{x["編號"]}', "name": x["地址"]} for i, x in enumerate(cur)]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": ([{"@type": "ListItem", "position": 1, "name": "首頁", "item": SITE + "/"}]
              + ([{"@type": "ListItem", "position": 2, "name": cc[3], "item": f"{SITE}/{cc[0]}"}] if cc else []) + [{"@type": "ListItem", "position": 3 if cc else 2, "name": f"{name}法拍屋"}])}]
    if cur: ld.append(faq_ld(list_faq(name + "法拍屋", cur)))
    return page(title, desc, f"/c/{slug(key)}", body, ld, SITE + "/og-tomin104.jpg")
def _road(x):
    a = re.sub(r"^.{2,3}?[市縣].{1,3}?[區鄉鎮市]", "", (x.get("資訊") or {}).get("完整地址") or "")
    m = re.match(r"([^\d]{1,8}?(?:路|街|大道)(?:[一二三四五六七八九十]段)?)", a)
    return m.group(1) if m else ""

_IDX = {}
def related_box(x, comm, area):
    """相關物件（內部連結）：同社區 → 同路段 → 同區同類型 → 同區，最多 6 筆，並附區、縣市、類型專區連結"""
    rd, ty = _road(x), x.get("類型", "")
    if not _IDX:   # 一次建好索引，避免每頁掃全部物件
        for y in ITEMS:
            a = area_of(y)
            for key in (("c", a[:2], _comm(y)), ("r", a, _road(y)), ("t", a, y.get("類型")), ("a", a)):
                if all(key): _IDX.setdefault(key, []).append(y)
    band = lambda y: next((c for c, n, lo, hi in PRICE_BANDS if lo <= price_num(y.get("價格", "")) < hi), "")
    same = [y for y in _IDX.get(("t", area, ty), []) if band(y) == band(x)]
    pools = [("同社區", _IDX.get(("c", area[:2], comm), []) if comm else []),
             ("同區同價帶同類型", same),
             ("同路段", _IDX.get(("r", area, rd), []) if rd else []),
             ("同區同類型", _IDX.get(("t", area, ty), [])),
             ("同區", _IDX.get(("a", area), []))]
    out, why = [], {}
    for lab, ys in pools:
        for y in sorted(ys, key=lambda y: (-(round_of(y) >= 3), deliver_of(y) != "點交", date_key(y))):
            if y is x or y in out or len(out) >= 6 or not live(y): continue
            out.append(y); why[lab] = why.get(lab, 0) + 1
    cc = city_of(x)
    links = [f'<a href="/area/{slug(area)}">{e(area)}全部法拍屋</a>']
    ck = comm_key(x)
    if ck in community_groups(): links.insert(0, f'<a href="/c/{slug(ck)}">{e(comm)}法拍屋整理</a>')
    if cc:
        links.append(f'<a href="/{cc[0]}">{e(cc[3])}</a>')
        t = next((t for t in TYPES if t[2] in ty and len(type_items(cc, t[2])) >= 3), None)
        if t: links.append(f'<a href="/{cc[0]}-{t[0]}">{e(cc[1] + t[1])}法拍屋</a>')
    head = "附近與相似物件" + (f'（{"、".join(f"{k}{v}筆" for k, v in why.items())}）' if why else "")
    grid = ('<div class="grid">' + "".join(card(y) for y in out) + "</div>") if out else ""
    tabs = "" if SEO_P0 else more_tabs(x, cc, grid)   # 12/27 90 天 SEO：物件頁只留同社區／同路段／同區價帶相近 6 筆，拿掉同縣市四個分頁（重複推薦約佔頁面 43%）
    if tabs:   # 2026-12-05 Anna 傳透明房訊「更多法拍物件」分頁截圖：學做法自己做，附近／公告應買／第三拍／最後一拍，同縣市各最多 6 筆
        return f'<section class="box"><h2>更多法拍物件</h2><p class="m">{e(head)}</p>{tabs}<p class="areas">{"".join(links)}</p></section>'
    return f'<section class="box"><h2>{e(head)}</h2>{grid}<p class="areas">{"".join(links)}</p></section>'

_CITY = {}
def more_tabs(x, cc, near_grid):
    """純 CSS 分頁（不用 JS）：附近物件｜直購免加價（公告應買）｜三四拍最省錢｜四拍最後機會（12/05 Anna：照透明房訊寫法）。只放同縣市、還在時效內的物件，沒有的分頁不顯示。"""
    if not cc: return ""
    if not _CITY:
        for y in ITEMS:
            c = city_of(y)
            if c: _CITY.setdefault(c[0], []).append(y)
    pool = [y for y in _CITY.get(cc[0], []) if y is not x and live(y)]
    soon = lambda y: (deliver_of(y) != "點交", date_key(y))
    sets = [("附近物件", None),
            ("直購免加價", sorted([y for y in pool if is_ying(y)], key=lambda y: deliver_of(y) != "點交")[:6]),
            ("三四拍最省錢", sorted([y for y in pool if round_of(y) >= 3 and not is_ying(y)], key=soon)[:6]),
            ("四拍最後機會", sorted([y for y in pool if round_of(y) >= 4 and not is_ying(y)], key=soon)[:6])]
    sets = [(n, ys) for n, ys in sets if ys is None and near_grid or ys]
    if len(sets) < 2: return ""
    rad, lab, pan = [], [], []
    for i, (n, ys) in enumerate(sets):
        rad.append(f'<input type="radio" name="mt" id="mt{i}"{" checked" if i == 0 else ""}>')
        lab.append(f'<label for="mt{i}">{e(n)}</label>')
        g = near_grid if ys is None else '<div class="grid">' + "".join(card(y) for y in ys) + "</div>"
        pan.append(f'<div class="mtp">{g}</div>')
    css = ("<style>.mt>input{position:absolute;opacity:0;pointer-events:none}.mtl{display:flex;gap:0;border-bottom:1px solid #ddd;margin:8px 0 12px;overflow-x:auto}"
           ".mtl label{flex:1;min-width:max-content;text-align:center;padding:10px 12px;cursor:pointer;color:#333;border-bottom:3px solid transparent;font-weight:600}"
           ".mtp{display:none}" + "".join(f"#mt{i}:checked~.mtl label[for=mt{i}]{{color:#1a5fb4;border-bottom-color:#1a5fb4}}#mt{i}:checked~.mtw .mtp:nth-child({i + 1}){{display:block}}" for i in range(len(sets)))
           + "#mt0:focus-visible~.mtl label[for=mt0],#mt1:focus-visible~.mtl label[for=mt1]{outline:2px solid #1a5fb4}</style>")
    note = '<p class="m">「直購免加價」指公告應買期間以公告底價申請購買、不用競標；應買條件、拍次與底價以法院拍賣公告為準。</p>'
    return f'{css}<div class="mt">{"".join(rad)}<div class="mtl">{"".join(lab)}</div><div class="mtw">{"".join(pan)}</div></div>{note}'

def utm(path, source, medium="", campaign="", content=""):
    """各管道連結統一加 UTM：source 用 fb_group、fb_page、marketplace、youtube、line、591、ho（對照表在 部門建議／各管道連結_UTM對照表.md）"""
    q = urllib.parse.urlencode([(k, v) for k, v in (("utm_source", source), ("utm_medium", medium), ("utm_campaign", campaign), ("utm_content", content)) if v])
    return SITE + path + ("&" if "?" in path else "?") + q

# 2026-11-27 Anna：做好的影片要放上官網。來源是營運總管的「影片平台總表」（影片製作\影片平台總表.csv），複製一份到 data/videos.csv
# 只放我們自己頻道的影片；tomin104編號 有填的才放到那一案的詳情頁；按了才載入 YouTube（頁面不變慢）
def _load_videos():
    import csv
    try: rows = list(csv.DictReader(open("data/videos.csv", encoding="utf-8-sig")))
    except FileNotFoundError: return {}, []
    by, know = {}, []
    for r in rows:
        vid = (r.get("youtube_id") or "").strip()
        if not re.fullmatch(r"[\w-]{11}", vid) or (r.get("YouTube") or "").strip() not in ("", "公開"): continue
        t = re.sub(r"\s*#\S+", "", r.get("標題") or "").strip()
        for n in re.split(r"[、,，\s]+", (r.get("tomin104編號") or "").strip()):
            if re.fullmatch(r"HW\d+", n): by.setdefault(n, []).append((vid, t))
        if (r.get("類型") or "").strip() == "知識": know.append((vid, t))
    return by, know
VIDEOS, VIDEOS_KNOW = _load_videos()
YT_JS = ('<script>document.addEventListener("click",function(ev){var a=ev.target.closest&&ev.target.closest("a[data-yt]");if(!a)return;ev.preventDefault();'
         'var f=document.createElement("iframe");f.src="https://www.youtube-nocookie.com/embed/"+a.dataset.yt+"?autoplay=1&rel=0";f.title=a.title;f.allow="autoplay; encrypted-media; picture-in-picture";f.allowFullscreen=true;'
         'f.style.cssText="width:100%;aspect-ratio:16/9;border:0;border-radius:10px;display:block";a.replaceWith(f)})</script>')
YT_CSS = ('<style>.ytw{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px}.yt{position:relative;display:block;aspect-ratio:16/9;border-radius:10px;overflow:hidden;background:#000}'
          '.yt img{width:100%;height:100%;object-fit:cover;display:block;opacity:.92}.yt span{position:absolute;left:50%;top:50%;width:64px;height:44px;margin:-22px 0 0 -32px;background:#e62117;border-radius:12px}'
          '.yt span:after{content:"";position:absolute;left:26px;top:13px;border-left:16px solid #fff;border-top:9px solid transparent;border-bottom:9px solid transparent}.ytt{font-size:14px;margin:6px 0 0;line-height:1.5}</style>')
def yt_card(vid, t):
    return (f'<div><a class="yt" href="https://www.youtube.com/watch?v={e(vid)}" data-yt="{e(vid)}" title="{e(t)}" target="_blank" rel="noopener">'
            f'<img loading="lazy" src="https://i.ytimg.com/vi/{e(vid)}/hqdefault.jpg" alt="{e(t)}"><span></span></a><p class="ytt">{e(t)}</p></div>')
def video_box(x):
    vs = VIDEOS.get(x["編號"], [])[1:3]   # 第一支已放在照片區第一張
    if not vs: return ""
    return (YT_CSS + '<section class="box"><h2>影片介紹</h2><div class="ytw">' + "".join(yt_card(v, t) for v, t in vs) + '</div>'
            '<p style="font-size:13px;color:#666;margin:8px 0 0">影片是製作當時的資訊；底價、拍次、開標日以本頁最新資料與法院公告為準。</p></section>' + YT_JS)

# ---------- 2026-12-03 營運總管／SEO 組：物件頁回答「法院公告有沒有記載非自然死亡？」（Search Console：社區名＋凶宅有曝光、0 點擊） ----------
# 只照法院公告（透明房訊整理的使用情形、備註＝筆錄）寫；否定句、制式免責條文（瑕疵擔保「如：凶宅…」）不算記載。
# 有記載 →「法院公告載明：曾發生非自然死亡。」；沒記載 →「法院公告未記載非自然死亡事項。」；判斷不出來（沒筆錄、句子看不準、案名寫凶宅但公告沒寫）→ 不加。
# 絕不寫「不是凶宅」。句型待 Pitt／Anna 看過，上線要 Anna 本人說「推」。
_HQ_NEG = re.compile(_HAUNT_NEG.pattern + r"|未聞|未聽聞|瑕疵|擔保|撤銷拍定|如：|如:|例如|諸如|審慎|無擔保|未據陳報|無資訊|尚無|自行查證")
_HQ_STD = re.compile(r"(並無|尚無|無)(顯著)?資訊可認定|未據陳報有?發生")   # 法院制式「並無資訊可認定…曾發生非自然死亡」＝沒記載
def haunt_status(x):
    inf = x.get("資訊", {}); n = inf.get("筆錄", "") or ""
    if not n.strip(): return None, ""
    pos, amb = [], []
    for sent in re.split(r"[。●\n]", n):
        sent = sent.strip()
        if not _HAUNT_W.search(sent): continue
        cls = [c for c in re.split(r"[，；]", sent) if _HAUNT_W.search(c)]
        if any(_HAUNT_POS.search(c) and not _HQ_NEG.search(c) for c in cls):
            if _HQ_STD.search(sent): continue          # 制式否定句
            if len(set(re.findall(r"輻射|海砂|地震|火災|漏水", sent))) >= 2: amb.append(sent); continue   # 12/23 車路頭街：列舉句缺字（「初步調查年輻射屋、地震受創…及發生非自然死亡等情形」）看不準，不寫
            if _HQ_NEG.search(sent): amb.append(sent)  # 同一句有肯定小句又有否定字：看不準，不寫
            else: pos.append(sent)
        elif not _HQ_NEG.search(sent): amb.append(sent)
    if pos: return "pos", pos[0]
    if amb: return None, ""
    # 2026-12-04：公告提到死亡、墜樓、逝世、過世、往生、骨灰（但沒用「非自然死亡」這幾個字）→ 判斷不出來，不寫「未記載」（例：疑似自頂樓墜落宣告死亡、勘查死亡案紀錄）
    for sent in re.split(r"[。●\n]", n):
        if re.search(r"死亡|墜樓|墜落|身亡|逝世|過世|往生|屍體|骨灰", sent) and not re.search(r"非自然死亡|有無|是否|無.{0,12}死亡|未.{0,6}死亡", sent): return None, ""
    if re.search(r"凶宅|兇宅", x.get("地址", "")): return None, ""   # 案名寫凶宅、公告卻沒寫：兩邊對不起來，不寫
    return "neg", ""

HAUNT_TXT = {"pos": "法院公告載明：曾發生非自然死亡。", "neg": "法院公告未記載非自然死亡事項。"}
def haunt_qa(x):
    st, _ = haunt_status(x)
    if not st: return []
    return [("法院公告有沒有記載非自然死亡？", HAUNT_TXT[st] + "投標前可傳 LINE@ 請我們幫您看公告。")]

def haunt_box(x):
    st, ev = haunt_status(x)
    if not st: return ""
    return (f'<section class="box" id="haunt"><h2>法院公告有沒有記載非自然死亡？</h2><p><b>{e(HAUNT_TXT[st])}</b></p>'
            + (f'<p style="color:#444">公告原文：{e(ev[:160])}{"…" if len(ev) > 160 else ""}</p>' if ev else "")
            + '<p>投標前可傳 LINE@ 請我們幫您看公告。</p>'
            + f'<p><a class="btn line" href="https://lin.ee/Y2bGSIB" target="_blank" rel="noopener">傳 LINE@ 請我們看公告</a></p>'
            + f'<p class="lk" style="color:#5b6875;font-size:13px">依法院拍賣公告的使用情形與備註（透明房訊整理，{e(UPDATED)} 更新），實際以法院公告正本為準。</p></section>')

# ---------- 2026-12-03 營運總管：物件頁「產權健檢（依法院公告整理）」客人版（資料：謄本清冊組 data/check_public/<HW>.json，透明房訊謄本＋法院公告） ----------
# 委託前點到表面：只放燈號＋一句說明＋一句最值得注意的發現；「要我們幫您查的事」只顯示件數，細節導去 LINE@
CHECK = {}
try:
    for _fn in os.listdir("data/check_public"):
        if _fn.startswith("HW") and _fn.endswith(".json"):
            _c = json.load(open("data/check_public/" + _fn, encoding="utf-8"))
            if _c.get("hw") and _c.get("燈號"): CHECK[_c["hw"]] = _c
except FileNotFoundError:
    pass
LAMP = {"綠": ("#2e8b57", "沒問題"), "黃": ("#d9a400", "要留意"), "紅": ("#d64532", "重大風險"), "灰": ("#9aa3ab", "不適用")}
CHECK_CSS = ('<style>.ck .ckt{font-size:17px;font-weight:700;color:#12324f;margin:4px 0 12px}.ck ul{list-style:none;padding:0;margin:0}'
             '.ck li{padding:10px 0;border-top:1px solid #e6e9ec}'
             '.ck .lp{display:inline-flex;align-items:center;gap:6px;font-weight:700;white-space:nowrap}.ck .lp i{width:12px;height:12px;border-radius:50%;display:inline-block}'
             '.ck .ls{display:block;margin:4px 0 0 18px;color:#444;font-size:15px}.ck .lk{color:#5b6875;font-size:13px;margin-top:10px}</style>')

def entrust_url(x):
    """12/26 Anna：委託按鈕的 LINE 預填文字帶社區、地址、物件編號（oaMessage 連結，不被 HLQ_JS 改寫）"""
    c = community_of(x) or "—"
    t = ("Anna 您好，我有意委託代標，請與我聯繫。\n" f"社區：{c}\n" f"地址：{(x.get('資訊') or {}).get('完整地址') or x['地址']}\n" f"物件編號：{x['編號']}\n"
         "希望了解：投標準備、點交及資金規劃\n方便聯絡時間：＿＿＿＿\n聯絡電話：＿＿＿＿\n" f"{SITE}/h/{x['編號']}")
    return OA_URL + urllib.parse.quote(t)
def check_box(x):
    c = CHECK.get(x["編號"])
    if not c: return ""
    lis = ""
    for l in c["燈號"]:
        col, word = LAMP.get(l.get("燈號"), LAMP["灰"])
        lis += (f'<li><span class="lp"><i style="background:{col}" title="{e(word)}" aria-label="{e(word)}"></i>{e(l.get("項目", ""))}</span>'
                f'<span class="ls">{e(l.get("說明", ""))}</span></li>')
    # 2026-12-03 Anna 範本第 8 版：展現判讀能力、給信任，不給可以自己拿去出價的數字，也不引導步驟
    #   不顯示每坪單價、實價比、保證金、稅費、2%；燈號只寫判讀結果和風險名稱；不點交只用 Anna 原句
    finds = list(c.get("消除誤會") or [])
    if "不點交" in (c.get("點交") or ""): finds.append(c.get("點交說明") or "不點交")   # 範本第 8 版：不點交列為一般人看不出的重點之一
    for want in ("紅", "黃"):
        for l in c["燈號"]:
            if l.get("燈號") == want and l.get("說明") and l["說明"] not in finds: finds.append(l["說明"])
    finds = finds[:4]
    qs = (c.get("三件事") or c.get("要查的事") or [])[:3]
    nodeliv = "不點交" in (c.get("點交") or "") or any("不點交" in f for f in finds)
    days = ""
    try:
        dd = (datetime.date.fromisoformat(c.get("開標日") or "") - _today()).days
        if dd > 0: days = f"距離開標只剩 {dd} 天，越早開始越有把握。"
    except ValueError:
        pass
    # 12/04 謄本清冊組：簡易健檢沒有謄本，不可寫「看過謄本」
    full = "簡易" not in (c.get("健檢類型") or "")
    src = "法院公告和謄本" if full else "法院公告和筆錄"
    return (CHECK_CSS + f'<section class="box ck" id="check"><h2>產權健檢（依法院公告整理）</h2>'
            + (f'<p class="ckt">我們看過{src}，這件有 {len(finds)} 個地方，一般人看不出來：</p><ul class="myth" style="padding-left:1.2em;margin:0 0 10px">'
               + "".join(f"<li>{e(f)}</li>" for f in finds) + "</ul>" if finds else "")
            + f'<ul>{lis}</ul><p style="color:#5b6875;margin-top:8px">一般網站只列底價和坪數；這些要看公告、謄本、筆錄才看得出來。</p>'
            + ('' if full else '<p style="color:#5b6875">謄本未取得：委託後我們調謄本逐項核對。</p>')
            + (('<h3 style="margin:14px 0 4px;font-size:16px">出價前一定要查清楚的 3 件事</h3><ol>' + "".join(f"<li>{e(q)}</li>" for q in qs) + "</ol>"
                + f'<p>{e(c.get("結尾") or "這 3 件事的答案，委託後我們實際查證，一項一項給您。")}</p>') if qs else "")
            + ('<p>不點交我們有些處理方式：費用和時間投標前就先跟您說清楚。</p>' if nodeliv else "")
            + (f'<p>投標保證金 {c["保證金"]:g} 萬（依法院公告）</p>' if isinstance(c.get("保證金"), (int, float)) and c["保證金"] > 0 else "")
            + (f'<p><b>{e(days)}</b></p>' if days else "")
            + '<p style="font-weight:700;color:#12324f;margin-top:12px">代標不只是陪您去法院投標：投標前把風險查清楚、成本算好、出價抓準；得標後點交、過戶一路處理到交屋，您只要決定喜不喜歡。</p>'
            + f'<p><a class="btn line" data-ck="1" href="{e(entrust_url(x))}" target="_blank" rel="noopener">我要委託，請 Anna 打給我</a>'
            + '<a class="btn" href="/about#why">看成交案例</a></p>'
            + '<p style="font-size:14px;color:#12324f;margin:6px 0 0">合法立案公司｜透明房訊品牌深耕法拍逾 40 年｜開立正式發票，日後報稅有憑證</p>'
            + f'<p class="lk">整理自法院拍賣公告{"、謄本" if full else ""}與筆錄（透明房訊），整理日 {e(c.get("產出日期", ""))}，實際以法院公告正本為準。'
            + '各項怎麼看，見 <a href="/learn/title-check">產權健檢說明</a>。</p></section>')

def check_api(hw, c):
    """給阿發的精簡版（公開）：Anna 12/03 拿掉實價比、保證金、每坪土地單價萬，避免整包被抓走"""
    o = {"hw": hw, "拍次": c.get("拍次"), "開標日": c.get("開標日"), "點交": c.get("點交"), "消除誤會": c.get("消除誤會") or [],
            "燈號": [{"項目": l.get("項目", ""), "燈號": l.get("燈號", ""), "說明": l.get("說明", "")} for l in c["燈號"]],
            "要查的事": (c.get("三件事") or c.get("要查的事") or [])[:3],
            "結尾": c.get("結尾") or "這 3 件事的答案，委託後我們實際查證，一項一項給您。", "產出日期": c.get("產出日期", ""), "聲明": c.get("聲明", "")}
    if isinstance(c.get("保證金"), (int, float)) and c["保證金"] > 0: o["保證金"] = c["保證金"]   # 12/03 Anna：自備款依法院公告，保證金是公告公開數字
    return o

def check_props(x):
    c = CHECK.get(x["編號"])
    if not c: return []
    return [{"@type": "PropertyValue", "name": "產權健檢：" + l.get("項目", ""), "value": f'{LAMP.get(l.get("燈號"), LAMP["灰"])[1]}。{l.get("說明", "")}'} for l in c["燈號"]]

# ---------- 2026-12-04 SEO 組「物件頁獨特內容（不碰實價版）」：白話重點、同社區歷次紀錄（不放金額）、影片 VideoObject ----------
# 營運總管 12/04 定：白話重點只放強打案，每件都要逐句對公告原文核對過才放（data/plain_ok.json，含改了什麼與核對日）；
# 規則 plain_points() 只產生初稿。同社區歷次紀錄、影片 VideoObject 全部物件頁都放。
try: PLAIN_OK = json.load(open("data/plain_ok.json", encoding="utf-8"))
except Exception: PLAIN_OK = {}
# 物件頁「白話重點」：只照法院公告與筆錄原文改寫成白話；查不到的那列不寫（2026-12-04 SEO 組不碰實價版）
_PB_BOILER = re.compile(r"已儘量|已盡量|使用情形欄|瑕疵擔保|擔保請求|撤銷拍定|自行查明|自行查證|應自行|請應買人注意是否|是否有積欠|未經鑑界|審慎|如有")
_PB_NEG = re.compile(r"無|未|沒|不曾|並非|非屬|非增建|非屬增建|是否|不知|不清楚|如有|似|疑似|可能")   # 保守：不確定的說法（似、疑似、可能）也不寫
def _pb_sents(notes):
    out = []
    for s in re.split(r"[●\n]|(?<=。)", notes or ""):
        s = re.sub(r"^\s*\d+[‧.、]\s*", "", s).strip().rstrip("。")
        if s and not s.startswith("點交情形→"): out.append(s)
    return out

def _pb_clauses(s):
    return [c.strip() for c in re.split(r"[，；,;]", s) if c.strip()]

def _pb_tidy(c):
    c = re.sub(r"^(另|且|惟|又|經|並|及)", "", c)
    c = re.sub(r"^.{0,30}?(?<!俗)(稱|表示|陳稱|指稱)[:：]?", "", c)
    return c.strip(" 「」")

def plain_points(x):
    inf = x.get("資訊", {}); notes = inf.get("筆錄", "") or ""
    if not notes.strip(): return []
    S = _pb_sents(notes); rows = []
    # 1. 點交（看使用情形；「如備註」不等於不點交）
    m = re.search(r"點交情形→([^●\n]+)", notes); dv = (m.group(1).strip() if m else "")
    body = re.sub(r"●點交情形→[^●\n]*●?", "", notes)
    dk = set()
    for c in re.split(r"[，。；,;]", body):
        if "點交" not in c or re.search(r"車位|如有|依法不能|得不點交|(本院|法院|本分署)均不點交|改定|是否|不在點交之列|點交時程|配合", c): continue
        dk.add("不" if "不點交" in c else "點")
    mixed = ("部分" in dv or "部份" in dv) or len(dk) > 1
    who = ""
    ITEMS_N = [re.sub(r"^\s*\d+[‧.、]\s*", "", t).strip() for t in re.split(r"[●\n]", notes) if t.strip()]
    for s in ([] if mixed else ITEMS_N):   # 以公告的一整點判斷誰在住；部分點交（有的點交有的不點交）誰住通常也混合，不寫
        if re.search(r"已儘量|已盡量|使用情形欄", s): continue
        if re.search(r"不明|原為|不清楚|不知", s) and re.search(r"居住|自住|使用|出租|承租", s): continue   # 保守：公告自己說不明，不寫
        if re.search(r"大門深鎖|無人應門|均無水電|無水無電", s) and re.search(r"鑑價報告|估價報告|鑑定報告", s): continue   # 查封現場沒人、只有報告說誰住：說法對不上，不寫
        if re.search(r"未居住|未住|不住在", s) and re.search(r"居住使用|居住", s):
            if re.search(r"無人(出入|居住|使用)|空屋", s): who = "查封時沒有人住"
            elif re.search(r"由[^，。；]{1,12}居住|由其居住|其他人", s): who = "查封時屋主沒住在這裡，是其他人住"
            else: who = "查封時屋主沒住在這裡"
            break
        s_ = re.sub(r"[^，。；]{0,12}車位[^，。；]{0,20}承租|(?:向|另向)(?:社區|管委會|管理委員會)承租|[^，。；]*優先(?:承買|購買|承典)[^，。；]*", "", s)   # 車位向社區承租、制式「承租人有優先承買權」都不算房子出租   # 車位向社區承租不算房子出租
        if re.search(r"(承租|租賃關係|租金每月|出租予)", s_) and re.search(r"終止租約|已搬遷|搬遷|搬離|遷出|租約.{0,6}終止", s_): continue   # 房客已搬走：不寫
        if re.search(r"(承租|租賃關係|租金每月|出租予)", s_) and not re.search(r"無出租|未出租|並未出租|不得再將房屋出租", s_): who = "查封時有人承租使用"; break
        if re.search(r"借名|有權占有|主張其為", s): break   # 有人主張借名登記或有權占有：誰在住有爭議，不寫
        REL = r"(養父|養母|岳父|岳母|公公|婆婆|媳婦|女婿|外祖母|外祖父|祖母|祖父|父親|母親|弟弟|妹妹|哥哥|姊姊|姐姐|二姊|大姊|兒子|女兒|配偶|太太|先生|阿姨|姑姑|舅舅|叔叔|伯伯|姪子|外甥|親戚|親屬|親友|弟|妹|兄|哥|姊|姐|父|母|子|女)"
        if re.search(r"債務人(及|與|和|暨)(其)?(家屬|家人|配偶|子女)", s): who = "查封時是屋主（債務人）自己住"; break   # 「由債務人及其家屬居住」是屋主住
        if re.search(r"(由|為)債務人之?" + REL + r"[^，。；]{0,10}(居住|使用)", s) or re.search(r"(現|目前)?由其?" + REL + r"[^，。；]{0,6}(居住|使用)", s) or re.search(r"債務人之?" + REL + r"[^。；]{0,40}(係由其|由其)[^，。；]{0,2}(居住|使用)", s):
            who = "查封時是屋主的家人住"; break
        if re.search(r"(債務人|所有權人|共有人).{0,20}(自用居住|自住|居住使用)|一家.{0,6}(自用|居住)|債務人[^，。；]{0,12}(係|為)自用", s): who = "查封時是屋主（債務人）自己住"; break
        if re.search(r"空屋|無人居住|無人使用|閒置", s) and not re.search(r"非空屋", s): who = "查封時沒有人住"; break
    if dv:
        if re.search(r"如備註|詳如|如附註|附註", dv):
            pd = "備註寫有的部分點交、有的部分不點交" if len(dk) > 1 else ("備註寫拍定後不點交" if dk == {"不"} else ("備註寫拍定後點交" if dk else ""))
            t = "公告寫「如備註」，不等於不點交" + (f"，{pd}" if pd else "，要看備註寫哪些部分點交")
        elif "部分" in dv or "部份" in dv: t = "法院記載部分點交、部分不點交，要看備註哪些部分點交"
        elif "不點交" in dv: t = "法院記載不點交"
        elif "點交" in dv: t = "法院記載點交"
        else: t = f"法院記載：{dv[:30]}"
        rows.append(("點交", t + (f"；{who}" if who else "") + "。"))
    elif who: rows.append(("點交", who + "。"))
    # 2. 車位（以公告的一整點為單位，編號和「使用權、不點交」常在不同句）
    nums, bits = [], []   # 12/04 第 8 輪：編號和「不點交」常在不同點，全部點一起看
    for s in ITEMS_N:
        if "車位" not in s or re.search(r"不含車位|未含車位|不包含車位|無車位(?!編號)|沒有車位(?!編號)|無配(屬)?.{0,4}車位", s): continue   # 「謄本並無車位編號」不是沒有車位
        specific = re.search(r"(?:車位|停車位)編號|編號\s*[A-Za-z一-鿿]{0,6}\d+號?.{0,4}停車位", s)
        if not specific and re.search(r"是否有積欠|是否.{0,10}停車位|應自行查明.{0,30}停車位|停車位使用權、|使用權.{0,4}(之有無|不明)|車位.{0,6}不明|無.{0,4}車位|未.{0,4}車位", s): continue   # 制式「是否有車位請自行查明」不算
        nums += re.findall(r"(?:車位|停車位)編號(?:為)?\s*([A-Za-z一-鿿]{0,6}?\d+(?:-\d+)?號?)", s)
        nums += re.findall(r"編號\s*([A-Za-z一-鿿]{0,6}?\d+號?)停車位", s)
        nums += [a + b.rstrip("之") + " 編號 " + c for a, b, c in re.findall(r"(B\d)?車位(?:為|位於)\s*(B\d之?)?編號\s*(\d+號?)", s)]   # 強打第 1 批：「車位位於B1編號49」「B1車位為編號14號」
        nums += re.findall(r"(?:車位|停車位)\s*[（(]編號\s*(\d+)[）)]", s)
        if re.search(r"(僅具|僅有|只有|屬)[^，。；]{0,6}使用權", s): bits.append("只有使用權")
        if re.search(r"不在點交|(車位|停車位)[^。；點]{0,20}(不點交|不予點交)", s) or (re.match(r"[^，。；]{0,30}車位", s) and re.search(r"不點交", s) and not re.search(r"其餘|土地|建物拍定後點交", s)): bits.append("不在點交範圍")
        if re.search(r"含車位[^）)]{0,10}[）)]\s*點交", s): bits = [b for b in bits if b != "不在點交範圍"] + ["一起點交"]   # 「建物（含車位26號）點交、土地不點交」   # 講車位的那一點最後寫「拍定後不點交」
        elif re.search(r"(車位|停車位)[^。；]{0,30}(一併點交|併予點交|拍定後點交)", s): bits.append("一起點交")
        if re.search(r"無優先承買", s) and re.search(r"車位[^。]{0,40}無優先承買", s): bits.append("共有人對車位沒有優先承買權")
    nums = list(dict.fromkeys(nums)); bits = list(dict.fromkeys(bits))
    if "不在點交範圍" in bits and "一起點交" in bits: bits.remove("一起點交")
    if nums or bits:
        rows.append(("車位", ("、".join(nums) if nums else "有車位") + ("，" + "，".join(bits) if bits else "") + "。"))
    # 3. 特別條件
    sp = []
    if re.search(r"公同共有人.{0,10}優先承買", notes): sp.append("這是分割遺產的拍賣，公同共有人可以用同樣條件優先承買")
    elif any(re.search(r"共有人[^。；]{0,30}優先承買", t) and not re.search(r"無優先承買", t) for t in ITEMS_N): sp.append(("這是變價分割共有物，" if re.search(r"變價分割共有物|共有物變價分割|變賣共有物", notes) else "") + "共有人可以用同樣條件優先承買")   # 12/04 第 11 輪：只照公告寫的「共有人／公同共有人」，不自己改成繼承人
    if re.search(r"未保存登記|未辦(理)?保存登記", notes): sp.append("有未保存登記的建物一起拍賣（沒有權狀）")
    if re.search(r"未辦理?建築物所有權第一次登記|無法逕持不動產權利移轉證書", notes): sp.append("有沒登記的增建，得標後這部分不能辦所有權移轉")
    if any(re.search(r"列管拆除|拆除之風險|被拆除", t) and not re.search(r"倘有增建|如有增建|若有增建", t) for t in ITEMS_N): sp.append("公告提到增建有被拆除的風險")   # 制式「倘有增建…需承擔被拆除之風險」不算
    if not any("增建" in t for t in sp) and any(re.search(r"增建|加蓋|頂加", c) and not _PB_NEG.search(c) and not re.search(r"是否|有無|如有", c) and not re.search(r"非在本次拍賣範圍|不在(本次)?拍賣範圍|倘有增建|如有增建|若有增建", t) for t in S for c in _pb_clauses(t)):
        sp.append("公告記載有增建")
    if sp: rows.append(("特別條件", "；".join(sp) + "。"))
    # 4. 屋況紀錄（筆錄寫到的漏水、裂痕、增建；否定句不算）
    cond = []
    for s in S:
        if _PB_BOILER.search(s) or re.search(r"海砂屋|輻射屋", s): continue
        cls_ = _pb_clauses(s)
        cls_ = [(cls_[i - 1] + "，" + c) if i and re.match(r"(已|且|並|亦)", c) else c for i, c in enumerate(cls_)]   # 「天花板為木製，已一半塌陷」主詞在前一小句
        for c in cls_:
            if re.search(r"漏水|滲水|壁癌|裂痕|裂縫|龜裂|破損|破裂|剝落|塌陷|坍塌|燒燬|燒毀|燒焦|發生火災", c) and not re.search(r"增建|加蓋|違建|租約|租賃", c) and not _PB_NEG.search(c.replace("無人", "")):   # 12/04 第 6 輪：增建移到特別條件一句帶過，屋況只寫損壞
                c2 = re.sub(r"^但", "", _pb_tidy(c))
                if re.search(r"[（(][0-9一二三四五][）)]|地政人員|協助測量|到場|指界", c2) or re.match(r"(嗣)?本院|經本院|查看|地政人員|由地政|拍定後", c2) or re.search(r"除.{0,20}外$|時$|可否|能否", c2): continue   # 保守：程序句、半句話不寫
                if re.match(r"(為|其中有|就該|就此)", c2) or re.search(r"因[^，。；]{0,4}$", c2): continue
                if 5 <= len(c2) <= 50 and not any(c2 in y or y in c2 for y in cond): cond.append(c2)
    if cond: rows.append(("屋況紀錄", "筆錄記載：" + "；".join(cond[:4]) + "。"))
    # 5. 得標後要處理的
    after = []
    for s in S:
        if re.search(r"動產", s) and re.search(r"保管|遺留物|搬遷|搬離", s):
            it = re.search(r"(?:查有|有|堆放)([^，；。]{2,30}?)等(?:物品|動產|物)", s)
            after.append(("屋內有" + it.group(1) + "等動產" if it else "屋內有動產") + "不在拍賣範圍，債務人沒搬走的話，得標人要先代為保管"); break
    for s in S:   # 以小句判斷，「沒有欠繳管理費」「正常繳納」不算
        if any(re.search(r"已積欠|積欠管理費.{0,3}\d|累積積欠|沒繳|未繳.{0,6}管理費|欠繳管理費|積欠.{0,4}管理費", c) and "管理費" in c and not re.search(r"有、無|有無|如有|是否|應注意|自行查明|沒有欠|無欠|未欠|正常繳納|並未有欠", c) for c in _pb_clauses(s)):
            after.append("公告記載有積欠管理費，得標後要自行處理"); break
    if after: rows.append(("得標後要處理的", "；".join(after) + "。"))
    return rows

PB_CSS = '<style>.pb{margin:12px 0 4px;padding:12px 14px;border:1px solid #e3e7eb;border-radius:12px;background:#fafbfc}.pb h2{font-size:17px;margin:0 0 6px}.pb dl{margin:0}.pb dt{font-weight:700;color:#12324f;margin-top:6px}.pb dd{margin:2px 0 0}.pb .lk{color:#5b6875;font-size:13px;margin:8px 0 0}</style>'
def plain_box(x):
    rows = (PLAIN_OK.get(x["編號"]) or {}).get("rows") or []   # 只用逐句核對過的定稿
    if not rows: return ""
    return (PB_CSS + '<div class="pb" id="plain"><h2>白話重點（依法院公告）</h2><dl>' + "".join(f"<dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in rows) + "</dl>"
            + f'<p class="lk">整理自法院拍賣公告與查封筆錄（透明房訊，{e(UPDATED)} 更新），實際以法院公告正本為準。</p></div>')

# 同社區歷次法拍紀錄（只列開標日、拍次、結果，不放金額；只用透明房訊）
def comm_hist_rows(x):
    c = community_of(x); city = area_of(x)[:2]
    if not c: return []
    rows = []
    for y in ITEMS:
        if y["編號"] != x["編號"] and community_of(y) == c and area_of(y)[:2] == city:
            rows.append((y["資訊"].get("開標日期", ""), str(round_of(y) or ""), "流標，待下一拍公告" if is_flow(y) else "待拍", y["編號"]))
    try: seen = json.load(open("data/seen.json", encoding="utf-8"))
    except Exception: seen = {}
    ids = {x["編號"]} | {r[3] for r in rows}
    for k, v in seen.items():
        if not k.startswith("HW") or k in ids or not v.get("gone"): continue
        if str(v.get("area", ""))[:2] != city: continue
        if (re.sub(r"[（(].*$", "", v.get("comm") or "").strip() or "") != c and not (len(c) >= 3 and c in v.get("addr", "")): continue
        sd = SOLD.get(k) or {}
        rows.append((v.get("date", ""), str(v.get("rd") or ""), (sd["status"] if sd.get("status") else "已下架（拍定、停拍或撤回，以法院公告為準）"), ""))
    def dk(r):
        try: y, m, d = (int(t) for t in r[0].split("/")); return y * 10000 + m * 100 + d
        except ValueError: return 0
    return sorted(rows, key=dk, reverse=True)

def comm_hist_box(x):
    rows = comm_hist_rows(x)
    if not rows: return ""
    c = community_of(x)
    tr = "".join(f'<tr><td>{e(d)}</td><td>{e(("第" + r + "拍") if r else "")}</td><td>' + (f'<a href="/h/{e(k)}">{e(res)}</a>' if k else e(res)) + "</td></tr>" for d, r, res, k in rows)
    return (f'<section class="box"><h2>{e(c)}歷次法拍紀錄</h2><table class="tbl"><tr><th>開標日</th><th>拍次</th><th>結果</th></tr>{tr}</table>'
            '<p class="note" style="text-align:left">同社區其他物件，依透明房訊整理的法院公告；開標日為民國年，實際以法院公告為準。</p></section>')

# 我們頻道影片的 VideoObject（上傳日期從 YouTube 頁面取一次，存 data/video_dates.json）
try: VIDEO_DATES = json.load(open("data/video_dates.json", encoding="utf-8"))
except Exception: VIDEO_DATES = {}
def video_ld(x):
    return [{"@context": "https://schema.org", "@type": "VideoObject", "name": t, "description": t, "thumbnailUrl": [f"https://i.ytimg.com/vi/{v}/hqdefault.jpg"],
             "uploadDate": VIDEO_DATES[v], "embedUrl": f"https://www.youtube.com/embed/{v}", "url": f"https://www.youtube.com/watch?v={v}"}
            for v, t in VIDEOS.get(x["編號"], [])[:3] if v in VIDEO_DATES]

_LOC = {}
def _loc_init():
    if _LOC: return _LOC
    import geocode, highlights, realprice
    try: geo = json.load(open("data/geo.json", encoding="utf-8"))
    except Exception: geo = {}
    _LOC["geo"], _LOC["geocode"], _LOC["H"] = geo, geocode, highlights
    _LOC["rp"] = realprice.build_all([x for x in ITEMS if x.get("狀態", "").startswith(OPEN_ST)], _today().year - 1911)
    return _LOC

_TIER = {"同社區": "同社區（同路段同門牌、門牌區間含本案，或同路段同完工年月）", "同路段": "同路段、同類型、屋齡差 5 年內、坪數相近", "同區": "同區、同類型、屋齡差 5 年內、坪數相近"}
def loc_box(x):
    L = _loc_init()
    g = L["geo"].get(L["geocode"].query_addr(x))
    pts = L["H"].points((g[0], g[1])) if g and len(g) > 2 and g[2] == 2 else []
    rp = L["rp"].get(x["編號"]) or {}
    if not pts and not rp.get("cheaper"): return ""
    h = '<section class="box" id="loc"><h2>' + ("位置亮點與實登比較" if pts and rp.get("cheaper") else "位置亮點" if pts else "比附近實登便宜多少") + "</h2>"
    if rp.get("cheaper"):
        d = area_of(x)[2:] if rp["tier"] == "同區" else ""
        ym = lambda t: f"{t[:3]}/{t[3:5]}"
        land = rp.get("basis") == "土地每坪"
        tier_txt = _TIER[rp["tier"]].replace("、坪數相近", "") if land else _TIER[rp["tier"]]
        h += ((f"<h3>比附近實登便宜多少</h3>" if pts else "")
              + f'<p>底價換算{"土地" if land else ""}每坪約 <b>{rp["unit"]:g} 萬</b>{"（含車位）" if rp["park"] else ""}。'
              + (f'{e(d)}{e(tier_txt)}的內政部實價登錄：' + "、".join(f'{f["ym"]} 成交 1 筆，{"土地" if land else ""}每坪 <b>{f["unit"]:g} 萬</b>' for f in rp["few"]) + '。</p>' if rp.get("few") else
                 f'{e(d)}{e(tier_txt)}的內政部實價登錄共 {rp["n"]} 筆（資料期間 {ym(rp["from"])}～{ym(rp["to"])} 成交），{"土地" if land else ""}每坪中位數約 <b>{rp["med"]:g} 萬</b>。</p>')
              + f'<p><b>底價{"土地" if land else ""}每坪約低 {rp["diff"]:g} 萬（約 {rp["pct"]}%）</b>。法拍底價不是成交價，得標價可能高於底價；'
              + (f'屋齡 30 年以上的透天以土地坪數計算（總價 ÷ 土地登記坪數），' if land else f'每坪都以登記總坪數（含公設{"、車位" if rp["park"] else ""}）計算，')
              + '實際以法院公告正本為準。</p>')
    if pts:
        h += ("<h3>位置亮點</h3>" if rp.get("cheaper") else "") + "<ul>" + "".join(f"<li><b>{e(k)}</b>　{e(t)}</li>" for k, t in pts) + "</ul>"
        h += f'<p><a href="/map?id={e(x["編號"])}">在「地圖找法拍」看周邊與附近法拍物件</a></p>'
    return h + f'<p class="note">{e(L["H"].DISCLAIMER)}</p></section>'

OA_URL = "https://line.me/R/oaMessage/%40tomin104/?"
def line_btn(label, msg, src, cls="btn line", hint=None):
    """LINE@ 按鈕：A 版連 lin.ee 並把訊息複製起來＋顯示提示；B 版（?v=b）直接開 LINE 對話預填 msg"""
    return (f'<a data-src="{e(src)}" class="{cls} lb" href="{e(OA_URL + urllib.parse.quote(msg))}" data-b="{e(OA_URL + urllib.parse.quote(msg))}" data-msg="{e(msg)}" target="_blank" rel="noopener">{e(label)}</a>'
            f'<small class="lbh">{e(hint or "開啟 LINE 後，確認訊息並送出")}</small>')
COPY_HINT = "開啟 LINE 後，確認訊息並送出"
AB_CSS = ("<style>.lbh{display:block;font-size:12.5px;color:#5b6875;margin:6px 0 0}.ask{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;background:#f1faf4;border:1px solid #cfe9d8;border-radius:12px;padding:12px 14px;margin:12px 0}"
          ".ask .t{flex:1 1 180px;font-weight:700;color:#1d3b53;font-size:15px;line-height:1.5}.ask .btn{margin:0;padding:8px 16px;border-radius:999px;font-weight:700}.ask .lbh{flex:1 0 100%;margin:0}"
          ".rpb .big{font-size:20px;font-weight:800;color:#b3261e;margin:2px 0 6px}.subp{margin:4px 0 14px}.subp .btn{border-radius:999px;font-weight:700}</style>")
AB_JS = ('<script>document.addEventListener("DOMContentLoaded",function(){var B=!/[?&]v=a/.test(location.search);try{if(B)sessionStorage.setItem("abv","b");else if(sessionStorage.getItem("abv")=="b")B=true}catch(e){}'
         'document.querySelectorAll("a.lb").forEach(function(a){if(B){a.href=a.dataset.b;var n=a.nextElementSibling;if(n&&n.classList.contains("lbh"))n.remove()}'
         'else a.addEventListener("click",function(){try{navigator.clipboard.writeText(a.dataset.msg)}catch(e){}})})})</script>')
def _short_name(x):
    addr = (x.get("資訊") or {}).get("完整地址") or x["地址"]
    sa = re.sub(r"^..[縣市](?=..?[市區鄉鎮])", "", addr); comm = community_of(x)
    return f"{comm}法拍屋｜{sa}" if comm else f"{sa}法拍屋"

def rp_html(x):
    rp = _loc_init()["rp"].get(x["編號"]) or {}
    if not rp.get("cheaper") or x.get("_area_q"): return ""
    # 公告記載死亡、墜樓、非自然死亡這類事：便宜很可能就是因為這個，不寫「便宜多少」以免誤導
    _n = (x.get("資訊") or {}).get("筆錄", "")
    if haunt_status(x)[0] == "pos" or any(re.search(r"死亡|墜樓|墜落|身亡|逝世|過世|往生|屍體|骨灰|自殺|兇殺|凶殺", t) and not re.search(r"非自然死亡|有無|是否|無.{0,12}死亡|未.{0,6}死亡", t) for t in re.split("[。●" + chr(10) + "]", _n)): return ""
    land = rp.get("basis") == "土地每坪"   # 老透天比土地每坪：價差 × 土地坪數
    try: ping = rp.get("ping") or float(re.match(r"[\d.]+", (x.get("資訊") or {}).get("土地登記總坪數" if land else "總登記坪數", "")).group())
    except (AttributeError, ValueError): return ""
    tot = rp["diff"] * ping
    tot = int(round(tot, -1)) if tot >= 100 else int(round(tot))
    if tot <= 0: return ""
    d = area_of(x)[2:] if rp["tier"] == "同區" else ""
    ym = lambda t: f"{t[:3]}/{t[3:5]}"
    sn = _short_name(x)
    return ('<div class="rpb"><h3>比附近實登便宜多少</h3>'
            + f'<p class="big">比附近實登便宜約 {tot:,} 萬</p>'
            + f'<p class="note" style="text-align:left">依{e(d)}{e(_TIER[rp["tier"]].replace("、坪數相近", "") if land else _TIER[rp["tier"]])}的內政部實價登錄 {rp["n"]} 筆（資料期間 {ym(rp["from"])}～{ym(rp["to"])} 成交）{"土地" if land else ""}每坪{"成交價" if rp.get("few") else "中位數"}換算；法拍底價不是成交價，實際以法院公告正本為準。</p>'
            + '</div>')   # 12/23 GPT 第四輪：物件頁只留一個主按鈕

# 2026-12-08 Anna「不要保守版」：把「比附近實登便宜」拉到全站最前面。只用同社區、同路段（說服力最強）；差超過 45% 的多半有特殊原因，不進排行
_DEAL = {}
def deal_of(x):
    k = x["編號"]
    if k not in _DEAL:
        r = _loc_init()["rp"].get(k) or {}; m = None
        if x.get("_area_q"): r = {}   # 12/28 坪數待核實／每坪隔離的不進價差排行
        if r.get("cheaper") and r["tier"] in ("同社區", "同路段") and r["pct"] <= 45 and x.get("狀態", "").startswith(OPEN_ST) and not is_flow(x): m = re.search(r"便宜約 ([\d,]+) 萬", rp_html(x))
        _DEAL[k] = int(m[1].replace(",", "")) if m else 0
    return _DEAL[k]
def deal_items():
    """開標還有 3 天以上（或公告應買）、差 50 萬以上，差額大的在前"""
    def ok(x):
        if deal_of(x) < 50 or area_of(x)[:2] in ("金門", "澎湖", "連江"): return False
        if is_ying(x): return True
        m = re.fullmatch(r"(\d+)/(\d+)/(\d+)", (x.get("資訊") or {}).get("開標日期", ""))
        return bool(m) and (datetime.date(int(m[1]) + 1911, int(m[2]), int(m[3])) - datetime.date.fromisoformat(str(_today()))).days >= 3
    return sorted([x for x in ITEMS if ok(x)], key=lambda x: -deal_of(x))
DEAL_NOTE = "比較方式：用內政部實價登錄，同社區或同路段、同類型的每坪中位數，換算這間的坪數後和法院底價比較。底價不是成交價，得標價可能高於底價；每間的資料期間與筆數寫在物件頁，金額、拍次、點交以法院公告正本為準。"
def deals_page():
    xs = deal_items(); g = {}
    for x in xs: g.setdefault(area_of(x)[:2], []).append(x)
    cs = sorted(g, key=lambda c: ({"台北": 0, "新北": 1, "桃園": 2}.get(c, 3), -len(g[c])))
    top = deal_of(xs[0]) if xs else 0
    t = f"比實登便宜的法拍屋排行｜{len(xs)} 間，最多差 {top:,} 萬"
    d = f"哪些法拍屋底價比附近實價登錄便宜？目前 {len(xs)} 間，最多差約 {top:,} 萬，涵蓋{'、'.join(cs[:6])}。用內政部同社區、同路段實登比較，每日更新。"
    faq = [("比實登便宜多少是怎麼算的？", DEAL_NOTE), ("底價便宜，就一定用底價買得到嗎？", "不一定。法拍是出價最高的人得標，得標價可能高於底價。可以到「法拍得標價查詢」看附近最近標多少。"),
           ("為什麼會比較便宜？", "常見原因是流標後降價、不能進屋看、付款時間短，或有占用、租約要處理。每間原因不同，投標前要看法院公告和筆錄。")]
    body = (f'<nav class="bc"><a href="/">首頁</a> › 比實登便宜排行</nav><h1>比實登便宜的法拍屋排行（{len(xs)} 間）</h1>'
            f'<p>底價和附近實價登錄差最多的，排在最前面。每天更新。</p><section class="box areas"><h2>選縣市</h2>' + "".join(f'<a href="#{e(c)}">{e(c)}（{len(g[c])}）</a>' for c in cs) + '</section>'
            + '<div style="text-align:center">' + SHP.replace("%T%", f"比附近實登便宜的法拍屋 {len(xs)} 間，最多差約 {top:,} 萬｜Tomin104 法拍網 Pitt&amp;Anna").replace("%U%", "/deals") + '</div>'
            + "".join(f'<h2 class="sec" id="{e(c)}">{e(c)}比實登便宜的法拍屋（{len(g[c])} 間）</h2><div class="grid">{"".join(card(x) for x in ph_first(g[c]))}</div>' for c in cs)
            + f'<section class="box"><h2>先看懂這個數字</h2>' + "".join(f"<details><summary>{e(a)}</summary><p>{e(b)}</p></details>" for a, b in faq) + '<p><a class="btn" href="/results">查附近最近標多少</a></p></section>' + know_box() + contact_box())
    ld = [ORG, {"@context": "https://schema.org", "@type": "CollectionPage", "name": t, "url": SITE + "/deals", "description": d, "inLanguage": "zh-TW"}, faq_ld(faq),
          {"@context": "https://schema.org", "@type": "ItemList", "name": t, "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f'{SITE}/h/{x["編號"]}', "name": _short_name(x)} for i, x in enumerate(xs[:50])]}]
    return page(f"{t}｜{NAME}", d, "/deals", body, ld, SITE + "/og-tomin104.jpg")
def learn_deals():
    xs = [x for x in deal_items() if has_cover(x)][:4]
    return ('<h2 class="sec">現在比附近實登便宜的法拍屋</h2><div class="grid">' + "".join(card(x) for x in xs) + '</div><p><a class="btn" href="/deals">看全部排行</a></p>') if xs else ""

def env_html(x):
    L = _loc_init()
    g = L["geo"].get(L["geocode"].query_addr(x))
    pts = L["H"].points((g[0], g[1])) if g and len(g) > 2 and g[2] == 2 else []
    has_map = x["編號"] in MAP_IDS
    if not pts and not has_map: return ""
    h = '<section class="box" id="loc"><h2>周邊環境</h2>'
    if pts: h += '<ul class="env">' + "".join(f"<li><b>{e(k)}</b><span>{e(t)}</span></li>" for k, t in pts) + "</ul>"
    if has_map: h += f'<p><a class="btn" href="/map?id={e(x["編號"])}">在「地圖找法拍」看周邊與附近法拍物件</a></p>'
    if pts or rp_html(x): h += f'<p class="note" style="text-align:left">{e(L["H"].DISCLAIMER)}</p>'
    return h + "</section>"

GATE_JS = ('<style>#gate{position:fixed;left:12px;right:12px;bottom:76px;max-width:420px;margin:0 auto;background:#fff;border:1px solid #d9d4c7;border-radius:12px;box-shadow:0 4px 18px rgba(0,0,0,.18);padding:12px 40px 12px 14px;z-index:30}'
           '#gate p{margin:0 0 8px}#gate .gx{position:absolute;right:6px;top:4px;border:0;background:none;font-size:24px;line-height:1;cursor:pointer;color:#666}@media(min-width:901px){#gate{bottom:20px;right:20px;left:auto;width:360px}}</style>'
           '<script>(function(){var g=document.getElementById("gate");if(!g)return;var d=new Date(Date.now()+8*3600e3).toISOString().slice(0,10),L;'
           'try{L=JSON.parse(localStorage.getItem("t104_seen")||"{}")}catch(e){L={}}if(L.d!==d)L={d:d,p:[]};if(L.p.indexOf(location.pathname)<0)L.p.push(location.pathname);'
           'try{localStorage.setItem("t104_seen",JSON.stringify(L))}catch(e){}if(L.p.length<3||L.x)return;'
           'function sh(){if(scrollY>document.body.scrollHeight*0.35){g.hidden=false;removeEventListener("scroll",sh)}}addEventListener("scroll",sh,{passive:true});'
           'g.querySelector(".gx").onclick=function(){g.hidden=true;L.x=1;try{localStorage.setItem("t104_seen",JSON.stringify(L))}catch(e){}}})()</script>')

D2CSS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;700;900&display=swap" rel="stylesheet" media="(min-width:900px)">'
    '<style>main{font-family:"Noto Sans TC",system-ui,sans-serif;line-height:1.7}main h1,main h2,main h3,.hero .price,.kst b{font-family:"Noto Sans TC",system-ui,sans-serif!important}.hero h1{font-size:21px;line-height:1.4;font-weight:900;letter-spacing:.3px}'
    '.gfull{margin:-16px -16px 0}.gfull .gal.sl{margin-top:0}.gfull .slt img{aspect-ratio:4/3;object-fit:contain;background:#111;width:100%;border-radius:0}''.gfull .sp,.gfull .sn{display:none!important}.gfull .sc{bottom:10px!important;right:10px!important;top:auto!important}'   # 12/05 Anna「海報跑版」：海報不裁切、拿掉左右箭頭（可滑動＋縮圖），不壓到照片上的按鈕'
    '.gth{display:flex;gap:6px;overflow-x:auto;padding:8px 0;scrollbar-width:none}.gth img{flex:0 0 68px;height:51px;object-fit:cover;border-radius:6px;opacity:.6;cursor:pointer}.gth img.on{opacity:1;outline:2px solid #1d3b53}'
    '.hero .price{font-size:34px;font-weight:900;color:#c62828;font-variant-numeric:tabular-nums}.hero .price s{font-size:14px;color:#9aa3ab;font-weight:400}'
    '.mo{margin:2px 0;font-size:15px}.mo b{color:#1d3b53;font-size:17px}.mo span{color:#5b6773;font-size:13px;margin-left:4px}.upd{margin:0 0 6px;color:#5b6773;font-size:13px}'
    '.acts2{margin:8px 0}.btn.ntf{display:inline-flex;align-items:center;min-height:44px;padding:0 14px;border-radius:999px;border:1.5px solid #05a14b;color:#05703a;background:#fff;font-weight:700;text-decoration:none}'
    '.jn{position:sticky;top:0;z-index:15;display:flex;gap:4px;overflow-x:auto;background:#fff;border-bottom:1px solid #e6e2d8;margin:0 -16px 10px;padding:6px 12px;scrollbar-width:none;transition:top .25s}'
    '.jn a{flex:0 0 auto;padding:6px 12px;border-radius:999px;font-size:14px;color:#1d3b53;text-decoration:none;background:#f3f1ea}.jn a.on{background:#1d3b53;color:#fff}'
    'section.box{scroll-margin-top:110px}.note.foot{font-size:12px;color:#5b6773;text-align:left}.intro p{font-size:14px;color:#5b6773}'
    '.gfull{position:relative}.ovl{position:absolute;left:0;right:0;top:0;z-index:5;display:flex;gap:10px;padding:12px}.ovl .sp2{flex:1}'
    '.ob{width:48px;height:48px;border-radius:50%;border:0;background:rgba(255,255,255,.92);color:#1b2733;font:700 17px/48px "Noto Sans TC",sans-serif;text-align:center;text-decoration:none;box-shadow:0 1px 6px rgba(0,0,0,.2);padding:0}'
    '.ob.bk2{font-size:26px;line-height:42px}.ob.hv.on,.db.hv.on{color:#e0245e}.hv.on svg{fill:#e0245e}.ob.pk.on{background:#1d3b53;color:#fff}'
    '.kst{display:grid;grid-template-columns:repeat(3,1fr);margin:10px 0 6px;border-top:1px solid #e6e2d8;border-bottom:1px solid #e6e2d8}.kst div{padding:8px 4px;text-align:center}.kst div+div{border-left:1px solid #e6e2d8}'
    '.kst b{display:block;font-size:19px;font-weight:900;color:#c62828;font-variant-numeric:tabular-nums}.kst span{font-size:12px;color:#5b6773}'
    '#pkbar{position:fixed;left:50%;transform:translateX(-50%);bottom:64px;z-index:36;background:#1d3b53;color:#fff;border-radius:999px;padding:10px 18px;font-weight:700;text-decoration:none;box-shadow:0 2px 10px rgba(0,0,0,.3)}#pkbar[hidden]{display:none}'
    '.dbar{position:fixed;left:0;right:0;top:0;z-index:40;display:flex;align-items:center;gap:10px;background:#fff;border-bottom:1px solid #e6e2d8;padding:6px 10px;height:56px}.dbar[hidden]{display:none}'
    '.dbar b{flex:1;font-size:16px;font-weight:900;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.db{min-width:48px;height:48px;border:0;background:none;font:700 16px "Noto Sans TC",sans-serif;color:#1b2733;text-decoration:none;display:inline-flex;align-items:center;justify-content:center;padding:0}.db{font-size:18px!important}.db.bk3{font-size:34px!important;font-weight:400}.db.on{color:#e0245e}.db.pk.on{color:#fff;background:#1d3b53;border-radius:8px}'
    '.hero .acts2 a.btn.ntf{color:#05703a!important;background:#fff!important;border:1.5px solid #05a14b!important}.hero .agb a{color:#1d3b53!important;background:#fff!important}.hero .mo a{color:#1a73e8!important;background:none!important;padding:0!important;border:0!important;display:inline!important;min-height:0!important;font-weight:700}'
    '.qch{display:flex;flex-wrap:wrap;gap:8px}.qc{display:inline-flex;align-items:center;min-height:44px;padding:0 14px;border-radius:999px;background:#f1f3f5;color:#1b2733;text-decoration:none;font-size:15px}.qc:before{content:"💬";margin-right:6px}'
    '.hsr{display:flex;gap:10px;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none}.hsr a{flex:0 0 42%;max-width:220px;scroll-snap-align:start;text-decoration:none;color:#1b2733}.hsr img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:8px;background:#eee}.hsr b{display:block;color:#c62828;font-size:18px;font-weight:900}.hsr span,.hsr small{display:block;font-size:13px;color:#5b6773}'
    '.mapb iframe{width:100%;height:220px;border:0;border-radius:10px;background:#eee}.mad{display:flex;justify-content:space-between;gap:8px;align-items:center;margin:8px 0}.mad a{color:#1a73e8;font-weight:700;text-decoration:none;white-space:nowrap}'
    '.agc{display:flex;gap:10px;align-items:center;border:1px solid #f0d9a0;background:#fffaf0;border-radius:12px;padding:10px;margin:10px 0}.agc img{border-radius:10px}.agt{flex:1;display:flex;flex-direction:column;font-size:13px;color:#5b6773}.agt b{font-size:16px;color:#1b2733}.agt .fee{color:#8a4710}'
    '.agb{display:flex;flex-direction:column;gap:6px}.agb a{font-size:13px;font-weight:700;color:#1d3b53;border:1px solid #1d3b53;border-radius:999px;padding:6px 10px;text-decoration:none;white-space:nowrap}'
    '.dcta{align-items:center}.dcta .who{display:flex;align-items:center;gap:6px;flex:1.3;min-width:0}.dcta .who img{border-radius:50%}.dcta .who span{display:flex;flex-direction:column;line-height:1.2;font-size:13px;color:#1b2733}.dcta .who small{color:#5b6773;font-size:11px}.dcta a{flex:1}'
    '@media(max-width:768px){body.dpg header.top{display:none}body.dpg .jn{top:56px!important}body.atop .jn{top:0!important}}'
    '@media(min-width:769px){.gfull{margin:0 0 12px}.gfull .slt img{border-radius:10px}}</style>'
    '<script>document.addEventListener("DOMContentLoaded",function(){var g=document.querySelector(".gfull .slt");if(g){var im=[].slice.call(g.querySelectorAll("img"));if(im.length>1){var t=document.querySelector(".gfull>.gth")||document.createElement("div");t.className="gth";'
    + ('im.forEach(function(x,i){var y=document.createElement("img");y.dataset.s=x.dataset.src||x.getAttribute("src")||"";y.alt="";y.loading="lazy";t.appendChild(y)});var tl=false;function TL(){if(tl)return;tl=true;[].forEach.call(t.children,function(y){if(y.dataset.s&&!y.getAttribute("src"))y.src=y.dataset.s})}["touchstart","pointerdown","wheel","keydown","scroll"].forEach(function(v){addEventListener(v,TL,{passive:true,once:true})});function T5(){[].slice.call(t.children,0,5).forEach(function(y){if(y.dataset.s&&!y.getAttribute("src"))y.src=y.dataset.s})}if(document.readyState==="complete")setTimeout(T5,1500);else addEventListener("load",function(){setTimeout(T5,1500)});' if LAZY_GAL else 'im.forEach(function(x,i){var y=document.createElement("img");if(document.readyState==="complete")y.src=x.src;else addEventListener("load",function(){setTimeout(function(){y.src=x.src},300)});y.alt="";y.loading="lazy";t.appendChild(y)});') + 't.onclick=function(e){[].forEach.call(t.children,function(y,i){var b=y.getBoundingClientRect();if(e.clientX>=b.left&&e.clientX<=b.right&&e.clientY>=b.top&&e.clientY<=b.bottom)g.scrollTo({left:i*g.clientWidth,behavior:"smooth"})})};g.parentNode.parentNode.appendChild(t);'
    'function on(){var k=Math.round(g.scrollLeft/g.clientWidth);[].forEach.call(t.children,function(y,j){y.classList.toggle("on",j===k)})}g.addEventListener("scroll",on,{passive:true});on()}}'
    'var ov=document.querySelector(".ovl");if(ov){var id=ov.dataset.id,G=function(k){try{return JSON.parse(localStorage.getItem(k)||"[]")}catch(e){return []}},P=function(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}};'
    'var hv=ov.querySelector(".hv"),pk=ov.querySelector(".pk"),bar=document.createElement("a");bar.id="pkbar";bar.href="/pk";document.body.appendChild(bar);'
    'var HV=document.querySelectorAll(".hv"),PK=document.querySelectorAll(".pk");'
    'function sync(){var f=G("fav104"),p=G("pk104"),fo=f.indexOf(id)>-1,po=p.indexOf(id)>-1;[].forEach.call(HV,function(b){b.classList.toggle("on",fo)});[].forEach.call(PK,function(b){b.classList.toggle("on",po)});bar.hidden=p.length<1;bar.textContent="比較 "+p.length+" 件 ›"}'
    '[].forEach.call(HV,function(b){b.onclick=function(){var f=G("fav104"),k=f.indexOf(id);k>-1?f.splice(k,1):f.push(id);P("fav104",f);sync()}});'
    '[].forEach.call(PK,function(b){b.onclick=function(){var p=G("pk104"),k=p.indexOf(id);if(k>-1)p.splice(k,1);else{if(p.length>=4)p.shift();p.push(id)}P("pk104",p);sync()}});sync();'
    '[].forEach.call(document.querySelectorAll(".bk2,.bk3"),function(b){b.onclick=function(){var r=document.referrer;if(r&&r.indexOf(location.host)>-1&&history.length>1){history.back();return false}var c=document.querySelectorAll("nav.bc a");location.href=c.length?c[c.length-1].href:"/";return false}});'
    'ov.querySelector(".bk2").onclick2=function(){var r=document.referrer;if(r&&r.indexOf(location.host)>-1&&history.length>1){history.back();return false}var b=document.querySelectorAll("nav.bc a");location.href=b.length?b[b.length-1].href:"/";return false};'
    'var gf=document.querySelector(".gfull"),db=document.getElementById("dbar");if(matchMedia("(max-width:768px)").matches){document.body.classList.add("dpg");var at=function(){var t=scrollY<gf.offsetHeight-60;document.body.classList.toggle("atop",t);if(db)db.hidden=t};addEventListener("scroll",at,{passive:true});at()}}'
    'var jn=document.getElementById("jn"),hd=document.querySelector("header.top");if(jn&&hd){var f=function(){jn.style.top=(hd.classList.contains("hd-hide")?0:hd.offsetHeight)+"px"};addEventListener("scroll",f,{passive:true});f();'
    '[].forEach.call(jn.querySelectorAll("a"),function(a){if(!document.querySelector(a.getAttribute("href")))a.remove()})}});</script>')
DCSS = ('<style>.prw{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.shb{min-height:40px;padding:0 14px;border:1.5px solid #1d3b53;border-radius:999px;background:#fff;color:#1d3b53;font-weight:700;font-size:15px}#shm{position:fixed;inset:0;z-index:70;background:rgba(0,0,0,.4);display:flex;align-items:flex-end;justify-content:center}#shm[hidden]{display:none}#shm .shp{background:#fff;width:100%;max-width:420px;border-radius:14px 14px 0 0;padding:16px;display:flex;flex-direction:column;gap:8px}#shm .shp>*{min-height:46px;border-radius:8px;border:1px solid #c9c2b2;background:#fff;font-size:16px;display:flex;align-items:center;justify-content:center;text-decoration:none;color:#1d3b53}#shm b{border:0;min-height:auto;font-size:17px}.fsh{position:fixed;right:12px;bottom:64px;z-index:35;width:48px;height:48px;border-radius:50%;border:0;background:#1d3b53;color:#fff;font-size:13px;font-weight:700;box-shadow:0 2px 8px rgba(0,0,0,.25)}.pinfo{margin:6px 0 4px}.pinfo td:first-child{width:7em;color:#666}.pct{font-size:14px;margin:6px 0 10px}.pct a{font-weight:600}.hero .sub{color:#555;margin:0 0 6px}.sl{position:relative;margin-top:12px}.gal.sl{display:block}'
        '.slt{display:flex;overflow-x:auto;scroll-behavior:smooth;scroll-snap-type:x mandatory;scrollbar-width:none;border-radius:8px;background:#e8eef2}.slt::-webkit-scrollbar{display:none}'
        '.gal.sl .slt img,.gal.sl .slt img:first-child{flex:0 0 100%;width:100%;height:auto;aspect-ratio:4/3;max-height:560px;object-fit:cover;scroll-snap-align:center;border-radius:0;display:block;grid-column:auto}'
        '.sl button{position:absolute;top:50%;transform:translateY(-50%);width:40px;height:40px;border-radius:50%;border:0;background:rgba(255,255,255,.9);font-size:26px;line-height:1;cursor:pointer;box-shadow:0 1px 4px rgba(0,0,0,.25);color:#1d3b53}'
        '.sl .sp{left:8px}.sl .sn{right:8px}.sl .sc{position:absolute;right:10px;bottom:10px;background:rgba(0,0,0,.55);color:#fff;font-size:13px;padding:2px 9px;border-radius:10px}'
        '#key .pb{margin:0;border:0;padding:0;background:none}.rpb{margin-top:12px;padding-top:12px;border-top:1px solid #eee}.rpb h3,#key h3{font-size:16px;margin:0 0 6px}'
        'ul.env{list-style:none;padding:0;margin:0 0 10px}ul.env li{display:flex;gap:10px;padding:7px 0;border-bottom:1px solid #f0eee8}ul.env b{flex:0 0 5.5em;color:#1d3b53}'
        'details.fold>summary{cursor:pointer;color:#1d3b53;font-weight:600;padding:6px 0}details.fold[open]>summary{margin-bottom:8px}'
        '.hq{background:#f6f4ef;border-radius:8px;padding:10px 12px;margin:0 0 10px}'
        '.grid.hs{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;gap:12px;padding-bottom:6px}.grid.hs .card{flex:0 0 78%;max-width:300px;scroll-snap-align:start}</style>')
SL_JS = ('<script>document.querySelectorAll(".sl").forEach(function(s){var t=s.querySelector(".slt"),c=s.querySelector(".sc"),p=s.querySelector(".sp"),n=s.querySelector(".sn");if(!t)return;'
         'function u(){var k=t.children.length;if(Date.now()-lock<700&&k>1)return;var i=Math.min(k,Math.round(t.scrollLeft/(t.clientWidth||1))+1);cur=i-1;if(c)c.textContent=i+" / "+k;if(k<2){if(p)p.remove();if(n)n.remove();if(c)c.remove()}}'
         't.addEventListener("scroll",u,{passive:true});var cur=0,lock=0;function go(d){var w=t.clientWidth||1,k=t.children.length;cur=(cur+d+k)%k;lock=Date.now();t.scrollLeft=cur*w;if(c)c.textContent=(cur+1)+" / "+k}if(p)p.onclick=function(){go(-1)};if(n)n.onclick=function(){go(1)};u()})</script>')

# 2026-12-16 使用者：每天把法院公告存檔。物件頁的拍賣紀錄改用存檔（court_archive.py site 產生），每一拍的日期、底價、結果都列出來
try: COURT_H = json.load(open("data/court_history.json", encoding="utf-8"))
except (FileNotFoundError, ValueError): COURT_H = {"items": {}}
def hist_rows(x):
    h = COURT_H["items"].get(x["編號"]) or []
    if not h: return ""
    t = datetime.date.today(); rows = []
    def _dk(t):
        try: y, m, dd = map(int, t[1].split('/')); return (y, m, dd)
        except Exception: return (0, 0, 0)
    def _rn(t):
        m = re.search(r"\d+", t[0]); return int(m.group()) if m else (3.5 if t[0] == "公告應買" else 0)
    h = sorted(h, key=lambda t: (_rn(t), _dk(t)), reverse=True)   # 12/23 依拍次排（新的在上）
    for i, (n, d, p, r, _s) in enumerate(h):
        _hi = [t for t in h[:i] if _rn(t) > _rn((n, d))]
        if _hi:   # 12/23 漏洞：舊紀錄的日期比後面拍次還晚（珍珠觀邸第3拍 116/2/26 在第4拍 116/1/6 之後）→ 日期不顯示，結果寫進入下一拍
            if _dk((n, d)) > min(_dk(t) for t in _hi): d = ""
            if not r: r = "未拍定（進入下一拍）"
        if not d:
            rows.append(f"<tr><td>{e(n)}</td><td>—</td><td>{p:,g} 萬</td><td>{e(r)}</td></tr>"); continue
        y, m, dd = map(int, d.split("/")); past = datetime.date(y + 1911, m, dd) < t
        if not past and r == "未拍定" and n != "公告應買": r = "即將開標"   # 12/23 漏洞：還沒開標卻寫未拍定
        r = r or ("應買中" if n == "公告應買" and past else "等結果" if past else "即將開標" if n != "公告應買" else "即將開始")
        if is_flow(x) and r == "等結果": r = "流標"
        rows.append(f"<tr><td>{e(n)}</td><td>{e(d)}{' 起' if n == '公告應買' else ''}</td><td>{p:,g} 萬</td><td>{e(r)}</td></tr>")
    s0 = COURT_H.get("since", ""); s0 = f"{int(s0[:4]) - 1911}/{int(s0[4:6])}/{int(s0[6:])}" if s0 else ""
    return ('<section class="box"><h2>歷次拍賣紀錄</h2><table class="hist"><tr><th>場次</th><th>日期</th><th>底價</th><th>結果</th></tr>' + "".join(rows)
            + f'</table><p class="note" style="text-align:left">{s0} 起每天存檔司法院與金服公告，更早的場次是本站原有紀錄，可能不完整。「未拍定」表示之後又排了下一場。實際以法院公告為準。</p></section>')

# ---------- 2026-12-23 Anna 確認「大字方塊版」模板：三格重點表、拍賣進度、功能圖示、教學鍵、附註、上一案／下一案 ----------
TPL_CSS = ('<style>.g3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));border:1px solid #9fcf8c;margin:10px 0 0}.g3>div{border-right:1px solid #9fcf8c;text-align:center;display:flex;flex-direction:column}.g3>div:nth-child(3n){border-right:0}'
           '.g3 .l{background:#dcf5d3;color:#123;font-size:17px;padding:6px 2px;border-bottom:1px solid #9fcf8c}.g3 .v{background:#f1f1ef;padding:8px 2px;font-size:21px;font-weight:700;line-height:1.35}.g3 .r{color:#d81b1b}.g3 .bl{color:#0b3fa8}.g3+.g3{border-top:0;margin-top:0}'
           '.cdb{display:inline-block;background:#d81b1b;color:#fff!important;font-weight:900;font-size:18px;padding:2px 12px;border-radius:6px;margin:6px 0 0}.cdb:empty{display:none}'
           '.stp{display:flex;margin:10px 0 0}.stp div{flex:1;text-align:center;font-size:16px;line-height:1.4;padding:6px 2px;background:#e3e3e0;color:#555;border-right:2px solid #fff}.stp div.dn{background:#c9c9c4;color:#333}.stp div.now{background:#d81b1b;color:#fff;font-weight:900}'
           '.icg{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin:12px 0 0}.icg a{display:flex;flex-direction:column;align-items:center;gap:2px;background:#fff;border:1px solid #9fcf8c;border-radius:10px;padding:10px 2px;text-decoration:none;color:#123;font-size:17px;font-weight:700}.icg svg{width:34px;height:34px}'
           '.tip{margin:12px 0 0;background:#fff6d8;border:2px solid #e0b100;padding:8px 12px;border-radius:8px}.tip b{font-size:19px}.tip ul{margin:2px 0 0;padding-left:1.2em}'
           '.box.hero{display:block}.box.hero>*{max-width:100%}.tgd{margin:0 0 10px;background:#fffbe0;border:2px solid #e0b100;border-radius:10px;padding:8px 10px;font-size:18px}.tgd .tb{margin-top:6px;display:flex;gap:8px}.tgd button{font:inherit;font-size:17px;border-radius:8px;padding:6px 14px;border:1px solid #999;background:#fff;min-height:44px}.tgd button.go{background:#0f5a3a;color:#fff;border:0}.tgd ol{margin:8px 0 0;padding-left:1.3em}'
           '.pn{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;margin:14px 0 0}.pn a,.pn button{text-align:center;background:#e9e9e6;border:1px solid #bbb;border-radius:8px;padding:10px 2px;font:inherit;font-size:17px;font-weight:700;color:#123;text-decoration:none;min-height:48px;cursor:pointer}.pn .hv.on{color:#e0245e}.pn span{visibility:hidden}</style>')
TPL_JS = ('<script>(function(){var g=document.getElementById("tgd");if(!g)return;try{if(localStorage.getItem("tg_no")){g.remove();return}}catch(e){}'
          'g.querySelector(".go").addEventListener("click",function(){g.querySelector("ol").hidden=false;this.remove()});'
          'g.querySelector(".no").addEventListener("click",function(){g.remove();try{localStorage.setItem("tg_no","1")}catch(e){}})})();'
          '(function(){var p=document.querySelector(".cdb[data-open]");if(!p)return;var n=Math.ceil((new Date(p.dataset.open+"T00:00:00+08:00")-Date.now())/864e5);'
          'p.textContent=n>1?"剩 "+n+" 天開標":n===1?"明天開標":n===0?"今天開標":""})();</script>')
TPL_ICON = {"rec": '<path d="M4 20h10M7 16l9-9M12 4l8 8"/>', "note": '<path d="M6 3h9l4 4v14H6z"/><path d="M9 11h7M9 15h7"/>', "rp": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
            "size": '<path d="M3 17L17 3l4 4L7 21z"/><path d="M7 13l2 2M10 10l2 2M13 7l2 2"/>', "map": '<path d="M12 21s-7-6-7-11a7 7 0 0114 0c0 5-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>', "calc": '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 7h8M8 12h2M12 12h2M16 12h0M8 16h2M12 16h2"/>'}
def tpl_icons(items):
    return '<div class="icg">' + "".join(f'<a href="{u}"><svg viewBox="0 0 24 24" fill="none" stroke="#0f5a3a" stroke-width="2" aria-hidden="true">{TPL_ICON[k]}</svg><span>{t}</span></a>' for k, t, u in items) + "</div>"
def tpl_round(x):
    r = (x.get("資訊") or {}).get("拍次", "")
    return int(r) if r.isdigit() else 4 if "最後" in r else 0
def tpl_steps(x, price_txt):
    r = tpl_round(x)
    if not r and not is_ying(x): return ""
    st = ["第一拍", "第二拍", "第三拍", "公告應買", "第四拍"] if is_ying(x) or r >= 4 else ["第一拍", "第二拍", "第三拍"]
    cur = 3 if is_ying(x) else (4 if r >= 4 else r - 1)
    return '<div class="stp">' + "".join(f'<div class="{"now" if i == cur else "dn" if i < cur else ""}">{t}' + (f'<br>{e(price_txt)}' if i == cur and price_txt else "") + "</div>" for i, t in enumerate(st)) + "</div>"
_NBR = {}
def tpl_nbr(x):
    a = area_of(x)
    if a not in _NBR: _NBR[a] = [y["編號"] for y in sorted([y for y in ITEMS if area_of(y) == a and live(y)], key=date_key)]
    L = _NBR[a]
    if x["編號"] not in L: return None, None
    i = L.index(x["編號"])
    return (L[i - 1] if i > 0 else None), (L[i + 1] if i + 1 < len(L) else None)
TPL_TIP = '<div class="tip"><b>附註</b><ul><li>看中了，可以先問我們</li><li>拍次越後面，不一定越便宜，也可能先被別人標走</li><li>開標前先問清楚，才不會錯過好房</li></ul></div>'
TPL_GUIDE = ('<div class="tgd" id="tgd"><b>第一次來？</b>30 秒看懂這頁<ol hidden><li>先看三格：開標日、拍次、屋齡</li><li>紅色是底價，下面是坪數和每坪多少</li><li>點圖示，直接跳到想看的資料</li><li>有興趣，按綠色按鈕「請幫我確認這案的點交與投標準備」，我們先幫你看公告</li></ol>'
             '<div class="tb"><button type="button" class="go">帶我看</button><button type="button" class="no">不需要</button></div></div>')

def detail_page(x):
    inf = dict(x.get("資訊", {}))
    notes, sched = inf.pop("筆錄", ""), inf.pop("拍賣紀錄", "")
    ph_all = photos(x); ph = real_first(live_photos(ph_all))
    _cc = [u for u in live_photos(card_photos(x)) if u not in NOT_REAL]   # 2026-12-22：物件頁第一張＝卡片封面＝分享圖，三處一致
    if _cc and _cc[0] in ph and ph[0] != _cc[0]: ph = [_cc[0]] + [u for u in ph if u != _cc[0]]
    if ph_all and not ph: PHOTO_DEAD.append({"編號": x["編號"], "地址": x["地址"], "區域": x.get("區域", ""), "拍次": inf.get("拍次", ""), "開標日期": inf.get("開標日期", ""), "照片數": len(ph_all)})
    area = area_of(x)
    addr = inf.get("完整地址") or x["地址"]
    comm = community_of(x)
    # 2026-11-19：拿掉每頁都一樣的「凶宅點交查證」（770 頁同一句像套版關鍵字）；標題只放社區名＋法拍屋＋地址
    # 2026-11-17 Anna：免費曝光先做。標題、H1、內文都要有「社區名＋法拍屋＋區＋路名」，搜社區名才找得到
    dist, rd = (area[2:] or area), _road(x)
    loc = addr if dist in addr else f"{dist}{rd}｜{addr}"
    full_title = (f'{comm}法拍屋｜{loc}｜{NAME}' if comm else f'{loc}法拍屋｜{x["類型"]}｜{NAME}')
    h1 = f"{comm}法拍屋｜{loc}" if comm else f"{addr}法拍屋"   # 2026-12-01：有社區名的 H1 跟標題一致＝社區名法拍屋｜地址
    # 2026-12-24 單案案名覆寫（data/title_override.json）：保留「社區名＋法拍屋＋區」（11/17、12/01 規則），後面接核對過的特色＋門牌
    _ov = TITLE_OV.get(x["編號"])
    if _ov:
        _feat = re.sub(r"^【[^】]*】", "", _ov).strip("｜ ")
        h1 = (f"{comm}法拍屋｜" if comm else "") + (f"{dist}｜" if dist not in _feat else "") + _feat + ("" if comm else "｜法拍屋")
        full_title = f"{h1}｜{NAME}"
    if PAGE_OV.get(x["編號"], {}).get("h1"): h1 = PAGE_OV[x["編號"]]["h1"]; full_title = f"{h1}｜{NAME}"
    if is_stop(x): h1 = "（停拍）" + h1; full_title = "（停拍）" + full_title   # 12/25 使用者：停拍照 fapai-listing 規則留在線上，標「（停拍）」、拿掉開標日（591 除外）
    lead = ((f"{comm}法拍屋，位於{dist}{rd}" if comm else f"{dist}{rd}法拍屋") + f"，門牌 {addr}，{x['類型']}"
            + (f"，公告應買，{ying_end(x)}" if is_ying(x) else "") + (f"，第{inf['拍次']}拍" if inf.get("拍次") else "") + (f"，開標日期 {inf['開標日期']}" if inf.get("開標日期") and not is_stop(x) else "，目前停拍，等法院新公告" if is_stop(x) else "")
            + "。以下整理法院公告的拍賣紀錄、筆錄與點交情形，實際內容以法院公告為準。") if (comm or rd) else ""
    _dv = deliver_of(x)
    vline = ((f"點交情形：{_dv}。" if _dv in ("點交", "不點交") else ""))
    # 12/08 搜尋結果摘要：價格、便宜多少、拍次日期放最前面（原本第一句是「未記載非自然死亡事項」，客人看到就不點）
    desc = ((f'{comm}法拍屋，' if comm else "") + f'{addr}，{x["類型"]}{x["格局坪數"]}，' + (f'第四拍流標（底價 {x["_flow"]}）。' if x.get("_last4") else f'下一拍預估 {x["_flow"]}。' if is_flow(x) else f'底價 {re.sub("^售", "", x["價格"])}。') + (f'比附近實登便宜約 {deal_of(x):,} 萬。' if deal_of(x) >= 50 else "")
            + (f'案號{inf["案號"]}，' if inf.get("案號") else "") + (f'第{inf["拍次"]}拍，' if inf.get("拍次") else "")
            + (f"公告應買，{ying_end(x)}。" if is_ying(x) else "") + (f'開標日期{inf["開標日期"]}。' if inf.get("開標日期") else "") + vline + HAUNT_TXT.get(haunt_status(x)[0], "") + "提供代標、產權調查、貸款諮詢。")
    if PAGE_OV.get(x["編號"], {}).get("desc_head"):
        _h0 = (f'{comm}法拍屋，' if comm else "") + f'{addr}，{x["類型"]}{x["格局坪數"]}，'
        desc = PAGE_OV[x["編號"]]["desc_head"] + (desc[len(_h0):] if desc.startswith(_h0) else desc)
    if SEO_P0:   # 12/28 第 25 項：預估價寫明「站方預估，非法院公告」；坪數待核實的不寫進摘要
        if is_flow(x) and x.get("_ying3"): desc = desc.replace(f'下一拍預估 {x["_flow"]}。', f'第{inf.get("拍次", "")}拍底價 {x["_flow"]} 已流標，可能公告應買，實際依法院公告。', 1)
        elif is_flow(x) and not x.get("_last4"): desc = desc.replace(f'下一拍預估 {x["_flow"]}。', f'第{inf.get("拍次", "")}拍已流標，下一拍站方預估約 {x["_flow"]}（非法院公告）。', 1)
        if not re.search(r"\d", x.get("格局坪數") or ""): desc = desc.replace(f'{x["類型"]}{x["格局坪數"]}，', f'{x["類型"]}，', 1)
    _gv = VIDEOS.get(x["編號"], [])[:1]   # 12/23 Anna「有的影片都要放在照片欄首頁，如 591」：影片當照片區第一張，按了才載入
    _gvh = "".join(f'<a class="yt slv" href="https://www.youtube.com/watch?v={e(v)}" data-yt="{e(v)}" title="{e(t)}" target="_blank" rel="noopener"><img fetchpriority=high src="https://i.ytimg.com/vi/{e(v)}/hqdefault.jpg" alt="{e(addr)} 影片：{e(t)}"><span></span><b class="slvb">▶ 影片</b></a>' for v, t in _gv)
    gal = ('<div class="gal sl"><div class="slt">' + _gvh + "".join(f'<img {"fetchpriority=\"high\" " if i==0 and not _gv else "loading=lazy "}{"data-src" if i >= 2 and LAZY_GAL else "src"}="{e(cover_src(u) if i==0 else u)}"{(" data-full=" + chr(34) + e(u) + chr(34)) if i==0 and cover_src(u)!=u else ""} alt="{e((comm + " ") if comm else "")}{e(addr)} 法拍屋照片{i+1}" onerror="{e(GAL_FB)}">' for i, u in enumerate(ph)) + '</div>' + ('<button type="button" class="sp" aria-label="上一張">‹</button><button type="button" class="sn" aria-label="下一張">›</button><span class="sc">1 / %d</span>' % (len(ph) + len(_gv)) if len(ph) + len(_gv) > 1 else "") + "</div>" + (YT_JS + YT_CSS + '<style>.slt>.slv{flex:0 0 100%;scroll-snap-align:center;aspect-ratio:4/3;max-height:560px;border-radius:0;position:relative}.slvb{position:absolute;left:10px;bottom:10px;background:#e62117;color:#fff;font-size:16px;padding:4px 10px;border-radius:6px}.slt>iframe{flex:0 0 100%;aspect-ratio:4/3!important;max-height:560px;border-radius:0!important}</style>' if _gv else "")) if (ph or _gv) else '<div class="gal"><div class="noimg" style="height:210px;width:100%;border-radius:0;padding-top:40px;box-sizing:border-box">實拍照整理中，歡迎 LINE@ 詢問</div></div>'   # 12/08 沒照片的物件也要有返回、收藏、底部聯絡列
    if ph and _is_street(ph[0]): gal += '<p class="note" style="text-align:left">目前只有附近街景照片，非本戶實拍，僅供參考。</p>'   # 2026-12-05
    if SITE_NOTES.get(x["編號"], {}).get("gal"): gal += f'<p class="note" style="text-align:left">{e(SITE_NOTES[x["編號"]]["gal"])}</p>'
    pr = (f'<s>{e(x["原價"])}</s>' if x["原價"] else "") + e(re.sub("^售", "公告應買價 " if is_ying(x) else "底價 ", x["價格"]))   # 12/23 GPT：不寫籠統的「售」
    if is_flow(x) and x.get("_last4"):
        pr = (f'第四拍（最後一拍）流標<small style="display:block;font-size:16px;font-weight:400;line-height:1.6">（第四拍底價 {e(x["_flow"])} 流標；後續依法院公告為準）</small>')
    elif is_flow(x) and x.get("_ying3"):
        pr = (f'第三拍流標，可能進入公告應買 {e(x["_flow"])}<small style="display:block;font-size:14px;font-weight:400;line-height:1.6">（第三拍流標後通常先公告應買，以第三拍底價承買；應買期間與條件尚未公告，實際依法院公告為準）</small>')
    elif is_flow(x):
        pr = (f'下一拍預估 {e(x["_flow"])}<small style="display:block;font-size:14px;font-weight:400;line-height:1.6">（第{e(inf.get("拍次", ""))}拍底價 {e(re.sub("^售", "", x["價格"]))} 流標，八折估算；下一拍日期與底價尚未公告，實際依法院公告為準）</small>')
    if x.get("狀態") == "開標結果待法院公告":   # 2026-12-25 Anna（明日學 HW198567）：開標日過了不可看起來還在刊登
        _od = re.findall(r"\d+", inf.get("上次開標日期") or inf.get("開標日期") or "")
        pr += f'<small style="display:block;font-size:17px;font-weight:700;line-height:1.6;color:#b3261e">已於 {int(_od[1]):02d}/{int(_od[2]):02d} 開標，結果待法院公告</small>' if len(_od) >= 3 else '<small style="display:block;font-size:17px;font-weight:700;line-height:1.6;color:#b3261e">已開標，結果待法院公告</small>'
    _sn = SITE_NOTES.get(x["編號"], {})
    if _sn.get("price") and _sn.get("when", "") in (inf.get("銷售狀態") or "") + x.get("狀態", ""): pr += f'<small style="display:block;font-size:16px;font-weight:400;line-height:1.6;color:#b3261e">{e(SITE_NOTES[x["編號"]]["price"])}</small>'
    # 2026-12-05 Anna「他網站很清楚，我們的也是要這樣的規格」：價格區學華先生頁版面（前次底價劃線→本拍價、案號、類型、總登記坪數、每坪單價、地址＋聯絡），只用透明房訊資料，沒有的不寫
    try: _pv = int(x.get("降價前") or 0) / 10000
    except ValueError: _pv = 0
    if _pv and price_num(x["價格"]) and price_num(x["價格"]) <= _pv * 10000 * 0.95 and not x["原價"] and not is_flow(x):
        pr = f'<s>前次底價 {_pv:,.0f}萬</s>' + pr
    _fl = re.search(r"(\d+)樓(?:之\d+|-\d+)?$", addr) or None
    _fl2 = re.search(r"(\d+)層樓$", addr)
    floor_txt = (_fl.group(1) + "樓") if _fl else (f"共 {_fl2.group(1)} 層" if _fl2 else "")
    pinfo = kv([("案號", inf.get("案號")), ("類型", x["類型"]), ("地址", addr)]).replace("<table>", '<table class="pinfo">', 1)
    # 12/05 Anna 傳 591「經紀業名稱」與經紀人卡片：廣告要寫公司名；代標收費一律寫「2% 起，實際依案件報價」
    pcontact = ('<div class="agc"><img src="/home/assets/pitt_anna.webp" alt="Pitt &amp; Anna" width="56" height="56"><div class="agt"><b>林小姐 Anna／黃先生 Pitt</b>'
                '<span>經紀業：財欣不動產管理顧問有限公司</span><span class="fee">代標收取服務費（2% 起，實際依案件報價）</span></div>'
                '<div class="agb"><a href="tel:0986678928">Anna 打電話</a><a href="tel:0918313888">Pitt 打電話</a></div></div>')
    tags = f'<span class="tag">{e(st_label(x))}</span>' + (f'<span class="tag">第{e(inf["拍次"])}拍</span>' if inf.get("拍次") else "") + (f'<span class="tag">開標 {e(inf["開標日期"])}</span>' if inf.get("開標日期") and not is_stop(x) else "")
    top = kv([("土地每坪單價", land_unit(x)), ("案名", x["地址"] if x["地址"] != addr else ""), ("地區", re.sub(r"-0房$", "", x["區域"])), ("物件編號", x["編號"])])
    det = kv([(k, (floor_txt or inf.get(k)) if k == "所在樓層" else (f'第{inf.get(k)}拍' if k == "拍次" and inf.get(k, "").isdigit() else inf.get(k))) for k in DETAIL_KEYS if k not in ("是否凶宅", "拍次", "開標日期", "屋齡", "銷售狀態")])   # 12/23 這四項已在首屏三格表
    size = kv([(k, (inf.get(k) + "坪") if inf.get(k) and re.fullmatch(r"[\d.]+", inf.get(k)) else inf.get(k)) for k in SIZE_KEYS])
    # 2026-11-29：權狀（總登記）坪數和法院公告坪數不同時，寫清楚差在哪，不讓客人看到兩個數字對不起來
    try:
        _t = float(re.match(r"[\d.]+", inf.get("總登記坪數") or "").group()); _a = float(re.match(r"[\d.]+", inf.get("公告坪數") or "").group())
    except (AttributeError, ValueError): _t = _a = 0
    if _t and _a and abs(_a - _t) >= 0.05:
        _x = inf.get("未登記增建")
        size += (f'<p class="note" style="text-align:left">權狀登記 {_t:g} 坪；法院公告坪數 {_a:g} 坪' +
                 (f'，多出的部分是法院公告列出的未保存登記增建約 {e(_x)} 坪（未登記，不能視為合法面積）' if _x and _a > _t else '，兩者計算範圍不同（例如是否含增建、公設）') +
                 '。每坪單價以權狀登記坪數計算，實際以法院公告為準。</p>')
    _cg = car_gap({**inf, "筆錄": notes})
    if _cg:
        size += (f'<p class="note" style="text-align:left">總登記 {e(inf.get("總登記坪數"))} 比主建物＋附屬＋公設多 {_cg:g} 坪，'
                 '依法院筆錄可能是車位坪數，每坪單價以總登記坪數計算（含車位），車位實際情形以法院公告為準。</p>')
    srows = ""
    if sched:
        rows = []
        for ln in sched.split("\n"):
            m = re.match(r"(第.{1,2}拍)\s*([\d/]+)?\s*底標價[：:]\s*(.+)", ln)
            _v = m.group(3) if m else ""
            if m and not rows and m.group(1) == f'第{inf.get("拍次", "")}拍':
                _a, _b = re.search(r"[\d.]+", _v), re.search(r"[\d.]+", x["價格"])
                if _a and _b and abs(float(_a.group()) - float(_b.group())) < 1: _v = re.sub(r"^售", "", x["價格"]).replace("萬", " 萬")
            rows.append(f"<tr><td>{e(m.group(1))}</td><td>{e(m.group(2) or '')}</td><td>{e(_v)}</td></tr>" if m else f'<tr><td colspan="3">{e(ln)}</td></tr>')
        srows = '<section class="box"><h2>拍賣紀錄（拍次／拍賣日期／底標價）</h2><table><tr><th>拍次</th><th>日期（月/日）</th><th>底標價</th></tr>' + "".join(rows) + "</table></section>"
    _hs = hist_rows(x)
    if _hs: srows = _hs
    nsec = f'<section class="box"><h2>法院筆錄</h2><div class="notes nrd">{notes_html(notes)}</div></section>' if notes else ""
    sim = related_box(x, comm, area)
    cc = city_of(x)
    _sub = ""   # 12/05 Anna：H1 下面又一行幾乎一樣的案名，拿掉
    _cd = countdown(x)
    # 2026-12-07 學 OSE 引導：先問客人心裡的問題（依這件公告的點交欄、底價），點了跳到答案，最後只請他傳案名
    _dj = deliver_of({"資訊": {"筆錄": notes}}); _p0 = re.sub(r"^售", "", x["價格"])
    _q1 = {"不點交": "公告寫不點交，裡面的人怎麼處理？", "點交": "公告寫點交，有沒有例外？"}.get(_dj, "" if not notes else "公告寫部分點交，哪些地方不點交？" if re.search(r"點交情形→[^●]*部[分份]", notes) else "公告點交欄寫「詳如備註」，到底點不點交？" if re.search(r"點交情形→[^●]*(備註|使用情形)", notes) else "這間到底點不點交？")
    _qs = ([("點交", _q1, "#key" if "點交" in plain_box(x) else "#notes")] if _q1 else []) + [("資金", "要準備多少自備款？", "#tools")] + ([("出價", f"底價 {_p0}，附近最近標多少？", "/results" + (f"?c={urllib.parse.quote(area_of(x)[:2])}" if area_of(x)[:2] in ("台北", "新北", "桃園", "台中") else ""))] if area_of(x)[:2] in ("台北", "新北", "桃園", "台中") else [])
    _cdq = ("<style>.aq{border:1px solid #cfe9d8;background:#f1faf4;border-radius:12px;padding:14px;margin:14px 0}.aq h2{font-size:18px!important;margin:0 0 6px!important;padding:0!important;border:0!important}.aq h2:before{display:none}.aq .aqi{background:none!important;display:flex;align-items:center;gap:10px;min-height:48px;border-top:1px solid #d7eadd;color:#18354b;text-decoration:none;font-weight:700;font-size:16px;line-height:1.5}.aq .aqi span{flex:0 0 auto;background:#18354b;color:#fff;border-radius:6px;padding:1px 8px;font-size:14px}.aq .aqi:after{content:'›';margin-left:auto;font-size:22px}.aq .st{margin:10px 0;font-size:15px;line-height:1.7;color:#3a4c58}.aq .btn{margin:0;width:100%;text-align:center;border-radius:999px;font-weight:700}</style>"
            '<div class="aq"><h2>這間，你可能想先問</h2>' + "".join(f'<a class="aqi" href="{u}"><span>{t}</span>{e(h)}</a>' for t, h, u in _qs) + f'<p class="st">傳案名 → 我們回你風險重點 → 你再決定要不要{"承買" if is_ying(x) else "標"}</p>'
            + "</div>"
            + "<style>" + CB_CSS + "</style>" + callback_form(_short_name(x)) + CB_JS) if live(x) else (   # 12/23 GPT 第 1、2 項：每案自己的問法＋回電表單
            '<div class="aq"><h2>這間，你可能想先問</h2><p class="st">等法院下一次公告前，可以先請我們看這案的公告與點交條件</p>'
            + "</div>"
            + "<style>" + CB_CSS + "</style>" + callback_form(_short_name(x)) + CB_JS)   # 12/23 營運總管：大學劍橋這類等下次公告的也要有
    if _cd and inf.get("開標日期"): tags = tags.replace(f'<span class="tag">開標 {e(inf["開標日期"])}</span>', "")
    _hs = haunt_status(x)[0]
    _key = plain_box(x) + rp_html(x)
    _faq = item_faq(x)
    _ck = check_box(x)
    _m = _ck.find('<ul class="myth"')
    _m = _ck.find("</ul>", _m) + 5 if _m >= 0 else _ck.find("</p>", _ck.find('class="ckt"')) + 4 if 'class="ckt"' in _ck else -1
    if _ck and _m > 4 and _ck.rstrip().endswith("</section>"):
        _ck = _ck[:_m] + '<details class="fold"><summary>看完整健檢燈號與出價前要查的事</summary>' + _ck.rstrip()[_m:-10] + "</details></section>"
    sim = sim.replace('<div class="grid">', '<div class="grid hs">', 1)
    _dn = area_of(x)
    _sb = '<p class="subp">' + line_btn(f"訂閱{_dn}新案", f"訂閱 {_dn}", "sub") + "</p>"
    sim = re.sub(r"<h2>附近與相似物件[^<]*</h2>", lambda m: m.group(0), sim, count=1)   # 12/23 拿掉重複的訂閱鈕
    _gate = ('<div id="gate" hidden><button type="button" class="gx" aria-label="關閉">×</button><p><b>想看更多好案？</b>加 LINE@ 訂閱這區新案</p>'
             + line_btn(f"訂閱{_dn}新案", f"訂閱 {_dn}", "gate") + "</div>")
    sim = re.sub(r"<h2>附近與相似物件（[^<]*）</h2>", "<h2>附近與相似物件</h2>", sim)
    # 2026-12-05 Anna「先圖、有設計感、資訊不要重複」＋學 591：大照片在最上面→標題→價格（參考月付、更新時間、降價流標通知）→快速導覽→重點…；麵包屑移到頁尾前（結構化資料不變）
    _bc = f'<nav class="bc"><a href="/">首頁</a> › ' + (f'<a href="/{cc[0]}">{e(cc[3])}</a> › ' if cc else "") + f'<a href="/area/{slug(area)}">{e(area)}法拍屋</a> › {e(x["類型"])}</nav>'
    _pn = price_num(x["價格"]); _mo = ""
    if _pn and not is_flow(x):
        _L = _pn * 0.8; _r = 0.025 / 12; _n = 360
        _mo = f'<p class="mo">參考月付 <b>{_L * _r / (1 - (1 + _r) ** -_n) / 10000:,.1f} 萬</b><span>（貸 8 成、30 年、年利率 2.5% 試算，<a href="#tools">自己算</a>）</span></p>'
    _upd = f'<p class="upd">資料更新 {e(UPDATED)}</p>'
    # 12/05 Anna 傳 591 截圖：價格下面三欄大數字一眼看完（拍次｜權狀坪數｜每坪），照片上直接放 返回／比較／收藏／分享
    _uv = (inf.get("每坪單價") or "").replace("/坪", "")
    _kst = ('<div class="kst">' + f'<div><b>{"公告應買" if is_ying(x) else "第" + e(inf.get("拍次") or "-") + "拍"}</b><span>{e(ying_end(x)) if is_ying(x) else (e(inf["開標日期"]) + " 開標") if inf.get("開標日期") and not is_stop(x) else "停拍中" if is_stop(x) else "停拍中" if inf.get("銷售狀態") == "停拍" else "等公告"}</span></div>'
            + f'<div><b>{e(inf.get("總登記坪數") or x.get("格局坪數") or "-")}</b><span>權狀坪數</span></div>'
            + f'<div><b>{e(_uv or "-")}</b><span>每坪單價</span></div></div>')
    _dbar = (f'<div class="dbar" id="dbar" hidden><a class="db bk3" href="/" aria-label="返回">‹</a><b>{e(comm or _short_name(x))}</b>'
             '<button type="button" class="db pk" aria-label="加入比較">PK</button><button type="button" class="db hv" aria-label="收藏"><svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8l1 1.1L12 21l7.8-7.5 1-1.1a5.5 5.5 0 0 0 0-7.8z"/></svg></button><button type="button" class="db" data-share aria-label="分享"><svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/><polyline points="16 6 12 2 8 6"/><line x1="12" y1="2" x2="12" y2="15"/></svg></button></div>')
    _ovl = (f'<div class="ovl" data-id="{e(x["編號"])}"><a class="ob bk2" href="/" aria-label="返回">‹</a><span class="sp2"></span>'
            '<button type="button" class="ob pk" aria-label="加入比較">PK</button><button type="button" class="ob hv" aria-label="收藏"><svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8l1 1.1L12 21l7.8-7.5 1-1.1a5.5 5.5 0 0 0 0-7.8z"/></svg></button>'
            '<button type="button" class="ob" data-share aria-label="分享"><svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/><polyline points="16 6 12 2 8 6"/><line x1="12" y1="2" x2="12" y2="15"/></svg></button></div>')
    _ntf = (('<p class="yp" style="margin:6px 0 0;font-weight:700;color:#7a4b00">公告應買價，期限與條件依法院公告</p>') if is_ying(x) else "") + '<div class="pq" style="margin:10px 0 0">' + line_btn(hook_of(x), "我想了解【" + _short_name(x) + "】，" + hook_of(x) + "。" + chr(10) + SITE + "/h/" + x["編號"], "price", cls="btn line", hint="先傳案名，我們先看法院公告，告訴你有哪些風險要查；想委託再談查證範圍與費用。") + '</div>'   # 12/23 GPT：問這案放價格旁
    # 12/05 Anna 傳 591：「大家都在問」一鍵問、「搶手物件」橫滑、「周邊配套」地圖＋導航
    _sn = _short_name(x)
    _asks = [("請問這件還能投標嗎？", f"請問 {_sn} 還能投標嗎？"), ("同社區實登價參考？", f"想看 {_sn} 同社區、附近實登價參考"),
             ("點交會順利嗎？", f"想問 {_sn} 點交會不會順利"), ("要準備多少錢？", f"想問 {_sn} 投標要準備多少錢（保證金、尾款、稅費）")]
    _ask = ('<section class="box" id="ask2"><h2>大家都在問</h2><div class="qch">' + "".join(line_btn(q, m + chr(10) + SITE + "/h/" + x["編號"], "faqask", cls="qc", hint=None) for q, m in _asks)
            + '</div><p class="m" style="margin:6px 0 0">開啟 LINE 後，確認訊息並送出，我們回覆。</p></section>')
    # 12/05 Anna「下面推薦不應該是其他縣市，要相關」：同縣市的精選優先，不夠再補同縣市第三拍以上／點交、開標日近的
    _cc = area_of(x)[:2]; _ok = lambda y: y is not x and live(y) and len(photos(y)) > 1 and area_of(y)[:2] == _cc and not is_ying(y)
    _hot = [y for y in featured_items() if _ok(y)]
    _hot += sorted([y for y in ITEMS if _ok(y) and y not in _hot and area_of(y) == area_of(x)], key=lambda y: (-(round_of(y) >= 3), deliver_of(y) != "點交", date_key(y)))
    _hot += sorted([y for y in ITEMS if _ok(y) and y not in _hot], key=lambda y: (-(round_of(y) >= 3), deliver_of(y) != "點交", date_key(y)))
    _hot = _hot[:4 if SEO_P0 else 8]   # 12/27 精選從 8 筆減到 4 筆
    _hotb = (f'<section class="box" id="hot2"><h2>{e(_cc)}精選法拍</h2><div class="hsr">' + "".join(
        f'<a href="/h/{e(y["編號"])}"><img loading="lazy" src="{e((real_first(photos(y)) or [""])[0])}" alt="{e(y.get("地址") or area_of(y))} 法拍屋照片"><b>{e(re.sub("^售", "", y["價格"]))}</b><span>{e((area_of(y)[2:] or area_of(y)) + "｜" + y["類型"])}</span><small>第{e((y.get("資訊") or {}).get("拍次", ""))}拍｜{e((y.get("資訊") or {}).get("開標日期", ""))}</small></a>' for y in _hot)
        + '</div></section>') if _hot else ""
    _mq = urllib.parse.quote(map_query(x))
    _mapb = (f'<div class="mapb"><iframe loading="lazy" title="{e(addr)} 位置" src="https://www.google.com/maps?q={_mq}&z=16&output=embed" referrerpolicy="no-referrer-when-downgrade"></iframe>'
             f'<p class="mad"><span>{e(addr)}</span><a href="https://www.google.com/maps/dir/?api=1&destination={_mq}" target="_blank" rel="noopener">導航 ➤</a></p></div>')
    _jn = ('<nav class="jn" id="jn" aria-label="快速導覽"><a href="#key">重點</a><a href="#spec">資料</a><a href="#size">坪數</a><a href="#notes">筆錄</a><a href="#loc">周邊</a><a href="#tools">試算</a><a href="#more">相似</a></nav>')
    _od = _open_date(x)
    _cdb = (f'<p class="cdb" data-open="{_od}"></p>' if _od and not is_ying(x) and not is_stop(x) else "")
    if inf.get("應買已截止") and not is_ying(x): _cdb = _cd   # 12/25：應買期滿也要顯示「應買期間已過」
    if is_ying(x): _cdb = _cd.replace(e(ying_end(x)) + "（期限與條件依法院公告）", "（期限與條件依法院公告）") if not ying_gone(x) else _cd
    _sub2 = "・".join(t for t in [x["類型"], floor_txt, ("案號 " + inf["案號"]) if inf.get("案號") else ""] if t)
    _rt = "公告應買" if is_ying(x) else (f'第{inf["拍次"]}拍' if inf.get("拍次", "").isdigit() else (inf.get("拍次") or "-"))
    if is_flow(x) and inf.get("拍次", "").isdigit(): _rt = f'第{inf["拍次"]}拍流標'   # 12/26 Anna：流標案拍次、每坪都對齊「下一拍預估」
    _m = re.match(r"([\d.,]+)", str(_uv or "")); _uvf = (f"{float(_m[1].replace(',', '')) * 0.8:.2f}".rstrip("0").rstrip(".") + "萬") if is_flow(x) and _m and x.get("_flow") else ""
    _g1 = ('<div class="g3">' + f'<div><span class="l">{"應買截止" if (is_ying(x) or inf.get("應買已截止")) else "開標日"}</span><span class="v bl">{e(re.sub(r"^應買截止\s*", "", ying_end(x)) if is_ying(x) else (inf["應買已截止"] + "（已過）") if inf.get("應買已截止") else (inf.get("開標日期") or "等公告"))}</span></div>'
           + f'<div><span class="l">拍次</span><span class="v r">{e(_rt)}</span></div><div><span class="l">屋齡</span><span class="v">{e(inf.get("屋齡") or "-")}</span></div></div>')
    _g2 = ('<div class="g3">' + f'<div><span class="l">權狀坪數</span><span class="v">{e(inf.get("總登記坪數") or x.get("格局坪數") or "-")}</span></div>'
           + f'<div><span class="l">{"每坪（下一拍預估）" if _uvf else "每坪底價"}</span><span class="v r">{e(_uvf or _uv or "-")}</span></div><div><span class="l">點交</span><span class="v">{e({"點交": "拍定後點交", "不點交": "不點交", "部分點交": "部分點交"}.get(deliver_of(x), "看筆錄"))}</span>{'<small class="dvh" style="display:block;font-size:13px;color:#5b6875;line-height:1.4">仍需查核車位、增建及積欠管理費</small>' if deliver_of(x) in ("點交", "部分點交") else ""}</div></div>')
    _stp = "" if is_flow(x) else tpl_steps(x, re.sub(r"^售", "", x["價格"]))
    _ic = [("rec", "拍賣紀錄", "#spec")] + ([("note", "法院筆錄", "#notes")] if (notes or _hs) else []) + ([("rp", "實價登錄", "#key")] if _key else []) + ([("size", "坪數", "#size")] if size else []) + [("map", "周邊地圖", "#loc"), ("calc", "貸款試算", "#tools")]
    _pv2, _nx2 = tpl_nbr(x)
    _opb = ""
    if is_opened(x):   # 2026-12-25 Anna「直接推」：過了開標日不撤頁，標已開標、帶同區待拍案
        _oa = area_of(x); _oy = [y for y in ITEMS if y is not x and area_of(y) == _oa and live(y) and not is_opened(y) and not is_stop(y)]
        _oy = sorted(_oy, key=lambda y: (x.get("類型") != y.get("類型"), date_key(y)))[:4]
        _opb = ('<section class="box" id="opened"><h2>本案已開標</h2><p style="font-size:18px">想知道開標結果或找同區待拍案件，傳案名到 LINE '
                f'<a href="https://lin.ee/Y2bGSIB" target="_blank" rel="noopener"><b>@tomin104</b></a>。</p>'
                + (f'<h3>{e(_oa)}待拍法拍屋</h3><div class="grid">' + "".join(card(y) for y in _oy) + f'</div><p class="areas"><a href="/area/{slug(_oa)}">{e(_oa)}全部法拍屋</a></p>' if _oy else "")
                + '</section>')
    _pnb = ('<div class="pn">' + (f'<a href="/h/{_pv2}">‹ 上一案</a>' if _pv2 else '<span></span>') + (f'<a href="/h/{_nx2}">下一案 ›</a>' if _nx2 else '<span></span>') + "</div>")
    _ntf = _ntf.replace(' hint="先傳案名，我們先看法院公告，告訴你有哪些風險要查；想委託再談查證範圍與費用。"', "")
    body = (DCSS + D2CSS + TPL_CSS + _dbar + (f'<div class="gfull">{_ovl}{gal}{'<div class="gth" style="min-height:67px;box-sizing:border-box"></div>' if len(ph) > 1 else ""}</div>') +
            f'<section class="box hero">{TPL_GUIDE}<h1>{e(h1)}</h1>' + (f'<p class="sub">{e(_sub2)}</p>' if _sub2 else "") + f'{_cdb}<div class="prw"><div class="price">{pr}</div><button type="button" class="shb" data-share aria-label="分享這個物件">分享</button></div>{_g1}{_g2}{_stp}{_mo}<div class="acts2">{_ntf}</div>{TPL_TIP}{tpl_icons(_ic)}{_upd}' + _cdq.replace("先傳案名，我們先看公告、把待查的風險說清楚；想委託，再確認查證範圍與費用。", "")
            + _pnb + '</section>' + _opb
            + NPT.html(x, price_num(x["價格"]), inf.get("拍次", ""), flow=is_flow(x), ying3=bool(x.get("_ying3")), last4=bool(x.get("_last4")), ying=is_ying(x) or is_stop(x) or is_opened(x))
            + (f'<section class="box" id="key"><h2>重點整理</h2>{_key}</section>' if _key else "") + video_box(x)
            + f'<section class="box" id="tools" data-price="{price_num(x["_flow"]) if is_flow(x) and price_num(x.get("_flow")) else price_num(x["價格"])}"{' data-base="下一拍預估（八折，站方估算）"' if is_flow(x) and price_num(x.get("_flow")) else ""} data-addr="{e(x["地址"])}" data-map="{e(map_query(x))}" data-id="{e(x["編號"])}"></section>'
            + f'<section class="box" id="spec"><h2>詳細資料</h2>{det}{top}' + (('<details class="fold"><summary>歷次拍賣紀錄（場次／日期／底價／結果）</summary>' + re.sub(r'<section class="box"><h2>.*?</h2>', "", srows).replace("</section>", "") + '</details>') if srows else "") + '</section>'
            + (f'<section class="box" id="size"><h2>坪數說明</h2>{size}<p class="note" style="text-align:left">坪數依透明房訊整理的法院公告與謄本資料；沒有資料的項目不列，實際以法院公告正本為準。</p></section>' if size else "")
            + _ck + comm_hist_box(x)
            + ('<section class="box" id="notes"><h2>法院筆錄</h2>'
               + (f'<p class="hq" id="haunt"><b>法院公告有沒有記載非自然死亡？</b>{e(HAUNT_TXT[_hs])}</p>' if _hs else "")
               + (f'<details class="fold"><summary>展開法院筆錄全文</summary><div class="notes nrd">{notes_html(notes)}</div></details>' if notes else "")
               + '</section>' if (notes or _hs) else "")
            + env_html(x).replace('<section class="box" id="loc"><h2>周邊環境</h2>', '<section class="box" id="loc"><h2>周邊配套</h2>' + _mapb, 1) + _hotb
            + (f'<section class="box" id="faq"><details class="fold"><summary>常見問題（{len(_faq)} 題）</summary>' + "".join(f"<details open><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in _faq) + "</details></section>" if _faq else "")
            + sim.replace('<section class="box"><h2>更多法拍物件', '<section class="box" id="more"><h2>更多法拍物件', 1) + (f'<section class="box intro"><h2>物件簡介</h2><p>{e(lead)}</p></section>' if lead else "") + _bc
            + f'<p class="note foot">本頁由 {e(NAME)}整理，拍次、底價、開標日來源：司法院與金服法拍公告（{e(UPDATED)} 更新）；照片與坪數整理：透明房訊。金額、拍次、點交與實際狀況以法院公告正本為準；實價登錄數字依內政部實價登錄，出處與期間寫在該區。</p>' + AB_CSS + GATE_JS + AB_JS + SL_JS + TPL_JS)
    _fi = body.find('<p class="note foot">')
    _hd, _tl = body[:_fi], body[_fi:]
    _hd = re.sub(r'[，,・]?\s*(?:實際(?:內容|結果)?|一切|後續)?(?:以|依)法院(?:拍賣)?公告(?:正本)?為準[。]?', '。', _hd)   # 12/25 加「・」「後續」：卡片「第三拍流標・實際依法院公告為準」原本被刪成「第三拍流標・。」
    _hd = re.sub(r'（透明房訊，[^）]{0,30}更新）', '', _hd).replace('。。', '。').replace('，。', '。')
    body = _hd + _tl
    ld = [ORG,
          {"@context": "https://schema.org", "@type": "RealEstateListing", "name": (f"{comm}法拍屋｜{addr}" if comm else f"{addr}法拍屋"), "url": f'{SITE}/h/{x["編號"]}', "description": desc,
           "image": ph[:6] or None, "dateModified": _mod(x),
           "offers": {"@type": "Offer", "price": price_num(x["價格"]), "priceCurrency": "TWD", "availability": "https://schema.org/InStock", "seller": {"@id": SITE + "/#org"}},
           "about": {"@type": "Place", "name": addr, "address": {"@type": "PostalAddress", "streetAddress": addr, "addressCountry": "TW"}}, **({"additionalProperty": check_props(x)} if check_props(x) else {})},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "首頁", "item": SITE + "/"},
              {"@type": "ListItem", "position": 2, "name": area + "法拍屋", "item": f"{SITE}/area/{slug(area)}"},
              {"@type": "ListItem", "position": 3, "name": addr}]}]
    if cc:   # 麵包屑加縣市層：首頁 › 縣市法拍屋 › 行政區法拍屋 › 物件
        bl = ld[-1]["itemListElement"]
        bl.insert(1, {"@type": "ListItem", "position": 2, "name": cc[3], "item": f"{SITE}/{cc[0]}"})
        for i, it in enumerate(bl, 1): it["position"] = i
    if haunt_qa(x) + item_faq(x): ld.append(faq_ld(haunt_qa(x) + item_faq(x)))
    ld.extend(video_ld(x))
    for o in ld:
        for k in [k for k, v in o.items() if v is None]: del o[k]
    # 2026-11-28 Anna「Line 加入詢問 不用顯示帳號 應該是直覺一鍵式加入」：按鈕改直接開 lin.ee 加好友，同時把「我想問這間＋網址」複製起來，加完貼上就好
    # 2026-11-27 Anna「推上去」：客人從 lin.ee 進來沒帶案件，阿發看不出問哪一件；改用 oaMessage 連結，LINE 自動帶入「我想問 社區名（編號）」
    # 11/27 Anna「給那個代號誰會知道？」：不給編號，給看得懂的「社區名法拍屋｜地址」＋網址（阿發也能從網址認出是哪一件）
    _sa = re.sub(r"^..[縣市](?=..?[市區鄉鎮])", "", addr)
    share_name = f"{comm}法拍屋｜{_sa}" if comm else f"{_sa}法拍屋"
    ask = f'我想問這間：{share_name}' + chr(10) + f'{SITE}/h/{x["編號"]}'
    oa = "https://line.me/R/oaMessage/%40tomin104/?" + urllib.parse.quote(ask)
    cta = (f'<div class="cta dcta"><span class="who"><img src="/home/assets/pitt_anna.webp" alt="" width="36" height="36"><span><b>Pitt &amp; Anna</b><small>財欣不動產</small></span></span><a class="l lb" id="ask" href="{e(OA_URL + urllib.parse.quote("我想了解【" + _short_name(x) + "】，" + hook_of(x) + "。" + chr(10) + SITE + "/h/" + x["編號"]))}" data-b="{e(OA_URL + urllib.parse.quote("我想了解【" + _short_name(x) + "】，" + hook_of(x) + "。" + chr(10) + SITE + "/h/" + x["編號"]))}" data-msg="{e("我想了解【" + _short_name(x) + "】，" + hook_of(x) + "。" + chr(10) + SITE + "/h/" + x["編號"])}" target="_blank" rel="noopener">請幫我看這案</a><a class="t" href="tel:0986678928">打給 Anna</a></div>'
           f'<script>document.getElementById("ask").onclick=function(){{var t={jd(ask)},s="";try{{s=sessionStorage.getItem("tm_src")||""}}catch(e){{}};if(s)t+=" （來源:"+s+"）";try{{navigator.clipboard.writeText(t)}}catch(e){{}}var m=document.createElement("div");m.className="toast";m.textContent="開啟 LINE 後，確認訊息並送出";document.body.appendChild(m);setTimeout(function(){{m.remove()}},4000)}};'
           # 2026-11-27 Anna「這個怎麼不能分享」：手機叫出系統分享（LINE、FB、Messenger…），電腦就複製；內容照 Anna 給的格式＝第一行案名、第二行網址
           f'var ST={jd("我發現這個物件，想跟你分享" + chr(10) + share_name + chr(10) + SITE + "/h/" + x["編號"])},SU={jd(SITE + "/h/" + x["編號"])};'
           # 12/05 Anna「分享按鍵一下子有、一下子沒有」：價格旁＋右下浮動按鈕永遠看得到；手機原生分享，不支援就跳 複製連結／LINE／FB
           'function SH(){if(navigator.share){navigator.share({title:document.title,text:ST,url:SU}).catch(function(){});return}var m=document.getElementById("shm");if(m){m.hidden=false;return}'
           'm=document.createElement("div");m.id="shm";m.setAttribute("role","dialog");m.innerHTML=\'<div class="shp"><b>分享這個物件</b><button type="button" data-k="copy">複製連結</button><a data-k="line" target="_blank" rel="noopener">LINE 分享</a><a data-k="fb" target="_blank" rel="noopener">Facebook 分享</a><button type="button" data-k="x">取消</button></div>\';'
           'm.querySelector("[data-k=line]").href="https://social-plugins.line.me/lineit/share?url="+encodeURIComponent(SU)+"&text="+encodeURIComponent(ST);m.querySelector("[data-k=fb]").href="https://www.facebook.com/sharer/sharer.php?u="+encodeURIComponent(SU);'
           'm.onclick=function(ev){var k=ev.target.dataset&&ev.target.dataset.k;if(ev.target===m||k==="x")m.hidden=true;if(k==="copy"){try{navigator.clipboard.writeText(ST);ev.target.textContent="已複製"}catch(e){prompt("複製這段文字",ST)}}};document.body.appendChild(m)}'
           ''   # 12/05：分享改放照片上與上方固定列（學 591），右下浮動鈕拿掉
           '[].forEach.call(document.querySelectorAll("#share,[data-share]"),function(b){b.onclick=SH});</script>')
    _hq = OA_URL + urllib.parse.quote("我想了解【" + _short_name(x) + "】，請幫我看公告和點交條件。" + chr(10) + SITE + "/h/" + x["編號"])
    return (page(full_title, desc, f'/h/{x["編號"]}', body + team3_box() + cta, ld, og_pick(ph), "<style>footer{padding-bottom:90px}" + CTA_BACK_CSS + "</style>", "", False, f'{x["地址"]} 法拍屋實拍照片')).replace('id="hlq" href="' + OA_URL + urllib.parse.quote(GEN_MSG) + '"', 'id="hlq" href="' + e(_hq) + '"').replace('>傳案名問我們</a>', '>問這案</a>', 1)

FAQ = [
    ("什麼是法拍屋的「點交」與「不點交」？", "點交是指拍定後，由法院協助將房屋點交給得標人；不點交則需得標人自行處理占用問題。各物件是否點交，請見該物件的「法院筆錄」與執行公告。"),
    ("法拍屋的「拍次」是什麼意思？", "拍次是法院拍賣的次數。第一拍無人應買（流標）後，法院通常會減價再拍，實際底價與日期以各物件「拍賣紀錄」及法院公告為準。"),
    ("可以委託代標嗎？需要準備什麼？", "可以。Tomin104 法拍網 Pitt&Anna全台都有服務，提供投標諮詢、全程代標、得標後點交處理，請透過電話或 LINE@ 聯絡黃先生 Pitt 或林小姐 Anna。"),
    ("法拍屋可以看屋嗎？", "一般法拍屋查封後無法入內參觀，可依建物平面圖推斷格局，或參考同棟樓上樓下。能看屋的物件會在資料中另行註明。"),
    ("代標服務費怎麼算？", "2% 起，實際依案件報價。服務項目請見「服務與收費」頁。"),
    ("法拍屋得標後多久能交屋？", "點交物件走司法程序，一般約 4 至 6 個月，有狀況會順延；不點交物件則取決於與占用人的協商，時間較難預估。"),
    ("投標保證金不夠或忘記附本票會怎樣？", "保證金未繳足、未附本票，或本票、印章有瑕疵，投標會被判為無效。投標前請逐項核對拍賣公告。"),
    ("得標後要在多久內繳尾款？可以貸款嗎？", "得標後通常需在 7 天內繳清價金。需要貸款或代墊尾款，請在投標前先告知，讓我們協助準備銀行徵信資料。"),
    ("本站資料多久更新一次？", "每天早上自動更新一次物件價格、拍次與開標日期，實際內容請以法院公告為準。"),
]

# 2026-12-23 Anna「國產署的案件開始做」：國產署標售不是法拍，頁面用語改成國產署（來源、備註、標題），不寫拍次
_detail_page0 = detail_page
def npa_fix(x, h):
    inf = x.get("資訊") or {}
    h = re.sub(r'<span class="l">拍次</span><span class="v r">[^<]*</span>', '<span class="l">標售機關</span><span class="v r">國產署</span>', h, 1)
    h = h.replace('<span class="l">權狀坪數</span>', '<span class="l">建物坪數</span>', 1)
    if "按現狀" in inf.get("筆錄", ""): h = re.sub(r'(<span class="l">點交</span><span class="v">)看筆錄(</span>)', r'\1按現狀\2', h, 1)
    h = h.replace(TPL_TIP, '<div class="tip"><b>附註</b><ul><li>這是財政部國有財產署公開標售，不是法院拍賣</li><li>投標方式、保證金與資格，以國產署投標須知為準</li><li>看中了，可以先問我們</li></ul></div>')
    h = h.replace("展開法院筆錄全文", "展開國產署公告備註全文").replace("<h2>法院筆錄</h2>", "<h2>國產署公告備註</h2>").replace(">法院筆錄<", ">公告備註<")
    h = h.replace("拍次、底價、開標日來源：司法院與金服法拍公告", "底價、開標日來源：財政部國有財產署標售公告（政府開放資料）").replace("照片與坪數整理：透明房訊。", "").replace("以法院公告正本為準", "以國產署標售公告正本為準").replace("實際以法院公告為準", "實際以國產署公告為準")
    def tt(m): return m.group(0).replace("法拍網", "\0").replace("法拍屋", "國產署標售").replace("法拍", "國產署標售").replace("\0", "法拍網")
    h = re.sub(r"<title>.*?</title>|<h1[^>]*>.*?</h1>|<meta (?:property|name)=\"(?:og:title|og:description|description|twitter:title)\"[^>]*>|\"name\": \"[^\"]*\"", tt, h)
    _fi = h.find('<p class="note foot">')   # 頁尾以前（含 FAQ、結構化資料）的「法院」用語改成國產署；頁尾與選單不動
    if _fi > 0: h = h[:_fi].replace("法院公告", "國產署公告").replace("法院筆錄", "國產署公告備註") + h[_fi:]
    h = re.sub(r'("text": "[^"]*?)法院(公告|筆錄)', lambda m: m.group(1) + ("國產署公告" if m.group(2) == "公告" else "國產署公告備註"), h)
    return h
def detail_page(x):
    h = _detail_page0(x)
    return npa_fix(x, h) if x.get("來源") == "國產署" else h
def _today():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).date()

def _within(d, days=7):
    try: return 0 <= (_today() - datetime.date.fromisoformat(d)).days <= days
    except Exception: return False

def new_items(): return [x for x in ITEMS if _within(x.get("新增日", ""))]
def changed_items(): return [x for x in ITEMS if _within(x.get("異動日", ""))]
def _rank(x): return {"台北": 0, "新北": 1, "桃園": 2}.get(x["區域"][:2], 3)

def drafts():
    pool = sorted(upcoming(14), key=lambda x: (_rank(x), date_key(x)))[:5]
    if not pool: pool = sorted([x for x in ITEMS if round_of(x) >= 3], key=lambda x: (_rank(x), price_num(x["價格"])))[:5]
    nw = len(new_items())
    fb = ["【本週開標・精選法拍屋】", ""]
    ln = ["📢 本週法拍精選", ""]
    for i, x in enumerate(pool, 1):
        inf = x.get("資訊", {})
        r = round_of(x)
        desc = f'第{r}拍｜開標 {inf.get("開標日期", "")}｜底價 {re.sub(r"^售", "", x["價格"])}'
        link = f'{SITE}/h/{x["編號"]}'
        fb += [f'{i}. {area_of(x)}｜{x["地址"]}', f'   {desc}', f'   👉 {utm(link[len(SITE):], "fb_page", "social", "weekly_" + f"{_today():%Y%m}", x["編號"])}', ""]
        ln += [f'{i}. {area_of(x)} {x["地址"]}', f'   {desc}', f'   {utm(link[len(SITE):], "line", "message", "weekly_" + f"{_today():%Y%m}", x["編號"])}', ""]
    if nw:
        fb.append(f'本週新增 {nw} 筆物件，完整清單看網站 ↓')
        ln.append(f'本週新增 {nw} 筆，完整清單：')
    fb += [f'{SITE}/?utm_source=fb', "", "想了解代標、產權調查與貸款，歡迎私訊或來電 黃先生 Pitt 0918-313-888、林小姐 Anna 0986-678-928 😊", "", "#法拍屋 #法拍 #法拍屋代標 #透明房訊 #Tomin104法拍網"]
    ln += [f'{SITE}/?utm_source=line', "", "有興趣請直接回覆，或聯絡 黃先生 Pitt 0918-313-888、林小姐 Anna 0986-678-928"]
    return "\n".join(fb), "\n".join(ln)

def post_page():
    fb, ln = drafts()
    box = lambda i, t, txt: (f'<section class="box"><h2>{t}</h2><textarea id="{i}" rows="14" style="width:100%;font-size:15px;padding:10px;border:1px solid #ccc;border-radius:6px">{e(txt)}</textarea>'
                             f'<button class="btn" type="button" onclick="var t=document.getElementById(\'{i}\');t.select();try{{navigator.clipboard.writeText(t.value)}}catch(e){{document.execCommand(\'copy\')}};this.textContent=\'已複製\'">複製貼文</button></section>')
    body = ('<h1>本週貼文草稿</h1><p>每天早上自動更新。按「複製貼文」後，貼到粉絲專頁或 LINE 社群即可發佈。（此頁不會被搜尋引擎收錄）</p>'
            + box("fb", "粉絲專頁貼文", fb) + box("ln", "LINE 社群推播", ln))
    return page("貼文草稿｜" + NAME, "本週貼文草稿", "/post", body, None, None, "", "", False).replace("index,follow", "noindex,nofollow")

def hero_banner():
    import random
    rnd = random.Random(7)
    rects, x = [], -10
    while x < 1200:
        w = rnd.randint(28, 52); h = rnd.randint(70, 230)
        rects.append(f'<rect x="{x}" y="{300 - h}" width="{w}" height="{h}" fill="#fff" opacity="{rnd.choice([0.04, 0.06, 0.08, 0.1])}"/>')
        x += w + rnd.randint(3, 10)
    roof = '<path d="M880 250 L960 180 L1040 250 M900 250 V300 M1020 250 V300" fill="none" stroke="#d9b97a" stroke-width="3" opacity=".55"/>'
    svg = f'<svg class="sky" viewBox="0 0 1200 300" preserveAspectRatio="xMidYMax slice" aria-hidden="true">{"".join(rects)}{roof}</svg>'
    return (f'<section class="hero2">{svg}<div class="hin"><img class="tm" src="/brand/team1.jpg" alt="黃先生 Pitt 與林小姐 Anna 夫妻雙人法拍代標顧問" width="582" height="800" onerror="this.remove()"><p class="eyebrow">透明房訊｜法拍屋查詢與代標</p><h1>法拍怕踩雷？<br>專業代標，幫你標到對的房子</h1>'
            f'<p class="sub">兩個人把關，查得清、標得穩</p>'
            f'<div class="cta2"><a class="b1" href="#list">瀏覽全部物件</a><a class="b2" href="{e(LINKS["LINE"])}" target="_blank" rel="noopener">LINE 諮詢</a></div>'
            f'<div class="stats"><span><b>{len(ITEMS)}</b>筆物件</span><span><b>每日</b>更新</span></div>'
            f'<div class="qk">' + "".join(f'<button type="button" data-c="{e(c)}">{e(c)}</button>' for c, _ in _city_counts()) + '<button type="button" data-r="3+">第3拍以上</button></div></div></section>')

def carousel(title, xs, href, cap=12, auto=False):
    """橫向滑動卡片（一次一張，底下圓點，最後 more 按鈕）"""
    if not xs: return ""
    slides = ""
    for x in xs[:cap]:
        ph = photos(x); inf = x.get("資訊", {}); r = round_of(x); dv = deliver_of(x)
        img = f'<img loading="lazy" src="{e(ph[0])}" alt="{e(x["地址"])} 法拍屋照片"{img_fb(ph)}>' if ph else '<div class="noimg">實拍照整理中，歡迎 LINE@ 詢問</div>'
        tag = "｜".join(filter(None, [ying_tag(x) if is_ying(x) else ("%d拍" % r) if r else "", dv]))
        top = "｜".join(filter(None, [st_label(x) if is_ying(x) else "" if is_stop(x) else inf.get("開標日期", ""), "" if is_ying(x) else st_label(x)]))
        sub = "｜".join(filter(None, [x.get("類型", ""), inf.get("總登記坪數", "") or x.get("格局坪數", "")]))
        slides += (f'<a class="crs" href="/h/{e(x["編號"])}"><div class="crh">{e(top)}</div><div class="cri">{img}<span class="crtg">{e(tag)}</span></div>'
                   f'<div class="crb"><div class="crct">{e(sub)}</div><div class="crn">{e(x["地址"])}</div><div class="crp"><span>底價</span><b>{e(re.sub("^售", "", x["價格"]))}</b></div></div></a>')
    return (f'<h2 class="sec">{e(title)}（{len(xs)}筆）</h2><div class="cr" data-cr{" data-auto" if auto else ""}><div class="crt">{slides}</div><div class="crdots"></div></div>'
            f'<p class="crmw"><a class="crmore" href="{href}">more</a></p>')

def featured_items():
    t = _today(); tk = (t.year - 1911) * 10000 + t.month * 100 + t.day
    xs = [x for x in ITEMS if (_age(x) is not None and _age(x) <= 10) and date_key(x) >= tk and "撤" not in x.get("狀態", "")]
    return sorted(xs, key=lambda x: (date_key(x), _age(x)))

def gone_entries():
    """近 7 天從列表消失的物件（拍定／停拍／撤回；結果以法院公告為準）"""
    try: seen = json.load(open("data/seen.json", encoding="utf-8"))
    except Exception: return []
    out = [v for v in seen.values() if v.get("gone") and v.get("addr") and _within(v["gone"])]
    return sorted(out, key=lambda v: v["gone"], reverse=True)

def gone_carousel(title, es, cap=12):
    if not es: return ""
    slides = ""
    for v in es[:cap]:
        rd = v.get("rd", ""); sub = "｜".join(filter(None, [(v.get("area", "").split("-")[0]), ("最後拍次 %s拍" % rd) if rd else ""]))
        slides += (f'<div class="crs"><div class="crh">{e(v["gone"])}｜已下架</div><div class="crb"><div class="crct">{e(sub)}</div><div class="crn">{e(v["addr"])}</div>'
                   f'<div class="crp"><span>最後底價</span><b>{e(re.sub("^售", "", v.get("ptxt", "")))}</b></div></div></div>')
    return (f'<h2 class="sec">{e(title)}（{len(es)}筆）</h2><div class="cr" data-cr><div class="crt">{slides}</div><div class="crdots"></div></div>'
            '<p class="note">物件從列表下架，可能是拍定、停拍或撤回，實際結果請以法院公告為準，歡迎來電詢問。</p>')

def results_items():
    """近 7 天（含之後日期）的拍定／停拍／撤回等開標結果；資料來自法院公告彙整"""
    xs = []
    for f in ("data/results.json", "data/results_tyd.json"):   # 雙北（toro591）＋桃園（透明房訊公開頁），每日自動更新
        try: xs += json.load(open(f, encoding="utf-8"))["items"]
        except Exception: pass
    if not xs: return []
    # 桃園流標很多（多為土地）：只保留本站有上架的物件；拍定／停拍／撤回全部保留
    site = [re.sub(r"[\s　]", "", x["地址"]) for x in ITEMS]
    def on_site(x):
        m = re.search(r"([\u4e00-\u9fff]+(?:路|街|道)[^號]*號)", x.get("addr", ""))
        k = m[1] if m else ""
        k = re.sub(r"^.*?[區鄉鎮市](?=.{2,}[路街道])", "", k) if k else ""
        return bool(k) and any(k in a for a in site)
    xs = [x for x in xs if x.get("status") != "流標" or on_site(x)]
    t = _today(); keep = []
    for x in xs:
        m = re.match(r"(\d+)/(\d+)/(\d+)", x.get("date", ""))
        if not m: continue
        try: d = datetime.date(int(m[1]) + 1911, int(m[2]), int(m[3]))
        except ValueError: continue
        if (t - d).days <= 7: keep.append((d, x))
    return [x for d, x in sorted(keep, key=lambda z: z[0], reverse=True)]

def results_carousel(title, xs, cap=40):
    if not xs: return ""
    slides = ""
    for x in xs[:cap]:
        win = f'<div class="crp"><span>拍定價</span><b>{e(x["win"])}</b></div>' if x.get("win") else ""
        tag = "｜".join(filter(None, [x.get("round", ""), x.get("deliver", "")]))
        cls = "crh" if x["status"] == "拍定" else "crh crx"
        slides += (f'<div class="crs"><div class="{cls}">{e(x["date"])}｜{e(x["status"])}</div><div class="crb"><div class="crct">{e("｜".join(filter(None, [x.get("type", ""), tag])))}</div>'
                   f'<div class="crn">{e(x["addr"])}</div><div class="crp"><span>底價</span><b>{e(x.get("base", ""))}</b></div>{win}</div></div>')
    return (f'<h2 class="sec">{e(title)}（{len(xs)}筆）</h2><div class="cr" data-cr><div class="crt">{slides}</div><div class="crdots"></div></div>'
            '<p class="note">開標結果依法院公告彙整，實際內容以法院公告為準。</p>')

def hero_html():
    h = (f'<div class="hero"><a class="l" href="{e(LINKS["LINE 社群"])}" target="_blank" rel="noopener">加入 LINE 社群，搶先看新物件</a>'
         f'<a class="f" href="{e(LINKS["粉絲專頁"])}" target="_blank" rel="noopener">追蹤粉絲專頁</a>'
         f'<a href="tel:0918313888">電話諮詢 黃先生 Pitt</a><a href="tel:0986678928">電話諮詢 林小姐 Anna</a></div>')
    h += ('<section class="box team"><img src="/img/team2.jpg" alt="黃先生 Pitt 與林小姐 Anna 研究格局圖" width="583" height="800" loading="lazy" onerror="this.remove()">'
          '<div><h2>同樣價格，兩個人幫你把關</h2><ol><li><b>產權調查</b>：查清楚有沒有占用、抵押、不點交風險</li><li><b>現場勘查</b>：兩人分工看屋況與周邊</li><li><b>出價精準評估</b>：比對行情與後續成本，算出合理出價</li><li><b>一條龍服務</b>：代標、貸款、點交到交屋，一次處理</li></ol>'
          '<p><a class="btn line" href="/member#ask">委託代標留言</a> <a class="btn" href="tel:0918313888">電話洽詢</a></p></div></section>')
    h += carousel("每週精選・10年內新屋", featured_items(), "/new-house", auto=True)
    h += carousel("本週新增", sorted(new_items(), key=date_key), "/new")
    h += carousel("降價・復拍更新", sorted(changed_items(), key=date_key), "/changes")
    h += results_carousel("每週拍定・停拍・撤回・流標", results_items())
    wk = upcoming(30)[:8]
    if wk:
        rows = "".join(f'<tr><td>{e("%d拍" % round_of(x) if round_of(x) else "—")}</td><td>{e(x["資訊"].get("開標日期", ""))}</td><td><a href="/h/{e(x["編號"])}">{e(x["地址"])}</a></td><td class="rt">{e(x["價格"])}</td></tr>' for x in wk)
        h += f'<h2 class="sec">近期開標（30 天內）</h2><table class="tbl"><tr><th>拍次</th><th>開標日期</th><th>地址</th><th class="rt">底價</th></tr>{rows}</table>'
    top = sorted([x for x in ITEMS if round_of(x) >= 3], key=lambda x: (price_num(x["價格"]), date_key(x)))[:6]
    if top: h += '<h2 class="sec">第 3 拍以上精選</h2><div class="grid">' + "".join(card(x) for x in top) + "</div>"
    return h

# 2026-12-02 Anna「點更多物件時畫面要與首頁一致；照片畫面要放大、要有動態瀏覽」：只用在 /list
LV_HEAD = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;700&display=swap" rel="stylesheet" media="(min-width:900px)">'
LV_CSS = """<style>
html,body{overflow-x:clip}
body{font-family:"Noto Sans TC","Microsoft JhengHei",sans-serif;color:#18222d}
header.top{background:#fff;border-bottom:3px solid #12324f;backdrop-filter:none}
header.top a.logo{font-family:"Noto Sans TC","Microsoft JhengHei",sans-serif;color:#12324f;letter-spacing:0;font-size:19px;display:flex;align-items:center;gap:10px}
header.top a.logo:before{content:"";width:40px;height:40px;flex:0 0 40px;border-radius:50%;background:#dbe9f7 url(/home/assets/pitt_anna.webp) 50% 20%/cover}
header.top a.lg{background:#05a14b;color:#fff;border:0;border-radius:999px;font-weight:700}
.lv-hero{background:#12324f;color:#fff;margin:-28px calc(50% - 50vw) 22px;padding:20px max(24px,calc(50vw - 576px)) 22px}
.lv-hero .goback{background:transparent;color:#fff;border:2px solid #fff;font-weight:700;margin:0 0 12px}
.lv-hero .lh{margin:0;font-size:30px;line-height:1.3;color:#fff}
.lv-hero .lh mark{background:linear-gradient(transparent 58%,#ffd84d 58%);color:inherit;padding:0 2px}
.lv-hero .ls{color:#c8d6e5;margin:6px 0 4px;font-size:15px}
.lv-hero .chips b{color:#fff}
.lv-hero .chips button{background:transparent;border:2px solid #fff;color:#fff;border-radius:999px;font-weight:700;min-height:44px}
.lv-hero .chips button:hover{background:rgba(255,255,255,.12)}
.lv-hero .chips button.on{background:#ffd84d;border-color:#ffd84d;color:#12324f}
.lv-hero .bar input,.lv-hero .bar select{border:0;border-radius:10px;background:#fff}
.lv-hero .bar #go{background:#ffd84d;border:0;color:#12324f;font-weight:700;border-radius:10px}
.lv-hero .bar #rs{background:transparent;border:2px solid #fff;color:#fff;border-radius:10px;font-weight:700}
.lv-hero .bar button{border-radius:10px}
.lv .m#n{font-weight:700;color:#12324f;margin:0 0 10px}
.lv .grid{grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:18px}
.lv .card{border:0;border-radius:14px;overflow:hidden;box-shadow:0 2px 12px rgba(18,50,79,.12);contain-intrinsic-size:auto 470px}
.lv .card:hover{border:0;box-shadow:0 10px 26px rgba(18,50,79,.18)}
.lv .ch{background:#12324f;color:#fff;border:0;font-weight:700;font-size:14px;letter-spacing:0}
.lv .cv{aspect-ratio:4/3;background:#e7edf3;overflow:hidden}
.lv .card img,.lv .card .noimg{width:100%;height:100%;object-fit:cover}
.lv .sw{display:flex;height:100%;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;-webkit-overflow-scrolling:touch}
.lv .sw::-webkit-scrollbar{display:none}
.lv .sw img{flex:0 0 100%;scroll-snap-align:start}
.lv .swn{position:absolute;right:10px;bottom:10px;background:rgba(18,34,45,.62);color:#fff;border-radius:999px;padding:1px 10px;font-size:13px;font-weight:700}
.lv .rd2{left:10px;right:auto;bottom:10px;background:#c43f22;color:#fff;border-radius:8px;font-weight:700;font-size:14px;letter-spacing:0;padding:3px 10px}
.lv .card .b{padding:12px 16px 16px}
.lv .card .m{color:#5b6875;font-size:14px}
.lv .card .b h3{font-family:inherit;font-size:18px;min-height:0;margin:4px 0 8px;color:#18222d}
.lv .card .pr{color:#5b6875;border-top:1px dashed #cfd8e1}
.lv .card .pr b{font-family:inherit;font-size:26px;color:#12324f}
.lv.js .card{opacity:0;transform:translateY(18px);transition:opacity .45s ease,transform .45s ease,box-shadow .2s}
.lv.js .card.in{opacity:1;transform:none}
@media(max-width:640px){header.top a.logo{font-size:0;gap:8px}header.top a.logo:after{content:"Tomin104 法拍網";font-size:18px}header.top a.logo:before{width:36px;height:36px;flex-basis:36px}header.top a.lg{padding:7px 12px;font-size:14px}.lv-hero{margin-top:-20px;padding:16px 16px 18px}.lv-hero .lh{font-size:26px}.lv .grid{grid-template-columns:1fr;gap:16px}}
@media(prefers-reduced-motion:reduce){.lv.js .card{opacity:1;transform:none;transition:none}}
</style>"""
LV_JS = """<script>(function(){var W=document.querySelector('.lv');if(!W||!('IntersectionObserver' in window))return;W.classList.add('js');
var B='https://www.104woo.com.tw/',cards=[].slice.call(W.querySelectorAll('.card'));
function build(cv){var s=cv.querySelector('.sw');if(!s||s.dataset.ok)return;s.dataset.ok=1;var a=(cv.dataset.ph||'').split('|').filter(Boolean),t=cv.querySelector('.swn'),alt=(s.querySelector('img')||{}).alt||'';
a.forEach(function(u){var i=document.createElement('img');i.loading='lazy';i.alt=alt;i.src=/^https?:/.test(u)?u:B+u;i.onerror=function(){i.remove();cnt()};s.appendChild(i)});
function cnt(){var n=s.children.length,k=Math.round(s.scrollLeft/(s.clientWidth||1))+1;if(t){t.textContent=k+'/'+n;t.style.display=n>1?'':'none'}}
s.addEventListener('scroll',function(){clearTimeout(s._t);s._t=setTimeout(cnt,60)},{passive:true});
['touchstart','pointerdown','wheel'].forEach(function(ev){s.addEventListener(ev,function(){s.dataset.hold=Date.now()},{passive:true})});
s.addEventListener('click',function(e){if(Date.now()-(+s.dataset.drag||0)<300)e.preventDefault()});cnt()}
var vis=new Set(),io=new IntersectionObserver(function(es){es.forEach(function(en){var c=en.target;if(en.isIntersecting){c.classList.add('in');var cv=c.querySelector('.cv[data-ph]');if(cv)build(cv);vis.add(c)}else vis.delete(c)})},{rootMargin:'150px 0px'});
cards.forEach(function(c){io.observe(c)});
setInterval(function(){if(document.hidden)return;var H=innerHeight;vis.forEach(function(c){var s=c.querySelector('.sw');if(!s||s.children.length<2||Date.now()-(+s.dataset.hold||0)<6000)return;var r=s.getBoundingClientRect();if(r.top<0||r.bottom>H)return;var w=s.clientWidth,n=s.children.length,k=Math.round(s.scrollLeft/w),nx=s.children[(k+1)%n];if(nx.tagName==='IMG'&&!(nx.complete&&nx.naturalWidth)){nx.loading='eager';return}s.scrollTo({left:((k+1)%n)*w,behavior:'smooth'})})},3200)})();</script>"""

def index_page(list_mode=False):
    cities = sorted({area_of(x)[:2] for x in ITEMS}, key=lambda c: ({"台北": 0, "新北": 1, "桃園": 2}.get(c, 3), c))
    types = sorted({x["類型"] for x in ITEMS})
    areas = {}
    for x in ITEMS: areas.setdefault(area_of(x), []).append(x)
    opts = lambda a: "".join(f"<option>{e(i)}</option>" for i in a)
    al = "".join(f'<a href="/area/{slug(a)}">{e(a)}（{len(v)}）</a>' for a, v in sorted(areas.items(), key=lambda t: ({"台北": 0, "新北": 1, "桃園": 2}.get(t[0][:2], 3), t[0])))
    faq = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in FAQ)
    js = """<script>(function(){var $=function(i){return document.getElementById(i)},g=$('g'),n=$('n'),cards=[].slice.call(g.children),orig=cards.slice();
var F=['q','c','a','y','r','j','pr','s'],TY=[],TL='',OVR=null,DR=null,DRL='',CS=null,PH=0;
function rk(k){return k.indexOf('台北')==0?0:k.indexOf('新北')==0?1:k.indexOf('桃園')==0?2:3}
function areas(){var c=$('c').value,seen={},o='<option value="">地區不拘</option>';cards.forEach(function(d){if((!c||d.dataset.c===c)&&!seen[d.dataset.a]){seen[d.dataset.a]=1}});Object.keys(seen).sort(function(a,b){return rk(a)-rk(b)||(a<b?-1:1)}).forEach(function(k){o+='<option>'+k+'</option>'});var cur=$('a').value;$('a').innerHTML=o;if(seen[cur])$('a').value=cur}
function f(){var k=$('q').value.trim(),c=$('c').value,a=$('a').value,y=$('y').value,r=$('r').value,j=$('j').value,pr=$('pr').value,s=$('s').value,cnt=0,lo=0,hi=1e9;if(pr){var p=pr.split('-');lo=+p[0]*10000;hi=+p[1]*10000}else if(OVR){lo=OVR[0]*10000;hi=OVR[1]*10000}
cards.forEach(function(d){var D=d.dataset,p=+D.p,rr=+D.r,ok=(!k||D.t.indexOf(k)>-1)&&(!c||D.c===c)&&(!a||D.a===a)&&(!y||D.y===y)&&(!r||(r==='4'?rr>=4:r==='3+'?rr>=3:rr===+r))&&(!j||D.j===j)&&((!pr&&!OVR)||(p>=lo&&p<hi))&&(!TY.length||TY.some(function(t){return D.y.indexOf(t)===0}))&&(!DR||(+D.d>=DR[0]&&+D.d<=DR[1]))&&(!CS||CS.indexOf(D.c)>-1)&&(!PH||!!d.querySelector('img'));d.style.display=ok?'':'none';if(ok)cnt++});
var arr=s?cards.slice().sort(function(x,y){var X=x.dataset,Y=y.dataset;return s==='pa'?X.p-Y.p:s==='pd'?Y.p-X.p:s==='da'?X.d-Y.d:Y.d-X.d}):orig;arr.forEach(function(d){g.appendChild(d)});n.textContent='共 '+cnt+' 筆'+(DR?'（'+DRL+'）':'')+(TY.length?'（類型：'+TL+'）':'')+(typeof NOTE==='string'?NOTE:'')}
[].forEach.call(document.querySelectorAll('.qk button'),function(b){b.addEventListener('click',function(){if(b.dataset.c){$('c').value=b.dataset.c;areas()}if(b.dataset.r){$('r').value=b.dataset.r;chipsOn()}f();$('list').scrollIntoView({behavior:'smooth'})})});
var rc=$('rc');function chipsOn(){[].forEach.call(rc.querySelectorAll('button'),function(b){b.className=b.dataset.v===$('r').value?'on':''})}rc.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;$('r').value=b.dataset.v;chipsOn();f()});
var NOTE='';function nl(){var t=$('q').value.trim();if(!t)return;NOTE='';t=t.replace(/臺/g,'台');var skip=[];
var CY={'台北':'台北','北市':'台北','新北':'新北','桃園':'桃園','基隆':'基隆','新竹':'新竹','苗栗':'苗栗','台中':'台中','彰化':'彰化','南投':'南投','雲林':'雲林','嘉義':'嘉義','台南':'台南','高雄':'高雄','屏東':'屏東','宜蘭':'宜蘭','花蓮':'花蓮','台東':'台東'};
var seen={};cards.forEach(function(d){seen[d.dataset.a]=1});var hit=null;Object.keys(seen).forEach(function(a){var d=a.slice(2),b=d.replace(/[區市鎮鄉]$/,'');if(b.length>=2&&t.indexOf(b)>-1&&(!hit||b.length>hit[1].length))hit=[a,b,d]});
if(hit){$('c').value=hit[0].slice(0,2);areas();$('a').value=hit[0];t=t.replace(hit[2],' ').replace(hit[1],' ')}
Object.keys(CY).forEach(function(k){if(t.indexOf(k)>-1){if(!hit){$('c').value=CY[k];areas()}t=t.replace(new RegExp(k+'[市縣]?'),' ')}});
var m=t.match(/(\\d+(?:\\.\\d+)?)\\s*[~～\\-到至]\\s*(\\d+(?:\\.\\d+)?)\\s*萬/);if(m){OVR=[+m[1],+m[2]];t=t.replace(m[0],' ')}
else if(m=t.match(/(\\d+(?:\\.\\d+)?)\\s*萬\\s*(以內|內|以下|之內|預算)?/)){var v=+m[1];OVR=/以上/.test(t.slice(t.indexOf(m[0])+m[0].length,t.indexOf(m[0])+m[0].length+2))?[v,1e6]:[0,v];t=t.replace(m[0],' ').replace('以上',' ')}
if(/不點交/.test(t)){$('j').value='不點交';t=t.replace(/不點交/g,' ')}else if(/點交/.test(t)){$('j').value='點交';t=t.replace(/(可|能|有)?點交/g,' ')}
if(/(第?三拍|最後底價|三拍以上)/.test(t)){$('r').value='3+';t=t.replace(/(第?三拍以上|第?三拍|最後底價)/g,' ')}else if(/第?二拍/.test(t)){$('r').value='2';t=t.replace(/第?二拍/g,' ')}else if(/第?一拍/.test(t)){$('r').value='1';t=t.replace(/第?一拍/g,' ')}
var TT=['大樓','華廈','公寓','透天','店面','套房'];TT.forEach(function(k){if(t.indexOf(k)>-1){TY=[k];TL=k;t=t.replace(k,' ')}});if(/電梯/.test(t)&&!TY.length){TY=['大樓','華廈'];TL='電梯大樓、華廈';t=t.replace(/電梯/g,' ')}
if(/[一二三四五六1-6]\\s*房/.test(t)){skip.push('房數');t=t.replace(/[一二三四五六1-6]\\s*房/g,' ')}
if(/捷運|車站|站附近/.test(t)){skip.push('捷運');t=t.replace(/捷運\\S*|\\S*站附近|車站/g,' ')}
t=t.replace(/法拍屋?|物件|附近|的|想找|我要|預算|內|以下|左右/g,' ').replace(/\\s+/g,' ').trim();$('q').value=t;
if(skip.length)NOTE='（'+skip.join('、')+'目前沒有查證過的資料，先略過）';chipsOn()}
var go=$('go');function done(){if(document.activeElement)document.activeElement.blur();nl();f();$('n').scrollIntoView({behavior:'smooth',block:'start'})}go.addEventListener('click',done);$('q').addEventListener('keydown',function(e){if(e.key==='Enter'){e.preventDefault();done()}});
F.forEach(function(i){$(i).addEventListener('input',function(){if(i==='c')areas();if(i==='pr')OVR=null;if(i==='y'){TY=[];TL=''}f()})});
$('rs').addEventListener('click',function(){TY=[];TL='';OVR=null;DR=null;CS=null;PH=0;F.forEach(function(i){$(i).value=''});areas();chipsOn();f()});var Q=new URLSearchParams(location.search);if(Q.get('c')){$('c').value=Q.get('c');areas()}var pq=Q.get('p');if(pq){var pp=pq.split('-');if([].some.call($('pr').options,function(o){return o.value===pq}))$('pr').value=pq;else if(pp.length===2&&!isNaN(pp[0])&&!isNaN(pp[1]))OVR=[+pp[0],+pp[1]]}if(Q.get('t')){TY=Q.get('t').split(',');TL=Q.get('tl')||Q.get('t')}if(Q.get('d')){var dd=Q.get('d').split('-'),rk2=function(n){var t=new Date(Date.now()+8*3600e3+n*864e5);return (t.getUTCFullYear()-1911)*10000+(t.getUTCMonth()+1)*100+t.getUTCDate()};DR=[rk2(+dd[0]),rk2(+dd[1])];DRL=dd[0]+'～'+dd[1]+' 天內開標'}if(Q.get('cs'))CS=Q.get('cs').split(',');if(Q.get('ph'))PH=1;areas();chipsOn();if(Q.get('q')){$('q').value=Q.get('q');nl()}f()})();</script>"""
    lead = (f'{LV_CSS}<div class="lv"><section class="lv-hero">{BACK}<h1 class="lh">全部<mark>法拍屋</mark>物件</h1><p class="ls">共 {len(ITEMS)} 筆{_LIST_SPLIT()}，含拍次、開標日期、底標價與法院筆錄，每日更新。</p><div id="list"></div>' if list_mode else
            f'<p>Tomin104 法拍網 Pitt&amp;Anna整理全台法拍屋、金拍屋物件資訊（資料來源：司法院與金服法拍公告、透明房訊），含拍次、開標日期、底標價與法院筆錄，並提供投標諮詢、全程代標、得標後點交處理。目前共 {len(ITEMS)} 筆物件。</p>' + hero_html() + '<h2 class="sec" id="list">全部法拍屋物件</h2>')
    body = (lead +
            f'<div class="chips" id="rc"><b>拍次：</b><button type="button" data-v="" class="on">全部（{len(ITEMS)}）</button>'
            f'<button type="button" data-v="1">第1拍（{sum(1 for x in ITEMS if round_of(x)==1)}）</button><button type="button" data-v="2">第2拍（{sum(1 for x in ITEMS if round_of(x)==2)}）</button>'
            f'<button type="button" data-v="3">第3拍（{sum(1 for x in ITEMS if round_of(x)==3)}）</button><button type="button" data-v="4">第4拍以上（{sum(1 for x in ITEMS if round_of(x)>=4)}）</button></div>'
            f'<div class="bar"><input id="q" type="search" enterkeyhint="search" placeholder="可直接打：新北 2000萬內 點交、三重 第三拍…" aria-label="搜尋"><button id="go" type="button">搜尋</button><select id="c" aria-label="縣市"><option value="">縣市不拘</option>{opts(cities)}</select><select id="a" aria-label="地區"><option value="">地區不拘</option></select>'
            f'<select id="y" aria-label="類型"><option value="">類型不拘</option>{opts(types)}</select>'
            f'<input type="hidden" id="r">'
            f'<select id="j" aria-label="點交情形"><option value="">點交不拘</option><option>點交</option><option>不點交</option><option>其他</option></select>'
            f'<select id="pr" aria-label="價格"><option value="">價格不拘</option><option value="0-500">500萬以下</option><option value="500-1000">500～1000萬</option><option value="1000-2000">1000～2000萬</option><option value="2000-3000">2000～3000萬</option><option value="3000-1000000">3000萬以上</option></select>'
            f'<select id="s" aria-label="排序"><option value="">預設</option><option value="pa">價格低→高</option><option value="pd">價格高→低</option><option value="da">開標日期近→遠</option><option value="dd">開標日期遠→近</option></select><button id="rs" type="button">重設</button></div>' + ('</section>' if list_mode else '') +
            f'<div id="n" class="m"></div><div class="grid" id="g">{"".join(card(x, big=list_mode) for x in ITEMS)}</div>' + ('</div>' + LV_JS if list_mode else '') +
            f'<section class="box areas" id="areas"><h2>依地區找法拍屋</h2>' + "".join(f'<a href="/{c[0]}"><b>{e(c[3])}</b></a>' for c in CITIES) + f'<br>{al}</section>'
            + (contact_box() if list_mode else f'<section class="box" id="faq"><h2>法拍屋常見問題</h2>{faq}</section>' + extras_index() + contact_box()) + js + GATE_JS)
    if list_mode:   # 2026-12-05 Anna「瀏覽性很差、沒有邏輯」「要像透明房訊有進階勾選」：/list 改用 list2（網址參數＋勾選抽屜＋摘要膠囊＋每次 30 件）
        import list2
        _top, _dr, _tail = list2.html_block(ITEMS, area_of, round_of)
        body = (f'{LV_CSS}<div class="lv"><section class="lv-hero">{BACK}<h1 class="lh" id="l2h">全部<mark>法拍屋</mark>物件</h1>'
                f'<p class="ls">共 {len(ITEMS)} 筆{_LIST_SPLIT()}，含拍次、開標日期、底標價與法院筆錄，每日更新。</p><div id="list"></div>' + _top + '</section>'
                + f'<div class="grid" id="g">{"".join(card(x, big=True) for x in sorted(ITEMS, key=lambda x: not has_cover(x)))}</div>' + _dr + _tail + '</div>' + LV_JS
                + f'<section class="box areas" id="areas"><h2>依地區找法拍屋</h2>' + "".join(f'<a href="/{c[0]}"><b>{e(c[3])}</b></a>' for c in CITIES) + f'<br>{al}</section>'
                + contact_box() + GATE_JS)
    ld = [ORG, {"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "url": SITE + "/", "inLanguage": "zh-TW",
           "potentialAction": {"@type": "SearchAction", "target": {"@type": "EntryPoint", "urlTemplate": SITE + "/list?q={search_term_string}"}, "query-input": "required name=search_term_string"}},   # 2026-12-22 學樹懶：站內搜尋
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]},
          {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f'{SITE}/h/{x["編號"]}', "name": x["地址"]} for i, x in enumerate(ITEMS[:50])]}]
    first = next((photos(x)[0] for x in ITEMS if photos(x)), None)
    return page(f"全台法拍屋查詢｜台北・新北・桃園・台中・台南・高雄法拍屋｜{NAME}", f"全台各縣市法拍屋物件查詢，含拍次、開標日期、底標價與法院筆錄；提供法拍屋代標、產權調查、不點交處理、貸款諮詢。共{len(ITEMS)}筆，每日更新。", "/list" if list_mode else "/", body, ld, SITE + "/og-tomin104.jpg", LV_HEAD if list_mode else "", "" if list_mode else hero_banner(), fab=True)

def _LIST_SPLIT():
    """12/28 第 21 項：列表件數寫清楚範圍（可投標＝待標＋公告應買；其餘流標、停拍、結果待公告＝追蹤中）"""
    if not SEO_P0: return ""
    w = sum(1 for x in ITEMS if x.get("狀態", "").startswith(OPEN_ST))
    return f"（可投標 {w} 筆、追蹤中 {len(ITEMS) - w} 筆）"
def list_page(path, h1, desc, xs):
    title = f"{h1}｜{len(xs)}筆｜{NAME}"
    body = (f'<nav class="bc"><a href="/">首頁</a> › {e(h1)}</nav><h1>{e(h1)}（{len(xs)}筆）</h1><p>{e(desc)}</p><div class="grid">{"".join(card(x) for x in ph_first(xs))}</div>' + contact_box())
    ld = [ORG, {"@context": "https://schema.org", "@type": "ItemList", "name": h1, "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f'{SITE}/h/{x["編號"]}', "name": x["地址"]} for i, x in enumerate(xs)]}]
    return page(title, desc, path, body, ld, SITE + "/og-tomin104.jpg")

def wan(n): return f"{n / 100000000:.1f}".rstrip("0").rstrip(".") + "億" if n >= 100000000 else f"{n / 10000:,.0f}萬"

# ---------- 2026-12-22 營運總管派工（Anna「做法要和樹懶一樣並超越」＋「近期的標的就寫上得標的價格」）----------
# 得標價只用司法院法拍屋公告查詢的「拍定結果」（court_sold_pull.py 產出 data/court_sold_all.json），只收全部拍賣（持分不列，和本站刊登範圍一致）
_SOLD = []
def court_sold():
    if not _SOLD:
        try: its = json.load(open("data/court_sold_all.json", encoding="utf-8"))["items"]
        except Exception: its = []
        b = {}
        for r in its: b.setdefault((r["crtid"], r["crm"], r["saledate"], r.get("batchno") or "", r.get("summinprc"), r.get("sumprice")), []).append(r)
        out = []
        for k, rs in b.items():
            if not all(r.get("rrange") == "全部" for r in rs) or not (rs[0].get("sumprice") or 0) > 0 or not (rs[0].get("summinprc") or 0) > 0: continue
            r0 = next((r for r in rs if r.get("budadd")), rs[0])
            city = (r0.get("hsimun") or "").replace("臺", "台")[:2]
            sd = r0["saledate"]; ping = sum(float(r.get("btotal") or 0) for r in rs if r.get("budadd")) / 3.30579
            out.append({"area": city + (r0.get("ctmd") or "").strip().replace("\u3000", ""), "city": city, "date": f"{int(sd[:3])}/{int(sd[3:5])}/{int(sd[5:])}", "dk": int(sd),
                        "addr": (r0.get("budadd") or "").replace("臺", "台"), "crm": r0["crm"], "court": r0.get("crtnm", ""), "round": r0.get("saleno") or "",
                        "base": rs[0]["summinprc"], "win": rs[0]["sumprice"], "ping": round(ping, 2), "pdf": r0.get("filenm") or "", "deliver": r0.get("checkynstr") or ""})
        out.sort(key=lambda t: -t["dk"]); _SOLD.append(out)
    return _SOLD[0]
_ZH = str.maketrans("０１２３４５６７８９－", "0123456789-")
def _anorm(a):
    a = re.sub(r"[（(][^）)]*[）)]|\s|　", "", str(a or "")).replace("臺", "台").translate(_ZH)   # 12/23 佳里中興街：司法院門牌後面有「(門牌整編前…)」要拿掉才對得到
    a = re.sub(r"(\d+)-(\d+)號", r"\1之\2號", a)   # 12/29：網站「42-1號」＝法院「42之1號」
    a = re.sub(r"號\d+(?:[,、]\d+)+(?:層樓|層|樓).*$", "號", a)   # 12/29：「118號1,2樓」＝整棟「118號」
    for z, d in (("一", "1"), ("二", "2"), ("三", "3"), ("四", "4"), ("五", "5"), ("六", "6"), ("七", "7"), ("八", "8"), ("九", "9")): a = a.replace(z + "段", d + "段")
    a = re.sub(r"^(台北市|新北市|桃園市|台中市|台南市|高雄市|基隆市|新竹市|嘉義市|[^市縣]{2}縣)", "", a); a = re.sub(r"^[^區鄉鎮市]{1,3}[區鄉鎮市]", "", a)
    def _cn(m):
        t = m[1]; D = "一二三四五六七八九"
        n = (D.index(t[0]) + 1 if t[0] in D else 1) * 10 + (D.index(t[-1]) + 1 if len(t) > 1 and t[-1] in D else 0) if "十" in t else D.index(t) + 1
        return f"{n}{m[2]}"
    a = re.sub(r"([一二三四五六七八九]?十[一二三四五六七八九]?|[一二三四五六七八九])(層樓|層|樓)", _cn, a)
    return re.sub(r"(\d+)(層樓|層|樓).*$", r"\1樓", a)
def court_win_for(addr, date):
    """2026-12-22 Anna「已經拍定的不要下架，仍然寫拍定的價格」：用司法院拍定結果補得標價（同開標日＋門牌相同）"""
    try: dk = int(re.sub(r"\D", "", "".join(f"{int(p):02d}" if i else p for i, p in enumerate(str(date).split("/")))))
    except ValueError: return None
    a = _anorm(addr)
    if not a or not re.search(r"\d+號", a): return None
    for t in court_sold():
        if t["dk"] != dk: continue
        b = _anorm(t["addr"])
        if b and (a == b or (re.sub(r"\d+樓$", "", a) == re.sub(r"\d+樓$", "", b) and ("樓" not in a or "樓" not in b))): return t
    for t in _court_sold_loose():   # 12/29：同一拍賣只賣一戶（另含車位、公設持分或未登記部分）也要對得到；兩戶以上一起拍的不對
        if t["dk"] != dk: continue
        b = _anorm(t["addr"])
        if b and (a == b or (re.sub(r"\d+樓$", "", a) == re.sub(r"\d+樓$", "", b) and ("樓" not in a or "樓" not in b))): return t
    return None
_LOOSE = []
def _court_sold_loose():
    """只給 court_win_for 用（區頁成交統計仍用 court_sold 的嚴格版）：主建物門牌只有一戶、權利範圍全部，其他筆是地下層車位、公設持分或同門牌未登記部分"""
    if _LOOSE: return _LOOSE[0]
    try: its = json.load(open("data/court_sold_all.json", encoding="utf-8"))["items"]
    except Exception: its = []
    FULL = ("全部", "1分之1", "公同共有1分之1")
    b = {}
    for r in its: b.setdefault((r["crtid"], r["crm"], r["saledate"], r.get("batchno") or "", r.get("summinprc"), r.get("sumprice")), []).append(r)
    strict = {(t["crm"], t["dk"], t["win"]) for t in court_sold()}; out = []
    for k, rs in b.items():
        if not (rs[0].get("sumprice") or 0) > 0 or not (rs[0].get("summinprc") or 0) > 0: continue
        main = [r for r in rs if r.get("budadd") and r.get("rrange") in FULL and not re.search(r"地下|未登記|增建|未保存", r["budadd"])]
        doors = {_anorm(r["budadd"]) for r in main}
        if len(doors) != 1: continue
        d0 = next(iter(doors))
        if not all(r in main or not r.get("budadd") or re.search(r"地下|未登記|增建|未保存", r["budadd"]) or _anorm(r["budadd"]) == d0 or r.get("rrange") not in FULL for r in rs): continue
        if any(r.get("budadd") and r.get("rrange") in FULL and r not in main and not re.search(r"地下|未登記|增建|未保存", r["budadd"]) for r in rs): continue
        r0 = main[0]; sd = r0["saledate"]
        if (r0["crm"], int(sd), rs[0]["sumprice"]) in strict: continue
        city = (r0.get("hsimun") or "").replace("臺", "台")[:2]
        out.append({"area": city + (r0.get("ctmd") or "").strip().replace("\u3000", ""), "city": city, "date": f"{int(sd[:3])}/{int(sd[3:5])}/{int(sd[5:])}", "dk": int(sd),
                    "addr": r0["budadd"].replace("臺", "台"), "crm": r0["crm"], "court": r0.get("crtnm", ""), "round": r0.get("saleno") or "",
                    "base": rs[0]["summinprc"], "win": rs[0]["sumprice"], "ping": 0, "pdf": r0.get("filenm") or "", "deliver": r0.get("checkynstr") or ""})
    _LOOSE.append(out); return out
def _sold_range():
    ds = [t["dk"] for t in court_sold()]
    f = lambda d: f"{d // 10000}/{d // 100 % 100}/{d % 100}"
    return (f(min(ds)), f(max(ds))) if ds else ("", "")
def sold_stats(rows):
    if not rows: return None
    w = sorted(t["win"] for t in rows); rt = sorted(t["win"] / t["base"] for t in rows)
    return {"n": len(rows), "med": w[len(w) // 2], "lo": w[0], "hi": w[-1], "ratio": round(rt[len(rt) // 2] * 100), "up": round(sum(1 for t in rows if t["win"] > t["base"]) * 100 / len(rows))}
def sold_box(place, rows, n=20):
    st = sold_stats(rows)
    if not st: return ""
    a, b = _sold_range()
    pdf = lambda t: f'<a href="https://aomp109.judicial.gov.tw/judbp/wkw/WHD1A02/DO_VIEWPDF.htm?filenm={urllib.parse.quote(t["pdf"])}" rel="nofollow noopener" target="_blank">{e(t["crm"])}</a>' if t["pdf"] else e(t["crm"])
    tr = "".join(f'<tr><td>{e(t["date"])}</td><td>{e(t["addr"])}</td><td>第{e(t["round"])}拍</td><td>{wan(t["base"])}</td><td><b>{wan(t["win"])}</b></td><td>{round(t["win"] * 100 / t["base"])}%</td><td>{"約 %g 萬" % round(t["win"] / 10000 / t["ping"], 1) if t["ping"] >= 5 else "—"}</td><td class="src">{pdf(t)}</td></tr>' for t in rows[:n])
    return ('<style>.tw{overflow-x:auto;-webkit-overflow-scrolling:touch}.sold{width:100%;border-collapse:collapse;font-size:14px}.sold th,.sold td{padding:6px 8px;border-bottom:1px solid #e5e5e5;white-space:nowrap;text-align:left}.sold td:nth-child(2){white-space:normal;min-width:180px}</style>'
            f'<section class="box" id="sold"><h2>{e(place)}法拍屋近期得標價（法院拍定結果）</h2>'
            f'<p>{e(a)}～{e(b)} 法院拍定 <b>{st["n"]}</b> 件（全部拍賣、不含持分），得標價中位數 <b>{wan(st["med"])}</b>（{wan(st["lo"])}～{wan(st["hi"])}），得標價約為底價的 <b>{st["ratio"]}%</b>（中位數），{st["up"]}% 高於底價得標。</p>'
            f'<div class="tw"><table class="sold"><tr><th>拍定日</th><th>地址</th><th>拍次</th><th>底價</th><th>得標價</th><th>為底價</th><th>每坪（建坪）</th><th>法院公告</th></tr>{tr}</table></div>'
            f'<p class="note">資料來源：司法院法拍屋公告查詢「拍定結果」，點案號可看法院公告正本；最近 {min(n, st["n"])} 件列表，每日更新。得標價不代表市場行情，也不是出價建議；金額、拍次、點交以法院公告正本為準。</p></section>')
def sold_faq(short, rows):
    st = sold_stats(rows)
    if not st: return []
    a, b = _sold_range()
    return [(f"{short}法拍屋最近得標價多少？", f"依司法院拍定結果，{a}～{b} {short}法拍屋（全部拍賣）拍定 {st['n']} 件，得標價中位數約 {wan(st['med'])}，約為底價的 {st['ratio']}%，{st['up']}% 高於底價得標。各件得標價與法院公告正本列在本頁「近期得標價」。")]
BUDGETS = [300, 500, 800, 1000, 1500, 2000]
def budget_links(cur=None):
    return '<section class="box areas"><h2>依預算找法拍屋</h2>' + "".join(f'<a href="/budget/{b}">{b}萬以下法拍屋</a>' for b in BUDGETS if b != cur) + "</section>"
def budget_page(b):
    xs = [x for x in ITEMS if live(x) and 0 < price_num(x["價格"]) <= b * 10000 and area_of(x)[:2] not in ("金門", "澎湖", "連江")]
    order = [c[1] for c in CITIES if len(c[2]) == 1]
    xs.sort(key=lambda x: (order.index(x["區域"][:2]) if x["區域"][:2] in order else 99, date_key(x)))
    by = {}
    for x in xs: by.setdefault(_CITY_FULL.get(x["區域"][:2], x["區域"][:2]), []).append(x)
    n3 = sum(1 for x in xs if round_of(x) >= 3); dv = sum(1 for x in xs if deliver_of(x) == "點交")
    h1 = f"{b}萬以下法拍屋"
    lead = f"全台 {b} 萬以下的待標法拍屋目前有 {len(xs)} 件，其中第三拍以上 {n3} 件、法院筆錄記載點交 {dv} 件，依縣市整理，每日更新（{UPDATED}）。"
    st = sold_stats([t for t in court_sold() if t["win"] <= b * 10000])
    a_, b_ = _sold_range()
    faq = [(f"{b}萬以下買得到法拍屋嗎？", f"買得到。本頁列出全台底價 {b} 萬以下、開標日還沒過的法拍屋 {len(xs)} 件，每件都有拍次、開標日、底價與法院筆錄；底價不是成交價，熱門物件常高於底價得標。"),
           (f"{b}萬以下的法拍屋要注意什麼？", "低總價常見的是小坪數、老公寓、偏遠地區或不點交，投標前要先看筆錄的點交與使用情形，再把稅費、修繕一起算進預算。"),
           ("保證金要準備多少？", "保證金約為法院底價的兩成，實際金額以法院公告為準，通常以銀行本票開立。")]
    if st: faq.insert(1, (f"{b}萬以下的法拍屋最近都用多少得標？", f"依司法院拍定結果，{a_}～{b_} 全台得標價 {b} 萬以下（全部拍賣）的有 {st['n']} 件，得標價約為底價的 {st['ratio']}%（中位數），{st['up']}% 高於底價得標。"))
    faq.append(("可以委託代標嗎？", f"可以。{NAME}（黃先生 Pitt、林小姐 Anna）全台都有服務，提供投標諮詢、全程代標與得標後點交處理，代標服務費 2% 起，實際依案件報價。"))
    nav = "".join(f'<a href="#c-{e(c)}">{e(c)}（{len(v)}）</a>' for c, v in by.items())
    cards = "".join(f'<h2 id="c-{e(c)}">{e(c)} {b}萬以下法拍屋（{len(v)}件）</h2><div class="grid">{"".join(card(x) for x in ph_first(v))}</div>' for c, v in by.items())
    body = (f'<nav class="bc"><a href="/">首頁</a> › 依預算找 › {e(h1)}</nav><h1>{e(h1)}｜全台{len(xs)}件待標・每日更新</h1><p class="lead"><strong>{e(lead)}</strong></p>'
            f'<section class="box areas"><h2>各縣市</h2>{nav}</section>' + cards + budget_links(b) + faq_html(faq) + contact_box())
    path = f"/budget/{b}"
    ld = [ORG, {"@context": "https://schema.org", "@type": "CollectionPage", "name": h1, "url": SITE + path, "description": lead[:150], "inLanguage": "zh-TW", "dateModified": _modmax(xs)},
          {"@context": "https://schema.org", "@type": "ItemList", "name": h1, "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f'{SITE}/h/{x["編號"]}', "name": x["地址"]} for i, x in enumerate(xs[:100])]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "首頁", "item": SITE + "/"}, {"@type": "ListItem", "position": 2, "name": h1, "item": SITE + path}]}, faq_ld(faq)]
    return len(xs), page(f"{h1}｜全台{len(xs)}件・拍次底價得標價｜{NAME}", lead[:150], path, body, ld, SITE + "/og-tomin104.jpg")
def sibling_areas(a):
    sib = sorted({area_of(x) for x in ITEMS if area_of(x)[:2] == a[:2] and area_of(x) != a})
    return (f'<section class="box areas"><h2>{e(a[:2])}其他行政區法拍屋</h2>' + "".join(f'<a href="/area/{slug(s)}">{e(s)}法拍屋</a>' for s in sib) + "</section>") if sib else ""
def deal_row(xs):
    ds = sorted((x for x in xs if deal_of(x) >= 50), key=lambda x: -deal_of(x))
    if not ds: return None
    rp = _loc_init()["rp"]; fr = min(rp[x["編號"]]["from"] for x in ds); to = max(rp[x["編號"]]["to"] for x in ds)
    return ("比附近實登便宜（內政部實價登錄）", f"{len(ds)} 件底價低於同社區或同路段實登每坪中位數，最多約 {deal_of(ds[0]):,} 萬（資料期間 {fr[:3]}/{fr[3:5]}～{to[:3]}/{to[3:5]}，各件算法見物件頁）")

def area_summary(a, xs):
    """區域整理文（原 部落格草稿 寫法）：件數、類型、底價範圍、最近開標，只用資料裡有的內容。"""
    t = datetime.date.today(); today = (t.year - 1911) * 10000 + t.month * 100 + t.day
    kinds = {}
    for x in xs:
        k = (x["類型"] or "其他").split("_")[0]; kinds[k] = kinds.get(k, 0) + 1
    kind_txt = "、".join(f"{k} {v} 件" for k, v in sorted(kinds.items(), key=lambda kv: -kv[1]))
    ps = sorted(p for p in (price_num(x["價格"]) for x in xs) if p > 0)
    up = sorted((x for x in xs if today <= date_key(x) < 99999999), key=date_key)
    md = lambda x: "/".join(str(int(v)) for v in x["資訊"]["開標日期"].split("/")[1:])
    r3 = sum(1 for x in xs if _rb(x) >= 3)
    dv = sum(1 for x in xs if deliver_of(x) == "點交")
    parts = [f"整理{a}近期法拍物件，共 {len(xs)} 件（{kind_txt}）" if not SEO_P0 else f"整理{a}目前可投標的法拍物件，共 {len(xs)} 件（{kind_txt}）" if xs else f"{a}目前沒有可投標的法拍物件"]
    if ps: parts.append(f"底價 {wan(ps[0])}～{wan(ps[-1])}")
    if up: parts.append(f"最近一場 {md(up[0])} 開標")
    r1, r2 = sum(1 for x in xs if _rb(x) == 1), sum(1 for x in xs if _rb(x) == 2)
    yn = sum(1 for x in xs if SEO_P0 and is_ying(x))
    rt = "、".join(t for t in [f"第一拍 {r1} 件" if r1 else "", f"第二拍 {r2} 件" if r2 else "", f"第三拍以上 {r3} 件" if r3 else "", f"公告應買 {yn} 件" if yn else ""] if t)
    if rt: parts.append(rt)
    if dv: parts.append(f"筆錄記載點交 {dv} 件")
    intro = "，".join(parts) + f"。資料每日更新（{UPDATED}），拍次與底價會變動，投標前請以法院最新公告為準。"
    soon = "".join(f'<li><a href="/h/{e(x["編號"])}">{e(md(x))}｜{e(x["地址"])}</a>｜{e("第%d拍" % round_of(x) if round_of(x) else "")} 底價 {e(re.sub(r"^售", "", x["價格"]))}</li>' for x in up[:6])
    head = f"{a[2:] or a}法拍屋｜{a}{len(xs)}件{'可投標' if SEO_P0 else '待標'}" + (f"・底價{wan(ps[0])}～{wan(ps[-1])}" if ps else "") + (f"・最近{md(up[0])}開標" if up else "")
    return head, intro, (f'<h2>{e(a)}近期開標</h2><ul class="soon">{soon}</ul>' if soon else "")

# 2026-11-28 營運總管 4.9 第 4 項（專題研究_Google與AI搜尋）：先做 6 個「區名＋法拍屋」落地頁。
# 開頭 40～60 字直接回答、團隊依法院公告整理的區域觀察（數字全由資料算出，不寫查不到的行情）、區域專屬 FAQ、知識頁連結、實名整理人與更新日
DIST6 = ["新北板橋區", "新北三重區", "新北中和區", "桃園桃園區", "桃園中壢區", "台北中山區"]
def _ping(x):
    m = re.match(r"[\d.]+", ((x.get("資訊") or {}).get("每坪單價") or "").replace(",", ""))
    return float(m.group(0)) if m else 0
def _pct(n, d): return f"{round(n * 100 / d)}%" if d else "—"
def dist_parts(a, xs):
    short = a[2:]; n = len(xs)
    r3 = sum(1 for x in xs if _rb(x) >= 3)
    dv = sum(1 for x in xs if deliver_of(x) == "點交"); nd = sum(1 for x in xs if deliver_of(x) == "不點交"); ot = n - dv - nd
    ps = sorted(p for p in (price_num(x["價格"]) for x in xs) if p > 0)
    pp = sorted(v for v in (_ping(x) for x in xs) if v > 0)
    kinds = {}
    for x in xs:
        k = (x["類型"] or "其他").split("_")[0]; kinds[k] = kinds.get(k, 0) + 1
    top = sorted(kinds.items(), key=lambda kv: -kv[1])[:3]
    rr = {k: sum(1 for x in xs if min(_rb(x), 3) == k) for k in (1, 2, 3)}
    yn = sum(1 for x in xs if SEO_P0 and is_ying(x))
    lead = (f"{short}法拍屋目前有 {n} 件{'可投標（含公告應買 %d 件）' % yn if yn else ('可投標' if SEO_P0 else '待標')}，第三拍以上 {r3} 件、點交 {dv} 件"
            + (f"，底價約 {wan(ps[0])}～{wan(ps[-1])}" if ps else "") + "，每日更新。")   # 開頭 40～60 字直接回答
    rows = [("可投標件數" if SEO_P0 else "待標件數", f"{n} 件" + (f"（含公告應買 {yn} 件）" if yn else "")),
            ("點交情形（法院筆錄）", f"點交 {dv} 件（{_pct(dv, n)}）、不點交 {nd} 件（{_pct(nd, n)}）" + (f"、其他或未載明 {ot} 件" if ot else "")),
            ("拍次分布", f"第一拍 {rr[1]} 件、第二拍 {rr[2]} 件、第三拍以上 {rr[3]} 件" + (f"、公告應買 {yn} 件" if yn else "")),
            ("常見類型", "、".join(f"{k} {v} 件" for k, v in top))]
    if ps: rows.append(("底價區間", f"{wan(ps[0])}～{wan(ps[-1])}，中間值約 {wan(ps[len(ps) // 2])}"))
    if pp: rows.append(("底價換算每坪", f"{pp[0]:g}～{pp[-1]:g} 萬，中間值約 {pp[len(pp) // 2]:g} 萬（{len(pp)} 件有坪數可換算）"))
    _dr = deal_row(xs)
    if _dr: rows.append(_dr)
    _st = sold_stats([t for t in court_sold() if t["area"] == a])
    if _st: rows.append(("近期得標價（法院拍定）", f"{_st['n']} 件，中位數 {wan(_st['med'])}，約為底價的 {_st['ratio']}%"))
    tbl = "".join(f"<tr><td>{e(k)}</td><td>{e(v)}</td></tr>" for k, v in rows)
    obs = (f'<section class="box"><h2>{e(short)}法拍屋區域觀察</h2><table>{tbl}</table>'
           f'<p class="note">以上由 {e(NAME)}依法院拍賣公告與查封筆錄整理，每日隨資料更新。底價不是成交價；同社區實價登錄行情差異大，想知道單一物件跟同社區行情差多少，請 LINE 問我們。</p></section>')
    learn = [("delivery-or-not", "點交與不點交差在哪？"), ("auction-rounds", "第一拍到第三拍，底價怎麼變？"), ("how-to-bid", "第一次投標要準備什麼？"),
             ("auction-costs-after-winning", "得標後要繳哪些稅費？"), ("risks", "買法拍屋常見的 5 個風險")]
    lk = f'<section class="box areas"><h2>買{e(short)}法拍屋前先看</h2>' + "".join(f'<a href="/learn/{k}">{e(t)}</a>' for k, t in learn) + "</section>"
    faq = [(f"{short}法拍屋去哪裡查？", f"本頁列出{a}目前 {n} 件待標法拍屋，每件都有拍次、開標日期、底價與法院筆錄，資料每日更新（{UPDATED}）；原始公告以司法院法拍屋查詢系統為準。"),
           (f"{short}法拍屋點交的多嗎？", f"目前 {n} 件中，查封筆錄記載點交 {dv} 件（{_pct(dv, n)}）、不點交 {nd} 件（{_pct(nd, n)}）。點交是法院協助把房子交給得標人；不點交要得標人自己處理占用，投標前務必先看筆錄。")]
    if pp: faq.append((f"{short}法拍屋每坪多少錢？", f"以底價換算，目前每坪約 {pp[0]:g}～{pp[-1]:g} 萬，中間值約 {pp[len(pp) // 2]:g} 萬。底價不等於成交價，熱門物件常會高於底價得標。"))
    faq += sold_faq(short, [t for t in court_sold() if t["area"] == a])
    if r3: faq.append((f"{short}有第三拍以上的法拍屋嗎？", f"有 {r3} 件。第三拍底價通常比第一拍低約三成多，但第三拍流標後會進入公告應買，仍要先查清產權與點交。"))
    faq.append((f"{short}法拍屋可以委託代標嗎？", f"可以。{NAME}（黃先生 Pitt、林小姐 Anna）提供{short}法拍屋投標諮詢、全程代標與得標後點交處理，LINE@ {LINKS['LINE']}，電話 {PHONE_P}（Pitt）、{PHONE_A}（Anna）。"))
    by = f'<p class="note">整理：黃先生 Pitt、林小姐 Anna（{e(NAME)}）｜最後更新 {e(UPDATED)}｜今日更新 {e(UPDATED[:10])}｜資料來源：司法院與金服法拍公告（含拍定結果）、內政部實價登錄、透明房訊</p>'
    return lead, obs, lk, faq, by

def area_market(a, xs):
    """12/25 Anna 要的區域頁頂部在地摘要（150～200 字）：數字全由法院公告、內政部實登、法院拍定結果算出，查不到的不寫。"""
    short = a[2:] or a; n = len(xs)
    if n < 2: return ""
    kinds = {}
    for x in xs:
        k = (x["類型"] or "其他").split("_")[0]; kinds[k] = kinds.get(k, 0) + 1
    top = [kv for kv in sorted(kinds.items(), key=lambda kv: -kv[1]) if kv[0] not in ("其他", "")][:2]
    r3 = sum(1 for x in xs if round_of(x) >= 3)
    dv = sum(1 for x in xs if deliver_of(x) == "點交"); nd = sum(1 for x in xs if deliver_of(x) == "不點交")
    pp = sorted(v for v in (_ping(x) for x in xs) if v > 0)
    s = [f"{NAME}每日同步司法院與金服法拍公告，{short}目前有 {n} 件待標法拍屋" + (("，以" + "、".join(f"{k}（{v} 件）" for k, v in top) + "較多") if top else "")]
    s.append(f"其中第三拍以上 {r3} 件，法院筆錄記載點交 {dv} 件、不點交 {nd} 件")
    if pp: s.append(f"以底價換算每坪中間值約 {pp[len(pp) // 2]:g} 萬")
    ds = sorted((x for x in xs if deal_of(x) >= 50), key=lambda x: -deal_of(x))
    if ds: s.append(f"有 {len(ds)} 件底價低於同社區或同路段內政部實價登錄每坪中位數，最多約便宜 {deal_of(ds[0]):,} 萬")
    _st = sold_stats([t for t in court_sold() if t["area"] == a])
    if _st: s.append(f"近期法院拍定 {_st['n']} 件，得標價中位數約為底價的 {_st['ratio']}%")
    return ('<section class="box mk"><h2>' + e(short) + '法拍市場重點</h2><p>' + e("；".join(s) + "。") + '</p><p class="note">'
            + e(f"資料：法院拍賣公告、內政部實價登錄、法院拍定結果，更新 {UPDATED[:10]}。金額、拍次、點交以法院公告正本為準；想知道單一物件跟行情差多少，請傳案名到 LINE@ @tomin104。") + "</p></section>")

AREA_BAR = os.environ.get("AREA_BAR", "1") == "1"   # 12/26 Anna 同意上線：縣市頁、行政區頁頂部的行政區膠囊列（真連結＋件數）；預覽確認前預設關
ABAR_CSS = ('<style>.abar{display:flex;gap:8px;overflow-x:auto;white-space:nowrap;padding:4px 0 12px;margin:0 0 6px;scrollbar-width:none;-webkit-overflow-scrolling:touch}'
            '.abar::-webkit-scrollbar{display:none}.abar a{flex:0 0 auto;display:inline-flex;align-items:center;min-height:40px;padding:0 14px;border:1.5px solid #1d3b53;'
            'border-radius:999px;background:#fff;color:#1d3b53;font-size:16px;font-weight:700;text-decoration:none}.abar a.on{background:#1d3b53;color:#fff}</style>')
def area_bar(prefixes, cur=None):
    """有案件的行政區才列，件數多的排前面；cur＝目前所在行政區（亮起來），None＝縣市頁「全部」亮"""
    if not AREA_BAR: return ""
    c = next((c for c in CITIES if list(c[2]) == list(prefixes)), None)
    if not c: return ""
    n = {}
    for x in ITEMS:
        a = area_of(x)
        if a[:2] in prefixes: n[a] = n.get(a, 0) + 1
    if len(n) < 2: return ""
    lab = (lambda a: a[2:] or a) if len(prefixes) == 1 else (lambda a: a)
    h = f'<a href="/{c[0]}"{" class=on" if cur is None else ""}>全部（{sum(n.values())}）</a>'
    h += "".join(f'<a href="/area/{slug(a)}"{" class=on" if a == cur else ""}>{e(lab(a))}（{k}）</a>' for a, k in sorted(n.items(), key=lambda t: (-t[1], t[0])))
    return ABAR_CSS + f'<nav class="abar" aria-label="{e(c[1])}行政區篩選">{h}</nav>' + ('<script>(function(){var a=document.querySelector(".abar .on");if(a)a.parentNode.scrollLeft=a.offsetLeft-a.parentNode.offsetLeft-16})()</script>' if cur else "")
def area_waiting(xs): return sum(1 for x in xs if x.get("狀態", "").startswith(OPEN_ST + ("流標", "停拍")))   # 收錄／sitemap 用：待標、應買、流標待下一拍、停拍都算還在拍
def _area_nums(a, xs):
    w = [x for x in xs if x.get("狀態", "").startswith(OPEN_ST)]
    pp = sorted(v for v in (_ping(x) for x in w) if v > 0)
    ps = sorted(p for p in (price_num(x["價格"]) for x in w) if p > 0)
    ds = sorted((x for x in w if deal_of(x) >= 50), key=lambda x: -deal_of(x))
    return dict(w=w, n=len(w), dv=sum(1 for x in w if deliver_of(x) == "點交"), nd=sum(1 for x in w if deliver_of(x) == "不點交"),
                r3=sum(1 for x in w if round_of(x) >= 3 and not is_ying(x)), yn=sum(1 for x in w if is_ying(x)),
                pp=pp, avg=round(sum(pp) / len(pp), 1) if pp else 0, ps=ps, ds=ds)
def area_brief(a, xs):
    """12/26 Anna：行政區頁頂部即時行情摘要（約 120 字），數字全由法院公告與內政部實登算出，查不到的不寫"""
    short = a[2:] or a; k = _area_nums(a, xs)
    _fl = sum(1 for x in xs if x.get("狀態", "").startswith(("流標", "停拍")))
    s = [f"{short}目前有 {k['n']} 件待標法拍屋" + (f"，法院筆錄記載拍定後點交 {k['dv']} 件" if k["n"] else "") + (f"；另有 {_fl} 件流標或停拍、等法院下一次公告" if _fl else "")]
    if k["r3"] or k["yn"]: s.append(f"第三拍以上 {k['r3']} 件、公告應買 {k['yn']} 件")
    if k["pp"]: s.append(f"以底價換算平均每坪約 {k['avg']:g} 萬（{len(k['pp'])} 件有坪數可換算）")
    src = "法院拍賣公告"
    if k["ds"]:
        rp = _loc_init()["rp"]; fr = min(rp[x["編號"]]["from"] for x in k["ds"]); to = max(rp[x["編號"]]["to"] for x in k["ds"])
        s.append(f"底價比同社區或同路段內政部實價登錄每坪中位數最多便宜約 {deal_of(k['ds'][0]):,} 萬")
        src += f"、內政部實價登錄（資料期間 {fr[:3]}/{fr[3:5]}～{to[:3]}/{to[3:5]}）"
    return ('<section class="box mk"><h2>' + e(short) + '法拍行情摘要（' + e(UPDATED[:10]) + ' 更新）</h2><p>' + e("；".join(s) + "。") + '</p><p class="note">'
            + e(f"資料：{src}，{UPDATED[:10]} 更新。金額、拍次、點交以法院公告正本為準。") + "</p></section>")
def area_hot(a):
    """12/26 Anna：同縣市待標件數前 8 名的其他行政區（附件數）"""
    n = {}
    for x in ITEMS:
        b = area_of(x)
        if b[:2] == a[:2] and b != a and x.get("狀態", "").startswith(OPEN_ST): n[b] = n.get(b, 0) + 1
    top = sorted(n.items(), key=lambda t: (-t[1], t[0]))[:8]
    return (f'<section class="box areas"><h2>{e(a[:2])}熱門行政區法拍屋</h2>' + "".join(f'<a href="/area/{slug(b)}">{e(b)}法拍屋（{k}件）</a>' for b, k in top) + "</section>") if top else ""
def area_faq3(a, xs):
    """12/26 Anna：行政區 FAQ 三題（可投標件數與點交數、每坪最低起、代標諮詢）"""
    short = a[2:] or a; k = _area_nums(a, xs)
    q = [(f"{short}法拍屋目前可以投標的有幾件？", f"目前有 {k['n']} 件待標（含公告應買 {k['yn']} 件），法院筆錄記載點交 {k['dv']} 件、不點交 {k['nd']} 件。資料 {UPDATED[:10]} 更新，以法院公告正本為準。")]
    if k["pp"]: q.append((f"{short}法拍屋每坪最低多少？", f"以底價換算，目前每坪 {k['pp'][0]:g} 萬起，平均約 {k['avg']:g} 萬（{len(k['pp'])} 件有坪數可換算）。底價不等於成交價。"))
    elif k["ps"]: q.append((f"{short}法拍屋底價最低多少？", f"目前待標物件底價 {wan(k['ps'][0])} 起；這些物件沒有可換算每坪的坪數資料。底價不等於成交價。"))
    q.append((f"{short}法拍屋可以委託代標嗎？", f"可以。{NAME}（黃先生 Pitt、林小姐 Anna）提供{short}法拍屋投標諮詢、全程代標與得標後點交處理，LINE@ {LINKS['LINE']}，電話 {PHONE_P}（Pitt）、{PHONE_A}（Anna）。"))
    return q

def area_page(a, xs):
    # 12/28 第 14、15 項：標題、摘要、表格、FAQ、JSON-LD 都用同一組「可投標」（待標＋公告應買）；流標、停拍、結果待公告列「追蹤中」，不算可投標
    w = [x for x in xs if x.get("狀態", "").startswith(OPEN_ST)] if SEO_P0 else xs
    trk = [x for x in xs if x not in w] if SEO_P0 else []
    head, intro, soon = area_summary(a, w)
    if SEO_P0 and not w: head = f"{a[2:] or a}法拍屋｜{a}{len(trk)}件追蹤中・等待下一拍公告"
    if trk: intro = intro.replace("。資料每日更新", f"；另有 {len(trk)} 件流標、停拍或開標結果待法院公告，列為追蹤中、不算可投標。資料每日更新", 1)
    title = f"{head}｜{NAME}"
    desc = _cut(intro, 150) if SEO_P0 else intro[:150]
    plus = dist_parts(a, w)
    if plus: desc = plus[0] + "含拍次、開標日、法院筆錄、每坪底價與代標諮詢。"
    city = next((c for c in CITIES if a[:2] in c[2] and len(c[2]) == 1), None)
    crumb = f'<a href="/{city[0]}">{e(city[3])}</a> › ' if plus and city else ""
    body = (f'<nav class="bc"><a href="/">首頁</a> › {crumb}{e(a)}法拍屋</nav><h1>{e(a[2:] or a)}法拍屋｜{e(a)}法拍物件整理（{(f"{len(w)}件可投標" if w else f"{len(trk)}件追蹤中") if SEO_P0 else f"{len(xs)}件"}）</h1>' + area_bar([a[:2]], a) + (area_brief(a, xs) if AREA_BAR else "") + (f'<p class="lead"><strong>{e(plus[0])}</strong></p>' if plus else "") + f'<p>{e(intro)}</p>' + (plus[1] if plus else "") +
            f'<p>{e(a)}法拍屋代標、產權調查與點交評估，可電話或 LINE 諮詢。</p>' + ("" if AREA_BAR else area_market(a, xs)) + f'{soon}{comm_links(lambda g, a=a: any(area_of(x) == a for x in g["cur"]), a + "社區法拍屋")}{tag_links(a)}' + (f'<section class="box"><h2>{e(a)}地圖找法拍屋</h2><iframe src="/map?embed=1#area-{slug(a)}" title="{e(a)}地圖找法拍屋" loading="lazy" style="width:100%;height:420px;border:0;border-radius:6px"></iframe><p><a href="/map#area-{slug(a)}">開大地圖看{e(a)}</a></p></section>' if a in MAP_AREAS else "") + f'<h2>{e(a)}全部法拍物件</h2><div class="grid">{"".join(card(x) for x in ph_first(xs))}</div>' + sold_box(a[2:] or a, [t for t in court_sold() if t["area"] == a]) + recent_sold_box(f"{a}近期拍定物件（結案紀錄）", area=a, n=20) + (area_hot(a) if AREA_BAR else sibling_areas(a)) + budget_links() + landshare_links(a) + (plus[2] if plus else "") + faq_html(area_faq3(a, xs) if AREA_BAR else plus[3] if plus else list_faq(a + "法拍屋", xs)) + (plus[4] if plus else "") + contact_box())
    ld = [ORG, {"@context": "https://schema.org", "@type": "CollectionPage", "name": f"{a}法拍屋", "url": f"{SITE}/area/{slug(a)}", "description": desc, "inLanguage": "zh-TW", "dateModified": _modmax(xs)},
          {"@context": "https://schema.org", "@type": "ItemList", "name": f"{a}法拍屋", "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f'{SITE}/h/{x["編號"]}', "name": x["地址"]} for i, x in enumerate(xs)]}, faq_ld(area_faq3(a, xs) if AREA_BAR else plus[3] if plus else list_faq(a + "法拍屋", xs))]
    if plus:
        bl = [{"@type": "ListItem", "position": 1, "name": "首頁", "item": SITE + "/"}] + ([{"@type": "ListItem", "position": 2, "name": city[3], "item": f"{SITE}/{city[0]}"}] if city else []) + [{"@type": "ListItem", "position": 3 if city else 2, "name": f"{a}法拍屋", "item": f"{SITE}/area/{slug(a)}"}]
        ld.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": bl})
        ld[1]["author"] = [{"@type": "Person", "name": "黃先生 Pitt"}, {"@type": "Person", "name": "林小姐 Anna"}]; ld[1]["publisher"] = {"@id": SITE + "/#org"}
    return title, page(title, desc, f"/area/{slug(a)}", body, ld, SITE + "/og-tomin104.jpg")

CITIES = [
    ("taipei", "台北", ["台北"], "台北法拍屋", "台北市"),
    ("new-taipei", "新北", ["新北"], "新北法拍屋", "新北市"),
    ("taoyuan", "桃園", ["桃園"], "桃園法拍屋", "桃園市"),
    ("keelung", "基隆", ["基隆"], "基隆法拍屋", "基隆市"),
    ("hsinchu", "新竹", ["新竹"], "新竹法拍屋", "新竹市、新竹縣"),
    ("miaoli", "苗栗", ["苗栗"], "苗栗法拍屋", "苗栗縣"),
    ("taichung", "台中", ["台中"], "台中法拍屋", "台中市"),
    ("changhua", "彰化", ["彰化"], "彰化法拍屋", "彰化縣"),
    ("nantou", "南投", ["南投"], "南投法拍屋", "南投縣"),
    ("yunlin", "雲林", ["雲林"], "雲林法拍屋", "雲林縣"),
    ("chiayi", "嘉義", ["嘉義"], "嘉義法拍屋", "嘉義市、嘉義縣"),
    ("tainan", "台南", ["台南"], "台南法拍屋", "台南市"),
    ("kaohsiung", "高雄", ["高雄"], "高雄法拍屋", "高雄市"),
    ("pingtung", "屏東", ["屏東"], "屏東法拍屋", "屏東縣"),
    ("yilan", "宜蘭", ["宜蘭"], "宜蘭法拍屋", "宜蘭縣"),
    ("hualien", "花蓮", ["花蓮"], "花蓮法拍屋", "花蓮縣"),
    ("taitung", "台東", ["台東"], "台東法拍屋", "台東縣"),
    ("kinmen", "金門", ["金門"], "金門法拍屋", "金門縣"),
    ("greater-taipei", "大台北", ["台北", "新北", "基隆"], "大台北法拍屋", "台北、新北、基隆"),
]
ALL_CITY_SLUGS = [c[0] for c in CITIES]
CITIES = [c for c in CITIES if any(x["區域"][:2] in c[2] for x in ITEMS)]   # 沒有物件的縣市不產生空頁

def city_faq(kw, scope):
    return [
        (f"{kw}怎麼查詢？", f"在本頁可直接瀏覽{scope}目前的法拍屋物件，每筆都有拍次、開標日期、底標價與法院筆錄，資料每日更新。想縮小範圍可點下方各行政區。"),
        (f"{kw}可以委託代標嗎？", "可以。Tomin104 法拍網 Pitt&Anna全台都有服務，提供投標諮詢、全程代標、得標後點交處理，請電話或 LINE 聯絡黃先生 Pitt 或林小姐 Anna。"),
        (f"{kw}第三拍以上的物件為什麼值得注意？", "第一拍流標後，法院通常會降價再拍。第三拍以上價格往往較低，但仍須先查清產權、占用與點交情形，再評估合理出價。"),
        ("點交與不點交差在哪裡？", "點交是拍定後由法院協助將房屋點交給得標人；不點交則需得標人自行處理占用問題。各物件請看「法院筆錄」中的點交情形。"),
        ("法拍屋可以看屋嗎？", "一般查封後無法入內，可依建物平面圖推斷格局，或參考同棟其他樓層。能看屋的物件會另行註明。"),
    ]

def city_page(slug_, short, prefixes, kw, scope):
    xs = [x for x in ITEMS if area_of(x)[:2] in prefixes]
    xs.sort(key=lambda x: (-min(round_of(x), 4), date_key(x)))
    areas = {}
    for x in xs: areas.setdefault(area_of(x), []).append(x)
    n3 = sum(1 for x in xs if round_of(x) >= 3)
    title = f"{kw}｜{scope}最新法拍物件{len(xs)}筆・拍次底價｜{NAME}"
    desc = f"{kw}最新物件{len(xs)}筆，涵蓋{scope}，含拍次、開標日期、底標價與法院筆錄；提供{short}法拍屋代標、產權調查、不點交處理與貸款諮詢，每日更新。"
    al = "".join(f'<a href="/area/{slug(a)}">{e(a)}法拍屋（{len(v)}）</a>' for a, v in sorted(areas.items()))
    others = "".join(f'<a href="/{c[0]}">{e(c[3])}</a>' for c in CITIES if c[0] != slug_)
    faq = city_faq(kw, scope) + sold_faq(short, [t for t in court_sold() if t["city"] in prefixes])
    fh = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq)
    intro = (f'<p>{e(kw)}專區：Tomin104 法拍網 Pitt&amp;Anna整理{e(scope)}目前共 {len(xs)} 筆法拍屋，其中第三拍以上 {n3} 筆，資料{e(UPDATED[:10])}更新。'
             f'每筆物件都列出拍次、開標日期、底標價與法院筆錄，並由黃先生 Pitt、林小姐 Anna 提供代標與產權調查。</p>')
    body = (f'<nav class="bc"><a href="/">首頁</a> › {e(kw)}</nav><h1>{e(kw)}｜{e(scope)}最新法拍物件（{len(xs)}筆）</h1>' + area_bar(prefixes) + f'{intro}'
            f'<section class="box areas"><h2>{e(short)}各區法拍屋</h2>{al}</section>'
            + comm_links(lambda g: g["city"] in prefixes, short + "熱門社區法拍屋")
            + (tag_links(_CITY_FULL.get(prefixes[0], prefixes[0])) if len(prefixes) == 1 else "")
            + (lambda cc: f'<section class="box areas"><h2>依類型找{e(short)}法拍屋</h2>' + "".join(f'<a href="/{cc[0]}-{t[0]}">{e(short + t[1])}法拍屋（{len(type_items(cc, t[2]))}）</a>' for t in TYPES if len(type_items(cc, t[2])) >= 3) + '</section>')(next(c for c in CITIES if c[0] == slug_))
            +
            f'<h2 class="sec">{e(kw)}物件列表（第三拍以上優先）</h2><div class="grid">{"".join(card(x) for x in ph_first(xs))}</div>'
            + sold_box(short, [t for t in court_sold() if t["city"] in prefixes]) + budget_links() + (landshare_links(prefixes[0]) if len(prefixes) == 1 else "") +
            f'{RES.top_box(e, short + "法拍得標結果", prefixes[0], True) if len(prefixes) == 1 else ""}<section class="box" id="faq"><h2>{e(kw)}常見問題</h2>{fh}</section>'
            f'<section class="box areas"><h2>其他地區</h2>{others}</section>' + know_box() + contact_box())
    ld = [ORG,
          {"@context": "https://schema.org", "@type": "CollectionPage", "name": kw, "url": f"{SITE}/{slug_}", "description": desc, "inLanguage": "zh-TW", "dateModified": _modmax(xs)},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
          {"@context": "https://schema.org", "@type": "ItemList", "name": kw, "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f'{SITE}/h/{x["編號"]}', "name": x["地址"]} for i, x in enumerate(xs[:50])]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "首頁", "item": SITE + "/"},
              {"@type": "ListItem", "position": 2, "name": kw, "item": f"{SITE}/{slug_}"}]}]
    return page(title, desc, f"/{slug_}", body, ld, SITE + "/og-tomin104.jpg")

TYPES = [("townhouse", "透天", "透天"), ("shop", "店面", "店面"), ("apartment", "公寓", "公寓"), ("building", "大樓", "大樓"), ("mansion", "華廈", "華廈"), ("studio", "套房", "套房")]

def type_items(c, tk):
    return [x for x in ITEMS if area_of(x)[:2] in c[2] and tk in (x.get("類型") or "")]

def type_page(c, t):
    ts, tn, tk = t
    xs = type_items(c, tk)
    xs.sort(key=lambda x: (-min(round_of(x), 4), date_key(x)))
    kw = f"{c[1]}{tn}法拍屋"
    slug_ = f"{c[0]}-{ts}"
    n3 = sum(1 for x in xs if round_of(x) >= 3)
    title = f"{kw}｜{c[4]}{tn}最新法拍物件{len(xs)}筆｜{NAME}"
    desc = f"{kw}最新物件{len(xs)}筆，含拍次、開標日期、底標價與法院筆錄；提供{c[1]}{tn}法拍屋代標、產權調查與貸款諮詢，每日更新。"
    others = "".join(f'<a href="/{c[0]}-{o[0]}">{e(c[1] + o[1])}法拍屋</a>' for o in TYPES if o[0] != ts and len(type_items(c, o[2])) >= 3)
    faq = city_faq(kw, f"{c[4]}{tn}")[:3]
    fh = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq)
    intro = f'<p>{e(kw)}專區：目前共 {len(xs)} 筆，其中第三拍以上 {n3} 筆，資料{e(UPDATED[:10])}更新。每筆列出拍次、開標日期、底標價與法院筆錄。</p>'
    body = (f'<nav class="bc"><a href="/">首頁</a> › <a href="/{c[0]}">{e(c[3])}</a> › {e(kw)}</nav><h1>{e(kw)}（{len(xs)}筆）</h1>{intro}'
            f'<div class="grid">{"".join(card(x) for x in ph_first(xs))}</div>'
            f'<section class="box" id="faq"><h2>{e(kw)}常見問題</h2>{fh}</section>'
            f'<section class="box areas"><h2>其他類型與地區</h2><a href="/{c[0]}">{e(c[3])}</a>{others}</section>' + know_box() + contact_box())
    ld = [ORG,
          {"@context": "https://schema.org", "@type": "CollectionPage", "name": kw, "url": f"{SITE}/{slug_}", "description": desc, "inLanguage": "zh-TW"},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
          {"@context": "https://schema.org", "@type": "ItemList", "name": kw, "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f'{SITE}/h/{x["編號"]}', "name": x["地址"]} for i, x in enumerate(xs[:50])]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "首頁", "item": SITE + "/"},
              {"@type": "ListItem", "position": 2, "name": c[3], "item": f"{SITE}/{c[0]}"},
              {"@type": "ListItem", "position": 3, "name": kw, "item": f"{SITE}/{slug_}"}]}]
    return page(title, desc, f"/{slug_}", body, ld, SITE + "/og-tomin104.jpg")

FEE_ITEMS = [
 ("追蹤法院核發權利移轉證書", "", 1), ("協助產權過戶", "相關代書費、稅費另計，詳見附註一", 1), ("撰擬點交聲請狀", "", 1), ("向法院遞交點交書狀", "", 1), ("持續追蹤點交進度", "", 1),
 ("協助代墊尾款", "", 2), ("協調轄區警員到場", "", 2), ("安排鎖匠與搬家公司待命", "", 2), ("協同法院協調現住人交屋時間", "", 2), ("處理原債務人戶籍及營業登記遷移", "包含原債務人戶籍中的幽靈人口遷移", 2), ("協助恢復水、電與瓦斯", "", 2),
 ("投標前案件調查", "現場訪查、法院筆錄核對、債權與水電調查；確認附屬增建是否在拍賣範圍、車位是否遭占用；查核第三人租約陳報與拍定後點交條件", 3),
 ("標價評估與投標準備", "投標現場陪同及最終標價建議、投標文件準備；核對投標書、委任狀及保證金票據；了解周邊競標情形，比對市價及法拍成交紀錄", 3),
 ("協調原屋主搬遷條件", "協商搬遷，配合法院點交程序進行", 3), ("全程承辦點交程序", "", 3), ("提供點交保固書", "限服務費 5% 的案件適用，詳見附註二", 3), ("協助於約定期限內和諧交屋", "", 3),
 ("處理遺留神明、神主牌及祖先牌位", "協助寄託廟宇管理", 3), ("有價遺留物清點與保管", "以貨櫃屋或倉庫存放，通知權利人領取；未領取時，依法聲請拍賣", 3)]

def fees_page():
    # 2026-11-26：收費只寫代標「點交案約 2%～3%」，不寫聲請點交、包辦點交（11/25 規則）；舊收費圖含舊價格，頁面不再放
    items = [(t, sub) for t, sub, lv in FEE_ITEMS if "保固書" not in t]
    rows = "".join(f'<li><b>{e(t)}</b>' + (f'<div style="color:#666;font-size:13px">{e(sub)}</div>' if sub else "") + '</li>' for t, sub in items)
    notes = ["服務費不含：過戶代書費、貸款設定代書費、過戶契稅、規費及貸款手續費。"]
    nh = "<ol>" + "".join(f"<li>{e(n)}</li>" for n in notes) + "</ol>"
    body = (f'<nav class="bc"><a href="/">首頁</a> › 服務與收費</nav><h1>服務與收費</h1>'
            f'<section class="box"><h2>全程代標</h2><p style="font-size:20px"><b>2% 起</b></p><p>實際依案件報價。</p></section>'
            f'<section class="box"><h2>全程代標包含</h2><ol>{rows}</ol></section>'
            f'<section class="box"><h2>費用附註</h2>{nh}</section>' + know_box() + contact_box())
    desc = "Tomin104 法拍網 Pitt&Anna全程代標收費：2% 起，實際依案件報價，並列出服務項目與費用附註。"
    ld = [ORG, {"@context": "https://schema.org", "@type": "Service", "name": "法拍屋代標服務", "provider": {"@id": SITE + "/#org"}, "areaServed": "TW", "description": desc}]
    return page(f"服務與收費｜法拍屋代標費用｜{NAME}", desc, "/fees", body, ld, SITE + "/og-tomin104.jpg")

def know_box():
    items = [("what-is-foreclosure-auction", "法拍屋是什麼？流程"), ("delivery-or-not", "點交與不點交"), ("how-long-to-move-in", "得標後多久交屋"), ("deposit-invalid", "投標保證金"), ("proxy-bid-process", "委託代標怎麼進行")]
    return '<section class="box areas"><h2>法拍知識與服務</h2>' + "".join(f'<a href="/learn/{s}">{e(t)}</a>' for s, t in items) + '<a href="/process">購屋流程</a><a href="/fees">服務與收費</a><a href="/about">關於我們</a>' + ('<a href="/promo">年前上車｜2 萬代標券</a>' if _today() <= PROMO_END else '') + '</section>'

ABOUT_FAQ = [
    ("這個網站是誰在經營？", "由 Tomin104 法拍網 Pitt&Anna經營，網站每日更新法拍物件的拍次、開標日期、底標價與法院筆錄，實際內容以法院公告為準。"),
    ("誰負責代標服務？", "由黃先生 Pitt 與林小姐 Anna 夫妻雙人顧問負責，提供產權調查、現場勘查、標價評估、點交與交屋協助。"),
    ("怎麼聯絡？服務哪些地區？", f"黃先生 Pitt {PHONE_P}、林小姐 Anna {PHONE_A}，或傳「案名」或地址到 LINE@ https://lin.ee/Y2bGSIB。全台都有服務。"),
]

def about_page():
    fh = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in ABOUT_FAQ)
    body = ('<nav class="bc"><a href="/">首頁</a> › 關於我們</nav><h1>關於 Tomin104 法拍網 Pitt&Anna</h1>'
            f'<p>{e(INTRO)}</p><p>本站每天更新法拍物件，實際內容以法院拍賣公告為準。</p>'
            '<section class="box"><h2>我們的團隊</h2><p>黃先生 Pitt 與林小姐 Anna 夫妻雙人顧問，協助產權調查、現場勘查、標價評估、投標、點交與交屋。</p>'
            f'<p>經紀業：{e(COMPANY)}。<a href="/cases">看代標成交案例</a></p></section>'
            + why_us_box() +
            '<section class="box"><h2>我們提供的服務</h2><ul><li>全程代標：2% 起，實際依案件報價</li></ul><p><a href="/fees">查看服務項目與收費說明</a></p></section>'
            f'<section class="box"><h2>聯絡我們</h2><ul><li>林小姐 Anna：{e(PHONE_A)}</li><li>黃先生 Pitt：{e(PHONE_P)}</li><li>LINE@：<a href="{e(LINKS["LINE"])}" target="_blank" rel="noopener">一鍵加入好友</a></li><li>服務範圍：全台都有服務</li><li>{e(COMPANY)}</li></ul></section>'
            f'<section class="box" id="faq"><h2>常見問題</h2>{fh}</section>' + know_box() + contact_box())
    ld = [ORG, {"@context": "https://schema.org", "@type": "AboutPage", "name": "關於 Tomin104 法拍網 Pitt&Anna", "url": SITE + "/about", "inLanguage": "zh-TW"},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in ABOUT_FAQ]}]
    return page(f"關於我們｜Tomin104 法拍網 Pitt&Anna｜{SLOGAN}", "Tomin104 法拍網 Pitt&Anna，你的法拍購屋夥伴：全台都有服務，提供投標諮詢、全程代標、得標後點交處理。財欣不動產管理顧問有限公司。", "/about", body, ld, SITE + "/og-tomin104.jpg")

try: SOLD = json.load(open("data/sold.json", encoding="utf-8"))   # 透明房訊開標結果：拍定／承受／撤回
except Exception: SOLD = {}

import results_page as RES
import notice_points as NPT   # 2026-12-25 Anna「直接推」：保證金、開標時間、公告重點（白話）、流標逐拍預估
RES.R = RES.load(); RES.keep(ITEMS)   # 12/07 每週得標記錄（透明房訊）
def _gaddr(v, addr):
    """12/28：結案頁標題地址。優先用公告完整地址；案名裡另一個門牌的樓層對不上時，只寫到「號」（未核實的樓層不寫）"""
    segs = [t for t in re.split(r"[\s｜|]+", re.sub(r"\d{1,2}/\d{1,2}(開標|應買截止)", "", addr)) if re.search(r"\d號", t)]
    full = (v.get("full") or "").replace("臺", "台") or (segs[-1] if segs else "")
    if not full: return addr
    if not re.match(r".{2,3}[市縣]", full):
        ar = (v.get("area") or "").split("-")[0]
        if ar and not full.startswith(ar[2:]): full = ar[2:] + full
    fl = lambda t: (re.search(r"\d號(.*)$", t) or [None, ""])[1].replace("之", "-").replace("，", ",").translate(str.maketrans("一二三四五六七八九", "123456789"))
    if any(fl(t) and fl(t) != fl(full) and re.sub(r".*?([^\d]+\d+號).*", r"\1", t) in full for t in segs):
        full = re.sub(r"(\d號).*$", r"\1", full)
    return re.sub(r"\s+", "", full)
def gone_page(k, v):
    """2026-12-04 結案紀錄頁（只放 HW＝透明房訊資料）：頁首「本件已結束」＋結束原因（有開標結果才寫），同社區／同區待拍案。
    首頁、列表不放；收錄並進 sitemap。標題、摘要不放凶宅字樣"""
    clean = lambda t: re.sub(r"[【\[(（]?[凶兇]宅[】\])）]?", "", str(t)).strip()
    addr, area = clean(v.get("addr", "")), (v.get("area", "").split("-")[0])
    x = {"編號": k, "地址": addr, "區域": v.get("area", ""), "類型": v.get("type", ""), "價格": v.get("ptxt", ""), "資訊": {"社區/大樓": v.get("comm") or next((g["name"] for g in community_groups().values() if (k, v) in g["past"]), "")}}
    sd = SOLD.get(k) or {}
    rr = RES.for_gone(k, v)   # 12/07 得標記錄：完整門牌與開標日都相同才用
    if rr and sd.get("status", "拍定") == "拍定": sd = {"status": "拍定", "date": sd.get("date") or RES.roc(rr["date"]), "win": sd.get("win") or RES.wan(rr["win"])}
    else: rr = None
    cw = court_win_for(v.get("full") or v.get("addr", ""), sd.get("date") or v.get("date", "")) if sd.get("status") == "拍定" and not sd.get("win") and not rr else None
    if cw: sd = dict(sd, win=wan(cw["win"]))
    if SEO_P0 and rr and sd.get("status") == "拍定":   # 12/28 第 26 項：透明房訊得標價和司法院「拍定結果」不同 → 以法院為準、附公告連結
        _cx = court_win_for(v.get("full") or v.get("addr", ""), sd.get("date") or v.get("date", ""))
        _wn = float(re.sub(r"[^\d.]", "", str(sd.get("win") or "")) or 0)
        if _cx and _cx.get("pdf") and abs(_wn - _cx["win"] / 10000) >= 1:
            SOLD_MISMATCH.append({"id": k, "page_win": sd.get("win"), "court_win": wan(_cx["win"]), "pdf": _cx.get("pdf"), "action": "改用法院拍定結果"})
            rr = None; cw = _cx; sd = {"status": "拍定", "date": sd.get("date", ""), "win": wan(_cx["win"])}
    st = sd.get("status", "")
    win = str(sd.get("win") or "").strip()
    if st == "拍定" and win: GONE_SOLD[k] = {"addr": addr, "area": area, "date": sd.get("date", ""), "win": win, "gone": v.get("gone", "")}   # 12/27 Anna 選 A：有拍定結果才保留收錄   # 12/05 Anna：得標不用拿掉，顯示得標金額（客人也會查）
    reason = (f"依法院開標結果，本件已於 {sd.get('date', '')} {st}" + (f"，拍定金額 {win}" if win else "") + "。" if st else "本件已不在待拍名單。") + "實際結果以法院公告為準。"
    rows = kv([("案名／地址", addr), ("地區", area), ("結束原因", st), ("拍定金額", win), ("得標每坪", f'約 {rr["unit"]:g} 萬（建坪 {rr["ping"]:g} 坪）' if rr and rr["unit"] else ""), ("和底價相比", RES.up(rr) if rr else (f'得標價為底價 {wan(cw["base"])} 的 {round(cw["win"] * 100 / cw["base"])}%' if cw else "")),
               ("最後底價", RES.wan(rr["base"]) if rr else re.sub(r"^售", "", v.get("ptxt", ""))), ("從待拍名單移除", v.get("gone", ""))]) + (f'<p class="note">得標價來源：司法院法拍屋公告查詢「拍定結果」，<a href="https://aomp109.judicial.gov.tw/judbp/wkw/WHD1A02/DO_VIEWPDF.htm?filenm={urllib.parse.quote(cw["pdf"])}" rel="nofollow noopener" target="_blank">{e(cw["crm"])} 公告正本</a>。</p>' if cw and cw["pdf"] else "")
    if SEO_P0 and st == "拍定" and win and not cw:   # 12/28 第 16、26 項：拍定價要附司法院「拍定結果」公告連結；金額對不上就記錄，以法院為準
        _cx = court_win_for(v.get("full") or v.get("addr", ""), sd.get("date") or v.get("date", ""))
        if _cx and _cx.get("pdf"):
            _wn = float(re.sub(r"[^\d.]", "", win) or 0); _cn = _cx["win"] / 10000
            if abs(_wn - _cn) >= 1: SOLD_MISMATCH.append({"id": k, "page_win": win, "court_win": wan(_cx["win"]), "pdf": _cx.get("pdf")})
            rows += f'<p class="note">拍定金額來源：司法院法拍屋公告查詢「拍定結果」，<a href="https://aomp109.judicial.gov.tw/judbp/wkw/WHD1A02/DO_VIEWPDF.htm?filenm={urllib.parse.quote(_cx["pdf"])}" rel="nofollow noopener" target="_blank">看法院公告正本</a>。</p>'
        else:
            SOLD_NOLINK.append(k)
            rows += '<p class="note">拍定金額來源：透明房訊整理的法院開標結果，尚未對到司法院「拍定結果」公告，實際以法院公告正本為準。</p>'
    comm = _comm(x)
    if not comm:   # 來源欄常沒有社區名，改從案名的【】取；排除「頂加」「捷運」「店面」這類不是社區名的字
        m = re.search(r"【([^】]{2,12})】", addr)
        if m and not re.search(r"樓|頂|加蓋|增建|捷運|站|店|車位|透天|邊間|電梯|公園|學區|近|坪|景觀|兇|凶|法拍|點交|持分|別墅|土地|廠|整棟|全棟", m.group(1)): comm = m.group(1)
    tag = "已" + st if st else "已結束"
    if area in {area_of(y) for y in ITEMS}: al, an = f"/area/{slug(area)}", f"{area}法拍屋"   # 該區沒有待拍就沒有區頁，改連縣市頁
    else:
        cc = next((c for c in CITIES if area[:2] in c[2] and c[0] != "greater-taipei"), None)
        al, an = (f"/{cc[0]}", cc[3]) if cc else ("/list", "法拍物件列表")
    body = (f'<nav class="bc"><a href="/">首頁</a> › <a href="{al}">{e(an)}</a> › 結案紀錄</nav>'
            f'<section class="box"><p class="note" style="font-weight:600">本件已結束</p><h1>{e(_gaddr(v, addr) if SEO_P0 else addr)}（{e(tag)}）</h1><p>{e(reason)}下面是同社區與附近正在待拍的物件。</p>{rows}'
            f'<p><a class="btn line" href="{e(LINKS["LINE"])}" target="_blank" rel="noopener">LINE 詢問</a> <a class="btn" href="tel:0918313888">電話洽詢</a> <a class="btn" href="{al}">看{e(an)}待拍物件</a></p></section>'
            + (related_box(x, comm, area) if al.startswith("/area/") else re.sub(r'<a href="/area/' + re.escape(slug(area)) + r'">[^<]*</a>', "", related_box(x, comm, area))))
    if rr:   # 12/07 得標結果：歷次底價、實登比較（便宜才寫）、筆錄；10 個社區另換標題，網址不變
        body = body.replace("</section>", RES.detail(globals(), k, rr) + "</section>", 1)
    if rr and k in RES.TOP:
        t = RES.top_name(rr); p = RES.lead(rr)
        body = re.sub(r"<h1>.*?</h1><p>.*?</p>", lambda _: f"<h1>{e(t)}</h1><p>{e(p)}</p><p>資料來源是透明房訊整理的法院開標結果，以法院公告為準。</p>", body, count=1, flags=re.S)
        body += ('<section class="box">' + AB_CSS + f"<h2>{e(rr['comm'])}下次開拍，通知我</h2><p>加 LINE@ 傳社區名，有新的拍賣公告就通知您。</p>" + line_btn("下次開拍通知我", f"訂閱 {rr['comm']}", "sub-comm") + "</section>" + RES.top_box(e, "其他社區得標結果", hub=True, skip=k))
        return page(f"{t}｜{NAME}", p[:150], f"/h/{k}", body).replace("</body>", AB_JS + "</body>", 1)
    _a2 = re.sub(r"^" + re.escape(comm) + r"(法拍屋)?[｜|\s]*", "", addr) if comm and SEO_P0 else addr   # 12/27 修「X法拍屋｜X法拍屋」重複
    if SEO_P0: _a2 = _gaddr(v, addr)   # 12/28 第 08 項：一個地址只寫一次；樓層兩種寫法對不上就只寫到門牌
    name = f"{comm}法拍屋｜{_a2}" if comm else f"{_a2 if SEO_P0 else addr}法拍屋"
    return page(f"{name}（{tag}）｜{NAME}", f"{name}：本件已結束。{reason}可查看{comm or area}其他待拍法拍屋。", f"/h/{k}", body)

GONE_URLS = []
SOLD_MISMATCH = []; SOLD_NOLINK = []   # 12/28 拍定價與法院拍定結果對不上／查無公告連結（證據）
GONE_SOLD = {}   # 12/27 有法院拍定結果的結案頁 {編號: {addr, area, date, win, gone}}
GONE_NOIDX = []
HH_NOMATCH = []
SEO_P0 = os.environ.get("SEO_P0", "1") == "1"   # 12/27 Anna 拍板：結案頁 A 案＋土地個別頁 noindex（預覽先開，同意後改預設 1）
try: GSC_KEEP = {u.replace("https://tomin104.com", "") for u, r in json.load(open("data/gsc_keep.json", encoding="utf-8")).items() if r.get("clicks") or r.get("indexed") or r.get("impr_any")}   # 12/27 有點擊或已被 Google 收錄的都算搜尋資產，保留收錄
except Exception: GSC_KEEP = set()
def recent_sold_box(title, keys=None, area=None, n=10):
    """12/27「近期拍定」入口：連到本站有拍定結果的結案頁（讓它們不是孤兒頁）"""
    if not SEO_P0: return ""
    rs = [(k, v) for k, v in GONE_SOLD.items() if (keys is None or k in keys) and (area is None or v["area"] == area)]
    if not rs: return ""
    rs.sort(key=lambda t: t[1]["gone"], reverse=True)
    li = "".join(f'<li><a href="/h/{e(k)}">{e(v["addr"])}</a>｜{e(v["date"])} 拍定 {e(v["win"])}</li>' for k, v in rs[:n])
    return f'<section class="box"><h2>{e(title)}</h2><ul>{li}</ul><p class="note">依法院開標結果整理，不是本團隊代標的案例；金額以法院公告正本為準。</p></section>'
def write_gone(cur_ids, keep_days=365):   # 2026-11-21 Google 建議轉址與舊網址至少保留 1 年
    """下架物件：有透明房訊同一物件（HO 停用後）就 301 轉址過去，其餘產生已下架頁；回傳 (已下架頁數, 轉址數)"""
    try: seen = json.load(open("data/seen.json", encoding="utf-8"))
    except Exception: return 0, 0
    red, n = [], 0
    # 2026-11-29 營運總管／Anna：HH 頁都是 House-Info 上華國峰的刊登，不是我們的。
    # 用「區＋路段門牌（＋樓層）」對到我們自己的透明房訊頁（HW）就 301 過去；對不到的保留頁面但不收錄、不進 sitemap
    # 2026-12-01 營運總管重查：舊比對太嚴（漏掉 29 件同一件）又沒核對樓層（4 件轉到同棟別層）。
    # 改成「區＋門牌號碼前兩字＋巷弄號（＋樓層）」比對；同一門牌多筆 HW 時取在架的、再取最新編號。
    def _akey(addr, area):
        t = re.sub(r"【[^】]*】|（[^）]*）|\([^)]*\)|[❶-❿]", " ", str(addr)).replace("臺", "台")
        t = t.translate(str.maketrans("０１２３４５６７８９", "0123456789"))
        m = re.search(r"(\D{3})((?:\d+巷)?(?:\d+弄)?\d+(?:[-之]\d+)?號)(?:(\d+)樓(?:[-之]\d+)?)?", t)
        if not m: return None, ""
        return (str(area)[:5], re.sub(r"[\s｜|]", "", m.group(1))[-2:] + m.group(2).replace("之", "-")), (m.group(3) or "")
    def _page_ok(k2):   # 轉過去的 HW 頁要存在：在架，或下架未滿保留天數（有已下架頁）
        if k2 in cur_ids: return True
        g = (seen.get(k2) or {}).get("gone")
        try: return bool(g) and (_today() - datetime.date.fromisoformat(g)).days <= keep_days
        except ValueError: return False
    hw_idx = {}
    for k2, v2 in seen.items():
        if not k2.startswith("HW") or not _page_ok(k2): continue
        key, fl = _akey(v2.get("full") or v2.get("addr", ""), v2.get("area", ""))
        if key: hw_idx.setdefault(key, []).append((k2, fl, k2 in cur_ids))
    def _hw_twin(v):
        key, fl = _akey(v.get("full") or v.get("addr", ""), v.get("area", ""))
        c = hw_idx.get(key) or []
        if fl: c = [x for x in c if x[1] == fl or not x[1]]
        elif len({x[1] for x in c}) > 1: return None   # 同棟不同樓層、HH 沒寫樓層：不猜
        if not c: return None
        if v.get("twin") in {x[0] for x in c}: return v["twin"]
        live = [x for x in c if x[2]] or c
        return max(x[0] for x in live)
    HH_NOMATCH.clear()
    LIVE_AREAS = {area_of(x) for x in ITEMS}
    CG = community_groups()
    _bad = r"樓|頂|加蓋|增建|捷運|站|店|車位|透天|邊間|電梯|公園|學區|近|坪|景觀|兇|凶|法拍|點交|持分|別墅|土地|廠|整棟|全棟"
    def _comm_name(v):
        c = re.sub(r"[（(].*$", "", v.get("comm") or "").strip()
        if not c:
            m = re.search(r"【([^】]{2,12})】", v.get("addr", ""))
            if m and not re.search(_bad, re.sub(r"大樓$|大廈$", "", m.group(1))): c = m.group(1)
        return c
    def _hh_area(v):
        a = str(v.get("area", "")).split("-")[0]
        cc = next((c for c in CITIES if a[:2] in c[2] and c[0] != "greater-taipei"), None)
        return f"/area/{slug(a)}" if a in LIVE_AREAS else (f"/{cc[0]}" if cc else "/")
    def _v2_to(k2, v):
        c = _comm_name(v); city = str(v.get("area", ""))[:2]
        if not c: return ""
        new = sorted((x for x in ITEMS if community_of(x) == c and area_of(x)[:2] == city), key=date_key)
        if new: return "/h/" + new[0]["編號"]
        ck = f"{city}-{_safe(c)}"
        if ck in CG: return f"/c/{slug(ck)}"
        for ck2, cg in CG.items():   # 社區頁裡本來就列了這件
            if any(k3 == k2 for k3, _ in cg["past"]): return f"/c/{slug(ck2)}"
        return ""
    for k in EXCL_IDS - set(seen): red.append(f'/h/{k} / 301')
    for k, to in DUP_MAP.items():   # 12/28 第 09 項：同一法院案號、同場次的跨來源重複 → 301 到保留的那筆，舊網址不 404
        red.append(f'/h/{k} /h/{to} 301')
        if os.path.exists(f"site/h/{k}.html"): os.remove(f"site/h/{k}.html")
    for k, v in seen.items():
        if k in DUP_MAP: continue
        if k in EXCL_IDS or str(v.get("area", ""))[:2] in EXCL_CITY:
            red.append(f'/h/{k} / 301'); continue   # 金門、澎湖、連江：轉首頁，不留 404
        if k in cur_ids or not v.get("addr"): continue
        if k.startswith("HH"):   # 只轉到「同一件」（門牌＋樓層對得上）；舊的 twin 也要過這關
            tw = _hw_twin(v)
            if tw and tw in cur_ids: red.append(f'/h/{k} /h/{tw} 301'); continue
            if tw:
                to = _v2_to(tw, seen.get(tw) or {}) or _v2_to(k, v)
                if to: red.append(f'/h/{k} {to} 301')
                HH_NOMATCH.append((k, v.get("addr", ""), v.get("area", ""), to or "404"))
                continue
        elif v.get("twin") in cur_ids:
            red.append(f'/h/{k} /h/{v["twin"]} 301'); continue
        if k.startswith("HH"):   # 華國峰刊登：不管下架多久都照同一順序（舊網址還有人點）
            to = _v2_to(k, v)
            if to: red.append(f'/h/{k} {to} 301')
            HH_NOMATCH.append((k, v.get("addr", ""), v.get("area", ""), to or "404")); continue
        if not v.get("gone"): continue
        try:
            if (_today() - datetime.date.fromisoformat(v["gone"])).days > keep_days: continue
        except ValueError: continue
        if k.startswith("HW"):   # 2026-12-04 SEO 深入研究：HW 結束後保留結案紀錄頁（透明房訊資料），收錄、進 sitemap
            _gh = gone_page(k, v); n += 1
            if not SEO_P0: GONE_URLS.append((f"/h/{k}", 0.4, v.get("gone", "")))
            elif k in GONE_SOLD or f"/h/{k}" in GSC_KEEP: GONE_URLS.append((f"/h/{k}", 0.4, v.get("gone", "")))   # 12/27 Anna A 案：有拍定結果＝保留收錄、進 sitemap
            else:   # 停拍／撤回等沒有成交結果：先移出 sitemap，下架滿 30 天改 noindex,follow（robots.txt 不擋）；Search Console 有點擊的先保留
                try: _gd = (_today() - datetime.date.fromisoformat(v["gone"])).days
                except ValueError: _gd = 0
                if _gd > 30 and f"/h/{k}" not in GSC_KEEP: _gh = _gh.replace("index,follow,max-image-preview:large,max-snippet:-1", "noindex,follow", 1); GONE_NOIDX.append(k)
            write(f"site/h/{k}.html", _gh); continue
        to = _v2_to(k, v)   # 2026-12-04 v2：透明房訊和華國峰刊登都一樣，對不到新案或社區頁就 404
        if to: red.append(f'/h/{k} {to} 301')
        if k.startswith("HH"): HH_NOMATCH.append((k, v.get("addr", ""), v.get("area", ""), to or "404"))
        continue
        if k.startswith("HH"):   # 2026-11-30 Anna 選 C（12/04 v2 停用）：對不到我們物件的華國峰刊登不再產生頁面，301 到同區列表；該區沒物件就到縣市頁，再沒有才到首頁（來源資料保留不刪）
            a = str(v.get("area", "")).split("-")[0]
            cc = next((c for c in CITIES if a[:2] in c[2] and c[0] != "greater-taipei"), None)
            to = f"/area/{slug(a)}" if a in LIVE_AREAS else (f"/{cc[0]}" if cc else "/")
            HH_NOMATCH.append((k, v.get("addr", ""), v.get("area", ""), to)); red.append(f'/h/{k} {to} 301'); continue
        html = gone_page(k, v)
        write(f"site/h/{k}.html", html); n += 1
        if "noindex" not in html[:3000]: GONE_URLS.append((f"/h/{k}", 0.4, v.get("gone", "")))
    write("site/_redirects", "# 自動產生：House-Info 舊物件網址轉到透明房訊同一物件\n" + "".join(r + "\n" for r in red[:1900]))
    write("site/hh_nomatch.txt", "".join("\t".join(r) + "\n" for r in HH_NOMATCH))
    print("HH（華國峰刊登）對不到我們物件、轉到同區列表：", len(HH_NOMATCH), "頁")
    return n, len(red)

def lastmod(x):
    """物件最後變動日（新增或降價降拍），沒有紀錄就不寫，避免每天都報全部更新"""
    d = max(x.get("新增日") or "", x.get("異動日") or "")
    return d if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) else ""

WRITTEN = set()
def _line_src(path):
    q = path.replace("\\", "/")
    return "首頁" if q == "site/index.html" else "h" if q.startswith("site/h/") else "area" if q.startswith("site/area/") else ""

def _sub_insert(path, s):
    q = path.replace("\\", "/")
    if not isinstance(s, str) or not (q.startswith("site/area/") or q.startswith("site/c/")) or "</h1>" not in s: return s
    if q.startswith("site/area/"):
        n = os.path.splitext(os.path.basename(q))[0]; lab, msg, src = f"訂閱{n}新案", f"訂閱 {n}", "sub-area"
    else:
        m = re.search(r"<h1>([^<｜]+?)法拍屋", s)
        if not m: return s
        n = m.group(1).strip(); lab, msg, src = f"訂閱{n}新案", f"訂閱 {n}", "sub-comm"
    return s.replace("</h1>", "</h1>" + AB_CSS + '<p class="subp">' + line_btn(lab, msg, src) + "</p>", 1).replace("</body>", AB_JS + "</body>", 1)

# 2026-12-07 Anna「分享清單應該每個縣市都要有」：所有標題寫（N件／N筆）又有物件卡片的頁面（縣市、行政區、社區、類型、拍次、本週新增…）都加同一顆分享鈕，
# 捲動時固定在上方；分享出去的是這一頁的網址，標題帶地區與件數，預覽圖用清單第一件實拍照。標題、canonical、內文不變
SHP = ("""<style>.shp{min-height:44px;padding:0 18px;border:0;border-radius:999px;background:#ffd84d;color:#12324f;font-size:16px;font-weight:700;margin:4px 0 12px}
#shb{position:fixed;left:0;right:0;top:0;z-index:19;display:flex;align-items:center;gap:8px;background:#12324f;color:#fff;padding:6px 12px;transition:top .25s}#shb[hidden],#shs[hidden]{display:none}#shb b{flex:1;font-size:15px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}#shb button{min-height:44px;padding:0 16px;border:0;border-radius:999px;background:#ffd84d;color:#12324f;font-size:15px;font-weight:700}
#shs{position:fixed;inset:0;z-index:70;background:rgba(0,0,0,.4);display:flex;align-items:flex-end;justify-content:center}#shs>div{background:#fff;color:#12324f;width:100%;max-width:420px;border-radius:14px 14px 0 0;padding:16px;display:flex;flex-direction:column;gap:8px}#shs a,#shs button{min-height:48px;border:1px solid #c9c2b2;border-radius:8px;background:#fff;color:#12324f;font-size:16px;display:flex;align-items:center;justify-content:center;text-decoration:none}</style>
<button type="button" class="shp" id="shp" data-t="%T%" data-u="%U%">分享這份清單</button>
<div id="shb" hidden><b></b><button type="button">分享清單</button></div><div id="shs" hidden role="dialog" aria-label="分享這份清單"><div><b>分享這份清單</b><a href="https://social-plugins.line.me/lineit/share" target="_blank" rel="nofollow noopener">LINE 分享</a><button type="button" data-k="c">複製連結</button><button type="button" data-k="x">取消</button></div></div>
<script>(function(){var d=document,b=d.getElementById("shp"),r=d.getElementById("shb"),s=d.getElementById("shs");r.querySelector("b").textContent=b.dataset.t.split("｜")[0];
function U(m){var u=b.dataset.u||location.pathname;return location.origin+u+(u.indexOf("?")<0?"?":"&")+"utm_source=share&utm_medium="+m}
function go(){var T=b.dataset.t;if(navigator.share){navigator.share({title:T,text:T,url:U("native")}).catch(function(){});return}
s.hidden=false;s.querySelector("a").href="https://social-plugins.line.me/lineit/share?url="+encodeURIComponent(U("line"))+"&text="+encodeURIComponent(T);s.querySelector("[data-k=c]").textContent="複製連結"}
b.onclick=go;r.querySelector("button").onclick=go;
s.onclick=function(e){var k=e.target.dataset.k,x=b.dataset.t+String.fromCharCode(10)+U("copy");if(e.target===s||k==="x")s.hidden=true;if(k==="c"){try{navigator.clipboard.writeText(x).then(function(){e.target.textContent="已複製，貼給客人就好"},function(){prompt("複製這段文字",x)})}catch(y){prompt("複製這段文字",x)}}};
if(b.dataset.u)return;function f(){var h=d.querySelector("header.top"),y=h&&!h.classList.contains("hd-hide")?Math.max(0,h.getBoundingClientRect().bottom):0;r.hidden=b.getBoundingClientRect().bottom>y;r.style.top=y+"px"}
addEventListener("scroll",function(){f();clearTimeout(f.t);f.t=setTimeout(f,320)},{passive:true})})()</script>""")
def share_bar(path, s):
    if not isinstance(s, str) or not path.endswith(".html") or 'class="card"' not in s or 'id="l2bb"' in s or 'id="shp"' in s or path.startswith(("site/h/", "site/i/")): return s
    m = re.search(r"<h1[^>]*>(.*?)（(\d+)\s*[件筆]）</h1>", s, re.S)
    if not m or m.group(2) == "0": return s
    nm = re.sub(r"<[^>]+>", "", m.group(1)).split("｜")[0].strip()
    s = s[:m.end()] + SHP.replace("%T%", f"{nm} {m.group(2)} 件｜Tomin104 法拍網 Pitt&amp;Anna").replace("%U%", "") + s[m.end():]
    im = re.search(r'class="card".{0,1500}?<img loading="lazy" src="([^"]+)"', s, re.S)
    if im:
        s = re.sub(r'<meta property="og:image:(?:width|height)" content="[^"]*">', "", s)
        s = re.sub(r'(<meta property="og:image" content=")[^"]*', lambda k: k.group(1) + im.group(1), s, count=1)
    return s
# 2026-12-07 Anna「我不要照片被複製」：物件照片不接觸控（長按、右鍵按到的是外框），外框與連結關掉長按選單，角落疊淡淡網址（截圖也帶得走）。
# 原圖檔、alt、分享預覽圖都不變；文字、電話照常可選取複製
NOCOPY = ("""<style id="nocopy">img[src*="104woo.com"],img[src*="/rt/"],img[src*="/t/Media"],img[src*="/t/www"]{pointer-events:none;-webkit-touch-callout:none;-webkit-user-select:none;user-select:none;-webkit-user-drag:none}
a.card,a.tk-img,a.r,a.crs,.hsr a,.cd a,.cv,.gal,.gth,.ph,.cri{-webkit-touch-callout:none}.cv,.tk-img,.gal,.gth,.ph,.cri,.rs .p{-webkit-user-select:none;user-select:none}
.cv:has(img)::after,.tk-img:has(img)::after,.gal:has(img)::after,.cri:has(img)::after,.ph:has(img)::after,.rs .p:has(img)::after{content:"tomin104.com";position:absolute;right:10px;top:50%;z-index:1;pointer-events:none;color:rgba(255,255,255,.72);font:600 13px/1.2 sans-serif;text-shadow:0 0 3px rgba(0,0,0,.6)}
.gal:has(img)::after{top:auto;right:auto;bottom:12px;left:12px;font-size:15px}.rs .p:has(img)::after,.ph:has(img)::after{top:auto;right:auto;bottom:4px;left:4px;font-size:10px}.gal{position:relative}
.grid>*{min-width:0;max-width:100%}.grid>.card{content-visibility:auto;contain-intrinsic-size:auto 356px auto 470px}.card .cv{aspect-ratio:4/3;overflow:hidden;background:#e8eef2}.card .cv img,.card .cv .noimg{width:100%;height:100%!important;object-fit:cover}.card .cv .sw{height:100%}
.gal.sl .slt img,.gal.sl .slt img:first-child{flex:0 0 100%;width:100%;height:auto!important;aspect-ratio:4/3;max-height:none;object-fit:cover;background:#e8eef2}.gal.sl .slt img.odd,.gal.sl .slt img.odd:first-child{object-fit:contain}
.gth{align-items:center}.gth img{flex:0 0 68px!important;width:68px!important;height:51px!important;min-height:51px;aspect-ratio:auto!important;object-fit:cover!important}@media(min-width:900px){.gal.sl .slt{max-height:560px}.gal.sl .slt img,.gal.sl .slt img:first-child{max-height:560px;object-fit:contain}}</style>
<script>(function(){addEventListener("load",function(){setTimeout(function(){var i=document.querySelector(".slt img[data-full]");if(!i)return;var n=new Image();n.onload=function(){i.src=n.src};n.src=i.dataset.full},800)});[].forEach.call(document.querySelectorAll(".slt img"),function(i){function f(){var k=i.naturalWidth/i.naturalHeight;if(k&&(k<1.15||k>1.85))i.classList.add("odd")}i.complete?f():i.addEventListener("load",f)});var Q=".cv,.tk-img,.gal,.gth,.ph,.cri,.rs .p,.hsr a";function h(e){var t=e.target;if(t&&t.closest&&t.closest(Q))e.preventDefault()}document.addEventListener("contextmenu",h);
document.addEventListener("dragstart",function(e){var t=e.target;if(t&&t.querySelector&&(t.tagName==="IMG"||t.querySelector("img")))e.preventDefault()})})()</script>""")
# 2026-12-23 Anna「字體很 AI」「客戶多是中高齡，字要清楚、盡量大」：全站黑體、內文 18px、最小 16px（write 時統一套）
BIGFONT_CSS = 'body{font-family:"Noto Sans TC","Microsoft JhengHei","PingFang TC","Heiti TC",sans-serif!important;font-size:18px!important;line-height:1.8!important;color:#1a1a1a!important;letter-spacing:.02em}h1,h2,h3,h4,h2.sec,.ch,.card .b h3,.card .pr b,.price,header.top a.logo,.logo b{font-family:inherit!important;letter-spacing:0!important;font-weight:700!important}h1{font-size:28px!important;line-height:1.4!important}h2{font-size:23px!important;line-height:1.4!important}h3{font-size:20px!important}p,li,td,th,dd,dt,label,summary,.lead,.kv,.card .b{font-size:18px!important}small,.small,.note,.bc,.hint,figcaption,.meta,.card .b .m{font-size:16px!important;color:#333!important}.btn,button,input,select,textarea{font-size:18px!important}.btn{padding:12px 20px!important;min-height:48px}nav a,.tn a,.sn a{font-size:16px!important}'
# 12/23 Anna 給透明房訊 App 截圖「這樣的字體跟排版呢」：區塊標題綠色條、重點數字三格表、表格加框線、手機滿版
BIGFONT_CSS += '.box>h2,section>h2{background:#e3f4da!important;border:1px solid #a8d394!important;border-left:1px solid #a8d394!important;border-radius:0!important;padding:10px 12px!important;color:#12301c!important;text-align:left!important;font-size:21px!important}.box>h2::before,.box>h2::after,section>h2::before{display:none!important}.kst{display:grid!important;grid-template-columns:repeat(3,1fr)!important;gap:0!important;border:1px solid #a8d394!important;border-radius:0!important;padding:0!important;background:#fff!important}.kst>div{display:flex!important;flex-direction:column!important;border-right:1px solid #a8d394;padding:0!important;text-align:center;background:#fff!important;border-radius:0!important}.kst>div:last-child{border-right:0}.kst span{order:-1;background:#e3f4da;padding:6px 2px;font-size:17px!important;color:#12301c!important;border-bottom:1px solid #a8d394}.kst b{padding:10px 2px;font-size:22px!important}table{border-collapse:collapse!important;width:100%}table td,table th{border:1px solid #c5dcb8!important;padding:10px 10px!important;vertical-align:top}table td:first-child{background:#f2f9ee;color:#12301c;white-space:nowrap;width:30%}@media(max-width:768px){ .box{margin-left:0!important;margin-right:0!important;border-radius:0!important;padding:12px 10px!important;box-shadow:none!important} .box>h2,section>h2{margin:-12px -10px 12px!important} main,.wrap,.main,.container{padding-left:4px!important;padding-right:4px!important}}'
AUTOSL_JS = '<script>(function(){function L(i){if(i&&i.dataset&&i.dataset.src&&!i.getAttribute("src"))i.src=i.dataset.src}document.addEventListener("scroll",function(e){var t=e.target;if(!t||!t.classList||!t.classList.contains("slt"))return;var k=Math.round(t.scrollLeft/(t.clientWidth||1)),c=t.children;L(c[k]);L(c[k+1]);L(c[k+2])},true)})();</script><script>(function(){if(matchMedia("(prefers-reduced-motion: reduce)").matches)return;document.querySelectorAll(".gal.sl .slt").forEach(function(t){var n=t.children.length;if(n<2)return;var stop=false;["touchstart","pointerdown","wheel","keydown"].forEach(function(v){t.addEventListener(v,function(){stop=true},{passive:true})});[].forEach.call(t.parentNode.querySelectorAll("button"),function(b){b.addEventListener("click",function(){stop=true})});var g=t.parentNode.parentNode.querySelector(".gth");if(g)g.addEventListener("click",function(){stop=true});setInterval(function(){if(stop||document.hidden)return;var r=t.getBoundingClientRect();if(r.bottom<0||r.top>innerHeight)return;var i=(Math.round(t.scrollLeft/t.clientWidth)+1)%n;t.scrollTo({left:i*t.clientWidth,behavior:"smooth"})},3500)})})();</script>'
def _bigfont(s):
    s = re.sub(r"font-size:\s*(\d+(?:\.\d+)?)px", lambda m: "font-size:16px" if float(m.group(1)) < 16 else m.group(0), s)
    s = re.sub(r"font-size:\s*(0?\.\d+)(em|rem)", lambda m: "font-size:.9" + m.group(2) if float(m.group(1)) < .9 else m.group(0), s)
    return s.replace("</head>", "<style>" + BIGFONT_CSS + "</style></head>", 1)
def write(path, s):
    if isinstance(s, str) and path.endswith(".html") and "</head>" in s and "BIGFONT" not in path: s = _bigfont(s)
    if isinstance(s, str) and path.endswith(".html") and 'class="slt"' in s: s = s.replace("</body>", AUTOSL_JS + "</body>", 1)   # 12/23 Anna「照片可以動畫瀏覽」：照片每 3.5 秒自動換下一張，客人一碰就停
    if isinstance(s, str) and path.startswith("site/h/") and 'class="gfull"' in s:   # 12/08：手機物件頁第一屏沒有頁首，一開始就決定，畫面不會跳一下；小圖列先留位置
        s = re.sub(r"(<body[^>]*>)", lambda m: m[1] + '<style>@media(max-width:768px){body.atop header.top{display:none}}</style><script>if(matchMedia("(max-width:768px)").matches&&!location.hash)document.body.classList.add("dpg","atop")</script>', s, count=1)
    if isinstance(s, str) and path.endswith(".html") and 'id="nocopy"' not in s and ("104woo.com" in s or "/rt/" in s or '"/t/' in s or 'class="card"' in s or 'class="gfull"' in s or path in ("site/map.html", "site/pk.html")): s = s.replace("</body>", NOCOPY + "</body>", 1)
    s = share_bar(path, _sub_insert(path, s))
    if isinstance(s, str) and path.endswith((".html", ".xml")): s = s.replace("第4拍以上", "最後一拍").replace("第4拍", "最後一拍")   # 12/04 Anna：第四拍改成最後一拍
    _src = _line_src(path)   # 2026-12-04 LINE@ 按鈕加 data-src（h／首頁／area），/api/click 分來源計數
    if _src and isinstance(s, str): s = re.sub(r'<a ((?:(?!data-src)[^>])*?href="https://lin\.ee/Y2bGSIB")', lambda m: f'<a data-src="{_src}" ' + m.group(1), s)
    WRITTEN.add(os.path.normpath(path))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    open(path, "w", encoding="utf-8").write(s)

# ---------- 新首頁（preview-home）動態區塊：隨每日資料自動更新 ----------
def _open_date(x):
    m = re.fullmatch(r"(\d+)/(\d+)/(\d+)", x.get("資訊", {}).get("開標日期", ""))
    if not m: return ""
    try: return datetime.date(int(m.group(1)) + 1911, int(m.group(2)), int(m.group(3))).isoformat()
    except ValueError: return ""

def _live_pick(n=6):
    """本週新增優先，各縣市最多取兩筆（需有照片）；不足再用 7 天內開標補滿"""
    pool = [x for x in new_items() if photos(x)]
    pool.sort(key=lambda x: (x.get("新增日", ""), ), reverse=True)
    out, per = [], {}
    for x in pool:
        c = x["區域"][:2]
        if per.get(c, 0) < 2:
            out.append(x); per[c] = per.get(c, 0) + 1
    for x in pool + [y for y in upcoming(7) if photos(y)]:
        if len(out) >= n: break
        if x not in out: out.append(x)
    out = out[:n]
    out.sort(key=lambda x: (_rank(x), x.get("新增日", "")))
    return out

def _live_card(x):
    inf = x.get("資訊", {})
    ph = photos(x)
    od = _open_date(x)
    price = re.sub(r"^售", "", x["價格"])
    old = f'<s>{e(re.sub(r"^售", "", x["原價"]))}</s>' if x.get("原價") else ""
    tag = "新上架" if _within(x.get("新增日", "")) else ""
    r = round_of(x)
    meta = "｜".join(filter(None, [x["區域"].split("-")[0], x["類型"].split("_")[0], x["格局坪數"]]))
    od_txt = re.sub(r"^\d+/", "", inf.get("開標日期", ""))
    lo = f'<p class="live-open is-soon">{YING}</p>' if is_ying(x) else f'<p class="live-open" data-open="{od}">{e(od_txt)} 開標</p>'
    return (f'<a class="live-card" href="/h/{e(x["編號"])}">'
            f'<div class="live-img"><img loading="lazy" decoding="async" width="400" height="300" src="{e(ph[0])}" alt="{e(x["地址"])} 法拍屋照片"{img_fb(ph)}>'
            f'{"<span class=live-tag>"+tag+"</span>" if tag else ""}</div>'
            f'<div class="live-body">{lo}'
            f'<h3>{e(x["地址"])}</h3><p class="live-meta-line">{e(meta)}{"｜公告應買" if is_ying(x) else ("｜第%d拍" % r) if r else ""}</p>'
            f'<p class="live-price"><span>底價</span><b>{old}{e(price)}</b></p></div></a>')

def home_live_html():
    total = len(ITEMS)
    tri = ITEMS
    cnt = dict(_city_counts())
    new_n, soon_n = len(new_items()), len(upcoming(7))
    idx = [[x["區域"][:2], x["類型"].split("_")[0], round(price_num(x["價格"]) / 10000)] for x in tri]
    chips = "".join(f'<a href="/list?c={c}">{c}<b>{n}</b></a>' for c, n in cnt.items())
    day = UPDATED[5:10].replace("-", "/")
    return ('<!--LIVE:start-->'
            '<section class="live-strip" id="live" aria-labelledby="live-title"><div class="container">'
            '<a class="resume-link" id="resume-link" href="/list" hidden></a>'
            '<div class="live-head"><div><p class="eyebrow">LIVE / 最新案件</p><h2 id="live-title">本週新增法拍物件</h2></div>'
            f'<p class="live-stats">資料更新 {day}　上架 <b data-total>{total}</b> 筆・本週新增 <b>{new_n}</b> 筆・7 天內開標 <b>{soon_n}</b> 筆</p></div>'
            f'<div class="live-chips" aria-label="依縣市瀏覽">{chips}<a class="chip-all" href="/list">全部 {total} 筆 →</a></div>'
            f'<div class="live-grid">{"".join(_live_card(x) for x in _live_pick())}</div>'
            f'<p class="live-more"><a class="button button-navy" href="/list">瀏覽全部 {total} 筆法拍物件 <span aria-hidden="true">↗</span></a></p>'
            f'<script type="application/json" id="live-index">{jd(idx)}</script>'
            '</div></section><!--LIVE:end-->')

def _city_counts():
    """各縣市件數，台北／新北／桃園在前，其餘依件數多到少"""
    c = {}
    for x in ITEMS: c[x["區域"][:2]] = c.get(x["區域"][:2], 0) + 1
    return sorted(c.items(), key=lambda t: ({"台北": 0, "新北": 1, "桃園": 2}.get(t[0], 3), -t[1], t[0]))

_CITY_FULL = {"台北": "台北市", "新北": "新北市", "桃園": "桃園市", "台中": "台中市", "台南": "台南市", "高雄": "高雄市", "基隆": "基隆市", "苗栗": "苗栗縣", "彰化": "彰化縣", "南投": "南投縣", "雲林": "雲林縣", "屏東": "屏東縣", "宜蘭": "宜蘭縣", "花蓮": "花蓮縣", "台東": "台東縣", "澎湖": "澎湖縣", "金門": "金門縣", "連江": "連江縣"}

def _home_regions(t):
    """首頁找屋的縣市按鈕與諮詢表單選項：跟著實際有物件的縣市產生"""
    names = [_CITY_FULL.get(c, c) for c, _ in _city_counts()]
    st = "flex:0 0 auto;font-size:16px;min-height:40px;padding:0 14px"
    tabs = "".join('<button type="button" data-region="%s" aria-pressed="%s" style="%s">%s</button>' % (e(n), "true" if i == 0 else "false", st, e(n)) for i, n in enumerate(names))
    t = re.sub(r'<div class="region-tabs"([^>]*)>.*?</div>', lambda m: '<div class="region-tabs"' + m[1] + ' style="display:flex;flex-wrap:wrap">' + tabs + "</div>", t, count=1, flags=re.S)
    opts = "".join("<option>%s</option>" % e(n) for n in names) + "<option>其他地區／尚未決定</option>"
    return re.sub(r'(<select id="inquiry-region">).*?(</select>)', lambda m: m[1] + opts + m[2], t, count=1, flags=re.S)

def write_home():
    """新首頁：由 tpl/home.html 產生 site/index.html（資產在 site/home/）"""
    t = open("tpl/home.html", encoding="utf-8").read()
    t = _home_regions(t)
    blk = home_live_html()
    if "<!--LIVE:start-->" in t:
        t = re.sub(r"<!--LIVE:start-->.*?<!--LIVE:end-->", lambda m: blk, t, flags=re.S)
    else:
        t = t.replace('<nav class="quick-routes', blk + '\n    <nav class="quick-routes', 1)
    t = re.sub(r'(data-total>)\d+', lambda m: m.group(1) + str(len(ITEMS)), t)
    t = t.replace('<meta name="robots" content="noindex,nofollow,noarchive">', '<meta name="robots" content="index,follow,max-image-preview:large">')
    t = re.sub(r'\s*<div class="preview-note">.*?</div>', '', t, count=1, flags=re.S)
    t = t.replace("https://tomin104.com/preview-home/assets/", SITE + "/home/assets/").replace("https://tomin104.com/preview-home/", SITE + "/")
    t = t.replace('"./', '"/home/')
    t = re.sub(r"\s*<!--PROMO:start-->.*?<!--PROMO:end-->", "", t, flags=re.S)
    t = t.replace('<a class="skip-link" href="#main">跳至主要內容</a>', '<a class="skip-link" href="#main">跳至主要內容</a>' + promo_banner(), 1)
    t = t.replace("</body>", CLICK_JS + "</body>", 1)
    # 2026-12-25 營運總管（Anna「他的首頁主打排序也請設定一樣」）：data/home_pins.json 依序列主打；live=false 只出預覽 /preview-home-pins，Anna 看過才改 live
    try: _pj = json.load(open("data/home_pins.json", encoding="utf-8"))
    except Exception: _pj = {}
    _byid = {x["編號"]: x for x in ITEMS}
    _pins = [_byid[h] for h in _pj.get("pins", []) if h in _byid and live(_byid[h]) and photos(_byid[h])]
    if _pins:
        _pb = ('<!--PINS:start--><section class="live-strip" id="pins" aria-labelledby="pins-title"><div class="container"><div class="live-head"><div><p class="eyebrow">主打推薦</p>'
               f'<h2 id="pins-title">本週主打法拍物件</h2></div><p class="live-stats">共 <b>{len(_pins)}</b> 件，依開標日與熱門程度排序</p></div>'
               f'<div class="live-grid">{"".join(_live_card(x) for x in _pins)}</div></div></section><!--PINS:end-->')
        _t2 = t.replace("<!--LIVE:start-->", _pb + "<!--LIVE:start-->", 1); _pv = _t2.replace('<meta name="robots" content="index,follow,max-image-preview:large">', '<meta name="robots" content="noindex,nofollow,noarchive">')
        _pv = re.sub(r'<link rel="canonical"[^>]*>', '', _pv)
        write("site/preview-home-pins/index.html", _pv)
        if _pj.get("live"): t = _t2
    write("site/index.html", t)

# ---------- 活動頁：年前上車｜2 萬代標券（2026-11-18 Anna 同意上線；活動至 2027/2/5 除夕） ----------
PROMO_END = datetime.date(2026, 11, 18)   # 2026-11-19 Anna：代標券全面取消（原訂至 2027/2/5）；過期後首頁橫幅、連結自動消失，活動頁改取消公告、不收錄
PROMO_CLAIM = "https://lin.ee/z4MUUbK"   # 領券
PROMO_LINE = "https://lin.ee/Y2bGSIB"    # 加 LINE@ 好友
PROMO_COMPANY = "財欣不動產管理顧問有限公司"
# 活動辦法全文：照定稿，一字不刪（來源：00_法拍事業部/01_營運總管/年前上車_上線素材_20261118.md）
PROMO_RULES = [
    "活動期間：即日起至 2027/2/5（除夕）23:59 止，以簽訂委託書之日期為準。",
    "名額：優惠券限量 30 張，送完即止，以 LINE@ 領取紀錄為準；額滿即停止領取，已領取者於活動期間內仍可使用。",
    "參加方式：加入 Tomin104 法拍網 LINE@（@tomin104）並領取「全程代標服務折 20,000 元」優惠券，於簽訂委託時出示，始得使用。未領券者不適用。",
    "適用範圍：限「全程代標服務」。單純聲請點交、包辦點交等其他服務不適用。",
    "折抵方式：得標並收取服務費時，自服務費中折抵新台幣 20,000 元；未得標不收取服務費，亦不予折抵。優惠券不得兌換現金、不找零。",
    "每一案件限用一張，每張限用一次，不得轉讓、不得與其他優惠併用。",
    "服務費依委託書約定之收費標準計算；優惠內容以委託書記載為準。",
    "法院拍賣之底價、拍次、開標日期、點交與否等，均以法院公告為準。本公司提供專業評估與投標協助，不保證得標，亦不保證投資報酬。",
    "本公司保留修改、暫停或終止本活動之權利，如有變更，以 LINE@ 公告為準。",
]
PROMO_SIGN = "財欣不動產管理顧問有限公司｜Pitt 0918-313-888｜Anna 0986-678-928"
PROMO_CSS = ("<style>.pm{max-width:760px;margin:0 auto}.pm-hero{text-align:center;background:#fbf7ef;border:1px solid #e6d6b4;border-radius:10px;padding:22px 16px 18px;margin-bottom:16px}"
             ".pm-hero .eb{color:#8a6a2f;font-size:14px;letter-spacing:.08em;margin:0 0 6px}.pm-hero h1{font-size:clamp(26px,7vw,40px);line-height:1.25;margin:0 0 10px;color:#18354b}"
             ".pm-hero .lead{font-size:17px;line-height:1.7;margin:0 0 6px;color:#222}.pm-tag{display:inline-block;background:#fff;border:1px solid #d9b97a;color:#18354b;border-radius:999px;padding:6px 14px;font-weight:700;margin:6px 0 4px}"
             ".pm-cta{display:flex;flex-direction:column;gap:10px;margin:16px auto 4px;max-width:420px}.pm-cta a{display:block;text-align:center;text-decoration:none;font-weight:700;font-size:18px;border-radius:8px;padding:15px 12px}"
             ".pm-cta .c1{background:#05a14b;color:#fff}.pm-cta .c2{background:#18354b;color:#fff}.pm-cta small{display:block;font-weight:400;font-size:13px;opacity:.9;margin-top:2px}"
             ".pm-img{margin:0 0 16px;text-align:center}.pm-img img{width:100%;max-width:560px;height:auto;border-radius:10px;border:1px solid #e6d6b4}"
             ".pm-rules ol{padding-left:1.4em;margin:8px 0 12px}.pm-rules li{line-height:1.8;margin:0 0 8px}.pm-sign{font-weight:700;color:#18354b;line-height:1.8}"
             ".pm-contact a{display:inline-block;margin:6px 10px 0 0;padding:10px 14px;border:1px solid #18354b;border-radius:6px;text-decoration:none;color:#18354b;font-weight:700}"
             ".pm-upd{color:#666;font-size:13px;margin:10px 0 0}.pm-end{background:#fff3cd;border:1px solid #e0c36a;border-radius:8px;padding:10px 14px;font-weight:700}"
             ".pm-tbl{width:100%;border-collapse:collapse;margin-top:10px;font-size:15px}.pm-tbl th,.pm-tbl td{border:1px solid #e2e2de;padding:8px 10px;text-align:left;vertical-align:top;line-height:1.6}.pm-tbl th{background:#f6f2ea;color:#18354b;white-space:nowrap;width:7.5em}"
             "@media(max-width:480px){.pm-tbl th{white-space:normal;width:5.5em}}"
             "@media(min-width:640px){.pm-cta{flex-direction:row}.pm-cta a{flex:1}}</style>")

PROMO_UPDATED = "2026-11-18"   # 活動內容更新日（改活動辦法時一起改）
PROMO_FAQ = [
    ("年前上車 2 萬代標券到什麼時候？", "活動至 2027/2/5（除夕）23:59 止，以簽訂委託書之日期為準；優惠券限量 30 張，送完即止。"),
    ("怎麼領 2 萬代標券？", "加入 Tomin104 法拍網 LINE@（@tomin104）領取「全程代標服務折 20,000 元」優惠券，簽訂委託時出示才能使用；未領券者不適用。"),
    ("沒有得標也會折 2 萬嗎？", "不會。得標並收取服務費時，才自服務費中折抵新台幣 20,000 元；未得標不收取服務費，亦不予折抵。"),
    ("聲請點交、包辦點交可以用這張券嗎？", "不行。優惠限「全程代標服務」，單純聲請點交、包辦點交等其他服務不適用。"),
    ("委託代標保證得標嗎？", "不保證。本公司提供專業評估與投標協助，不保證得標，亦不保證投資報酬；底價、拍次、開標日期、點交與否等，均以法院公告為準。"),
]

def promo_page():
    # 2026-11-26：代標券 11/19 已全面取消，活動頁只留取消公告（noindex）；原活動內容與 Offer 結構化資料一併拿掉
    notice = '<p class="pm-end">本活動已取消，不再發放代標券。服務與收費請見<a href="/fees">服務與收費</a>，有問題歡迎 LINE@ 詢問。</p>'
    return page("年前上車活動已取消｜" + NAME, "年前上車代標券活動已取消。", "/promo", '<nav class="bc"><a href="/">首頁</a> › 活動</nav><h1>年前上車活動已取消</h1>' + notice).replace("index,follow,max-image-preview:large,max-snippet:-1", "noindex,follow")

def promo_banner():
    """首頁最上方活動橫幅：活動期間（至 2027/2/5）才出現，過期自動消失"""
    if _today() > PROMO_END: return ""
    href = e("/promo?utm_source=tomin104&utm_medium=home_banner&utm_campaign=nianqian2w")
    return ('<!--PROMO:start--><a class="promo-bar" href="' + href + '" style="display:block;background:#18354b;color:#fff;text-align:center;text-decoration:none;'
            'padding:10px 12px;font-size:clamp(14px,3.9vw,16px);line-height:1.5;font-weight:700;border-bottom:3px solid #d9b97a">'
            '<span style="color:#f1d48f">年前上車｜2 萬代標券</span>（限量 30 名，至 2/5 除夕）'
            '<span style="display:inline-block;margin-left:6px;background:#d9b97a;color:#18354b;border-radius:999px;padding:2px 12px;font-size:14px">看活動辦法 →</span></a><!--PROMO:end-->')

exec(compile(open("learn.py", encoding="utf-8").read(), "learn.py", "exec"))
exec(compile(open("helper.py", encoding="utf-8").read(), "helper.py", "exec"))
exec(compile(open("landshare.py", encoding="utf-8").read(), "landshare.py", "exec"))
exec(compile(open("portal.py", encoding="utf-8").read(), "portal.py", "exec"))   # 2026-12-23 大類選單、開標資訊、綜合查詢   # 2026-12-22 /land 法拍土地、/share 持分物件

MAP_IDS, MAP_AREAS = set(), set()   # 2026-11-25 有座標的物件與行政區（詳情頁、區域頁才放地圖）
MAP_PASS_HASH = 2008841021   # 內部版密碼的 djb2 雜湊（密碼不寫在程式裡，請向 Anna 索取）

DASH_HTML = r"""<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>客人在看哪些案子｜內部儀表板</title><style>body{font-family:system-ui,"Noto Sans TC",sans-serif;margin:0;background:#f6f4ef;color:#222}main{max-width:1000px;margin:0 auto;padding:16px}
h1{font-size:20px;margin:4px 0 12px}.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:12px}.bar button{padding:7px 14px;border:1px solid #c9c2b2;background:#fff;border-radius:999px;cursor:pointer}.bar button.on{background:#1d3b53;color:#fff;border-color:#1d3b53}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-bottom:14px}.cards div{background:#fff;border:1px solid #e2e2de;border-radius:10px;padding:12px}.cards b{display:block;font-size:24px;color:#1d3b53}.cards span{font-size:13px;color:#666}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid #e2e2de;border-radius:10px;overflow:hidden;font-size:14px}th,td{padding:8px 10px;border-bottom:1px solid #f0eee8;text-align:left;vertical-align:top}th{background:#faf9f6;font-weight:600;cursor:pointer;white-space:nowrap}td.n{text-align:right;font-variant-numeric:tabular-nums}
a{color:#1d3b53}.note{font-size:13px;color:#666;margin:10px 0}#login{background:#fff;border:1px solid #e2e2de;border-radius:10px;padding:16px;max-width:420px}#login input{width:100%;padding:9px;font-size:16px;margin:8px 0;box-sizing:border-box}
.small{font-size:12px;color:#888}h2{font-size:16px;margin:18px 0 8px}</style></head><body><main>
<h1>客人在看哪些案子</h1>
<div id="login"><p>請輸入管理密碼（Cloudflare 設定的 ADMIN_KEY）。只存在這台裝置，不會傳到其他地方。</p><input id="k" type="password" autocomplete="current-password"><button id="go">查看</button><p id="err" class="note"></p></div>
<div id="app" hidden>
<div class="bar"><button data-d="1">今天</button><button data-d="7" class="on">近 7 天</button><button data-d="30">近 30 天</button><button data-d="0">全部</button><span class="small" id="upd"></span></div>
<div class="cards"><div><b id="cv">0</b><span>物件頁瀏覽</span></div><div><b id="cl">0</b><span>按 LINE@</span></div><div><b id="cc">0</b><span>要健檢</span></div><div><b id="cn">0</b><span>被看過的案子</span></div><div><b id="cs">0</b><span>從 Google 等搜尋來</span></div><div><b id="cnv">0</b><span>新訪客／回訪</span></div></div>
<table id="t"><thead><tr><th data-s="name">案子</th><th data-s="view">瀏覽</th><th data-s="srch">搜尋來</th><th data-s="line">LINE@</th><th data-s="check">健檢</th><th data-s="last">最後一次</th></tr></thead><tbody></tbody></table>
<h2>每天瀏覽（12/22 Anna：要看到我們的瀏覽率）</h2><p class="small" id="kpi"></p><table id="daily"><thead><tr><th>日期</th><th>物件頁瀏覽</th><th>新訪客</th><th>回訪</th><th>搜尋來</th><th>按 LINE@</th></tr></thead><tbody></tbody></table><h2>物件頁瀏覽從哪裡來</h2><table id="vsrc"><tbody></tbody></table><h2>待拍案子還沒被搜尋到的（期間內 0 次搜尋來）</h2><p class="small">這些案子要繼續做標題、內文與內部連結優化。</p><table id="nos"><tbody></tbody></table><h2>LINE@ 按鈕從哪類頁面按的</h2><table id="src"><tbody></tbody></table>
<h2>從哪裡來（網址帶 utm 的造訪）</h2><table id="utm"><tbody></tbody></table>
<p class="note">瀏覽數從 12/04 改版上線後開始記（同一個分頁同一頁只算一次；網址帶 ?test 的內部測試裝置不算）。LINE@ 點擊從 11/25 開始記。數字每次打開這頁都是最新的。</p>
<p class="small"><a href="#" id="out">登出這台裝置</a></p></div>
<script>
var KEY="t104_admin",rows=[],days=7,sortK="view",names={};
function $(i){return document.getElementById(i)}
function csv(t){var o=[],r=[],c="",q=false;for(var i=0;i<t.length;i++){var ch=t[i];if(q){if(ch=='"'&&t[i+1]=='"'){c+='"';i++}else if(ch=='"')q=false;else c+=ch}else if(ch=='"')q=true;else if(ch==","){r.push(c);c=""}else if(ch=="\n"){r.push(c.replace(/\r$/,""));o.push(r);r=[];c=""}else c+=ch}if(c||r.length){r.push(c);o.push(r)}return o}
function load(k){fetch("/api/click",{headers:{Authorization:"Bearer "+k}}).then(function(r){if(r.status==403)throw "密碼不對";if(!r.ok)throw "讀取失敗（"+r.status+"）";return r.text()}).then(function(t){localStorage.setItem(KEY,k);rows=csv(t.replace(/^﻿/,"")).slice(1).filter(function(r){return r.length>=4});$("login").hidden=true;$("app").hidden=false;$("upd").textContent="讀取時間 "+new Date().toLocaleString("zh-TW");draw()}).catch(function(e){$("err").textContent=e;localStorage.removeItem(KEY)})}
fetch("/map.json").then(function(r){return r.json()}).then(function(j){(j.items||[]).forEach(function(x){names[x.i]=(x.m?x.m+"｜":"")+x.a+"｜第"+x.r+"拍 "+x.o})}).catch(function(){}).then(draw);
function since(){if(!days)return "0000";var d=new Date(Date.now()+8*3600e3-(days-1)*864e5);return d.toISOString().slice(0,10)}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function draw(){if(!rows.length&&$("app").hidden)return;var s0=since(),m={},src={},utm={},vs={},tv=0,tl=0,tc=0,ts=0,nv=[0,0];
var dy={};rows.forEach(function(r){var d=r[0],b=r[1],p=r[2],n=+r[3]||0;if(d<s0)return;var q=dy[d]=dy[d]||{v:0,n:0,r:0,s:0,l:0};if(b=="view")q.v+=n;if(b=="line@")q.l+=n;if(b=="訪客")q[p=="新"?"n":"r"]+=n;if(/^view@(google|bing|yahoo)$/.test(b))q.s+=n;
if(b.indexOf("utm:")==0){var k=b.slice(4)+"｜"+p;utm[k]=(utm[k]||0)+n;return}
if(b=="line@來源"){src[p]=(src[p]||0)+n;return}
if(b=="訪客"){nv[p=="新"?0:1]+=n;return}
if(b.indexOf("view@")==0){var vr=b.slice(5);vs[vr]=(vs[vr]||0)+n;var hs=(p.match(/^\/h\/(H[WH]\d+)/)||[])[1];if(hs&&/^(google|bing|yahoo)$/.test(vr)){ts+=n;var os=m[hs]=m[hs]||{id:hs,view:0,srch:0,line:0,check:0,last:""};os.srch+=n}return}
var h=(p.match(/^\/h\/(H[WH]\d+)/)||[])[1];if(b=="line@")tl+=n;if(b=="check")tc+=n;if(b=="view")tv+=n;if(!h)return;
var o=m[h]=m[h]||{id:h,view:0,srch:0,line:0,check:0,last:""};if(b=="view")o.view+=n;if(b=="line@")o.line+=n;if(b=="check")o.check+=n;if(d>o.last)o.last=d});
var list=Object.values(m);list.forEach(function(o){o.name=names[o.id]||o.id});
list.sort(function(a,b){return sortK=="name"?a.name.localeCompare(b.name):(b[sortK]>a[sortK]?1:b[sortK]<a[sortK]?-1:b.view-a.view)});
$("daily").tBodies[0].innerHTML=Object.keys(dy).sort().reverse().map(function(d){var q=dy[d];return "<tr><td>"+d+"</td><td class='n'>"+q.v+"</td><td class='n'>"+q.n+"</td><td class='n'>"+q.r+"</td><td class='n'>"+q.s+"</td><td class='n'>"+q.l+"</td></tr>"}).join("")||"<tr><td colspan=6>還沒有資料</td></tr>";var Y=new Date(Date.now()+8*3600e3-864e5).toISOString().slice(0,10),W=new Date(Date.now()+8*3600e3-7*864e5).toISOString().slice(0,10),y1=0,w7=0;rows.forEach(function(r){if(r[1]!="view")return;if(r[0]==Y)y1+=+r[3]||0;if(r[0]>=W&&r[0]<=Y)w7+=+r[3]||0});$("kpi").textContent="KPI：昨日物件頁瀏覽 "+y1+"、近 7 天 "+w7+"（不含今天）";$("cv").textContent=tv;$("cl").textContent=tl;$("cc").textContent=tc;$("cn").textContent=list.length;$("cs").textContent=ts;$("cnv").textContent=nv[0]+"／"+nv[1];
$("vsrc").tBodies[0].innerHTML=Object.entries(vs).sort(function(a,b){return b[1]-a[1]}).map(function(e){return "<tr><td>"+esc(e[0])+"</td><td class='n'>"+e[1]+"</td></tr>"}).join("")||"<tr><td>12/22 改版上線後開始記</td></tr>";
$("nos").tBodies[0].innerHTML=Object.keys(names).filter(function(i){return !(m[i]&&m[i].srch)}).slice(0,200).map(function(i){return "<tr><td><a href='/h/"+i+"' target='_blank'>"+esc(names[i])+"</a></td></tr>"}).join("");
$("t").tBodies[0].innerHTML=list.map(function(o){return "<tr><td><a href='/h/"+o.id+"' target='_blank'>"+esc(o.name)+"</a><div class='small'>"+o.id+"</div></td><td class='n'>"+o.view+"</td><td class='n'>"+o.srch+"</td><td class='n'>"+o.line+"</td><td class='n'>"+o.check+"</td><td>"+o.last+"</td></tr>"}).join("")||"<tr><td colspan=6>這段期間還沒有資料</td></tr>";
var S={"h":"物件頁","首頁":"首頁","area":"區頁"};$("src").tBodies[0].innerHTML=Object.keys(src).map(function(k){return "<tr><td>"+esc(S[k]||k)+"</td><td class='n'>"+src[k]+"</td></tr>"}).join("")||"<tr><td>還沒有資料</td></tr>";
$("utm").tBodies[0].innerHTML=Object.entries(utm).sort(function(a,b){return b[1]-a[1]}).slice(0,30).map(function(e){return "<tr><td>"+esc(e[0])+"</td><td class='n'>"+e[1]+"</td></tr>"}).join("")||"<tr><td>還沒有資料</td></tr>"}
document.querySelectorAll(".bar button").forEach(function(b){b.onclick=function(){document.querySelectorAll(".bar button").forEach(function(x){x.classList.remove("on")});b.classList.add("on");days=+b.dataset.d;draw()}});
document.querySelectorAll("#t th").forEach(function(th){th.onclick=function(){sortK=th.dataset.s;draw()}});
$("go").onclick=function(){load($("k").value.trim())};$("k").onkeydown=function(e){if(e.key=="Enter")load($("k").value.trim())};
$("out").onclick=function(e){e.preventDefault();localStorage.removeItem(KEY);location.reload()};
if(localStorage.getItem(KEY))load(localStorage.getItem(KEY));
</script></main></body></html>"""

def map_files():
    """地圖找法拍屋：公開版 /map 與內部版 /i/map（加密碼、不被搜尋、每間可跳 Google Earth、含行情／點交風險／筆記備註）。座標來自 geocode.py。"""
    import geocode
    try: geo = json.load(open("data/geo.json", encoding="utf-8"))
    except Exception: geo = {}
    try: notes = json.load(open("data/internal_notes.json", encoding="utf-8"))
    except Exception: notes = {}
    rows, miss = [], 0
    FEAT = {x["編號"] for x in featured_items()}
    for x in ITEMS:
        g = geo.get(geocode.query_addr(x))
        if not g or g[2] < 0: miss += 1; continue
        inf = x.get("資訊") or {}
        ph = photos(x)
        sz = re.match(r"[\d.]+", x.get("格局坪數") or "")
        up = re.match(r"[\d.]+", inf.get("每坪單價") or "")
        rows.append({"i": x["編號"], "a": re.sub(r"[❶-❿①-⑳？?]", "", inf.get("完整地址") or x["地址"]), "c": area_of(x)[:2], "d": area_of(x)[2:], "t": x["類型"].split("_")[0],
                     "p": round(price_num(x["價格"]) / 10000), "f": round(first_price(x) / 10000), "r": "Y" if is_ying(x) else round_of(x),
                     "o": _open_date(x), "s": x.get("狀態", ""), "j": deliver_of(x), "z": float(sz[0]) if sz else 0, "u": float(up[0]) if up else 0,
                     "y": _age(x), "m": community_of(x), "g": ph[0] if ph else "", "n": 1 if _within(x.get("新增日", "")) else 0,
                     "k": 1 if (_within(x.get("異動日", "")) and x.get("降價前", 0)) else 0, "h": 1 if x["編號"] in FEAT else 0, "x": g[0], "q": g[1], "e": g[2]})
    MAP_IDS.update(r["i"] for r in rows)
    MAP_AREAS.update(r["c"] + r["d"] for r in rows)
    tpl = open("tpl/map.html", encoding="utf-8").read()
    if SEO_P0:   # 12/28 第 21、29 項：地圖只放有座標的物件，數字寫明「可定位」，另列沒座標的件數
        _nm = len(ITEMS) - len(rows)
        tpl = tpl.replace("目前 {{COUNT}} 件", "目前可定位 {{COUNT}} 件").replace("全台 {{COUNT}} 件待標法拍屋標在地圖上", "全台 {{COUNT}} 件可定位的法拍物件標在地圖上（含流標、停拍等追蹤中物件" + (f"；另有 {_nm} 件沒有座標，沒有標在地圖上，可到物件列表查看" if _nm > 0 else "") + "）")
    def render(mode, jsonpath, head):
        return (tpl.replace("{{UPDATED}}", e(UPDATED)).replace("{{COUNT}}", str(len(rows))).replace("{{LINE}}", LINKS["LINE"])
                .replace("{{V}}", re.sub(r"\D", "", UPDATED)).replace("{{MODE}}", mode).replace("{{JSON}}", jsonpath).replace("{{HEAD}}", head))
    # 公開版
    json.dump({"更新時間": UPDATED, "items": rows}, open("site/map.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    write("site/map.html", render("public", "/map.json", "").replace("</body>", CLICK_JS + "</body>", 1))
    # 12/05 Anna 傳 591「PK」：物件比較頁 /pk（最多 4 件，存在瀏覽器 pk104，不用登入）
    _pk = {x["編號"]: {"n": x["地址"], "p": re.sub("^售", "", x["價格"]), "r": "公告應買" if is_ying(x) else (x.get("資訊") or {}).get("拍次", ""), "d": ying_end(x) if is_ying(x) else (x.get("資訊") or {}).get("開標日期", ""),
                      "z": (x.get("資訊") or {}).get("總登記坪數") or x.get("格局坪數", ""), "u": (x.get("資訊") or {}).get("每坪單價", ""), "a": (x.get("資訊") or {}).get("屋齡", ""),
                      "y": x["類型"], "j": deliver_of(x), "i": (photos(x) or [""])[0], "c": area_of(x)} for x in ITEMS}
    write("site/pk.json", json.dumps(_pk, ensure_ascii=False, separators=(",", ":")))
    _pkb = ('<h1>物件比較（PK）</h1><p class="m">在物件頁按照片上的「PK」加入，最多 4 件；資料存在你的手機，不用登入。金額、拍次、點交以法院公告正本為準。</p><div id="pkw" style="overflow-x:auto"></div>'
            '<style>#pkw table{border-collapse:collapse;min-width:100%;font-size:14px}#pkw th,#pkw td{border-bottom:1px solid #e6e2d8;padding:8px;vertical-align:top;text-align:left;min-width:130px}#pkw th{background:#f6f4ef;position:sticky;left:0;min-width:72px;z-index:1}'
            '#pkw img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:8px}#pkw .p{color:#c62828;font-weight:900;font-size:18px}#pkw button{border:1px solid #c9c2b2;background:#fff;border-radius:999px;padding:4px 10px}</style>'
            '<script>(function(){var w=document.getElementById("pkw"),L;try{L=JSON.parse(localStorage.getItem("pk104")||"[]")}catch(e){L=[]}'
            'if(!L.length){w.innerHTML="<p>還沒有加入比較的物件。到物件頁按照片上的「PK」就能加入。</p><p><a class=\\"btn\\" href=\\"/list\\">去找物件</a></p>";return}'
            'fetch("/pk.json").then(function(r){return r.json()}).then(function(D){var X=L.map(function(k){return [k,D[k]]}).filter(function(t){return t[1]});'
            'function e(s){return String(s||"-").replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;","\\"":"&quot;"}[c]})}'
            'var R=[["","i"],["物件","n"],["底價","p"],["拍次","r"],["開標日","d"],["權狀坪數","z"],["每坪","u"],["屋齡","a"],["類型","y"],["點交","j"],["地區","c"]];'
            'var h="<table>"+R.map(function(r){return "<tr><th>"+r[0]+"</th>"+X.map(function(t){var v=t[1][r[1]];if(r[1]==="i")return "<td>"+(v?"<a href=\\"/h/"+t[0]+"\\"><img src=\\""+e(v)+"\\" alt=\\"\\"></a>":"")+"<button data-k=\\""+t[0]+"\\">移除</button></td>";'
            'if(r[1]==="n")return "<td><a href=\\"/h/"+t[0]+"\\">"+e(v)+"</a></td>";if(r[1]==="r")return "<td>第"+e(v)+"拍</td>";return "<td"+(r[1]==="p"?" class=\\"p\\"":"")+">"+e(v)+"</td>"}).join("")+"</tr>"}).join("")+"</table>";w.innerHTML=h;'
            'w.onclick=function(ev){var k=ev.target.dataset&&ev.target.dataset.k;if(!k)return;L=L.filter(function(x){return x!==k});try{localStorage.setItem("pk104",JSON.stringify(L))}catch(e){}location.reload()}})})()</script>')
    write("site/pk.html", page(f"物件比較｜{NAME}", "把想看的法拍物件放在一起比較底價、拍次、開標日、坪數與每坪單價。", "/pk", _pkb).replace('<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1">', '<meta name="robots" content="noindex,follow">'))   # 2026-12-02 地圖頁也記 LINE@ 點擊
    # 內部版（/i/map）：每間帶入內部備註
    irows = [dict(r, n1=notes.get(r["i"], {}).get("行情", ""), n2=notes.get(r["i"], {}).get("風險", ""), n3=notes.get(r["i"], {}).get("筆記", "")) for r in rows]
    os.makedirs("site/i", exist_ok=True)
    json.dump({"更新時間": UPDATED, "items": irows}, open("site/i/map.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    gate = ('<meta name="robots" content="noindex,nofollow"><script>document.cookie="t104_test=1;path=/;max-age=31536000;samesite=lax"</script><script>(function(){try{if(localStorage.getItem("i1")==="1")return;'
            'var h=function(s){var n=5381,i;for(i=0;i<s.length;i++)n=((n*33)+s.charCodeAt(i))>>>0;return n};'
            'var t=prompt("Tomin104 法拍網 內部地圖・請輸入密碼");'
            'if(t&&h(t)===' + str(MAP_PASS_HASH) + '){localStorage.setItem("i1","1")}'
            'else{document.documentElement.innerHTML="<body style=\\"font-family:sans-serif;padding:40px;text-align:center;color:#334\\">密碼錯誤或已取消，請重新整理再試。</body>"}}catch(e){}})();</script>')
    write("site/i/map.html", render("internal", "/i/map.json", gate))
    print("地圖找法拍屋：公開", len(rows), "件；內部版 /i/map（含備註，無座標", miss, "件）")

# ---------- 2026-12-03 營運總管＋SEO 組：/urban 都更、危老潛力法拍屋（資料：謄本清冊組 data/urban_web.json，透明房訊） ----------
# 規則：只寫「可能符合」「潛力」，不寫會都更、必漲；附法規出處；開標前 2 天（含）不露出；使用分區查不到寫「待查」；土地坪數空白寫「土地持分待謄本核對」
try:
    _UW = json.load(open("data/urban_web.json", encoding="utf-8"))
    URBAN_DATE = _UW.get("判斷日期", "")
    URBAN = {r["hw"]: r for r in _UW.get("案件", [])}
except Exception:
    URBAN_DATE, URBAN = "", {}
URBAN_LINKS = [("內政部國土管理署 都市更新入口網", "https://twur.nlma.gov.tw/"), ("新北市政府都市更新處", "https://www.uro.ntpc.gov.tw/")]
URBAN_NOTE = "都更、危老要看基地大小、容積和鄰地整合，不是老房子就會增值。是否劃入更新單元、能否重建，以各縣市都更主管機關公告與審議為準。"

def _urban_ok(x):
    """雷達有、開標日至少還有 3 天（有效廣告期）"""
    if x["編號"] not in URBAN or not live(x): return False
    t = _today() + datetime.timedelta(days=3); tk = (t.year - 1911) * 10000 + t.month * 100 + t.day
    dk = date_key(x)
    return is_ying(x) or dk == 99999999 or dk >= tk

def urban_items(): return [x for x in ITEMS if _urban_ok(x)]

def _urban_slug_map(xs):
    """區頁網址：去掉「區」的短名（永和、板橋），跨縣市同名時加縣市（台北中山區、基隆中山區）"""
    areas = sorted({area_of(x) for x in xs})
    short = {a: re.sub(r"^(台北|新北|桃園|台中|台南|高雄|基隆|新竹|苗栗|彰化|南投|雲林|嘉義|屏東|宜蘭|花蓮|台東)(縣|市)?", "", a) for a in areas}
    short = {a: (n[:-1] if n.endswith("區") and len(n) > 2 else n) for a, n in short.items()}
    cnt = {}
    for n in short.values(): cnt[n] = cnt.get(n, 0) + 1
    return {a: (n if cnt[n] == 1 else a) for a, n in short.items()}

def urban_cell(x):
    r = URBAN[x["編號"]]
    land = f'土地 {r["土地坪"]:g} 坪' if r.get("土地坪") else "土地持分待謄本核對"
    zone = r.get("使用分區") or "待查"
    laws = "、".join(f'<a href="{e(l["網址"])}" target="_blank" rel="noopener">{e(l["名稱"])}{e(l["條號"])}</a>' for l in (r.get("法規出處") or [])[:2])
    need = "、".join((r.get("還要看") or [])[:3])
    return (f'<div class="ub">{card(x)}<div class="ubx"><p class="ubt">{e(r.get("題材類型", ""))}</p>'
            f'<p>屋齡 {e(str(r.get("屋齡", "")))} 年｜{e(land)}｜使用分區 {e(zone)}</p>'
            f'<p>基地大小：{e(r.get("基地大小") or "公告未載明")}（要不要整合鄰地，待謄本核對）</p>'
            f'<p>{e(r.get("題材理由", ""))}</p>' + (f'<p class="ubn">還要看：{e(need)}</p>' if need else "")
            + (f'<p class="ubn">法規：{laws}</p>' if laws else "") + '</div></div>')

URBAN_CSS = ('<style>.ub{display:flex;flex-direction:column;gap:8px}.ubx{font-size:14px;color:#334;background:#f6f4ef;border-radius:10px;padding:10px 12px}'
             '.ubx p{margin:2px 0}.ubt{font-weight:700;color:#12324f}.ubn{color:#5b6875;font-size:13px}.ubx a{color:#12324f}'
             '.unote{background:#fff7d6;border-left:4px solid #e0b400;padding:10px 14px;border-radius:6px}</style>')

URBAN_FAQ = [
    ("法拍老公寓可以參加都更嗎？", "得標並完成過戶後就是所有權人，可以依都市更新條例參與。但這間房子是否劃入更新單元、能不能整合成功，要看各縣市都更主管機關的公告與審議，買之前先查清楚。"),
    ("都更和危老差在哪裡？", "都更依都市更新條例，以更新單元整合，依劃定方式需要過半到五分之四的所有權人同意；危老依都市危險及老舊建築物加速重建條例，針對合法建築物，須經結構安全評估，且要全體所有權人同意。"),
    ("怎麼查一間房子在不在都更範圍裡？", "到內政部國土管理署都市更新入口網，或房子所在縣市的都更處網站查詢已劃定的更新地區與案件。本頁每件附的法規出處可以對照條文。"),
    ("買法拍屋等都更，要注意哪些風險？", "先看土地有沒有一起拍、是不是持分、有沒有頂樓加蓋或增建、是否點交。基地太小時單獨重建效益有限，要看鄰地能不能整合；這些我們投標前都會幫你核對。"),
    ("法拍屋得標後，原屋主的都更權利會跟著轉移嗎？", "整理中。這題涉及法律，內容確認後再補上，想先了解可以傳案號到 LINE@ 問我們。"),
]

def urban_page(path, h1, title, desc, xs, groups, crumb2=None, faq=None):
    low = min((price_num(x["價格"]) for x in xs if price_num(x["價格"])), default=0)
    intro = (f"本頁列出{crumb2 or '各地'}屋齡 30 年以上、目前待拍、可能符合都更或危老條件的法拍屋 {len(xs)} 件"
             + (f"，最低底價 {low / 10000:,.0f} 萬" if low else "") + f"。資料來源：透明房訊，題材判斷日 {URBAN_DATE}。")
    cards = "".join(f'<h2 id="{e(g_id)}">{e(g)}（{len(gx)}件）</h2>' + (sub or "") + f'<div class="grid">{"".join(urban_cell(x) for x in ph_first(gx))}</div>' for g_id, g, sub, gx in groups if gx)
    links = "".join(f'<li><a href="{e(u)}" target="_blank" rel="noopener">{e(n)}</a></li>' for n, u in URBAN_LINKS)
    faq = faq or URBAN_FAQ
    bc = f'<a href="/">首頁</a> › ' + (f'<a href="/urban">都更危老潛力法拍屋</a> › {e(crumb2)}都更潛力' if crumb2 else "都更危老潛力法拍屋")
    body = (URBAN_CSS + f'<nav class="bc">{bc}</nav><h1>{e(h1)}</h1><p>{e(intro)}</p><p class="unote">{e(URBAN_NOTE)}</p>' + cards
            + f'<section class="box"><h2>都更、危老條件去哪裡查</h2><p>獎勵與程序會隨法規和各縣市規定調整，以官方公告為準：</p><ul>{links}</ul>'
            + '<p>每件的「產權健檢」與投標前要看的事，見 <a href="/learn">法拍小教室</a>。</p></section>'
            + faq_html(faq) + contact_box())
    crumbs = [{"@type": "ListItem", "position": 1, "name": "首頁", "item": SITE + "/"}, {"@type": "ListItem", "position": 2, "name": "都更危老潛力法拍屋", "item": SITE + "/urban"}]
    if crumb2: crumbs.append({"@type": "ListItem", "position": 3, "name": f"{crumb2}都更潛力法拍屋", "item": SITE + path})
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": h1, "url": SITE + path, "description": desc[:150], "inLanguage": "zh-TW",
           "publisher": {"@id": SITE + "/#org"}, "dateModified": _modmax(xs)},
          {"@context": "https://schema.org", "@type": "ItemList", "name": h1, "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f'{SITE}/h/{x["編號"]}', "name": x["地址"]} for i, x in enumerate(xs[:100])]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": crumbs}, faq_ld(faq)]
    return page(title, desc, path, body, ld, SITE + "/og-tomin104.jpg")

def urban_pages():
    """回傳 [(路徑, 件數)]；區頁 3 件以上才開（SEO 組：避免薄頁）"""
    xs = urban_items()
    if not xs: return []
    by = {}
    for x in xs: by.setdefault(area_of(x), []).append(x)
    sm = _urban_slug_map(xs)
    out = []
    order = ["台北", "新北", "桃園"]
    cities = sorted({a[:2] for a in by}, key=lambda c: (order.index(c) if c in order else 9, c))
    groups = []
    for c in cities:
        cx = [x for a, v in by.items() if a[:2] == c for x in v]
        subs = [a for a in sorted(by) if a[:2] == c and len(by[a]) >= 3]
        sub = ('<p class="areas">' + "".join(f'<a href="/urban/{slug(sm[a])}">{e(sm[a])}都更潛力（{len(by[a])}）</a>' for a in subs) + '</p>') if subs else ""
        groups.append((c, _CITY_FULL.get(c, c), sub, cx))
    os.makedirs("site/urban", exist_ok=True)
    write("site/urban.html", urban_page("/urban", "都更、危老潛力法拍屋", "都更危老潛力法拍屋｜全台老公寓、透天法拍清單（每日更新）｜" + NAME,
                                        "全台屋齡 30 年以上的待拍法拍公寓與透天，依區整理底價、拍次、開標日，附都更、危老條件說明與法規出處。是否劃入更新單元，以各縣市都更處公告為準。", xs, groups))
    out.append(("/urban", len(xs)))
    for a, ax in by.items():
        if len(ax) < 3: continue
        n = sm[a]
        faq = [(f"{n}有幾件都更、危老潛力法拍屋？", f"目前 {len(ax)} 件，都是屋齡 30 年以上、待拍的公寓或透天；每件的題材理由和法規出處都列在上面，是否能都更以主管機關公告為準。"),
               (f"{n}的都更、危老條件去哪裡查？", "到內政部國土管理署都市更新入口網或當地縣市都更處網站查詢；本頁每件附的法規條號可以對照。"),
               URBAN_FAQ[3]]
        write(f"site/urban/{n}.html", urban_page(f"/urban/{slug(n)}", f"{n}都更潛力法拍屋", f"{n}都更潛力法拍屋｜{n}老公寓、透天法拍清單與都更條件｜{NAME}",
                                               f"{a}屋齡 30 年以上的待拍法拍公寓與透天 {len(ax)} 件，附都更、危老條件與法規出處。是否劃入更新單元，以都更處公告為準。", ax, [(a, a, "", ax)], crumb2=n, faq=faq))
        out.append((f"/urban/{slug(n)}", len(ax)))
    # SEO 組：區頁關掉（不到 3 件）時 301 回 /urban，不留 404；開過的區頁記在 data/urban_slugs.json（每日排程會 commit data/）
    try: ever = set(json.load(open("data/urban_slugs.json", encoding="utf-8")))
    except Exception: ever = set()
    cur = {u for u, _ in out if u != "/urban"}
    json.dump(sorted(ever | cur), open("data/urban_slugs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    gone = sorted(ever - cur)
    if gone: open("site/_redirects", "a", encoding="utf-8").write("".join(f"{u} /urban 301\n" for u in gone))
    print("都更危老專區：", len(xs), "件；區頁", len(cur), "個；關掉轉址", len(gone), "個")
    return out


# ---------- 2026-12-03 SEO 組：/learn/title-check 產權健檢 9 項指南（和物件頁健檢區塊同名同順序） ----------
TITLE_CHECK = [
    ("土地是否一起拍", "拍賣公告的「拍賣標的」、土地謄本標示部", "只拍建物、不拍土地，或只拍土地",
     "看拍賣公告列出的標的，土地和建物是不是都在裡面。只拍建物的案子，得標後可能和地主有使用土地的爭議，銀行也多半不承作貸款。"),
    ("持分", "拍賣公告「權利範圍」欄、謄本所有權部", "權利範圍不是「全部」（例如 1/4）",
     "權利範圍寫「全部」才是整間。持分案的其他共有人有優先承買權，也很難點交、很難貸款；「公同共有 1/1、權利範圍全部」是整筆拍賣，不算持分。"),
    ("建物登記（含未保存）", "拍賣公告建物附表、建物謄本", "未辦保存登記的建物或增建",
     "附表若有「未保存登記」或增建，代表那部分沒有權狀，不能單獨過戶，也可能被查報拆除。使用面積看起來大，要分清楚哪些有登記。"),
    ("他項權利", "謄本他項權利部", "公告載明某項權利「不塗銷」或得標人須承受",
     "抵押權等多數權利，拍定後由法院囑託塗銷；但公告若寫某項權利不塗銷、或有租約、地上權須承受，得標後就跟著房子走，要算進成本。"),
    ("查封／限制登記", "謄本其他登記事項", "預告登記、假處分等其他限制登記",
     "法院查封、假扣押通常拍定後一併塗銷。若還有預告登記等其他限制，要看公告怎麼處理，投標前問清楚。"),
    ("使用分區", "土地謄本、都市計畫土地使用分區證明", "工業區、農業區等不得作住宅使用的分區",
     "分區決定這塊地能做什麼。工業區、農業區的房子不得作住宅使用，貸款與轉手都較難；住宅區、商業區最單純。"),
    ("屋齡與結構", "建物謄本的建築完成日期、主要建材", "屋齡老、無電梯、疑似海砂屋或結構問題",
     "屋齡和結構影響貸款年限、修繕費和耐震。老屋要預留修繕預算，必要時做結構或氯離子檢測。"),
    ("基地大小／鄰地整合", "土地謄本面積、權利範圍、地籍圖", "基地很小、形狀不完整",
     "基地太小時，單獨重建可能蓋不出比現在更多的樓地板，效益有限，要看能不能和鄰地一起整合。"),
    ("都更／危老潛力", "建物謄本屋齡、使用分區、各縣市都更處公告", "以為老房子就一定能都更",
     "屋齡 30 年以上可能符合危老的屋齡條件，但還要經結構安全評估、全體所有權人同意；都更要看是否劃入更新單元和同意比例。實際能否重建，以主管機關審議為準。"),
]
TITLE_CHECK_LAWS = [("都市危險及老舊建築物加速重建條例", "https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=D0070249"),
                    ("都市更新條例", "https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=D0070008")]

def title_check_page():
    path = "/learn/title-check"
    t = "法拍屋產權健檢：投標前要看的 9 件事"
    lead = ("法拍屋投標前，要對照法院拍賣公告和土地、建物謄本，檢查 9 件事：土地有沒有一起拍、持分、建物有沒有登記、他項權利、"
            "查封與限制登記、使用分區、屋齡與結構、基地大小與鄰地整合，以及都更、危老潛力。")
    rows = "".join(f"<tr><td>{e(a)}</td><td>{e(w)}</td><td>{e(r)}</td></tr>" for a, w, r, _ in TITLE_CHECK)
    secs = "".join(f'<section class="box"><h2>{i + 1}. {e(a)}：要看什麼？</h2><p><b>在哪裡看：</b>{e(w)}</p><p><b>危險訊號：</b>{e(r)}</p><p>{e(d)}</p></section>'
                   for i, (a, w, r, d) in enumerate(TITLE_CHECK))
    laws = "".join(f'<li><a href="{e(u)}" target="_blank" rel="noopener">{e(n)}</a>（全國法規資料庫）</li>' for n, u in TITLE_CHECK_LAWS)
    body = (f'<nav class="bc"><a href="/">首頁</a> › <a href="/learn">法拍小教室</a> › 產權健檢</nav><h1>{e(t)}</h1><p>{e(lead)}</p>'
            f'<section class="box"><h2>9 項一次看</h2><table><tr><th>項目</th><th>在哪裡看</th><th>危險訊號</th></tr>{rows}</table></section>'
            + secs
            + f'<section class="box"><h2>法規出處</h2><ul>{laws}</ul><p>資料來源：司法院法拍公告、地政事務所謄本。最後更新：{e(UPDATED[:10])}。</p>'
            + '<p>作者：Tomin104 法拍網 Pitt&amp;Anna（財欣不動產管理顧問有限公司），<a href="/about">認識我們</a>。</p></section>'
            + f'<p style="color:#666;font-size:13px">{e(LEARN_NOTE)}</p>'
            + '<section class="box"><h2>想知道某一件的健檢結果？</h2><p>每件物件頁都有「產權健檢（依法院公告整理）」，完整健檢請傳案號給我們。</p>'
            + f'<p><a class="btn line" data-ck="1" href="{e(LINKS["LINE"])}" target="_blank" rel="noopener">要完整健檢 → 傳到 LINE@</a><a class="btn" href="/urban">都更危老潛力法拍屋</a></p></section>')
    faq = [(f"{a}要看什麼？", d) for a, _, _, d in TITLE_CHECK]
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": t, "description": lead[:150], "inLanguage": "zh-TW",
           "author": {"@id": SITE + "/#org"}, "publisher": {"@id": SITE + "/#org"}, "mainEntityOfPage": SITE + path}, faq_ld(faq)]
    return page(f"法拍屋怎麼看謄本？產權健檢 9 項清單（含都更潛力判斷）｜{NAME}", lead[:150], path, body, ld)


# ---------- 2026-12-03 營運總管（Anna：「我們要有過人本事」）：首頁與 /about「為什麼找我們」六項，每項附證據，數字從資料帶 ----------
TRACK_N, TRACK_DATE = 14, "12/03"   # 上架助手\data\拍況\追蹤清單.md「- 」開頭的行數；網站組每次推版時更新（GitHub 讀不到本機檔）
CHECK_SAMPLE = "HW197870"           # 東南街健檢樣本（客人版）
def why_items():
    ids = {x["編號"] for x in ITEMS}
    n_wait = sum(1 for x in ITEMS if x.get("狀態", "").startswith(OPEN_ST) and live(x))
    n_urban = len(urban_items())
    out = [("合法經營、開立發票", f"{COMPANY}（統一編號 22857204）合法立案；透明房訊品牌深耕法拍逾 40 年；服務費開立正式發票，日後報稅有憑證。", "/about", "認識我們")]   # 2026-12-03 Anna 信任點
    if CHECK_SAMPLE in CHECK and CHECK_SAMPLE in ids:
        out.append(("每案產權健檢", "謄本和法院公告逐項核對，紅黃綠燈號一看就懂，名字一律遮掉。", f"/h/{CHECK_SAMPLE}#check", "看一件健檢樣本"))
    if n_urban:
        out.append(("都更、危老題材雷達", f"全台 {n_urban} 件屋齡 30 年以上、可能符合都更或危老條件的待拍案，每件附法規出處。", "/urban", "看都更危老潛力法拍屋"))
    # 12/25：追蹤件數改由資料算（待拍第三拍以上＋公告應買＋應買期滿待法院公告），日期跟資料更新同一天
    _tn = sum(1 for x in ITEMS if live(x) and (is_ying(x) or str(x.get("資訊", {}).get("拍次", "")).isdigit() and int(x["資訊"]["拍次"]) >= 4)) + sum(1 for x in ITEMS if x.get("狀態", "").startswith("應買期滿"))   # 應買期＋最後一拍（第四拍）＋應買期滿待法院公告
    TRACK_N, TRACK_DATE = _tn, UPDATED[5:10].replace("-", "/")
    out.append(("拍況追到底", f"拍況追蹤中 {TRACK_N} 件（含第三拍流標後的應買期與最後一拍），截至 {TRACK_DATE}。", "/round3", "看第三拍物件"))
    out.append(("不點交也能處理", "金服第三拍得標 590.1 萬、實價登錄 818 萬，原本是不點交案。", "/cases", "看成交案例"))
    out.append(("新公告當天全平台上架", f"tomin104 目前待標 {n_wait} 件，依司法院與金服法拍公告更新（最近更新 {UPDATED}）。", "/list", "看全部物件"))
    out.append(("LINE@ 24 小時回覆", "智能法拍助理阿發 24 小時即時回覆，09:00～22:00 由 Pitt、Anna 本人接手。", LINKS["LINE"], "加入 LINE@ 問物件"))
    return out

def why_us_home():
    cards = "".join(f'<a class="note" href="{e(u)}"' + (' target="_blank" rel="noopener"' if u.startswith("http") else "") + f'><h3 class="hand">{e(t)}</h3><p>{e(d)}</p><span>{e(l)} →</span></a>' for t, d, u, l in why_items())
    return ('<section class="sec"><div class="wrap"><h2 class="hand">為什麼找我們</h2><p class="lead">每一項都附證據，點進去就看得到。</p><p style="font-weight:700;color:#12324f">代標不只是陪您去法院投標：投標前把風險查清楚、成本算好、出價抓準；得標後點交、過戶一路處理到交屋，您只要決定喜不喜歡。</p>'
            f'<div class="notes why">{cards}</div></div></section>')

def why_us_box():
    lis = "".join(f'<li><b>{e(t)}</b>：{e(d)} <a href="{e(u)}"' + (' target="_blank" rel="noopener"' if u.startswith("http") else "") + f'>{e(l)}</a></li>' for t, d, u, l in why_items())
    return f'<section class="box" id="why"><h2>為什麼找我們</h2><p><b>代標不只是陪您去法院投標：投標前把風險查清楚、成本算好、出價抓準；得標後點交、過戶一路處理到交屋，您只要決定喜不喜歡。</b></p><ul>{lis}</ul></section>'


# 2026-12-25 行銷長：FB 文案和官網用同一套實登數字 → 每次 build 匯出 data/realprice_deal.json（只放物件頁真的有寫「比附近實登便宜」的案）
def export_realprice_deal():
    out = []
    for x in ITEMS:
        h = rp_html(x)
        if not h: continue
        rp = _loc_init()["rp"].get(x["編號"]) or {}
        m = re.search(r"便宜約 ([\d,]+) 萬", h)
        if not m: continue
        out.append({"HW": x["編號"], "地址": x.get("地址", ""), "比較範圍": rp.get("tier"), "實登每坪中位數_萬": rp.get("med"), "底價每坪_萬": rp.get("unit"),
                    "每坪差_萬": rp.get("diff"), "總差額_萬": int(m[1].replace(",", "")), "實登筆數": rp.get("n"), "計價": rp.get("basis"), "逐筆_1到2筆": rp.get("few") or [], "註記_不寫": rp.get("flags") or [], "同棟同社區": ("用同社區" if rp.get("tier") == "同社區" else ("同棟無資料" if not rp.get("same_n") else f"同社區僅 {rp.get('same_n')} 筆，不夠比")) if x.get("類型") == "大樓" else "",
                    "出處": "內政部實價登錄", "期間": f'{rp["from"][:3]}/{rp["from"][3:5]}～{rp["to"][:3]}/{rp["to"][3:5]}',
                    "網址": f"{SITE}/h/{x['編號']}"})
    json.dump({"更新": UPDATED, "說明": "只放物件頁有寫『比附近實登便宜』的案；比較範圍是同社區／同路段／同區，不一定是同棟，文案照比較範圍寫", "items": out},
              open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "realprice_deal.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("實登差價匯出", len(out), "件")

if __name__ == "__main__":
    for d in ("site/h", "site/area"): shutil.rmtree(d, ignore_errors=True)
    write("site/list.html", index_page(True))
    urls = [("/", 1.0), ("/list", 0.9), ("/map", 0.9), ("/member", 0.5)]
    map_files()
    for x in ITEMS:
        write(f'site/h/{x["編號"]}.html', detail_page(x))
        _i = x.get("資訊") or {}
        if x.get("狀態", "").startswith(OPEN_ST + ("流標",)) and _i.get("總登記坪數") and _i.get("筆錄"): urls.append((f'/h/{x["編號"]}', 0.8, _mod(x)))   # 2026-12-01 收錄救援：sitemap 只放待拍、資料完整的物件頁
    ng, nr = write_gone({x["編號"] for x in ITEMS}); urls += GONE_URLS   # 2026-12-04 HW 結案紀錄頁進 sitemap   # 2026-12-01：已下架頁不再放進 sitemap（頁面照舊可收錄）
    areas = {}
    for x in ITEMS: areas.setdefault(area_of(x), []).append(x)
    shutil.rmtree("site/c", ignore_errors=True)
    for ck, cg in community_groups().items():
        write(f"site/c/{ck}.html", community_page(ck, cg))
        if cg["cur"]: urls.append((f"/c/{slug(ck)}", 0.8, _modmax(cg["cur"])))   # 2026-11-19 沒有待拍物件的社區頁先不送 sitemap
    for a, xs in areas.items():
        _ah = area_page(a, xs)[1]
        if (area_waiting(xs) < 1 if AREA_BAR else len(xs) < 2): _ah = _ah.replace("index,follow,max-image-preview:large,max-snippet:-1", "noindex,follow")   # 12/26 Anna：有待標就收錄、進 sitemap   # 2026-11-30 學 91APP：只有 1 件的地區頁內容太薄，頁面保留但先不給 Google 收錄
        write(f"site/area/{a}.html", _ah)
        if (area_waiting(xs) >= 1 if AREA_BAR else len(xs) >= 2): urls.append((f"/area/{slug(a)}", 0.7, _modmax(xs)))   # 2026-12-01 改成 2 件以上才送 sitemap（1 件的已 noindex）
    for c in CITIES:
        write(f"site/{c[0]}.html", city_page(*c) if c[0] != "greater-taipei" else re.sub(r'<section class="box areas"><h2>依類型找[^<]*</h2>.*?</section>', "", city_page(*c), flags=re.S))   # 雙北沒有產生類型頁，不放連結
        if c[0] != "kinmen": urls.append((f"/{c[0]}", 0.9, _modmax([x for x in ITEMS if area_of(x)[:2] in c[2]])))   # 12/08 修正：這段原本被寫進註解，縣市頁一直沒進 sitemap
        if c[0] != "greater-taipei":
            for t in TYPES:
                if len(type_items(c, t[2])) >= 3:
                    write(f"site/{c[0]}-{t[0]}.html", type_page(c, t)); urls.append((f"/{c[0]}-{t[0]}", 0.8))
    write("site/deals.html", deals_page()); urls.append(("/deals", 0.9))
    shutil.rmtree("site/budget", ignore_errors=True)
    for _b in BUDGETS:
        _n, _h = budget_page(_b); write(f"site/budget/{_b}.html", _h)
        if _n >= 3: urls.append((f"/budget/{_b}", 0.8))
    urls += landshare_pages()
    _own_init(ITEMS)
    for _p, _f, _pr in (("schedule", schedule_page, 0.8), ("stopped", stopped_page, 0.7), ("daily", daily_page, 0.8), ("links", links_page, 0.4), ("search", search_page, 0.7)):
        write(f"site/{_p}.html", _f()); urls.append((f"/{_p}", _pr))
    write("site/v3.html", home_v3(len(ITEMS), len(_LS.get("land", [])), len(_LS.get("share", [])), 0))
    _sp, _sn, _sw = sold_page(); write("site/sold.html", _sp); urls.append(("/sold", 0.8)); print("近期拍定頁", _sn, "件，有得標價", _sw)
    write("site/app.html", app_page(len(_LS.get("land", [])), len(_LS.get("share", [])))); urls.append(("/app", 0.6))   # 2026-12-23 土地持分移到 App
    write("site/subscribe.html", subscribe_page()); urls.append(("/subscribe", 0.5)); write("site/terms.html", terms_page()); urls.append(("/terms", 0.3))
    _bh, _br = b_split(home_b()); write("site/b.html", _bh)   # 首頁 B 版預覽（不收錄）
    if _br: write("site/b-rest.html", _br)
    write("site/new.html", week_new_page()); urls.append(("/new", 0.8))
    write("site/round3.html", round3_page()); urls.append(("/round3", 0.8))
    urls += RES.pages(globals())
    shutil.rmtree("site/urban", ignore_errors=True)
    urls += [(u, 0.8) for u, n in urban_pages()]   # 2026-12-03 都更危老潛力專區
    write("site/delivery.html", delivery_page()); urls.append(("/delivery", 0.8))
    TAGS = tag_pages()   # 2026-12-04 標籤頁不進 sitemap
    shutil.rmtree("site/topic", ignore_errors=True)
    write("site/topic.html", topic_index()); urls.append(("/topic", 0.7))
    for t in TOPICS:
        write(f"site/topic/{t[0]}.html", topic_page(t)); urls.append((f"/topic/{t[0]}", 0.7))
    write("site/changes.html", list_page("/changes", "降價・降拍更新法拍屋", "最近 7 天價格下降或拍次往後的法拍屋。", changed_items())); urls.append(("/changes", 0.8))
    write("site/new-house.html", list_page("/new-house", "10年內新屋法拍屋", "屋齡 10 年以內的法拍屋，由新到舊排列，含拍次、開標日期與底標價。", sorted([x for x in ITEMS if _age(x) is not None and _age(x) <= 10], key=lambda x: (_age(x), date_key(x))))); urls.append(("/new-house", 0.8))
    write("site/fees.html", fees_page()); urls.append(("/fees", 0.8))
    write("site/about.html", about_page()); urls.append(("/about", 0.7))
    write("site/cases.html", cases_page()); urls.append(("/cases", 0.6)); urls += [(f"/cases/{c['id']}", 0.5) for c in our_cases()]
    write("site/promo.html", promo_page())
    if _today() <= PROMO_END: urls.append(("/promo", 0.8))
    write_learn(urls)
    write("site/learn/title-check.html", title_check_page()); urls.append(("/learn/title-check", 0.7))   # 2026-12-03 產權健檢指南
    shutil.rmtree("site/check", ignore_errors=True); os.makedirs("site/check", exist_ok=True)
    for _hw, _c in CHECK.items(): json.dump(check_api(_hw, _c), open(f"site/check/{_hw}.json", "w", encoding="utf-8"), ensure_ascii=False)   # 2026-12-03 Anna：只送必要欄位（阿發讀）
    open("site/_headers", "w", encoding="utf-8").write("/check/*\n  X-Robots-Tag: noindex\n/i/*\n  X-Robots-Tag: noindex\n/b-rest.html\n  X-Robots-Tag: noindex\n/b-rest\n  X-Robots-Tag: noindex\n" + ("/404\n  X-Robots-Tag: noindex\n/404.html\n  X-Robots-Tag: noindex\n" if SEO_P0 else ""))   # 12/28 第 29 項錯誤頁不收錄；2026-12-03 健檢 JSON 與內部頁不收錄
    urls += [("/team/pitt", 0.6), ("/team/anna", 0.6)]   # 2026-11-27 Pitt、Anna 本人頁
    day = UPDATED[:10]
    # 2026-12-22 收錄策略：sitemap 分檔（物件／地區／預算／土地持分／其他），sitemap.xml 改成索引；lastmod 只寫真的有變動日的
    _NEWH = {"/h/" + x["編號"] for x in ITEMS if _within(x.get("新增日", ""), 14)}; _SOLDH = {"/h/" + k for k in GONE_SOLD}
    def _smk(u):
        p = u[0]
        if SEO_P0 and p.startswith("/h/"):   # 12/27 90 天 SEO：新上架（14 天內）／在架／拍定紀錄 分檔，Search Console 可分開看收錄率
            return "items-new" if p in _NEWH else "items-sold" if p in _SOLDH else "items"
        return "items" if p.startswith("/h/") else "areas" if p.startswith(("/area/", "/c/")) or p.count("/") == 1 and any(p == "/" + c[0] for c in CITIES) else "budget" if p.startswith("/budget") else "landshare" if p.startswith(("/land", "/share")) else "pages"
    _sm = {}
    if SEO_P0:   # 12/28 第 01 項：同一網址只列一次（/cases/1 由兩處各加一次）
        _su = set(); urls = [u for u in urls if not (u[0] in _su or _su.add(u[0]))]
    for u in urls: _sm.setdefault(_smk(u), []).append(u)
    for _k, _us in _sm.items():
        write(f"site/sitemap-{_k}.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
              "".join(f"<url><loc>{e(SITE + u[0])}</loc>" + (f"<lastmod>{u[2]}</lastmod>" if len(u) > 2 and u[2] else "") + f"<priority>{u[1]}</priority></url>\n" for u in _us) + "</urlset>\n")
    write("site/sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
          "".join(f"<sitemap><loc>{SITE}/sitemap-{_k}.xml</loc>" + (f"<lastmod>{max((u[2] for u in _us if len(u) > 2 and u[2]), default='')}</lastmod>" if any(len(u) > 2 and u[2] for u in _us) else "") + "</sitemap>\n" for _k, _us in _sm.items()) + "</sitemapindex>\n")
    write("site/sitemap-all.txt", "".join(SITE + u[0] + "\t" + (u[2] if len(u) > 2 and u[2] else "") + "\n" for u in urls))   # IndexNow 比對用
    write("site/i/clicks.html", DASH_HTML)
    _fx = sorted([x for x in ITEMS if x["編號"].startswith("HW") and x.get("狀態", "").startswith(OPEN_ST)], key=lambda x: (_mod(x), x["編號"]), reverse=True)[:60]
    def _rfc(dd):
        try: return datetime.datetime.strptime(dd, "%Y-%m-%d").strftime("%a, %d %b %Y 09:00:00 +0800")
        except ValueError: return ""
    write("site/feed.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>最新法拍物件｜Tomin104 法拍網 Pitt&amp;Anna</title>'
          f'<link>{SITE}/</link><description>透明房訊每日更新的待標法拍物件：新上架、改拍次、降價。實際內容以法院公告為準。</description><language>zh-TW</language>'
          + "".join(f'<item><title>{e(_short_name(x))}</title><link>{SITE}/h/{x["編號"]}</link><guid isPermaLink="true">{SITE}/h/{x["編號"]}</guid>'
                    f'<pubDate>{_rfc(_mod(x))}</pubDate><description>{e(("第" + x["資訊"].get("拍次", "") + "拍・") if x["資訊"].get("拍次") else "")}{e("開標 " + x["資訊"].get("開標日期", "") + "・" if x["資訊"].get("開標日期") else "")}底價 {e(re.sub("^售", "", x["價格"]))}・{e(area_of(x))}</description></item>' for x in _fx)
          + "</channel></rss>\n")   # 2026-12-04 Anna：客人在看哪些案子（內部、不收錄）
    write("site/robots.txt", "User-agent: CCBot\nDisallow: /\n\nUser-agent: Bytespider\nDisallow: /\n\n" + "".join(f"User-agent: {b}\nAllow: /\nDisallow: /tag/\n" + ("" if SEO_P0 else "Disallow: /*?\nAllow: /*?utm_\n") + "Disallow: /i/\nDisallow: /pro\nDisallow: /api/\n\n" for b in ["*", "Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "PerplexityBot", "Google-Extended", "Applebot-Extended"]) + f"Sitemap: {SITE}/sitemap.xml\n")
    INDEXNOW_KEY = "c6b6778d16f80f2c3489da91b9c1b52c"   # 2026-12-02 SEO：IndexNow 驗證檔（公開金鑰，不是帳密；Bing／Yandex 用來確認網站是我們的）
    write(f"site/{INDEXNOW_KEY}.txt", INDEXNOW_KEY)
    write("site/llms.txt", f"# {NAME}\n\n> Tomin104 法拍網 Pitt&Anna（財欣不動產管理顧問有限公司）的法拍屋、金拍屋資訊網站，提供拍次、開標日期、底標價、法院筆錄；全台都有服務：投標諮詢、全程代標、得標後點交處理。資料每日更新（{UPDATED}）。\n\n"
          f"## 主要頁面\n- [比實登便宜的法拍屋排行]({SITE}/deals): 底價低於同社區、同路段實價登錄的法拍屋\n- [物件列表]({SITE}/list): 全部法拍屋物件與搜尋\n- [本週新增法拍屋]({SITE}/new): 最近 7 天新上架，依日期分區、雙北在前\n- [第三拍法拍屋・最後底價]({SITE}/round3): 第三拍以上物件\n- [點交法拍屋]({SITE}/delivery): 法院筆錄記載點交的物件\n" + "".join(f"- [{c[3]}]({SITE}/{c[0]}): {c[4]}法拍屋最新物件\n" for c in CITIES) + "".join(f"- [{a}法拍屋]({SITE}/area/{slug(a)}): {len(xs)}筆\n" for a, xs in sorted(areas.items())) +
          f"\n## 服務與收費\n- [服務與收費]({SITE}/fees): 全程代標 2% 起，實際依案件報價\n- [購屋流程]({SITE}/process): 法拍屋 9 個步驟\n- [關於我們]({SITE}/about): 黃先生 Pitt 與林小姐 Anna 夫妻雙人代標顧問\n"
          + "\n## 法拍小教室\n" + "".join(f"- [{t}]({SITE}/learn/{s}): {l}\n" for s, t, l, _ in LEARN)
          + "\n## 類型專區\n" + "".join(f"- [{c[1]}{t[1]}法拍屋]({SITE}/{c[0]}-{t[0]})\n" for c in CITIES if c[0] != "greater-taipei" for t in TYPES if len(type_items(c, t[2])) >= 3)
          + "\n## 法拍知識主題\n" + "".join(f"- [法拍屋{t[1]}]({SITE}/topic/{t[0]}): {t[2]}\n" for t in TOPICS)
          + "\n## 標籤集合頁（縣市）\n" + "".join(f"- [{t[2]}{t[3]}法拍屋]({SITE}{t[0]}): {t[1]}件\n" for t in TAGS if t[1] >= 3 and t[2] in _CITY_FULL.values())
          + "\n## 社區法拍屋\n" + "".join(f"- [{g['name']}法拍屋]({SITE}/c/{slug(k)}): {len(g['cur'])}件待標\n" for k, g in sorted(community_groups().items()) if g["cur"])
          + f"\n## 聯絡\n- 黃先生 Pitt：{PHONE_P}\n- 林小姐 Anna：{PHONE_A}\n- LINE@：https://lin.ee/Y2bGSIB\n- 服務範圍：全台都有服務\n- {COMPANY}\n")
    # 2026-11-27 雲端監督每天讀這個小檔（data.json 2.7MB 太大）：只放對帳要的六欄，緊湊格式壓在 300KB 內
    def _st(x):
        i = x.get("資訊") or {}; m = re.search(r"[\d.]+", (PRICE_SRC.get(x.get("編號")) or x.get("價格") or "").replace(",", ""))
        return {"編號": x.get("編號", ""), "完整地址": i.get("完整地址") or x.get("地址", ""), "拍次": i.get("拍次") or i.get("_原拍次", ""),
                "開標日期": i.get("開標日期", ""), "銷售狀態": i.get("銷售狀態", ""), **({"應買截止": i["應買截止"]} if i.get("應買截止") else {}), "底價": float(m.group(0)) if m else None}
    write("site/status.json", json.dumps({"更新時間": UPDATED, "件數": len(D["104"]), "底價單位": "萬", "104": [_st(x) for x in D["104"]]}, ensure_ascii=False, separators=(",", ":")))
    write_home()
    try: export_realprice_deal()
    except Exception as _e: print("實登差價匯出失敗（不影響）", _e)
    # 2026-11-27 Anna 說「推」：首頁換成 Pitt & Anna 版（和同業做出區隔）。舊首頁備份在 /home-old（不收錄），沿用它的 FAQ 等結構化資料
    import home_v2
    home_v2.IS_WAIT = lambda x: x.get("狀態", "").startswith(OPEN_ST) and live(x)   # 12/25 首頁件數統一
    def _wait_cases():
        """12/08 Anna：多舉『不用等到第三拍』的真實案例。A＝第三拍以後得標，價格比前一拍底價還高；B＝第一、二拍就被標走。只用歷次紀錄完整的"""
        A, Bs = [], []
        for k, v in RES.SEEN.items():
            if not (k.startswith("HW") and v.get("gone")) or k not in RES.HIST or k == "HW178840": continue
            r = RES.for_gone(k, v)
            if not r or not r.get("win"): continue
            h = [x for x in RES.HIST[k] if x[3] != "停拍"]
            _s = max([i for i, x in enumerate(h) if x[0] == 1] or [0]); h = h[_s:]   # 重新開拍過的，只看最近這一輪
            if not h or h[-1][3] != "得標" or [x[0] for x in h] != list(range(1, len(h) + 1)) or r["win"] < h[-1][2]: continue
            it = (k, r.get("comm") or re.sub(r"^..[縣市]", "", r["addr"]), RES.dname(r), len(h), RES.roc(r["date"]), h, r["win"])
            if len(h) >= 3 and r["win"] > h[-2][2]: A.append(it)
            elif len(h) <= 2: Bs.append(it)
        key = lambda t: (0 if t[2][:2] in ("台北", "新北", "桃園") else 1, -t[6])
        rr = [r for r in RES.R if r.get("round")]
        return sorted(A, key=key)[:3], sorted(Bs, key=key)[:4], sum(1 for r in rr if r["round"] in ("第一拍", "第二拍")), len(rr)
    try: _WAIT = _wait_cases()
    except Exception as _e: print("等拍案例略過", _e); _WAIT = None
    _old = open("site/index.html", encoding="utf-8").read()
    write("site/home-old.html", _old.replace('<meta name="robots" content="index,follow,max-image-preview:large">', '<meta name="robots" content="noindex,follow">'))
    _ld = []
    for _j in re.findall(r'<script type="application/ld\+json">(.*?)</script>', _old, flags=re.S):
        try: _g = json.loads(_j)
        except ValueError: continue
        _ld += [dict(n, **{"@context": "https://schema.org"}) for n in _g.get("@graph", [_g]) if n.get("@type") in ("WebSite", "Service", "FAQPage")]
    _ld = [ORG] + _ld   # 2026-12-02 SEO：首頁也用同一個品牌實體（@id /#org），home_v2 會改用它
    home_v2.build(D, json.load(open("site/photos.json", encoding="utf-8")), write,
                  (datetime.datetime.utcnow() + datetime.timedelta(hours=8)).date(), _ld, photos, photo_tier, SHP, CLICK_JS, VIDEOS, VIDEOS_KNOW, YT_CSS, YT_JS, yt_card, WHY=why_us_home(), COVER=cover_src, DEALS=[(deal_of(x), x) for x in deal_items()], DEAL_NOTE=DEAL_NOTE, CITY_URL={c[2][0]: "/" + c[0] for c in CITIES if len(c[2]) == 1},
                  AREAS=[(a, f"/area/{slug(a)}", len(v)) for a, v in sorted(areas.items()) if a[:2] in ("台北", "新北", "桃園") and len(v) >= 2], CNAME=card_name, NEW=[x for x in ITEMS if x.get("狀態", "").startswith(OPEN_ST) and _within(x.get("新增日", ""))], CUT=changed_items(), WAIT=_WAIT)
    json.dump(COVER_NEED, open("data/cover_need.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    if len(WRITTEN_T) > 500:   # 不再使用的封面小圖清掉
        for _f in os.listdir("site/t"):
            if "t/" + _f not in WRITTEN_T: os.remove("site/t/" + _f)
    write("site/post.html", post_page())
    write("site/helper.html", helper_page())
    write("site/member.html", member_page())
    # 2026-11-25 舊的縣市／類型頁（這次沒產生的）刪掉，301 到該縣市頁或首頁，避免留著舊品牌、舊按鈕
    live_c = {c[0] for c in CITIES}; red = []
    for fn in sorted(os.listdir("site")):
        stem = fn[:-5] if fn.endswith(".html") else ""
        base = next((c for c in sorted(ALL_CITY_SLUGS, key=len, reverse=True) if stem == c or stem.startswith(c + "-")), None)
        if not base or os.path.normpath("site/" + fn) in WRITTEN: continue
        os.remove("site/" + fn); red.append(f"/{stem} " + (f"/{base}" if base in live_c else "/") + " 301")
    if red: open("site/_redirects", "a", encoding="utf-8").write("".join(r + "\n" for r in red))
    print("舊縣市／類型頁轉址:", len(red))
    _404 = page("找不到頁面｜" + NAME, "找不到這個頁面，請回到物件列表。", "/404", '<h1>找不到頁面</h1><p>這個網址不存在，或物件已經轉到新的網址。</p><p><a href="/">回首頁</a>｜<a href="/list">看法拍屋物件列表</a>｜<a href="/map">地圖找法拍屋</a></p>')
    if SEO_P0:   # 12/28 第 29 項：錯誤頁不指向 /404 canonical、不收錄（Cloudflare 對不存在網址回 HTTP 404）
        _404 = re.sub(r'<link rel="canonical"[^>]*>', "", _404); _404 = re.sub(r'<meta property="og:url"[^>]*>', "", _404)
        _404 = _404.replace('<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1">', '<meta name="robots" content="noindex,follow">')
    write("site/404.html", _404)
    if SEO_P0: json.dump({"sold_mismatch": SOLD_MISMATCH, "sold_nolink": SOLD_NOLINK, "gone_noindex": GONE_NOIDX, "dup_redirect": DUP_MAP}, open("data/seo_build_report.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("pages:", len(urls), "已下架頁:", ng, "轉址:", nr)
    os.makedirs("data", exist_ok=True)
    json.dump(OG_DIMS, open("data/og_dims.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump(PHOTO_DEAD, open("data/photo_dead.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("照片全部失效：", len(PHOTO_DEAD), "件（清單 data/photo_dead.json）")
    print("og 圖尺寸：", len(OG_DIMS), "張（本次新查", OG_NEW[0], "）")
    try:   # 2026-12-08 收尾補強：缺分享圖、缺結構化資料的頁面補齊（負責人同意這類小補強直接上線）
        import polish; polish.run("site")
    except Exception as _e: print("收尾補強沒跑成：", _e)
