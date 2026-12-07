"""同棟不同樓層不可併成一件（2026-12-07：HW198692「不點交」被同棟 3 樓的筆錄蓋成點交）。不連網路、不寫正式檔。
用法：python -X utf8 test_scrape_units.py"""
import json, os, shutil, tempfile
src = os.getcwd(); tmp = tempfile.mkdtemp(); os.makedirs(tmp + "/site"); os.makedirs(tmp + "/data")
shutil.copy("data/detail.json", tmp + "/data/detail.json"); os.chdir(tmp)
import sys; sys.path.insert(0, src)
import scrape_woo as w

def c(no, full, fp, rd="第一拍", day="2027/01/11", price="900", pic="a.jpg"):
    return {"NO": no, "FULL_ADDRESS": full, "ADDRESS": full.split("區")[-1].split("<")[0], "TITLE": full, "CITY": "SLD", "FP_ID": fp, "PIC1": pic, "MOBILE": w.MOBILE,
            "BID_COUNT": rd, "BID_DATE": day, "TOTAL_PRICE": price, "NOW_STATUS": "待標", "TYPE": "大樓", "BID_TYPE": "大樓"}
A = [c(198692, "新北市八里區龍米路二段36號11樓-6<23>", 1, "第三拍", "2026/12/09", "792"), c(203586, "新北市八里區龍米路二段36號3樓-6<23>", 2, pic="b.jpg"),
     c(198691, "新北市淡水區淡金路23號18樓<29>", 3, "第二拍", "2026/12/09", "1103"), c(203587, "新北市淡水區淡金路23號4樓-8<29>", 4, pic="b.jpg"),
     c(900001, "新北市淡水區淡金路23號4樓-9<29>", 5), c(900002, "台北市中山區淡金路23號4樓-9", 6)]
real = {k: w.DETAIL.get(k, {}).get("筆錄") for k in ("HW198692", "HW198691")}
for x in A:   # 筆錄：舊物件用真的，新物件給假筆錄
    k = f"HW{x['NO']}"; w.DETAIL[k] = {"筆錄": real.get(k) or f"●點交情形→點交●{k}", "_key": w.detail_key(x), "總登記坪數": "20坪", "屋齡": "9年"}
w.market = lambda *a, **k: {}; w.get_text = lambda *a, **k: ""; w.detail_save = lambda: None; w.time.sleep = lambda s: None
for order in (A, A[::-1]):   # 先來後到都不能影響
    w.fetch_all = lambda o=order: list(o)
    items, _, _ = w.sync([]); D = {x["編號"]: x for x in items}; P = json.load(open("site/photos.json", encoding="utf-8"))
    assert len(D) == 6, sorted(D)
    for x in A:
        k = f"HW{x['NO']}"
        assert D[k]["資訊"]["筆錄"] == w.DETAIL[k]["筆錄"], k + " 筆錄不是自己的"
        assert f"/{x['FP_ID']}/" in P[k[2:]][0], k + " 照片不是自己的"
assert not real["HW198692"] or "不點交" in D["HW198692"]["資訊"]["筆錄"]
print("同棟不同樓層測試：6 戶都分開，筆錄與照片都是自己的（正序、倒序）")
