// 12/11（表示の速さ）：GPU を使えず、ソフトウェアで描いている環境か（WebGL の failIfMajorPerformanceCaveat で確かめる）。
//   その環境では水・滴・作品・部屋の WebGL を画面の px のまま（devicePixelRatio 1）で描く。高精細のままだと 1 コマに 80ms ほどかかり、
//   スクロールも押した反応も詰まっていた。GPU がある端末（ふつうのスマホ・PC）は何も変わらない
let soft = null;
export function softGL() {
  if (soft === null) {
    soft = false;
    try {
      const c = document.createElement('canvas');
      const gl = c.getContext('webgl2', { failIfMajorPerformanceCaveat: true });
      soft = !gl && !!document.createElement('canvas').getContext('webgl2');
      const lose = gl && gl.getExtension('WEBGL_lose_context');
      if (lose) lose.loseContext();
    } catch { soft = false; }
  }
  return soft;
}
// 描く解像度の上限：GPU なしなら 1
export const dprCap = (cap) => (softGL() ? 1 : cap);
