// 試作51：見ている人の時間で部屋が変わる（朝・昼・夕方・夜の 4 枚、blender-lab/portfolio-room/portfolio-room-v4.blend）。
// 端末の時刻で選ぶ：朝 5–10 時、昼 10–16 時、夕方 16–19 時、夜 19–5 時。読み込むのはその時間帯の 1 枚だけ。
// 確認用：?time=morning|day|evening|night（トップで付けると About にも持ち越す。sessionStorage の pf-time。?time=auto で時計に戻す）
export const TIMES = ['morning', 'day', 'evening', 'night'];
export function timeOfHour(h) {
  if (h >= 5 && h < 10) return 'morning';
  if (h >= 10 && h < 16) return 'day';
  if (h >= 16 && h < 19) return 'evening';
  return 'night';
}
let cached = null;
export function roomTime() {
  if (cached) return cached;
  const q = new URLSearchParams(location.search).get('time');
  if (q === 'auto') try { sessionStorage.removeItem('pf-time'); } catch { /* */ }
  if (TIMES.includes(q)) {
    try { sessionStorage.setItem('pf-time', q); } catch { /* */ }
    return (cached = q);
  }
  try { const s = sessionStorage.getItem('pf-time'); if (TIMES.includes(s)) return (cached = s); } catch { /* */ }
  return (cached = timeOfHour(new Date().getHours()));
}
