// 紙ににじむ水彩（自前 WebGL2）
// 状態テクスチャ RGBA = 水の量 / 浮いている顔料 / 紙に定着した顔料 / 予備
// 1 フレームで：スクロール分ずらす → 紙の繊維に沿って水が広がる → 顔料が水に運ばれ縁にたまる
//               → 乾く（水が減る）→ 定着する。止まると水がなくなり、跡だけが残る。
import { dprCap } from './gpu.js';


const VERT = `#version 300 es
in vec2 aPos; out vec2 vUv;
void main(){ vUv = aPos*0.5+0.5; gl_Position = vec4(aPos,0.,1.); }`;

const NOISE = `
float hash(vec2 p){ p = fract(p*vec2(123.34,456.21)); p += dot(p,p+45.32); return fract(p.x*p.y); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); vec2 u=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),u.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),u.x), u.y); }
float fbm(vec2 p){ float v=0., a=.5; for(int i=0;i<4;i++){ v+=a*noise(p); p*=2.03; a*=.5; } return v; }
vec2 hash22(vec2 p){ vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); q+=dot(q,q.yzx+33.33); return fract((q.xx+q.yz)*q.zy); }
// 紙の凹凸は重いので、起動時に 1 回だけ TILE px 四方の繰り返し模様としてテクスチャに焼く（PAPER_BAKE）。
// 各フレームはそれを読むだけ。
`;

const TILE = 1024;
// 水彩紙（細目寄り）の高さ 0–1。px は紙の上の CSS px。TILE px で繰り返す。
// 丸い凸（目）が並び、その間が谷になる。繊維はうっすら、ゆるいうねり（コックリング）
const PAPER_BAKE = `#version 300 es
precision highp float;
in vec2 vUv; out vec4 o;
const float T = ${TILE}.;
float hashP(vec2 i, float per){ vec2 p = mod(i, per); p = fract(p*vec2(123.34,456.21)); p += dot(p,p+45.32); return fract(p.x*p.y); }
float noiseP(vec2 p, float per){ vec2 i=floor(p), f=fract(p); vec2 u=f*f*(3.-2.*f);
  return mix(mix(hashP(i,per),hashP(i+vec2(1,0),per),u.x), mix(hashP(i+vec2(0,1),per),hashP(i+vec2(1,1),per),u.x), u.y); }
float fbmP(vec2 p, float per){ float v=0., a=.5; for(int i=0;i<4;i++){ v+=a*noiseP(p,per); p*=2.; per*=2.; a*=.5; } return v; }
vec2 hash22P(vec2 p, float per){ p = mod(p, per); vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); q+=dot(q,q.yzx+33.33); return fract((q.xx+q.yz)*q.zy); }
float worleyP(vec2 p, float per){ vec2 i=floor(p), f=fract(p); float d=8.;
  for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec2 g=vec2(x,y); vec2 r=g+hash22P(i+g,per)-f; d=min(d,dot(r,r)); }
  return sqrt(d); }
uniform float uKind;    // 0 = 紙A（コールドプレスの水彩紙） / 1 = 紙B（蝋引き紙）
// 細い繊維：ランダムな向きの短い線。いくつかの向き・太さを重ねる（TILE で繰り返す）
float fibers(vec2 px){
  float f = 0.;
  for(int i=0;i<4;i++){
    float a = float(i)*.785 + .3;
    // ゆるく曲げてから回す（まっすぐな線は傷に見えるので）
    vec2 wq = px + (vec2(noiseP(px/22. + float(i)*3.1, T/22.), noiseP(px/22. + float(i)*5.7 + 2., T/22.)) - .5)*16.;
    vec2 p = mat2(cos(a), -sin(a), sin(a), cos(a))*wq;
    float line = noiseP(vec2(p.x/(34. + float(i)*6.), p.y/1.3), T);       // 長さ方向に伸ばした細い尾根
    float gate = noiseP(p/26. + float(i)*9.1, T/26.);                      // 短く切れる
    f = max(f, smoothstep(.9, .985, line)*smoothstep(.55, .78, gate));
  }
  return f;
}
float paperH(vec2 px, out float fib){
  vec2 wp = px + (vec2(fbmP(px/25.6, 40.), fbmP(px/25.6 + 7., 40.)) - .5)*5.;
  float cock = fbmP(px/256., T/256.);
  fib = fibers(px);
  if(uKind > .5){
    // 紙B：繊維の紙に蝋がしみて表面は平ら。目は埋まり、うすいうねりと、蝋の下に透ける繊維だけ
    float grain = noiseP(px/1.28 + 11., 800.);
    float wax = fbmP(px/64. + 3., T/64.);                                              // 蝋の厚みのむら
    return clamp(.55 + (cock - .5)*.5 + (wax - .5)*.16 + grain*.025 + fib*.03, 0., 1.);
  }
  // 紙A：コールドプレス。~10px の丸い凸（目）がゆるく不揃いに並び、その間が谷。細かい粒と繊維を重ねる
  float tooth = worleyP(wp/(T/100.), 100.);                                            // 目（直径 ~ 10px）
  tooth = 1. - smoothstep(.05, .95, tooth);
  float tooth2 = 1. - smoothstep(0., 1.05, worleyP(wp/(T/320.), 320.));                // 細かい目（~3px）
  float bump2 = noiseP(px/1.28 + 11., 800.);                                           // 1px ほどの粒
  return clamp(.16 + tooth*.34 + tooth2*.2 + bump2*.14 - fib*.08 + (cock - .5)*.28, 0., 1.);
}
void main(){
  vec2 px = vUv*T;
  float fib, fl2;
  float h = paperH(px, fib);
  float hl = paperH(px + vec2(-.7, -.7), fl2);
  float lit = clamp((h - hl)*(uKind > .5 ? 9. : 2.2), -1., 1.);
  float big = fbmP(px/32., T/32.);                    // 水の吸い込みのむら（シミュレーション用）
  o = vec4(h, lit*.5 + .5, big, fib);
}`;

