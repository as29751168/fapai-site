"""用透明房訊公開的每日開標清單（不需登入）校正 104法拍網物件資料：拍次、開標日期、底價、狀態。
比對依據：案號尾碼（如「宇156447」）＋區，其次地址；每日清單範圍：過去 8 天～未來 45 天。"""
import os, re, json, html, time, datetime, urllib.parse, concurrent.futures as cf, requests

OLD = "http://www.104woo.com.tw/tom1/house/lin2_k_index00a.asp"
COURTS = ["台北市", "新北市", "基隆市", "高雄市", "台北法院", "士林法院", "新北法院", "桃園法院", "基隆法院", "新竹法院", "苗栗法院", "台中法院", "宜蘭法院", "台南法院", "高雄法院", "橋頭法院", "屏東法院"]
NUMS = "一二三四五六七八九十"
CLOSED = re.compile(r"停拍|撤|得標|拍定|承受|流標")   # 這些狀態的場次不會開標

def _clean(t):
    t = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", "", t)
    t = html.unescape(re.sub(r"<[^>]+>", "|", t))
    return re.sub(r"\s*\|\s*(\|\s*)*", "|", t)

def _rnd(s): return re.sub(r"^(.)拍", lambda m: (str(NUMS.index(m[1]) + 1) + "拍") if m[1] in NUMS else m[0], s)

def day_rows(court, d, sess):
    q = lambda x: urllib.parse.quote(x, encoding="big5")
    u = f"{OLD}?endDay0={d:%Y/%m/%d}&acity={q(court)}&sel_ect0={q('不限')}&asblo=all&achange1=all&achange2=all&achange3=all&achange4=all&achange5=all&achange6=all&achange7=0"
    for i in range(3):
        try: t = _clean(sess.get(u, timeout=40).content.decode("big5", "ignore")); break
        except Exception: time.sleep(1 + i); t = ""
    rows = []
    for chunk in re.split(r"\|\d+\.\|", t)[1:]:
        p = [x.strip() for x in chunk.split("|") if x.strip()]
        if len(p) < 8 or not re.match(r"\d+/\d+", p[1]): continue
        get = lambda pre: next((x.split("：", 1)[1] for x in p if x.startswith(pre + "：")), "")
        rows.append({"court": court, "date": d, "name": p[0], "round": _rnd(p[2]), "status": p[3], "base": get("底價"), "win": get("標價"),
                     "deliver": next((x for x in p if x in ("點交", "不點交", "有點交", "部份點交", "依現況點交", "詳如備註")), ""), "addr": p[-2], "type": p[-1]})
    return rows

def collect(back=8, ahead=45, workers=4):
    today = datetime.date.today(); days = [today + datetime.timedelta(days=k) for k in range(-back, ahead + 1)]
    jobs = [(c, d) for c in COURTS for d in days if d.weekday() < 5]
    out = []
    def run(j):
        s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (fapai-site daily sync)"
        time.sleep(0.15); return day_rows(j[0], j[1], s)
    with cf.ThreadPoolExecutor(workers) as ex:
        for r in ex.map(run, jobs): out += r
    seen, uniq = set(), []
    for r in out:
        k = (r["date"], r["name"], r["addr"], r["round"], r["status"])
        if k not in seen: seen.add(k); uniq.append(r)
    return uniq

SHARE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fapai-site-build-tools", "public_rows.json")
def share(rows, when):
    """12/07：開標清單存一份給全組共用（HO 比對、客人追蹤、得標記錄都讀這份，不再各自連透明房訊）。只放本機，不進 repo；抓太少時不覆蓋"""
    if len(rows) < 2000 or not os.path.isdir(os.path.dirname(SHARE)): return
    out = [{"addr": r["addr"], "status": r["status"], "round": r["round"], "date": str(r["date"]), "base": r["base"], "win": r["win"], "case": r["name"], "court": r["court"], "type": r["type"], "deliver": r["deliver"]} for r in rows]
    with open(SHARE + ".tmp", "w", encoding="utf-8") as f: json.dump({"更新時間": when, "來源": "透明房訊公開開標清單", "rows": out}, f, ensure_ascii=False)
    os.replace(SHARE + ".tmp", SHARE)

def _suffix(case): m = re.match(r"\d+(.+)", case or ""); return m[1] if m else ""
def _district(area): m = re.search(r"[區鄉鎮市]", area[2:]) ; return area[2:2 + (m.start() + 1 if m else 0)] if len(area) > 2 else ""
def _key(title):
    m = re.findall(r"([一-鿿]+(?:路|街|大道)[^號]*?號)", title or "")
    return m[-1] if m else ""

