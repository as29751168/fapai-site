"""2026-12-04 Anna：物件頁「位置亮點」。只寫查得到、算得出的事實（站名、學校名、直線距離），不寫「明星學校」「增值」這類評價字。
地點資料：data/poi.json（OpenStreetMap 貢獻者，ODbL，頁面要標出處）。只用門牌精準定位（geo 精準度 2）的物件，路段推估、行政區定位的不寫。
步行時間＝直線距離 × 1.3 ÷ 每分鐘 80 公尺，無條件進位；頁面一定附免責。
"""
import json, math, re

BIG = r"百貨|購物中心|SOGO|新光三越|微風|遠百|遠東|環球|Outlet|OUTLET|三井|家樂福|好市多|Costco|COSTCO|大潤發|愛買|IKEA|宜家|統一時代|京站|美麗華|大魯閣|漢神|義大|夢時代|中友|廣三|老虎城|秀泰|LaLaport|lalaport"

try: POI = json.load(open("data/poi.json", encoding="utf-8"))
except Exception: POI = {}

DISCLAIMER = ("※距離為地圖直線距離，步行時間依直線距離推估，實際路線可能較遠；地點資料來自 OpenStreetMap 貢獻者，"
              "實價登錄依內政部公開資料整理，僅供參考，實際以現場及法院公告為準。學區以各縣市教育局公告為準，重劃區範圍以地政機關公告為準。")


def _m(a, b):
    """兩點（經度, 緯度）距離，公尺"""
    lo1, la1, lo2, la2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371000 * 2 * math.asin(math.sqrt(h))


def _xy(p, o):
    return ((p[0] - o[0]) * 111320 * math.cos(math.radians(o[1])), (p[1] - o[1]) * 110540)


def _inside(p, ring):
    x, y, c = p[0], p[1], False
    for i in range(len(ring)):
        (x1, y1), (x2, y2) = ring[i], ring[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c


def _edge(p, ring):
    """點到多邊形邊界的最短距離（公尺，平面近似）"""
    best = 1e12
    for i in range(len(ring)):
        a, b = _xy(ring[i - 1], p), _xy(ring[i], p)
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0, min(1, -(a[0] * dx + a[1] * dy) / (dx * dx + dy * dy))) if dx or dy else 0
        best = min(best, math.hypot(a[0] + t * dx, a[1] + t * dy))
    return best


def _near(p, rows, kinds, limit):
    best = None
    for r in rows:
        if r[1] not in kinds or abs(r[-1] - p[1]) > 0.05 or abs(r[-2] - p[0]) > 0.06: continue
        d = _m(p, (r[-2], r[-1]))
        if d <= limit and (best is None or d < best[1]): best = (r, d)
    return best


def _walk(d): return max(1, math.ceil(d * 1.3 / 80))
def _dist(d): return f"直線約 {int(round(d, -1))} 公尺" if d < 1000 else f"直線約 {d / 1000:.1f} 公里"


def points(p):
    """回傳 [(類別, 文字)]；p＝(經度, 緯度)"""
    if not POI or not p: return []
    out = []
    s = _near(p, POI.get("station", []), ("捷運", "輕軌"), 800)
    if s: out.append(("交通", f"{s[0][2] or s[0][1]}「{s[0][0]}站」：{_dist(s[1])}，步行約 {_walk(s[1])} 分鐘"))
    t = _near(p, POI.get("station", []), ("台鐵",), 800)
    if t: out.append(("交通", f"台鐵「{t[0][0]}站」：{_dist(t[1])}，步行約 {_walk(t[1])} 分鐘"))
    h = _near(p, POI.get("station", []), ("高鐵",), 3000)
    if h: out.append(("交通", f"高鐵「{h[0][0]}站」：{_dist(h[1])}"))
    zin, znear, tech = None, None, None
    for name, kind, rings in POI.get("zone", []):
        if abs(rings[0][0][1] - p[1]) > 0.08 or abs(rings[0][0][0] - p[0]) > 0.09: continue
        if kind == "重劃區":
            if any(_inside(p, r) for r in rings): zin = name
            else:
                d = min(_edge(p, r) for r in rings)
                if d <= 500 and (not znear or d < znear[1]): znear = (name, d)
        elif name.endswith("園區") and not re.search(r"停車場|社區|都市計[畫劃]|VILLA|廢|美超微", name):
            d = 0 if any(_inside(p, r) for r in rings) else min(_edge(p, r) for r in rings)
            if d <= 3000 and (not tech or d < tech[1]): tech = (name, d)
    if zin: out.append(("重劃區", f"位在「{zin}」範圍內"))
    elif znear: out.append(("重劃區", f"鄰近「{znear[0]}」：{_dist(znear[1])}"))
    if tech: out.append(("產業園區", f"「{tech[0]}」：" + ("位在園區範圍內" if tech[1] == 0 else _dist(tech[1]))))
    for kind, lim in (("國小", 800), ("國中", 1000)):
        sc = _near(p, POI.get("school", []), (kind,), lim)
        if sc: out.append(("學校", f"{sc[0][0]}：{_dist(sc[1])}"))
    big = [r for r in POI.get("market", []) if (r[1] == "市場" or re.search(BIG, r[0])) and not re.search(r"小北|大創|廢|停業|歇業", r[0])]
    for kind, lim in (("市場", 600), ("百貨商場", 1500), ("量販店", 1500)):
        m = _near(p, big, (kind,), lim)
        if m: out.append(("生活機能", f"{m[0][0]}：{_dist(m[1])}"))
    pk = _near(p, POI.get("park", []), ("公園",), 400)
    if pk: out.append(("生活機能", f"{pk[0][0]}：{_dist(pk[1])}"))
    hp = _near(p, POI.get("hospital", []), ("醫院",), 1500)
    if hp: out.append(("生活機能", f"{hp[0][0]}：{_dist(hp[1])}"))
    return out