const PAPER_READ = `
uniform sampler2D uPaperTex;
vec4 paperT(vec2 px){ return texture(uPaperTex, px/${TILE}.); }   // h, lit(0–1), big, 繊維
`;

// 試作38：Curtis et al. 1997 の考え方（表面の水・浮いた顔料・沈んだ顔料・紙のしめり）を、1 枚の RGBA で 1 pass に縮めた形
//   R 水（紙の上に溜まった水）/ G 浮いている顔料 / B 紙に沈んだ顔料 / A 紙のしめり（水が引いた後も少し残り、ゆっくり乾く）
const SIM = `#version 300 es
precision highp float;
uniform sampler2D uState;
uniform vec2 uTexel;
uniform float uAspect;
uniform float uShift;      // このフレームのスクロール量（uv）
uniform float uDoc;        // 紙の位置（累積スクロール / 画面の高さ）
uniform vec4 uSplat[16];   // x, y, 半径, 水
uniform float uSplatPig[16];
uniform int uSplatN;
uniform float uEvap;
uniform float uSDry;       // 水が引いた紙のしめりが乾く速さ（1 回あたり）
uniform float uFade;
uniform float uFadeSub;
uniform float uStill;      // 1 = Motion オフ（広がらず、ずれるだけ）
uniform vec2 uRes;         // 画面の CSS px
in vec2 vUv; out vec4 o;
${NOISE}
${PAPER_READ}
vec4 st(vec2 uv){
  vec2 u = uv - vec2(0., uShift);
  if(u.y < 0. || u.y > 1.) return vec4(0.);
  return texture(uState, u);
}
float H;   // この点の紙の高さ（目の頭 1 / 谷 0）
float NZ;  // 細かいむら（しめった紙での広がりの揺らぎ）
float paper(vec2 uv){
  // 紙の吸い込みやすさ：凹み（目の谷）と繊維ほど水を引く
  vec2 px = vec2(uv.x*uRes.x, (1.-uv.y)*uRes.y + uDoc*uRes.y);
  vec4 pt = paperT(px);
  H = pt.x;
  NZ = paperT(px*4.1 + 371.).z;
  // 凸の頭は乾いていて水を弾き、谷（低い所）と繊維ほど水と顔料が入り込む（にじみの先が紙目と繊維に沿って伸びる）
  return clamp((1. - pt.x)*.6 + pt.z*.55 + pt.w*.35 - .08, 0., 1.);
}
float thr0;
// 乾いた紙へは、押す側に十分な水がないと進まない（ぎざぎざでくっきりした縁＝ウェット・オン・ドライ）。
// しめった紙へは少しの水でも進む（ふわっと広がる＝ウェット・イン・ウェット）
float thrAt(float s){ return thr0*mix(1., .02 + 1.1*NZ*NZ*NZ, smoothstep(.12, .55, s)); }
float fl(vec4 nb, vec4 me){
  float f = nb.r - me.r;
  if(f > 0. && nb.r < thrAt(me.a)) f = 0.;
  if(f < 0. && me.r < thrAt(nb.a)) f = 0.;
  return f;
}
// 濡れた紙・しめった紙の上では、水は少し離れた所ともならされる（速く、ふわっと広がる）。乾いた紙へは飛ばない
float fl3(vec4 nb, vec4 me){
  float f = nb.r - me.r;
  if(f > 0. && me.r < .004 && (me.a < .3 || nb.r < .03 + .6*NZ*NZ*NZ)) f = 0.;   // しめった所へ進むのも、むらで進みやすさが違う（枝分かれ）
  if(f < 0. && nb.r < .004 && (nb.a < .3 || me.r < .03 + .6*NZ*NZ*NZ)) f = 0.;
  if(nb.r < .004 && me.r < .004) f = 0.;
  return f;
}
// 顔料の流れ：入るときは相手の濃さ、出るときは自分の濃さで運ぶ
float carry(float f, vec4 nb, float cMe){ return f > 0. ? f*nb.g/max(nb.r, .02) : f*cMe; }
// 縁へ運ばれる顔料（乾くとき、縁の薄い水が先に蒸発し、それを補う流れが顔料を外へ運ぶ＝縁が濃くなる）
float drift(vec4 nb, float W, float P, float dpMe){
  if(nb.r < .004 || W < .004) return 0.;
  float out_ = dpMe*P*clamp((W - nb.r)/.06, 0., 1.)*smoothstep(.25, .02, nb.r);   // 縁の近く（相手の水が薄い）へだけ
  float dpNb = smoothstep(.55, .04, nb.r)*smoothstep(.0, .08, nb.r);
  float in_ = dpNb*nb.g*clamp((nb.r - W)/.06, 0., 1.)*smoothstep(.25, .02, W);
  return in_ - out_;
}
void main(){
  vec4 c = st(vUv);
  float W = c.r, P = c.g, D = c.b, S = c.a;
  if(uStill > .5){
    // 動きなし：落とした顔料はその場で乾いた跡になる
    for(int i=0;i<16;i++){
      if(i >= uSplatN) break;
      vec4 sp = uSplat[i];
      vec2 d = (vUv - sp.xy)*vec2(uAspect, 1.);
      float r = length(d)*(1. + .55*(noise(d*18. + float(i)*3.7) - .5));
      D += uSplatPig[i]*smoothstep(sp.z, sp.z*.82, r)*(.75 + .5*paper(vUv));
    }
    o = vec4(0., 0., D + P, 0.);
    return;
  }
  vec4 n = st(vUv + vec2(0., uTexel.y));
  vec4 s = st(vUv - vec2(0., uTexel.y));
  vec4 e = st(vUv + vec2(uTexel.x, 0.));
  vec4 w = st(vUv - vec2(uTexel.x, 0.));
  float pf = paper(vUv);
  float h = H;
  float W0 = W, S0 = S;
  thr0 = .012 + .08*(1.-pf);

  // 1. 水の移動と、それに運ばれる顔料。しめった紙ほど速く広がる
  float fN = fl(n, c), fS = fl(s, c), fE = fl(e, c), fW = fl(w, c);
  float k = .23*mix(mix(.35, 1., pf), 1., S*.7);
  float cMe = P / max(W, .02);
  float dP = carry(fN, n, cMe) + carry(fS, s, cMe) + carry(fE, e, cMe) + carry(fW, w, cMe);
  float inflow = max(fN, 0.) + max(fS, 0.) + max(fE, 0.) + max(fW, 0.);
  vec4 n3 = st(vUv + vec2(0., uTexel.y*3.)), s3 = st(vUv - vec2(0., uTexel.y*3.));
  vec4 e3 = st(vUv + vec2(uTexel.x*3., 0.)), w3 = st(vUv - vec2(uTexel.x*3., 0.));
  float gN = fl3(n3, c), gS = fl3(s3, c), gE = fl3(e3, c), gW = fl3(w3, c);
  float k3 = .05*(.6 + .4*NZ);
  inflow += .3*(max(gN, 0.) + max(gS, 0.) + max(gE, 0.) + max(gW, 0.));
  W += k*.85*(fN+fS+fE+fW) + k3*(gN+gS+gE+gW);
  P += k*.85*dP*.9 + k3*(carry(gN, n3, cMe) + carry(gS, s3, cMe) + carry(gE, e3, cMe) + carry(gW, w3, cMe))*.9;

  // 2. 濡れた所どうしでは顔料が水の中で混ざり合う（ぼけ）。乾いた紙の境は越えない。紙のむらで羽毛のように
  float wm = smoothstep(.01, .08, W0);
  float kd = .1*(.45 + .8*pf)*wm;
  P += kd*(smoothstep(.01, .08, n.r)*(n.g - c.g) + smoothstep(.01, .08, s.r)*(s.g - c.g)
         + smoothstep(.01, .08, e.r)*(e.g - c.g) + smoothstep(.01, .08, w.r)*(w.g - c.g));

  // 3. 縁へ運ばれる顔料（水が薄くなってきてから効く）
  float dpMe = smoothstep(.55, .04, W0)*smoothstep(.0, .08, W0);   // 最後に残った小さな水たまりでは運ばない（十字のむらを出さない）
  P += .22*(drift(n, W0, c.g, dpMe) + drift(s, W0, c.g, dpMe) + drift(e, W0, c.g, dpMe) + drift(w, W0, c.g, dpMe));

  // 落とした水と顔料
  for(int i=0;i<16;i++){
    if(i >= uSplatN) break;
    vec4 sp = uSplat[i];
    vec2 d = (vUv - sp.xy)*vec2(uAspect, 1.);
    float r = length(d);
    r *= 1. + .55*(noise(d*18. + float(i)*3.7) - .5);
    // 澄んだ水が、しめった跡の上に落ちたとき：水は紙のむらに沿って枝分かれしながら押し出す（花の縁）
    if(uSplatPig[i] == 0. && S > .1) r *= 1. + 1.9*(fbm(d*34./max(sp.z*8., .3) + float(i)*7.1) - .5);
    float g = smoothstep(sp.z, sp.z*.55, r)*.75 + exp(-r*r/(sp.z*sp.z))*.25;
    W += sp.w*g*(.7 + .6*pf);
    P += uSplatPig[i]*g;
  }

  // 4. 水が紙にしみる（しめり）。水が引いた後もしばらく残って、ゆっくり乾く。乾いた紙へも少しずつ伝わる
  if(W > .004) S = min(1., S + .25*clamp(W*3., 0., 1.));
  else S = max(S - uSDry*(.75 + .5*(1.-pf)), 0.);

  // 5. 戻り水：しめった跡に新しい水が来ると、沈んだばかりの顔料が水に浮き上がる（谷より目の頭から）
  // （ずっと濡れている所では浮かせない。水が引いてしめっているだけの所へ水が戻った瞬間に、まとめて浮く）
  float lift = .45*step(.004, W)*step(W0, .004)*smoothstep(.05, .5, S0)*(.4 + h)*D;
  D -= lift; P += lift;

  // 6. 乾く：薄いところ・縁（水の勾配が大きい所）ほど早い
  float grad = length(vec2(n.r - s.r, e.r - w.r))*1.3;   // 向きによらない勾配（縦横に偏ると十字のむらが出る）
  float edge = smoothstep(.0, .06, grad);
  W = max(W - uEvap*(.7 + .8*(1.-pf))*(1. + 1.2*edge), 0.);

  // 7. 沈む：縁で多く（輪じみ）、目の谷ほど多く（粒状化）。
  //    乾きかけの所へ押し寄せた水の先では、運ばれてきた顔料がすぐ沈む＝にじみの花（カリフラワーの縁）
  float rate = .003 + .45*edge*smoothstep(.3, .0, W);
  // 押し寄せた水が薄い膜になって止まりかけた所（しめった跡の上）で、むらに沿って沈む
  float bloom = step(W0, .04)*step(W, .04)*step(.0005, inflow)*smoothstep(.15, .5, S0);
  rate += bloom*(.03 + .25*NZ*NZ);
  rate *= mix(1., .3 + 1.4*(1. - h), .22);
  if(W < .004) rate = 1.;
  float dep = P*clamp(rate, 0., 1.);
  D += dep; P -= dep;
  // 跡がゆっくり薄れるのは、紙が乾いてから
  float dry = step(S, .02)*step(W, .004);
  D = mix(D, max(D*uFade - uFadeSub, 0.), dry);
  o = vec4(min(W, 1.6), min(P, 2.), min(D, 3.), S);
}`;

