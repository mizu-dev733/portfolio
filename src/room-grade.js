// 試作57：部屋の色温度（みずさん 12/10「About の色温度をもうちょっと抑えたい」。参考は昼の自然光の北欧の部屋＝壁は白〜わずかに灰、白は中立、木だけが暖色）。
// 白に近い所（色みの薄い壁・天井・カーテン・窓の光）だけを中立〜わずかに冷たい白へ寄せ、色みのはっきりした所（木の床・梁・家具・植物）はそのまま。
// 明るさ（輝度）は変えない（明るさは ABOUT_VIEW の dim で）。About の部屋（other-side.js）と、紙B の滴の映り込み（env.js）で同じものを使う
export const ROOM_GRADE_GLSL = `
const vec3 ROOM_WB = vec3(.89, .99, 1.12);   // 白の寄せ方（赤を引き、青を足す）
vec3 roomGrade(vec3 c){
  float mx = max(c.r, max(c.g, c.b)), mn = min(c.r, min(c.g, c.b));
  float ch = (mx - mn)/max(mx, 1e-4);           // 色みの強さ（明るさに依らない）
  float w = 1. - smoothstep(.2, .5, ch);        // 色みの薄い所ほど強く寄せる（ベージュの壁 ≈ .2〜.3、オークの木 ≈ .45〜.6）
  float l0 = dot(c, vec3(.2126, .7152, .0722));
  c *= mix(vec3(1.), ROOM_WB, w);
  return c*(l0/max(dot(c, vec3(.2126, .7152, .0722)), 1e-5));
}`;
