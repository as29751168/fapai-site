"""得標行情用的歷史資料（12/07）。從 git 舊版 site/data.json 補一次：python win_archive.py；之後每次 build 由 keep() 接著記。
data/rounds.json：每件各拍的開標日與底價 {HW: {"拍次": [日期, 底價萬]}}
data/win_items.json：快開標或剛結束物件的最後一版資料（筆錄、坪數），供已結束頁用"""
import datetime, json, re, subprocess

RF, WF = "data/rounds.json", "data/win_items.json"
def _load(f):
    try: return json.load(open(f, encoding="utf-8"))
    except (FileNotFoundError, ValueError): return {}
def day(s):
    m = re.fullmatch(r"(\d+)/(\d+)/(\d+)", s or "")
    try: return datetime.date(int(m[1]) + 1911, int(m[2]), int(m[3])) if m else None
    except ValueError: return None

def add(items, R, W, today, want=None):
    for x in items:
        k, i = x["編號"], x.get("資訊") or {}
        d, p = day(i.get("開標日期")), re.search(r"[\d.]+", (x.get("價格") or "").replace(",", ""))
        if not k.startswith("HW") or not d or not p or not str(i.get("拍次", "")).isdigit(): continue
        R.setdefault(k, {})[i["拍次"]] = [i["開標日期"], float(p[0])]
        if (d <= today + datetime.timedelta(days=3)) if want is None else k in want:
            W[k] = {"類型": x.get("類型", ""), "區域": x["區域"], "地址": x["地址"], "資訊": {a: i[a] for a in ("完整地址", "筆錄", "總登記坪數", "屋齡", "主建物", "附屬建物", "公共設施", "土地登記總坪數", "公告坪數", "案號", "開標日期") if i.get(a)}}

def save(R, W):
    for f, o in ((RF, R), (WF, W)): json.dump(o, open(f, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"), sort_keys=True)

def keep(items, matched):
    """build 時呼叫：記今天的資料；結束超過 60 天又沒有得標記錄的拿掉，檔案才不會一直變大"""
    R, W, t = _load(RF), _load(WF), datetime.date.today()
    add(items, R, W, t)
    W = {k: v for k, v in W.items() if k in matched or ((day(v["資訊"].get("開標日期")) or t) > t - datetime.timedelta(days=60))}
    save(R, W); return R, W

if __name__ == "__main__":
    import results_page as P
    P.R = P.load()
    want = {k for k, v in P.SEEN.items() if k.startswith("HW") and v.get("gone") and P.for_gone(k, v)}
    R, W = {}, {}
    cs = subprocess.run(["git", "log", "--reverse", "--format=%H", "origin/main", "--", "site/data.json"], capture_output=True, text=True).stdout.split()
    for c in cs:
        try: add(json.loads(subprocess.run(["git", "show", c + ":site/data.json"], capture_output=True).stdout.decode("utf-8"))["104"], R, W, datetime.date.today(), want)
        except (ValueError, KeyError): pass
    for k in ("HW203586", "HW203587"): R.pop(k, None)   # 12/07 曾套到同棟別戶的場次
    save(R, W); print("版本", len(cs), "件數", len(R), "已結束頁資料", len(W), "／", len(want))
