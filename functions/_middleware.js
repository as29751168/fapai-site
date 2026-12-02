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

export async function onRequest(context) {
  const url = new URL(context.request.url);
  if (url.hostname === "www.tomin104.com") {
    url.hostname = "tomin104.com";
    return Response.redirect(url.toString(), 301);
  }
  if (context.request.method === "GET" && url.searchParams.has("utm_source") && !url.pathname.startsWith("/api/")) {
    context.waitUntil(countUtm(context.env, url, context.request));   // 不等寫入，頁面照常回應
  }
  return context.next();
}
