# Portfolio — proto 5「紙と藍」

水彩紙（コールドプレス＝中目）＋巨大な文字＋藍のにじみ（自前 WebGL2）。設計図は `../portfolio-research/okada/report.md` 6章。
試作 1（滲む紙）は commit 2ba0708、試作 2 は 4651ea4、試作 3 は cbb72fe、試作 4 は b4884e3。

試作 45：About へは「ページのこっち側へ振り向く」場面転換（three.js 0.180.0、`src/other-side.js`。About へのリンクにポインタが乗った・フォーカス・タッチの時に遅延読み込み）。
今のページ（main・紙と藍の `#water`・紙B の滴）は DOM のまま、three.js のカメラと同じ 3D の変形を CSS でかけて 1 枚の板にする。カメラは右へ弧を描いて半回転し、
見る人の側の部屋（半径 10 の球の内側にパノラマ）を向く。湾曲した壁（円筒）に大きな About の見出し。About ページ（`/about/`）の背景も同じ場面（読む文字は DOM）。
画は `public/env/room.webp`（Poly Haven「Brown Photostudio 02」2k、CC0。`tools/room44.py` で作成）。
**自分の部屋の 360 度写真に替えるとき**：横:縦 = 2:1 の正距円筒の JPEG / WebP（横 2048px ほど）を `public/env/room.webp` に置くだけ。正面の向きは `src/other-side.js` の `ROOM.u`。
確認は `tools/capture45.py`（動画・fps）と `tools/frames45.py`（途中のコマ）→ `shots/proto45/`。`?debug&slow=3` で遅回し。
試作 44 の「滴に寄って部屋へ入る」場面転換は tag `proto44-drop-trip`（commit 06636ba）。

試作 5 の変更：Works は試作 3 の形（枠＋左の作品名・年・役割・技術）に戻し、切り替えは水滴レンズをやめて「次の作品が枠の中の小さな窓から枠いっぱいに広がり、広がりきってから左の文字が入れ替わる」（rosca.jp/about の写真区画の考え方）。Works と Lab を統合：大きく 3 つ（人口のかたち・Window Condensation・Rice Field）＋小さく 4 つ（Watercolor・Steam・Bookends・Dappled Light）、終わりに Lab へのリンクを小さく。Client work は実案件表（feedback/2026-12-08_client-projects.md）から 18 件を選び直し（期間は実工数 8h/日からの目安）。Say hello の水滴は試作 3 の形に戻し、映り込みは空と窓だけ（作品は映さない）。`src/lens.js` は削除。スクショ・動画・fps は `tools/capture5.py` → `shots/proto5/`。

試作 4 の変更：紙は rosca.jp/about くらいの細かく浅い目（`shots/proto4/paper_vs_rosca.png`）／Works は「人口のかたち」1 つ：紙に 1 滴落ち、レンズが画面いっぱいに広がって作品の区画に切り替わり、中央に作品名・一文・リンク（レンズの外は紙、黒で埋めない）／実装の実績の表（Client work）を Works と Lab の間に／Window Condensation と Rice Field は Lab へ／Contact：「Say hello」をマスキング液で描いた文字とみなし、水は文字の上だけで玉になり、紙にはみ出すと吸われてにじむ（クリック／タップでも 1 滴）。名前（Kenta Mizuno → X）を Contact に、Elsewhere は外した。

```
npm install
npm run dev     # http://12- 動きは OS の「視差効果を減らす」でオフ（切り替えの表示はなし。確認用に `?motion=off`）
- `?debug` fps と水の解像度を表示（開発時だけ）
- `?loader` 2 回目以降でも最初のローディングを見る（2 回目以降は滴を省いて約 0.6 秒）

=1` fps と水の解像度を表示

構成（上から）
0. ローディング：紙に 1 滴落ちて、にじんだ所から見出しが染まってページが現れる（約 2 秒）
1. ファーストビュー：見出し「Portfolio / Developer」（名前は出さない）。水が見出しを染める
2. About（ひとこと）
3. Works：章の見出しは小さなラベル。1 画面 1 作品をピン留めし、スクロールで水滴が落ちてレンズになり次の作品へ（作品 3 つ、1 つにつき 130vh。枠は高さ 540px が上限）。滴の中の景色は上下逆さまで、広がりきるころ正しい向きに戻る
4. Lab：小さな実験 4 つのサムネ（にじむように現れる）＋ Visit Lab（lab-2fs.pages.dev）
5. Contact＋フッター：1 画面の上半分に紙がはじいた水滴（後ろの文字と作品が上下逆さまに屈折・反射して映る）、下半分がフッター

ファイル
- `src/water.js` 紙と藍のにじみ（水量・浮いた顔料・定着した顔料。紙はコールドプレス：丸い凸と谷、谷に顔料が溜まる。紙の凹凸は起動時に 1024px の繰り返しテクスチャへ 1 回だけ焼く）
- `src/lens.js` 作品の切り替え（水滴レンズ：落ちる→にじみの縁を残して広がる→中に次の作品が屈折して映る）
- `src/drop.js` お問い合わせの水滴（屈折・反射・影・揺れ）
- `src/main.js` Lenis（duration 1.1 / wheelMultiplier 0.7）、スクロール→水、作品の切り替え、水滴のばね
- `tools/capture4.py` 試作 4 のスクショ・動画・fps → `shots/proto4/`（contact_*.mp4 はお問い合わせだけ）、`tools/paper4.py` 紙の見比べ、`tools/jinko_hero.py` Works の全画面の画（作品サイトのレキシス図）を撮る
- `tools/capture3.py` スクショ・動画・fps → `shots/proto3/`（loading_*.mp4 はローディングだけ）、`tools/clip3.py` 作品切り替えだけの短い動画

作品は仮：Works＝人口のかたち・Window Condensation・Rice Field、Lab の章＝Watercolor・Steam・Bookends・Dappled Light（重複なし。サムネは Lab の thumb.jpg を切り抜き、技術の表記は仮）。
