// www.mizunokenta.com はルートへ 301 で寄せる。ほかはそのまま静的アセット（dist）を返す
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.hostname === 'www.mizunokenta.com') {
      url.hostname = 'mizunokenta.com';
      return Response.redirect(url.toString(), 301);
    }
    return env.ASSETS.fetch(request);
  },
};
