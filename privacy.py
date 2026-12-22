# 隱私權說明頁 /privacy（由 learn.py 載入，寫法同 services.py）
# 2026-12-08 網站組：負責人決定之後要放第三方追蹤碼，先有說明頁。這一版是預覽，法律用語是草稿，還沒請專業人士看過。
# 內容照程式實際在做的事寫，改到下面這些程式時，這頁要跟著改：
#   functions/_middleware.js（來源造訪次數，400 天）、functions/api/click.js（按鈕次數，400 天）
#   functions/api/line-login.js、line-callback.js（LINE 登入 2026-11-25 停用，舊名單還在 KV）、leads.js（下載舊名單）
#   build.py 的 GEO_JS、tpl/map.html（定位只在瀏覽器裡算）、CLICK_JS／UX_JS、site/ui.js（本機儲存）、_hide_pii（筆錄遮姓名電話）
# 第三方追蹤碼（Google、Meta、LINE）這次沒有裝。裝上去的那一天：把 PRIVACY_TRACKERS_ON 改成 True、PRIVACY_UPDATED 改成當天
PRIVACY_UPDATED = "2026 年 12 月 8 日"
PRIVACY_TRACKERS_ON = False

PRIVACY_CSS = ("<style>.pv p,.pv li{font-size:16px;line-height:1.8;letter-spacing:.02em;color:#3a4c58;max-width:44em}"
               ".pv ul{margin:0 0 16px;padding-left:24px}.pv li{margin:8px 0}"
               ".pv h3{font-family:inherit;font-size:18px;line-height:1.5;letter-spacing:0;min-height:0;color:var(--navy);margin:24px 0 8px}"
               ".pv .sum{background:var(--paper)}.pv .sum li{color:var(--ink)}"
               ".pv .off{display:inline-block;margin:0 0 16px;padding:8px 12px;border:1px solid var(--line);border-radius:3px;background:var(--paper);color:var(--navy);font-size:16px;font-weight:700;line-height:1.5}"
               ".pv .nt{font-size:14px;color:var(--muted)}"
               ".pv .btn{display:inline-flex;align-items:center;min-height:44px;padding:0 16px;font-size:16px;box-sizing:border-box}"
               ".pv .btn:active{transform:scale(.97);transition:transform .12s}"
               ".pv a.tel{display:inline-block;padding:10px 2px}"
               "@media(prefers-reduced-motion:reduce){.pv .btn:active{transform:none;transition:none}}</style>")

# 三家服務：名稱、用途、怎麼拒絕（連結文字, 網址）
PRIVACY_TRACKERS = [
    ("Google（網站分析、廣告成效）",
     "統計有多少人來、看了哪些頁；也用來知道 Google 上的廣告有沒有帶來詢問。",
     "可以到 Google 的「我的廣告中心」關掉個人化廣告。", ("Google 我的廣告中心", "https://myadcenter.google.com/")),
    ("Meta（Facebook、Instagram 廣告成效）",
     "知道 Facebook、Instagram 上的廣告有沒有帶來詢問。",
     "可以到 Facebook 的「廣告偏好設定」調整。", ("Facebook 廣告偏好設定", "https://www.facebook.com/adpreferences")),
    ("LINE（廣告成效）",
     "知道 LINE 上的廣告有沒有帶來詢問。",
     "可以在 LINE App 的「設定」裡，到隱私相關的項目調整廣告設定。", None),
]

