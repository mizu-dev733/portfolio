// www.mizunokenta.com はルートへ 301 で寄せる。ほかはそのまま静的アセット（dist）を返す
// 12/11（表示の速さ）：名前にハッシュが入っている /assets/ の JS・CSS は 1 年キャッシュ（中身が変われば名前が変わる）。
//   画（/env・/works・/desk53・/swatch・/paper）は名前が同じまま差し替えることがあるので 1 日。HTML は今のまま（毎回確かめる）
const LONG = 'public, max-age=31536000, immutable';
const DAY = 'public, max-age=86400';
const IMG = /^\/(env|works|desk53|swatch|paper)\//;
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.hostname === 'www.mizunokenta.com') {
      url.hostname = 'mizunokenta.com';
      return Response.redirect(url.toString(), 301);
    }
    const res = await env.ASSETS.fetch(request);
    const cc = url.pathname.startsWith('/assets/') ? LONG : IMG.test(url.pathname) ? DAY : null;
    if (!cc || !res.ok) return res;
    const out = new Response(res.body, res);
    out.headers.set('Cache-Control', cc);
    return out;
  },
};
