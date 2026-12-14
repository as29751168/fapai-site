// 2026-11-25 站內轉換：LINE@ 按鈕點擊次數
// POST /api/click  {p: 頁面路徑, t: "line@"|"ask"|"login"}  → KV LEADS 的 c:<日期>:<t>:<路徑> 加 1
// GET  /api/click  （標頭 Authorization: Bearer <ADMIN_KEY>）→ 下載 CSV：日期、按鈕、頁面、次數
// 2026-12-02：同一份 CSV 也列出 _middleware.js 記的 utm 造訪（按鈕欄＝utm:來源，頁面欄＝campaign）
// 2026-12-14 Anna：KV 免費每天只能存 1,000 次，物件頁瀏覽計數（12/04 起）一天就用完 → 計數改存 D1（綁定名 CLICKS_DB，免費每天 10 萬次）
//   沒綁 CLICKS_DB 時照舊存 KV；報表（GET）把 D1 和 KV 舊資料合在一起，舊數字不會不見
export async function bump(env, day, kind, page) {
  if (env.CLICKS_DB) {
    await env.CLICKS_DB.prepare("INSERT INTO clicks(day,kind,page,n) VALUES(?,?,?,1) ON CONFLICT(day,kind,page) DO UPDATE SET n=n+1").bind(day, kind, page).run();
    return;
  }
  const k = kind.startsWith("utm:") ? `v:${day}:${kind.slice(4)}:${page}` : `c:${day}:${kind}:${page}`;
  const n = parseInt((await env.LEADS.get(k)) || "0", 10) || 0;
  await env.LEADS.put(k, String(n + 1), { expirationTtl: 400 * 86400 });
}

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
    if (!t || !p || !(env.CLICKS_DB || env.LEADS)) return new Response(null, { status: 204, headers: NOSTORE });
    // 2026-12-02 營運總管：內部測試裝置（cookie t104_test=1）不記
    if (/(^|;\s*)t104_test=1/.test(request.headers.get("Cookie") || "")) return new Response(null, { status: 204, headers: NOSTORE });
    const day = new Date(Date.now() + 8 * 3600e3).toISOString().slice(0, 10);   // 台北日期
    await bump(env, day, t, p);
    // 2026-12-04 來源標記：按鈕帶 data-src（h／首頁／area）時，另記 c:<日期>:line@來源:<來源>，CSV 按鈕欄＝line@來源
    const src = t === "line@" && ["h", "首頁", "area", "sub", "sub-area", "sub-comm", "gate", "detail", "countdown"].includes(b.s) ? b.s : "";   // 12/04 加訂閱、提醒小卡、詳細算法、開標前
    if (src) {
      await bump(env, day, "line@來源", src);
    }
  } catch (e) {}
  return new Response(null, { status: 204, headers: NOSTORE });
}

export async function onRequestGet({ request, env }) {
  const auth = request.headers.get("Authorization") || "";
  const key = auth.startsWith("Bearer ") ? auth.slice(7) : "";
  if (!env.ADMIN_KEY || !same(key, env.ADMIN_KEY)) return new Response("Forbidden", { status: 403, headers: NOSTORE });
  // 2026-12-14：同一天同一格若 KV（舊）和 D1（新）都有，次數相加
  const sum = new Map(), add = (day, t, page, n) => { const key = JSON.stringify([day, t, page]); sum.set(key, (sum.get(key) || 0) + (parseInt(n, 10) || 0)); };
  if (env.LEADS) for (const pre of ["c:", "v:"]) {
    let cursor;
    do {
      const l = await env.LEADS.list({ prefix: pre, cursor });
      for (const k of l.keys) {
        const [, day, t, ...rest] = k.name.split(":");
        add(day, pre === "v:" ? "utm:" + t : t, rest.join(":"), (await env.LEADS.get(k.name)) || "0");
      }
      cursor = l.list_complete ? null : l.cursor;
    } while (cursor);
  }
  if (env.CLICKS_DB) {
    const { results } = await env.CLICKS_DB.prepare("SELECT day,kind,page,n FROM clicks").all();
    for (const r of results) add(r.day, r.kind, r.page, r.n);
  }
  const rows = [["日期", "按鈕", "頁面", "次數"]];
  for (const [key, n] of [...sum].sort()) rows.push([...JSON.parse(key), String(n)]);
  const csv = "﻿" + rows.map((r) => r.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(",")).join("\r\n");
  return new Response(csv, { headers: { ...NOSTORE, "Content-Type": "text/csv; charset=utf-8" } });
}