def privacy_page():
    line = e(LINKS["LINE"])
    tel = (f'<a class="tel" href="tel:{PHONE_P.replace("-", "")}">黃先生 Pitt {PHONE_P}</a>　'
           f'<a class="tel" href="tel:{PHONE_A.replace("-", "")}">林小姐 Anna {PHONE_A}</a>')
    def ul(xs): return "<ul>" + "".join(f"<li>{x}</li>" for x in xs) + "</ul>"
    def box(t, inner, cls="", id_=""): return f'<section class="box{(" " + cls) if cls else ""}"{(f" id={chr(34)}{id_}{chr(34)}") if id_ else ""}><h2>{e(t)}</h2>{inner}</section>'
    state = ("這些服務已經啟用，以下說明現在適用。" if PRIVACY_TRACKERS_ON
             else f"還沒啟用。到 {PRIVACY_UPDATED} 為止，本站沒有裝下面任何一家的追蹤程式。以下說明等啟用後才適用。")
    tr = ""
    for name, use, how, link in PRIVACY_TRACKERS:
        tr += (f"<h3>{e(name)}</h3>" + ul([
            f"<b>用來做什麼：</b>{e(use)}",
            "<b>會用到 cookie：</b>會。這家服務會在您的瀏覽器放 cookie，用來分辨是不是同一台裝置。",
            f"<b>不想被記錄：</b>{e(how)}" + (f' <a href="{e(link[1])}" target="_blank" rel="noopener">{e(link[0])}</a>' if link else "")]))
    h = ('<div class="pv"><nav class="bc"><a href="/">首頁</a> › 隱私權說明</nav><h1>隱私權說明</h1>'
         f'<p>這一頁說明本站會記錄哪些資料、用來做什麼、您可以怎麼做。最後更新：{PRIVACY_UPDATED}。</p>')
    h += box("先講結論", ul([
        "逛本站不用登入，不用留姓名和電話。",
        "我們只算「哪個按鈕被按了幾次」這類數字，不記是誰按的。",
        "收藏、比較的物件，存在您自己的手機或電腦裡，不會傳給我們。",
        "手機定位只在您的手機上計算，位置不會傳給我們。",
        "之後會使用 Google、Meta、LINE 的服務來看廣告成效。" + ("" if PRIVACY_TRACKERS_ON else "現在還沒啟用。"),
        "想查詢、更正或刪除您的資料，用 LINE 或電話跟我們說。"]), "sum")
    h += box("誰在管這個網站", f"<p>本站「Tomin104 法拍網」（tomin104.com）由{e(COMPANY)}經營，對外稱「{e(NAME)}」。</p>"
             "<p>下面說的「我們」，就是指這家公司。</p>")
    h += box("您逛網站時，我們記了什麼", "<p>只記次數，不記是誰。</p>" + ul([
        "<b>按鈕被按了幾次：</b>例如「LINE@ 問物件」在哪一頁、哪一天被按了幾次。",
        "<b>物件頁被看了幾次：</b>哪一間、哪一天被看了幾次。",
        "<b>從哪裡來：</b>您如果是點我們在 Facebook、YouTube、LINE 等地方放的連結進來，我們會記「這個來源今天多了一次造訪」。"])
        + "<p>這些紀錄裡沒有您的姓名、電話，也不存 IP 位址（您上網時的網路位址）。每一筆大約 400 天後自動刪除。</p>"
        "<p>用途只有一個：知道哪些頁面、哪些管道對大家有幫助，把網站做得更好用。</p>")
    h += box("存在您自己裝置上的資料", "<p>下面這些只存在您的手機或電腦的瀏覽器裡，不會傳給我們。</p>" + ul([
        "<b>收藏的物件：</b>您按愛心收藏的物件。",
        "<b>比較的物件：</b>您按「PK」加入比較的物件。",
        "<b>今天看過的頁面：</b>用來決定要不要顯示提醒小卡，每天重新計算。",
        "<b>您選的縣市：</b>下次進站直接顯示同一個縣市。",
        "<b>有沒有看過新手導覽、有沒有問過定位：</b>看過、問過就不再跳出來。",
        "<b>返回時的畫面位置和篩選條件：</b>按返回能回到剛才看的地方。關掉分頁就清除。",
        "<b>您從哪個管道進站：</b>例如從 Facebook 的連結進來。關掉分頁就清除。您在物件頁按「LINE 詢問」時，按鈕會打開 LINE 並帶入詢問文字（可能附上這個來源名稱）；開啟 LINE 後，確認訊息再送出，要不要送出由您決定。"])
        + "<p><b>怎麼清除：</b>在瀏覽器的設定裡「清除瀏覽資料」或「清除網站資料」，上面這些就會全部消失。</p>"
        "<p><b>cookie 是什麼：</b>網站放在您瀏覽器裡的一小段記號。本站自己目前有三種 cookie，都不含您的個人資料：</p>" + ul([
        "一種是瀏覽統計用的隨機碼（t104_vid，保留一年）：只用來分辨「第一次來」還是「再次來訪」，並統計每個物件頁被看了幾次、從哪個管道來（例如 Google 搜尋、LINE、Facebook）。不記 IP、不記姓名電話，也不交給其他公司。想清除就在瀏覽器清除 cookie。",
        "一種是我們內部測試用的，用來把自己人的點擊排除在統計外。一般訪客不會有。",
        "一種是以前 LINE 登入留下的，只記「這台裝置登入過」，沒有姓名。LINE 登入已經停用（見下面說明）。"]))
    h += box("定位功能", ul([
        "<b>首頁和物件列表：</b>我們會先問您要不要定位，您按「好」才會開始。手機算出您離哪個縣市最近，只把縣市名稱（例如「新北」）記在您的手機裡。經緯度不會傳給我們，也不會存下來。",
        "<b>地圖頁：</b>您按定位後，地圖會移到您的位置並標一個點。位置只在您的瀏覽器裡使用，不會傳給我們。地圖畫面由外部的地圖服務提供，載入您附近的地圖時，地圖服務會知道要傳哪一區的地圖給您。",
        "<b>不想定位：</b>按「先不要」，或在手機跳出詢問時選「不允許」。照樣可以自己選縣市看物件。"]))
    h += box("LINE 登入（已停用）", "<p>本站從 2026 年 11 月 25 日起不再使用 LINE 登入。現在逛網站不需要登入。</p>"
        "<p>在那之前用 LINE 登入過的人，我們還留著當時的紀錄：</p>" + ul([
        "LINE 顯示名稱（您在 LINE 上的暱稱）",
        "LINE 給本站的使用者編號（一串代碼，不是您的 LINE ID，別人不能用它搜尋到您）",
        "第一次和最近一次登入的時間、登入次數",
        "登入前看的是哪一頁",
        "有沒有加我們的 LINE 官方帳號為好友"])
        + "<p>我們沒有透過 LINE 登入拿您的電話、電子信箱或好友名單。</p>"
        "<p>這份紀錄只用來知道有誰對法拍物件有興趣。想刪除您的這筆紀錄，請用 LINE 或電話告訴我們。</p>")
    h += box("您主動聯絡我們時", "<p>您用 LINE、電話或刊登平台詢問時，會告訴我們姓名、電話、想問的物件和需求。</p>" + ul([
        "<b>用來做什麼：</b>回覆您的問題，以及提供投標諮詢、代標、點交協助這些服務。",
        "<b>誰看得到：</b>只有黃先生 Pitt 和林小姐 Anna 兩位顧問。",
        "<b>會不會給別人：</b>不會賣給別人，也不會拿去做跟這些服務無關的事。辦理代標需要交給法院、代書或銀行的資料，會先跟您說明。",
        "<b>不想提供：</b>可以不提供，照樣能逛網站。只是我們沒辦法回覆您，或沒辦法幫您辦理。"])
        + "<p>本站「委託代標留言」的表單，不會把您填的內容傳到我們的主機。它會打開 LINE 並帶入您填的文字；開啟 LINE 後，確認訊息並送出，送不送出由您決定。</p>"
        "<p>LINE 上的對話由 LINE 公司的系統處理，適用 LINE 自己的隱私權政策。</p>")
    h += box("本站用到的外部服務", "<p>網站要正常顯示，會連到下面這些外部服務。連線時，對方會收到您的 IP 位址和瀏覽器種類，這是上網必經的過程。</p>" + ul([
        "<b>網站主機（Cloudflare）：</b>本站放在這家公司的主機上，網頁由它傳給您。",
        "<b>字型（Google Fonts）：</b>部分頁面的字型由 Google 提供。",
        "<b>物件照片（透明房訊）：</b>物件照片從透明房訊的主機載入。",
        "<b>地圖（OpenFreeMap、OpenStreetMap、內政部國土測繪中心）：</b>地圖頁的地圖畫面。",
        "<b>影片（YouTube）：</b>您按下播放，才會載入 YouTube 的影片。"])
        + "<p>頁面上通往 LINE、Facebook、YouTube、Google 地圖的連結，點了會離開本站，之後適用對方的隱私權政策。</p>")
    h += box("之後會使用的廣告與分析服務", f'<p class="off">{e(state)}</p>'
        "<p>本站將使用下列服務。它們是別家公司提供的工具，裝在網頁裡，用來統計造訪情形和廣告有沒有效。</p>"
        "<p>啟用後，這些服務會知道：您看了本站哪些頁、按了哪些按鈕、大概在哪個縣市、用什麼裝置和瀏覽器。它們也可能把這些和您在該平台的帳號連在一起，並在該平台對您顯示本站的廣告。</p>"
        "<p>我們不會把您的姓名、電話交給這些服務。</p>" + tr
        + "<h3>三家都適用的拒絕方法</h3>" + ul([
        "在瀏覽器設定裡「封鎖第三方 cookie」，或清除 cookie。",
        "用瀏覽器的「無痕」或「私密瀏覽」視窗看本站。",
        "拒絕之後，本站所有內容照樣可以看，不受影響。"])
        + ("" if PRIVACY_TRACKERS_ON else '<p class="nt">實際啟用那一天，我們會更新本頁上方的日期和這一段的說明。</p>'), "", "ads")
    h += box("法院筆錄裡的個人資料", "<p>物件頁會引用法院公告和查封筆錄的內容。筆錄裡如果出現當事人的姓名或電話，我們在產生頁面前會用程式自動遮掉，顯示成「（姓名已隱去）」「（電話已隱去）」。</p>"
        "<p>程式有可能漏掉。如果您發現本站頁面上有您的個人資料，請用 LINE 或電話告訴我們是哪一頁，我們確認後會盡快遮蔽或移除。</p>", "", "remove")
    h += box("您的權利", "<p>依照《個人資料保護法》，對於我們手上關於您的資料，您可以要求：</p>" + ul([
        "<b>查詢、閱覽：</b>問我們有沒有您的資料、是哪些，並且看內容。",
        "<b>給一份複本：</b>請我們把您的資料複製一份給您。",
        "<b>補充、更正：</b>資料有缺或有錯，請我們補上或改正。",
        "<b>停止蒐集、處理、利用：</b>請我們不要再收集、整理或使用您的資料。",
        "<b>刪除：</b>請我們把您的資料刪掉。"])
        + "<p>這些權利不能事先要您放棄。為了避免資料交給錯的人，我們會先確認是您本人，再辦理。</p>")
    h += box("怎麼聯絡我們", "<p>隱私相關的問題，或要行使上面的權利，請用下面的方式找我們：</p>"
        f'<p><a class="btn line" href="{line}" target="_blank" rel="noopener">LINE 聯絡我們</a></p><p>{tel}</p>'
        f"<p>{e(NAME)}｜{e(COMPANY)}</p>", "", "contact")
    h += box("這一頁會更新", "<p>網站功能有變動時，例如開始使用上面說的廣告與分析服務，我們會先更新這一頁，並改掉最上面的「最後更新」日期。</p>")
    h += "</div>"
    desc = "Tomin104 法拍網 Pitt&Anna隱私權說明：本站記錄哪些造訪與點擊資料、哪些資料只存在您的裝置、定位怎麼用、之後會使用的廣告與分析服務，以及您可以行使的權利與聯絡方式。"
    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": "隱私權說明", "description": desc, "url": SITE + "/privacy",
          "inLanguage": "zh-TW", "publisher": {"@type": "Organization", "name": NAME, "legalName": COMPANY}}
    return page(f"隱私權說明｜{NAME}", desc, "/privacy", h, [ld], None, PRIVACY_CSS)

_write_learn_privacy_base = write_learn
def write_learn(urls):
    _write_learn_privacy_base(urls)
    write("site/privacy.html", privacy_page()); urls.append(("/privacy", 0.3))