const VIEW = `#version 300 es
precision highp float;
uniform sampler2D uState;
uniform vec2 uTexel;
uniform vec2 uRes;
uniform float uDoc;        // 累積スクロール（px）
uniform vec3 uKa, uKb, uKs; // 藍の Kubelka–Munk（a, b, S）
uniform float uPaper;      // 紙の凹凸の強さ
uniform float uKind;       // 0 = 紙A（水彩紙） / 1 = 紙B（蝋引き紙）
in vec2 vUv; out vec4 o;
${NOISE}
${PAPER_READ}
float Db(vec2 uv){ vec4 c = texture(uState, uv); return c.b + c.g*.8; }
// 厚さ x の藍の層を、反射率 Rg の紙に重ねる（Kubelka–Munk）。重なるほど深く、白っぽく濁らない
vec3 km(float x, vec3 Rg){
  vec3 bsx = min(uKb*uKs*x, vec3(20.));
  vec3 sh = sinh(bsx), ch = cosh(bsx);
  vec3 cc = uKa*sh + uKb*ch;
  vec3 R = sh/cc, T = uKb/cc;
  return R + T*T*Rg/(1. - R*Rg);
}
void main(){
  vec2 uv = vUv;
  vec4 c = texture(uState, uv);
  // 紙：画面の px に固定した目と繊維。左上からの光で陰をつける（乗算なので暗くするだけ）
  vec2 px = vec2(uv.x*uRes.x, (1.-uv.y)*uRes.y + uDoc);
  vec4 pt = paperT(px);
  float h = pt.x;
  float lit = pt.y*2. - 1.;
  float fib = pt.w;
  float wet = smoothstep(.04, .7, c.a);          // しめり
  float pool = smoothstep(.02, .35, c.r);        // 表面に水が溜まっている（つや）
  float shade, speck;
  if(uKind > .5){
    // 紙B：蝋で平ら。うねりに沿ってうすい艶（明るい所は紙色のまま、陰の側だけわずかに沈む）。
    // 蝋の下に繊維がうっすら透ける
    float sheen = smoothstep(.15, .9, lit);
    shade = .985 - .03*max(-lit, 0.) + .015*sheen - .012*fib;
    speck = 0.;
  } else {
    // 水が溜まっている間は目の陰が浅くなる（水面が凹凸を埋める）
    float pp = uPaper*(1. - .55*pool);
    shade = 1. - pp*(.06*(1.-h) + .1*max(-lit, 0.)) + pp*.02*max(lit, 0.) - .012*fib;
    speck = step(.9975, hash22(floor(px/1.4)).x)*.04;    // 紙に漉き込まれた小さな点（ごくまばら）
  }

  // 顔料：定着＋浮いているもの
  float d0 = Db(uv);
  vec2 t1 = uTexel*1.5, t2 = uTexel*4.5;
  float a1 = (Db(uv+vec2(t1.x,0.)) + Db(uv-vec2(t1.x,0.)) + Db(uv+vec2(0.,t1.y)) + Db(uv-vec2(0.,t1.y)))*.25;
  float a2 = (Db(uv+t2) + Db(uv-t2) + Db(uv+vec2(-t2.x,t2.y)) + Db(uv+vec2(t2.x,-t2.y)))*.25;
  // 跡のふちの細い線（縁の濃さの本体はシミュレーションで顔料が運ばれて出る。ここは乾いた縁の締まりだけ）
  float rim = (max(d0 - a1, 0.)*1.6 + max(d0 - a2, 0.)*.7)*(1. - .7*wet);
  // にじみの面：薄いところでも輪郭がはっきり出るよう、量を少し持ち上げる
  float cov = smoothstep(.006, .05, d0);
  float dens = cov*(.07 + d0*.78) + rim;
  if(uKind < .5){
    // 紙A：顔料は目の谷と繊維に沈む（粒状化の細かい側。大きな粒はシミュレーションで谷に沈む）
    float gr = clamp(d0*4., 0., 1.)*(.9 - .3*smoothstep(.5, 1.4, d0));
    float grain = noise(px/1.7)*.6 + noise(px/4.3 + 17.)*.4;
    dens *= mix(1., (.6 + .8*(1.-h))*(.7 + .6*grain), gr*(1. - .5*pool));
    dens *= 1. + fib*.15*cov;
  }
  // 濡れている間は濃く見え、乾くと 2〜3 割明るくなる（水が紙の中の光の散乱を減らすため）
  dens *= 1. + .55*wet;
  vec3 Rg = vec3(shade - speck);
  if(uKind < .5) Rg *= 1. - (.025 + .025*pool)*wet;            // 濡れた紙は少し暗い（澄んだ水でも）
  vec3 col = km(dens, Rg);
  if(uKind < .5){
    // つや：溜まった水の面に窓の光がうっすら映る。乾くと消える
    col += pool*(.018 + .05*pow(max(lit, 0.), 2.)*(.6 + .4*h));
  }
  // 蝋がしみた紙は、わずかに温かく透ける色
  if(uKind > .5) col *= vec3(1., .994, .978);
  o = vec4(col, 1.);
}`;

