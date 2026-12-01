// 2026-12-01 網站組：www.tomin104.com 一律 301 到 tomin104.com（同路徑、同參數），讓 Google 只收一個網址
export async function onRequest(context) {
  const url = new URL(context.request.url);
  if (url.hostname === "www.tomin104.com") {
    url.hostname = "tomin104.com";
    return Response.redirect(url.toString(), 301);
  }
  return context.next();
}