# 2026-12-07：同棟不同戶被套到別戶的價格、拍次、開標日（HW203586 3樓-6 顯示成 11樓-6 的 792 萬）。
# 原因：樓層從標題最後一段取，新標題尾巴是「｜01/11開標」就取不到，樓層檢查整個略過。改成逐字比對「縣市＋門牌＋樓層分戶」
COURT_CITY = {"台北法院": "台北新北", "士林法院": "台北新北", "新北法院": "新北", "桃園法院": "桃園", "基隆法院": "基隆新北", "新竹法院": "新竹", "苗栗法院": "苗栗", "台中法院": "台中",
              "宜蘭法院": "宜蘭", "台南法院": "台南", "高雄法院": "高雄", "橋頭法院": "高雄", "屏東法院": "屏東"}
def _unit(a):
    """(門牌到號, 樓層分戶)；透天、平房的樓層數不是分戶，一律記 H。看不出門牌回傳 None"""
    a = re.sub(r"[\s　]", "", a or "").replace("臺", "台").replace("之", "-").translate(str.maketrans("，、∼~－", ",,～～-"))
    a = re.sub(r"[（(<].*$", "", a)
    m = re.match(r"^(?:..[縣市])?(?:.{1,3}?[區鄉鎮市])?(.+?號)(.*)$", a)
    if not m or "？" in m[1] or "?" in m[1] or "地號" in m[1]: return None
    return m[1], re.sub(r",?(?:\d+層樓?|平房)$", "H", m[2]) or "H"
def _own_addr(x):
    """物件自己的地址：完整地址優先；沒有才用標題，先拿掉「｜MM/DD開標」和【】"""
    full = (x.get("資訊") or {}).get("完整地址")
    if full: return full
    t = re.sub(r"[｜|]\s*\d+/\d+開標\s*$", "", (x.get("地址") or "").strip())
    return re.sub(r"^.*】", "", re.split(r"[\s　|｜]+", t)[-1])
def _own_date(x):
    m = re.match(r"(\d+)/(\d+)/(\d+)", (x.get("資訊") or {}).get("開標日期", ""))
    try: return datetime.date(int(m[1]) + 1911, int(m[2]), int(m[3])) if m else None
    except ValueError: return None
def same_house(x, r):
    """公開清單這一場是不是這一戶。縣市、門牌、樓層分戶都要相同；來源沒寫清楚門牌時，開標日和拍次都和自己的一樣才算"""
    city = COURT_CITY.get(r["court"], r["court"][:2])
    if x["區域"][:2] not in city: return False
    if "持分" in r["addr"] and "持分" not in _own_addr(x) + (x.get("地址") or ""): return False   # 同門牌的持分拍賣是另一案
    inf = x.get("資訊") or {}
    agree = _own_date(x) == r["date"] and inf.get("拍次", "") == re.sub(r"拍", "", r["round"])
    a, b = _unit(_own_addr(x)), _unit(r["addr"])
    if not a or not b: return agree
    if a != b: return False
    mine, his = re.sub(r"[金法]$", "", _suffix(inf.get("案號", ""))), re.sub(r"[金法]$", "", r["name"].split("_")[-1])
    if re.match(r"[一-鿿]{1,3}\d{3,}", mine) and re.match(r"[一-鿿]{1,3}\d{3,}", his) and mine != his: return agree   # 同一戶但案號不同：場次和自己的一樣才算
    return True