function compile(gl, type, src) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
  return s;
}
function program(gl, fs) {
  const p = gl.createProgram();
  gl.attachShader(p, compile(gl, gl.VERTEX_SHADER, VERT));
  gl.attachShader(p, compile(gl, gl.FRAGMENT_SHADER, fs));
  gl.bindAttribLocation(p, 0, 'aPos');
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const u = {};
  const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < n; i++) {
    const name = gl.getActiveUniform(p, i).name.replace(/\[0\]$/, '');
    u[name] = gl.getUniformLocation(p, name);
  }
  return { p, u };
}

// 色：白い紙の上で厚さ 1 のときにこの色（Rw）、黒い紙の上ではこの色（Rb）になる藍（Kubelka–Munk）。
// Rb が小さい＝透明で散乱の少ない顔料：重ねるほど深い藍になり、白っぽく濁らない
const COLORS = {
  ai: { w: [0x2a, 0x45, 0x70], b: [0x05, 0x07, 0x0c] }, // 藍（固定）
};
// Curtis et al. 1997 の式で、Rw と Rb から吸収 K・散乱 S（ここでは a, b, S）を求める
function kmCoef(rw, rb) {
  const a = 0.5 * (rw + (rb - rw + 1) / rb);
  const b = Math.sqrt(a * a - 1);
  const x = (b * b - (a - rw) * (a - 1)) / (b * (1 - rw));
  const S = (1 / b) * 0.5 * Math.log((x + 1) / (x - 1));
  return [a, b, S];
}

