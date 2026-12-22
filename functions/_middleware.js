// 2026-12-01 網站組：www.tomin104.com 一律 301 到 tomin104.com（同路徑、同參數），讓 Google 只收一個網址
// 2026-12-02 網站組：網址帶 utm_source 的造訪，記到 KV LEADS「v:<台北日期>:<來源>:<campaign>」加 1（不存 IP、不存個資）
// 2026-12-02 修正：前綴由 u: 改 v:（u: 已被 LINE 登入名單 line-callback.js／leads.js 使用）
//   給影片組（youtube）、社群組（fb／line／gbp）、SEO 專案看各來源每週造訪數；Cloudflare 網站分析看不到網址參數
const BOT = /bot|crawl|spider|slurp|facebookexternalhit|preview|lighthouse|headless/i;
// 2026-12-02 營運總管：內部測試不記（網址帶 ?test，或裝置有 cookie t104_test=1；cookie 由頁面上的 CLICK_JS 設定）
const isTest = (url, request) => url.searchParams.has("test") || /(^|;\s*)t104_test=1/.test(request.headers.get("Cookie") || "");

async function countUtm(env, url, request) {
  try {
    const src = (url.searchParams.get("utm_source") || "").toLowerCase();
    if (!/^[a-z0-9_-]{1,20}$/.test(src) || !env.LEADS) return;
    if (BOT.test(request.headers.get("User-Agent") || "")) return;
    if (isTest(url, request)) return;
    let camp = url.searchParams.get("utm_campaign") || "";
    camp = /^[A-Za-z0-9_-]{1,30}$/.test(camp) ? camp : (url.pathname.match(/^\/h\/(H[WH]\d+)/) || [, "-"])[1];
    const day = new Date(Date.now() + 8 * 3600e3).toISOString().slice(0, 10);   // 台北日期
    const k = `v:${day}:${src}:${camp}`;
    const n = parseInt((await env.LEADS.get(k)) || "0", 10) || 0;
    await env.LEADS.put(k, String(n + 1), { expirationTtl: 400 * 86400 });
  } catch (e) {}
}

const PREVIEW = /facebookexternalhit|line-poker|twitterbot|telegrambot|whatsapp|slackbot|discordbot/i;
export const TYPES = ["一樓", "公寓", "大樓", "透天"];
// 標題只用查得到的字（縣市、地區、類型要真的在物件資料裡），避免有人亂改網址做出假標題
export function shareTitle(q, pk) {
  const list = k => (q.get(k) || "").split(",").filter(Boolean), all = Object.values(pk);
  const cities = new Set(all.map(x => (x.c || "").slice(0, 2))), areas = new Set(all.map(x => x.c));
  const c = list("c").filter(v => cities.has(v)), a = list("a").filter(v => areas.has(v)), y = list("y").filter(v => TYPES.includes(v)), kw = (q.get("q") || "").trim();
  const place = a.length ? a.slice(0, 3).join("、") : c.length ? c.slice(0, 3).join("、") + (c.length > 3 ? "等" : "") : "全台";
  let t = y.join("、");
  if (kw.length >= 2 && kw.length <= 12 && !t.includes(kw) && !place.includes(kw) && (TYPES.includes(kw) || all.some(x => (x.n || "").includes(kw)))) t += kw;
  const day = { "0-7": " 7天內開標", "3-14": " 3～14天內開標", "0-30": " 30天內開標" }[q.get("d")] || "";
  return `${place}${day}${t}法拍 ${Number(q.get("n"))} 件｜Tomin104 法拍網 Pitt&Anna`;
}
async function sharePreview(context, url) {
  const [res, pj] = await Promise.all([context.next(), context.env.ASSETS.fetch(new URL("/pk.json", url))]);
  const pk = await pj.json(), title = shareTitle(url.searchParams, pk), img = (pk[url.searchParams.get("f")] || {}).i;
  const set = v => ({ element(el) { el.setAttribute("content", v); } }), drop = { element(el) { el.remove(); } };
  let r = new HTMLRewriter().on('meta[property="og:title"]', set(title)).on('meta[property="og:url"]', set(url.toString()))
    .on('meta[property="og:description"]', set("打開就是這份清單：照片、底價、拍次、開標日。金額與拍次以法院公告正本為準。"));
  if (img) r = r.on('meta[property="og:image"]', set(img)).on('meta[property="og:image:width"]', drop).on('meta[property="og:image:height"]', drop);
  return r.transform(res);
}

export async function onRequest(context) {
  const url = new URL(context.request.url);
  if (url.hostname === "www.tomin104.com") {
    url.hostname = "tomin104.com";
    return Response.redirect(url.toString(), 301);
  }
  if (context.request.method === "GET" && url.searchParams.has("utm_source") && !url.pathname.startsWith("/api/")) {
    context.waitUntil(countUtm(context.env, url, context.request));   // 不等寫入，頁面照常回應
  }
  // 2026-12-07 列表分享（Anna 要把搜尋結果發給客戶）：LINE、FB 來抓預覽時，標題換成「台中透天法拍 56 件」、圖換成清單第一件實拍照。一般訪客與 Google 看到的頁面不變
  if (PREVIEW.test(context.request.headers.get("User-Agent") || "") && /^\/list(\.html)?$/.test(url.pathname) && /^\d{1,4}$/.test(url.searchParams.get("n") || "")) {
    try { return await sharePreview(context, url); } catch (e) {}
  }
  return context.next();
}
