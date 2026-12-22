// 2026-11-25 站內轉換：LINE@ 按鈕點擊次數
// POST /api/click  {p: 頁面路徑, t: "line@"|"ask"|"login"}  → KV LEADS 的 c:<日期>:<t>:<路徑> 加 1
// GET  /api/click  （標頭 Authorization: Bearer <ADMIN_KEY>）→ 下載 CSV：日期、按鈕、頁面、次數
// 2026-12-02：同一份 CSV 也列出 _middleware.js 記的 utm 造訪（按鈕欄＝utm:來源，頁面欄＝campaign）
function same(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}
const NOSTORE = { "Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow" };
const TYPES = new Set(["line@", "ask", "login", "check", "view"]);   // 2026-12-04 加 view：物件頁瀏覽（儀表板 /i/clicks）   // 2026-12-03 加 check：物件頁「要完整健檢」按鈕

export async function onRequestPost({ request, env }) {
  try {
    const b = JSON.parse((await request.text()).slice(0, 500) || "{}");
    const t = TYPES.has(b.t) ? b.t : "";
    const p = typeof b.p === "string" && b.p.startsWith("/") ? b.p.slice(0, 120) : "";
    if (t === "view" && !/^\/h\/H[WH]\d+(\.html)?$/.test(p)) return new Response(null, { status: 204, headers: NOSTORE });   // 瀏覽只記物件頁
    if (!t || !p || !env.LEADS) return new Response(null, { status: 204, headers: NOSTORE });
    // 2026-12-02 營運總管：內部測試裝置（cookie t104_test=1）不記
    if (/(^|;\s*)t104_test=1/.test(request.headers.get("Cookie") || "")) return new Response(null, { status: 204, headers: NOSTORE });
    const day = new Date(Date.now() + 8 * 3600e3).toISOString().slice(0, 10);   // 台北日期
    const k = `c:${day}:${t}:${p}`;
    const n = parseInt((await env.LEADS.get(k)) || "0", 10) || 0;
    await env.LEADS.put(k, String(n + 1), { expirationTtl: 400 * 86400 });
    // 2026-12-22 Anna：物件頁瀏覽記來源（google／line／fb／直接…）→ c:<日期>:view@<來源>:<頁面>；新舊訪客 → c:<日期>:訪客:新｜回訪
    if (t === "view") {
      const r = typeof b.r === "string" && /^(直接|站內|google|bing|yahoo|line|fb|ig|threads|youtube|ai|其他|utm:[\w-]{1,24})$/.test(b.r) ? b.r : "其他";
      for (const k3 of [`c:${day}:view@${r}:${p}`, `c:${day}:訪客:${b.nv ? "新" : "回訪"}`]) {
        const n3 = parseInt((await env.LEADS.get(k3)) || "0", 10) || 0;
        await env.LEADS.put(k3, String(n3 + 1), { expirationTtl: 400 * 86400 });
      }
    }
    // 2026-12-04 來源標記：按鈕帶 data-src（h／首頁／area）時，另記 c:<日期>:line@來源:<來源>，CSV 按鈕欄＝line@來源
    const src = t === "line@" && ["h", "首頁", "area", "sub", "sub-area", "sub-comm", "gate", "detail", "countdown"].includes(b.s) ? b.s : "";   // 12/04 加訂閱、提醒小卡、詳細算法、開標前
    if (src) {
      const k2 = `c:${day}:line@來源:${src}`;
      const n2 = parseInt((await env.LEADS.get(k2)) || "0", 10) || 0;
      await env.LEADS.put(k2, String(n2 + 1), { expirationTtl: 400 * 86400 });
    }
  } catch (e) {}
  return new Response(null, { status: 204, headers: NOSTORE });
}

export async function onRequestGet({ request, env }) {
  const auth = request.headers.get("Authorization") || "";
  const key = auth.startsWith("Bearer ") ? auth.slice(7) : "";
  if (!env.ADMIN_KEY || !same(key, env.ADMIN_KEY)) return new Response("Forbidden", { status: 403, headers: NOSTORE });
  const rows = [["日期", "按鈕", "頁面", "次數"]];
  for (const pre of ["c:", "v:"]) {
    let cursor;
    do {
      const l = await env.LEADS.list({ prefix: pre, cursor });
      for (const k of l.keys) {
        const [, day, t, ...rest] = k.name.split(":");
        rows.push([day, pre === "v:" ? "utm:" + t : t, rest.join(":"), (await env.LEADS.get(k.name)) || "0"]);
      }
      cursor = l.list_complete ? null : l.cursor;
    } while (cursor);
  }
  const csv = "﻿" + rows.map((r) => r.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(",")).join("\r\n");
  return new Response(csv, { headers: { ...NOSTORE, "Content-Type": "text/csv; charset=utf-8" } });
}