export class Water {
  // size・dpr・simScale：画面全体ではなく決まった大きさで使うとき（紙の切り替えの円の試し塗り。試作39）。
  // size は紙の上の CSS px [幅, 高さ]、dpr は canvas px / CSS px、simScale は水の解像度（CSS px あたり）
  constructor(canvas, { mobile = false, size = null, dpr = null, simScale = null, preserve = false } = {}) {
    this.canvas = canvas;
    this.mobile = mobile;
    this.size = size;
    this.fixDpr = dpr;
    this.simScale = simScale;
    const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, premultipliedAlpha: false, preserveDrawingBuffer: preserve });
    if (!gl) throw new Error('webgl2 unavailable');
    this.gl = gl;
    const f32 = gl.getExtension('EXT_color_buffer_float') && gl.getExtension('OES_texture_float_linear');
    if (!f32 && !gl.getExtension('EXT_color_buffer_half_float') && !gl.getExtension('EXT_color_buffer_float')) {
      throw new Error('float render target unavailable');
    }
    this.f32 = !!f32;
    this.sim = program(gl, SIM);
    this.view = program(gl, VIEW);
    this.bake = program(gl, PAPER_BAKE);
    const vb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);

    this.splats = [];
    this.splatBuf = new Float32Array(64);
    this.pigBuf = new Float32Array(16);
    this.still = false;
    this.doc = 0;
    this.shift = 0;
    this.keep = false;  // true の間は跡を薄れさせない（Say hello のシミ）
    this.kind = 0;      // 0 = 紙A（水彩紙） / 1 = 紙B（蝋引き紙）
    this.paperTex = [];
    this.setColor('ai');
    this.bakePaper(0);
    this.resize();
  }

  // 紙の凹凸を 1 回だけ焼く（R 高さ / G 光の当たり / B 吸い込みのむら / A 繊維）。繰り返しで敷く。
  // 紙B は選ばれたときに初めて焼く
  bakePaper(kind) {
    const gl = this.gl;
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, TILE, TILE, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.REPEAT);
    const f = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
    gl.viewport(0, 0, TILE, TILE);
    gl.useProgram(this.bake.p);
    gl.uniform1f(this.bake.u.uKind, kind);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.deleteFramebuffer(f);
    this.paperTex[kind] = t;
  }

  // 焼いた紙の凹凸を読み出す（紙B の水滴が、下の紙の繊維を屈折して映すのに使う。1 回だけ）
  // n：左上から n px 四方だけ読む（小さな試し塗りでは全部いらない）
  paperPixels(kind, n = TILE) {
    if (!this.paperTex[kind]) this.bakePaper(kind);
    const gl = this.gl;
    const f = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, this.paperTex[kind], 0);
    const px = new Uint8Array(n * n * 4);
    gl.readPixels(0, 0, n, n, gl.RGBA, gl.UNSIGNED_BYTE, px);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.deleteFramebuffer(f);
    return { px, size: n };
  }

  // 紙を替える（にじみの跡は残す。消すのは clear）
  setKind(kind) {
    this.lastActive = 0;
    if (!this.paperTex[kind]) this.bakePaper(kind);
    this.kind = kind;
  }

  clear() {
    const gl = this.gl;
    this.lastActive = 0;
    this.splats.length = 0;
    this.tex.forEach((t) => {
      gl.bindFramebuffer(gl.FRAMEBUFFER, t.f);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
    });
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }

  setColor(name) {
    const c = COLORS[name] || COLORS.ai;
    const k = c.w.map((v, i) => kmCoef(v / 255, c.b[i] / 255));
    this.km = [0, 1, 2].map((j) => k.map((v) => v[j]));
  }

  resize() {
    const gl = this.gl;
    const dpr = this.fixDpr || Math.min(window.devicePixelRatio || 1, dprCap(this.mobile ? 1.5 : 2));
    const [cw, ch] = this.size || [innerWidth, innerHeight];
    const w = Math.max(1, Math.round(cw * dpr));
    const h = Math.max(1, Math.round(ch * dpr));
    this.canvas.width = w;
    this.canvas.height = h;
    this.cssW = cw;
    this.cssH = ch;
    // 水の解像度：PC は CSS px の 0.5、スマホは 0.35（画素数は PC の約 1/5）
    const s = this.simScale || (this.mobile ? 0.35 : 0.5);
    const sw = Math.max(this.size ? 16 : 64, Math.round(cw * s));
    const sh = Math.max(this.size ? 16 : 64, Math.round(ch * s));
    this.simW = sw;
    this.simH = sh;
    this.iters = Math.min(3, Math.max(1, Math.round(sh / 220)));
    if (this.tex) this.tex.forEach((t) => { gl.deleteTexture(t.t); gl.deleteFramebuffer(t.f); });
    this.tex = [0, 1].map(() => {
      const t = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, t);
      if (this.f32) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, sw, sh, 0, gl.RGBA, gl.FLOAT, null);
      else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, sw, sh, 0, gl.RGBA, gl.HALF_FLOAT, null);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      const f = gl.createFramebuffer();
      gl.bindFramebuffer(gl.FRAMEBUFFER, f);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
      return { t, f };
    });
    this.cur = 0;
    this.lastActive = 0;
  }

  // x, y は画面の CSS px（上から）。r は画面の高さに対する割合
  drop(x, y, r, water, pigment) {
    // 紙B（蝋引き紙）は水を吸わないので、紙ににじみは出さない（水は beads.js の滴になる）
    if (this.kind === 1) return;
    if (this.splats.length >= 64) return;
    // 縦長の画面では高さ基準の半径が大きくなりすぎるので縮める
    const k = Math.min(1, (this.cssW / this.cssH) * 1.6);
    this.splats.push([x / this.cssW, 1 - y / this.cssH, r * k, water, pigment]);
  }

  // 確認用：画面の点 (CSS px) の [水, 浮いた顔料, 沈んだ顔料, しめり]
  probe(x, y) {
    const gl = this.gl;
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.tex[this.cur].f);
    const out = new Float32Array(4);
    gl.readPixels(Math.floor((x / this.cssW) * this.simW), Math.floor((1 - y / this.cssH) * this.simH), 1, 1, gl.RGBA, gl.FLOAT, out);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    return [...out].map((v) => Math.round(v * 1000) / 1000);
  }

  // dy：このフレームのスクロール量（px）、doc：累積スクロール（px）
  step(dy, docY) {
    const gl = this.gl;
    // 水も動きもない間（最後のしずく・スクロールから 12 秒＝紙が乾ききった後）は、6 フレームに 1 回だけ進める
    // （跡がゆっくり薄れるだけなので見た目は同じ。GPU と電池を休ませる）
    const now = performance.now();
    if (this.splats.length || dy !== 0 || !this.lastActive) this.lastActive = now;
    const idle = now - this.lastActive > 12000;
    this.skip = false;
    if (idle && (this.idleN = ((this.idleN || 0) + 1) % 6) !== 0) { this.skip = true; return; }
    const fadeN = idle ? 6 : 1;
    const aspect = this.cssW / this.cssH;
    this.doc = docY / this.cssH;
    this.docPx = docY;
    let shift = dy / this.cssH;
    gl.useProgram(this.sim.p);
    const u = this.sim.u;
    gl.viewport(0, 0, this.simW, this.simH);
    gl.uniform2f(u.uTexel, 1 / this.simW, 1 / this.simH);
    gl.uniform1f(u.uAspect, aspect);
    gl.uniform2f(u.uRes, this.cssW, this.cssH);
    gl.uniform1f(u.uEvap, 0.0011 * 2 / this.iters * 0.55);   // 試作37 より遅く（濡れている時間が見える）。端末で秒数をそろえる
    // 水が引いてから紙が乾ききるまで約 5 秒（端末で 1 フレームの回数が違っても同じ秒数に）
    gl.uniform1f(u.uSDry, 1 / (60 * 4.5 * this.iters));
    gl.uniform1f(u.uFade, this.keep ? 1 : this.f32 ? (this.fade || 0.99965) ** fadeN : 1);   // fade：紙の切り替えの円では速く薄れる（試作39）
    gl.uniform1f(u.uFadeSub, this.keep ? 0 : (this.f32 ? 0.00002 : 0.0003) * fadeN);
    gl.uniform1f(u.uStill, this.still ? 1 : 0);
    const iters = this.still ? 1 : this.iters;
    for (let i = 0; i < iters; i++) {
      const sp = i === 0 ? this.splats.splice(0, 16) : [];
      this.splatBuf.fill(0);
      this.pigBuf.fill(0);
      sp.forEach((s, j) => {
        this.splatBuf.set(s.slice(0, 4), j * 4);
        this.pigBuf[j] = s[4];
      });
      gl.uniform4fv(u.uSplat, this.splatBuf);
      gl.uniform1fv(u.uSplatPig, this.pigBuf);
      gl.uniform1i(u.uSplatN, sp.length);
      gl.uniform1f(u.uShift, shift);
      gl.uniform1f(u.uDoc, this.doc);
      shift = 0;
      const src = this.tex[this.cur];
      const dst = this.tex[1 - this.cur];
      gl.bindFramebuffer(gl.FRAMEBUFFER, dst.f);
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, src.t);
      gl.uniform1i(u.uState, 0);
      gl.activeTexture(gl.TEXTURE1);
      gl.bindTexture(gl.TEXTURE_2D, this.paperTex[0]);   // にじみの広がりは、どちらの紙でも水彩紙の目で
      gl.uniform1i(u.uPaperTex, 1);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      this.cur = 1 - this.cur;
    }
    if (this.splats.length > 32) this.splats.length = 32;
  }

  render() {
    const gl = this.gl;
    if (this.skip) return;   // 進めなかったフレームは描き直さない（前の絵がそのまま残る）
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, this.canvas.width, this.canvas.height);
    gl.useProgram(this.view.p);
    const u = this.view.u;
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, this.tex[this.cur].t);
    gl.uniform1i(u.uState, 0);
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D, this.paperTex[this.kind]);
    gl.uniform1i(u.uPaperTex, 1);
    gl.uniform2f(u.uTexel, 1 / this.simW, 1 / this.simH);
    gl.uniform3fv(u.uKa, this.km[0]);
    gl.uniform3fv(u.uKb, this.km[1]);
    gl.uniform3fv(u.uKs, this.km[2]);
    gl.uniform2f(u.uRes, this.cssW, this.cssH);
    gl.uniform1f(u.uDoc, this.docPx || 0);
    gl.uniform1f(u.uPaper, this.paperK || 0.42);   // 凹凸の陰は浅く（汚れに見えない範囲で、目が分かるくらい）。paperK：紙の切り替えの円では濃く（試作39）
    gl.uniform1f(u.uKind, this.kind);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
}