def apply(items, rows=None, today=None):
    """校正 items；回傳 (items, 統計)。拍定／承受／撤回的物件移除；停拍保留並標註；流標且無新日期者標註待公告。"""
    today = today or datetime.date.today()
    rows = rows if rows is not None else collect()
    if len(rows) < 2000:   # 來源異常（抓到太少）：不動資料，避免誤判
        return items, {"skipped": len(rows)}
    by_suf, rows_by_dist = {}, {}
    for r in rows:
        by_suf.setdefault(r["name"].split("_")[-1], []).append(r)
        rows_by_dist.setdefault(r["addr"][:3], []).append(r)
    def core(addr):   # 去掉縣市／區，取到「號」為止，例如「三民路95巷9號」
        m = re.match(r"^(?:.{2,3}[市縣])?(?:.{1,3}?[區鄉鎮市])?(.+?(?:地號|號))", addr)
        return m[1] if m else ""
    stat = {"updated": 0, "removed": 0, "stopped": 0, "flow": 0, "unmatched": 0}
    kept = []
    for x in items:
        inf = x.setdefault("資訊", {})
        dist = _district(x["區域"]); raw = _suffix(inf.get("案號", "")); suf = re.sub(r"[金法]$", "", raw)
        title = re.sub(r"[\s　]", "", x["地址"] + "|" + inf.get("完整地址", ""))
        cands = []
        if suf and not suf.startswith("國"):
            cs = by_suf.get(raw, []) or by_suf.get(suf, [])
            cands = [r for r in cs if (not dist) or dist in r["addr"]] or ([r for r in cs] if len({r["addr"] for r in cs}) == 1 else [])
            if raw not in by_suf: cands = [r for r in cands if (c := core(r["addr"])) and c in title]   # 去掉金／法才對上時，要同門牌，避免不同年度同編號
        if not cands and dist:
            pool = [r for k3, rs in rows_by_dist.items() if k3.startswith(dist[:3]) for r in rs]   # 2026-11-26「平鎮」「新市」這類區名只有兩字時也要對得到「平鎮區」
            cands = [r for r in pool if r["addr"].startswith(dist) and (c := core(r["addr"])) and len(c) >= 5 and c in title]
        cands = [r for r in cands if same_house(x, r)]
        if not cands:
            stat["unmatched"] += 1; stat.setdefault("ids", []).append(x["編號"])
            m = re.match(r"(\d+)/(\d+)/(\d+)", inf.get("開標日期", ""))
            try: dd = datetime.date(int(m[1]) + 1911, int(m[2]), int(m[3])) if m else None
            except ValueError: dd = None
            if dd and (today - dd).days > 21:   # 開標日期已過很久、公開清單查無新場次：標註待確認
                x["狀態"] = "開標日期已過・待確認"; inf["銷售狀態"] = "待確認"; stat["stale"] = stat.get("stale", 0) + 1
            kept.append(x); continue
        cands.sort(key=lambda r: r["date"]); last = cands[-1]
        x["_tw"] = {"case": last["name"], "court": last["court"], "deliver": last["deliver"]}   # 2026-11-19 透明房訊場次資料（HH 換欄位用，寫檔前移除）
        st = last["status"]; fut = [r for r in cands if r["date"] >= today and not CLOSED.search(r["status"])]
        if fut:   # 還有仍有效的未開標場次：以最近一場為準；已停拍或撤回的未來場次不算
            r = fut[0]; inf.pop("應買截止", None)   # 應買期後已排新場次
            inf["拍次"] = re.sub(r"拍", "", r["round"]); inf["開標日期"] = f"{r['date'].year - 1911}/{r['date'].month}/{r['date'].day}"
            if r["base"]:
                x["價格"] = "售" + r["base"]; inf["銷售狀態"] = "待標中"
                # 2026-11-27：拍賣紀錄要和售價一致（原本售價改成公開清單 655.2 萬，拍賣紀錄還留 656 萬）
                bv = re.search(r"[\d.]+", r["base"])
                if bv and (not inf.get("拍賣紀錄") or inf["拍賣紀錄"].startswith("第")):
                    rest = inf.get("拍賣紀錄", "").split("\n")[1:]
                    inf["拍賣紀錄"] = "\n".join([f'第{inf["拍次"]}拍 {r["date"].month:02d}/{r["date"].day:02d} 底標價：{float(bv.group(0)):g} 萬'] + rest)
                    tp = re.match(r"[\d.]+", inf.get("總登記坪數", ""))
                    if tp and float(tp.group(0)) > 0: inf["每坪單價"] = f"{float(bv.group(0)) / float(tp.group(0)):.2f}萬/坪"
            x["狀態"] = "待標中"; stat["updated"] += 1; kept.append(x); continue
        if inf.get("應買截止"): stat["ying"] = stat.get("ying", 0) + 1; kept.append(x); continue   # 公告應買中：清單上的流標是前一場，不改狀態
        od = _own_date(x)
        if od and od >= today and od > last["date"]:   # 12/07：清單是上一場的結果，自己的公告已有更新的場次 → 保留自己的，不標流標、不移除
            stat["newer"] = stat.get("newer", 0) + 1; kept.append(x); continue
        if st in ("得標", "拍定", "承受") or st.startswith("撤"):
            stat["removed"] += 1   # 已拍定或撤回：不再顯示（11/19 Anna：拍定直接下架）
            stat.setdefault("sold", {})[x["編號"]] = {"status": "撤回" if st.startswith("撤") else ("承受" if st == "承受" else "拍定"), "date": f"{last['date'].year - 1911}/{last['date'].month}/{last['date'].day}", "win": last.get("win", "")}
            continue
        if st.startswith("停拍"):
            x["狀態"] = "停拍（可能再拍）"; inf["銷售狀態"] = "停拍"; stat["stopped"] += 1; kept.append(x); continue
        if st == "流標":
            x["狀態"] = "流標・待下一拍公告"; inf["銷售狀態"] = "流標"; stat["flow"] += 1; kept.append(x); continue
        kept.append(x)
    return kept, stat
