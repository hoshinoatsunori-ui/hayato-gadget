# 家で使うAIキャラ端末 設計書（M5StickS3 版）

- 版: v0.2（設計のみ。ビルドと実機は未検証）
- 更新日: 2026-12-20
- 参照元: note「VIVANT映画化記念で、Museをエンジンとした持ち歩けるAIハヤトを7000円で作ってみたｗ」（ziki_works, 2026-12-16 公開、V0.4 の記録）
- 参照 SDK: [facebookincubator/muse-gadget-sdk](https://github.com/facebookincubator/muse-gadget-sdk) commit `8dc5508a6942bbadd88c2e8cd77f230300dc5678`（2026-12-19）。以下、SDK のパスは `esp32/` を起点に書く。

本書の記述は、上記の記事、SDK の文書・ソース、販売店のページに基づく。根拠の場所は各所に示す。
**「未検証」と書いた項目は、ビルドか実機で確かめるまで決まらない。**
「（作り手判断）」と書いた項目は、本人の確認を経ていない設計者の判断で、作る人が変えてよい。

---

## 1. 目的

元記事のガジェットと同じコンセプトの端末を、国内で買える部品で作り直す。

コンセプトは次のとおり。
- 会話エンジンは Muse。
- ボタンを押しながら話しかけると、本体のスピーカーから日本語で返事がある。
- 画面の自作キャラが、待機・聞き取り・考え中・返答中で動きを変える。

使う場所は**家の中が中心**（本人の回答）。そのため、通信は自宅の 2.4 GHz Wi-Fi を前提とし、電池の持ちは主要な要件にしない。
**一番力を入れるのはキャラの見た目と動き**である。

### 1.1 目標

- G1：押して話すと、本体から日本語で返答がある（Muse SDK の標準機能）。
- G2：自分で描いたキャラが表示され、状態に合わせて動く。返答中は声の大きさに合わせて口が動く。
- G3：返答の字幕が日本語で読める。
- G4：絵の差し替えから端末への反映までを、変換・プレビュー・ビルドの手順で繰り返せる。

### 1.2 やらないこと

- 外出先での利用に向けた最適化（テザリングの検証、電池の持ちの改善）。
- タッチ操作の日本語設定画面（StickS3 にはタッチがない）。
- Muse に登録したキャラ画像との同期（§3.4）。
- SDK のソースの改変。
- 元記事にあった「グルメレーダー」などの追加アプリ。

### 1.3 失敗とみなす状態

技術的に動いても、次のどれかに当たれば失敗とする。
- 返答中にキャラが消える、または止まったまま。
- 字幕の日本語が四角（□）や欠けで読めない。
- 絵を直すたびに、手作業での C 編集が必要になる。
- 既存の作品のキャラクターを使っている。キャラは本人の自作に限る。

## 2. ハードウェア

### 2.1 採用機種

**M5Stack M5StickS3**（スイッチサイエンス SKU 10921、税込 ¥4,334、2026-12-20 時点で在庫あり、1会員2個まで）

選定条件は次の3つ。
- 国内で入手できる。
- 市販の筐体に入っている。
- Muse SDK の機能表で、押して話す・スピーカー／マイク・電池残量がすべて ✅ になっている。

選んだ理由は、条件を満たす中で一番安いことと、本人が選んだこと。比較した候補は CoreS3、スタックチャン、SenseCAP Watcher、StopWatch など。

### 2.2 仕様

| 項目 | 値 | 根拠 |
|---|---|---|
| SoC | ESP32-S3-PICO-1-N8R8 | `devices/sdkconfig.muse-m5stack-sticks3` |
| Flash / PSRAM | 8 MB / 8 MB（octal） | 同上 |
| 画面 | 1.14" 135×240 LCD、タッチなし | `devices/README.md` のボード表 |
| ボタン | 前面（話す）、側面（メニュー）、電源 | `devices/README.md` 機能表と StickS3 の節 |
| オーディオ | ES8311 | `devices/README.md`（StopWatch の節に「the StickS3's ES8311 audio」とある） |
| 電池 | 内蔵（容量は販売ページに 200 mAh と 250 mAh の両方の記載があり未確定） | スイッチサイエンス商品ページ |
| 寸法・重量 | 48.0×24.0×15.0 mm、20.0 g | 同上 |

### 2.3 調達

| 品目 | 数量 | 価格（税込） |
|---|---|---|
| M5StickS3 | 1 | ¥4,334 |
| USB Type-C データケーブル（充電専用は不可） | 1 | 手持ち品 |

ハードの改造やはんだ付けはしない。

## 3. 制約（SDK と機種から来るもの）

### 3.1 フラッシュ 8 MB

- StickS3 用の設定は `partitions_muse_8mb.csv` を使う。アプリ領域は `ota_0` と `ota_1` が各 `0x3E0000`（約 3.9 MB）。
- オフライン音声クリップは使えない（`devices/README.md`）。
- 日本語字幕用の CJK フォントで増える量（`devices/README.md`「CJK captions」）:
  - `devices/sdkconfig.muse-cjk`（GNU Unifont）：約 1.2 MB
  - `devices/sdkconfig.muse-cjk-noto`（Noto Sans SC）：約 910 KB。「kana and GB2312's hanzi」なので、GB2312 にない日本の漢字は出ない可能性がある。
- **CJK を入れてアプリ領域に収まるかは未検証**（M1 で確かめる）。

### 3.2 小さい画面での返答表示

- StickS3 の標準設定は `CONFIG_MUSE_SMALL_FULL_REPLY=y`。返答中はキャラが退き、文字が画面全体に出る。これは §1.3 の失敗状態に当たる。
- **本設計では `n` にする。** Kconfig（`components/muse/Kconfig`）のヘルプによると、無効にした場合は「keeps the avatar and pages replies two lines at a time in a band along the bottom」となる。
- 135×240 の画面で、キャラと2行の字幕帯が読みやすく収まるかは実機で確かめる（M5）。

### 3.2.1 返事の声

- **SDK は返事を声にしない。** Muse はガジェットに文字で返事をし、SDK は字幕を読む速さで無音のまま流す（`components/muse/muse_tts.h`「With no provider set (the default) … in silence」）。音声合成は開発者が組み込む前提で、SDK には入っていない。
- 実機（2026-12-27）でも確認した。返事の間にスピーカーへ送られるデータは全部 0 で、テスト音（シリアルの `m`）は鳴った。故障ではない。
- **本設計ではライブ通話（`CONFIG_MUSE_REALTIME_VOICE=y`、実験的機能）を使う。**
- SDK の StickS3 の標準の操作は次のとおり。
  - 0.25 秒未満の短押しで通話が始まる。
  - 押し続けると音声メモになり、返事は字幕だけになる。
  - 実機では短押しがほとんど成功しなかった（4 回中 3 回は音声メモになった）。
- そこで、StopWatch の「押して話す」通話を StickS3 でも使えるようにした（`patches/0001-sticks3-push-to-talk-calls.patch`）。`tools/sdk.ps1` / `sdk.sh` が SDK に当てる。
  - **話すボタン（正面）**：押した瞬間に通話が始まる。押している間だけ話し、離すと Muse が声で答える。次に話すときも、押して話して離す。
  - **側面のボタン**：通話中は通話を切る。このとき、離してもメニューは開かない。通話中でなければ、今までどおりメニューを開く。
  - **自動で切れる**：45 秒話さない、または 15 分たつと切れる。
  - **音声メモ**：設定の Voice notes がオフ（既定）のときは使えない。返事が字幕だけになるので、使えなくても困らない。
- **パッチは小さく保つ。** SDK の固定 commit を上げるときは、パッチが当たるかを `tools/sdk.ps1` で確かめる。当たらない場合は止まる。
- 8 MB 構成に収まる。アプリは 3,674,112 B（90%）。日本語で話せることは実機で確かめた（§8）。

### 3.3 自作キャラの形式

SDK が想定している自作キャラの形は次のとおり（`tools/muse/AVATAR_RECIPE.md`）。
- 64×64 ドットのドット絵を描く C ファイル `components/muse/avatar/muse_pixel.c` として実装する。
- このファイルがあれば、ビルドとプレビューの道具が SDK 既定のキャラの代わりに使う。
- このディレクトリは SDK 側で gitignore されている。

実装する関数（`components/muse/muse_pixel.h`）:

| 関数 | 必須 | 役割 |
|---|---|---|
| `void muse_pixel_render(const muse_pose_t *pose)` | 必須 | 64×64 の枠に1フレームを描く |
| `void muse_pixel_set_size(int px)` | 必須 | 拡大後の一辺（最大 512 px）を受け取る |
| `void muse_pixel_scale(uint16_t *dst, int stride_px, int x0, int x1, int y0, int y1)` | 必須 | 拡大した画素を RGB565 で帯ごとに書く。全画面分のバッファは作らない |
| `uint32_t muse_pixel_accent(muse_mode_t mode)` | 必須 | 状態ごとの差し色（0xRRGGBB） |
| `uint32_t muse_pixel_working_accent(void)` | 実装する（0 を返せば THINKING の色を使う） | 作業中の差し色 |
| `uint16_t muse_pixel_cell_rgb565(int x, int y)` | `MUSE_PIXEL_OPTIONAL_CELLS` を定義しない呼び出し側のために実装する | 64×64 のマスの色 |
| `void muse_pixel_set_background(uint32_t rgb)` | 任意 | 背景色の変更 |

`muse_pose_t` の中身:
- `mode`：状態。`BOOT`, `IDLE`, `LISTENING`, `THINKING`, `SPEAKING`, `ERROR`, `OFF`
- `t`：起動からの秒数
- `mode_t`：今の状態に入ってからの秒数
- `level`：音声レベル 0〜1。聞き取り中はマイク、返答中は声
- `happy`：喜びの度合い 0〜1。1 まで上がり、約 1.6 秒で戻る
- `working`：THINKING 中だけ 0 か 1

守ること（`tools/muse/avatar_prompt.md`、`AVATAR_RECIPE.md`）:
- フレームバッファは `uint8_t` のパレット番号で 64×64。番号 0 は黒の背景。
- パレットは 32 色まで（背景を含む）。
- S3 では1フレームの描画を 10 ms 未満にする。フレームは 25 fps（40 ms ごと）で描かれる。
- include してよいのは `<math.h>` `<stdbool.h>` `<stdint.h>` `<stdlib.h>` `<string.h>` `"muse_pixel.h"` `"muse_speaking.h"` だけ。
- `cc -O2 -Wall` と ESP-IDF の GCC の両方で、警告なしにコンパイルできること。

著作権の扱い:
- SDK 既定のキャラは Meta のキャラクターで、Apache License はその権利を許諾していない（`AVATAR_RECIPE.md`）。
- **本設計のレンダラーは一から書き、既定キャラの絵もコードも流用しない。** よって Meta の著作権表記は入れず、本リポジトリの著作権表記とする（作り手判断）。

### 3.4 使わない機能

- **Muse のキャラ画像の同期**（`CONFIG_MUSE_AVATAR_SYNC`）：Experimental で、実機で確かめたのは 1.75C だけ。静止画しか表示できない（`docs/avatar-sources.md`）。
- **Muse にキャラを描かせるツール**（`tools/muse/avatar.py`）：実機と Muse 側の登録が必要で、絵柄を本人が決められない。

### 3.5 「喜ぶ」反応のきっかけ

- 喜ぶ反応（`happy`）のきっかけは、タッチ端末では画面をタップした時（`components/muse/muse_home.c` の `happy_tap`）。
- それ以外に、`components/muse/muse_voice.c` の中で、会話の1ターンが終わって待機に戻る時にも呼ばれている。
- StickS3 にはタッチがないので、**返答が終わった後の反応として表示される見込み**である。実際の頻度は実機で確かめる（M5）。

### 3.6 初回の書き込み

- 出荷時の UiFlow2 は USB シリアルを止めているので、そのままでは esptool から見えない。
- 手順は `devices/README.md` の StickS3 の節にある。
  1. UiFlow2 の REPL で USB シリアルを有効にする。
  2. `--after no-reset` を付けて、純正のフラッシュ全体（`0 0x800000`）をバックアップする。
  3. Muse を書き込む。
- 2回目以降の書き込みでは、この手順は要らない。

## 4. 検討した方法と採用

自作キャラを動かす方法として、次の3つを比べた。

| 方法 | 内容 | 良い点 | 弱い点 |
|---|---|---|---|
| **A. 絵を描いて変換**（採用） | 64×64 の PNG を数枚描き、変換ツールで C にする。状態と声の大きさで絵を切り替え、揺れはコードで足す | 絵柄を本人が完全に決められる。元記事の「1枚目を複製して口と目だけ描き替える」作り方が使える。実機なしでプレビューできる | 動きはコマ数に縛られ、パラパラ漫画的になる |
| B. コードで描く | SDK 既定キャラと同じく、形と色をプログラムで描く | 動きが最もなめらか | 見た目を言葉で伝えてコードにするので、細かい絵柄を再現しにくい |
| C. Muse に描かせる | `tools/muse/avatar.py` で Muse に C ファイルを書かせる | 手間が最も少ない | 実機と Muse 側の登録が先に要る。絵柄は Muse 任せ |

**本人が A を選んだ**。理由は「自作キャラを用意する」という希望に最も合うこと。

## 5. 設計

### 5.1 全体構成

```
[本人が描く]           [このリポジトリ]                          [SDK（commit 固定）]
avatar/art/*.png  ─┐
avatar/art.json   ─┴→ tools/png2pixel.py ─→ avatar/generated/muse_pixel.c
                                                  │ （tools/build.sh がコピー）
                                                  ▼
                       config/sdkconfig.hayato ─→ idf.py build ─→ アプリ bin ─→ 書き込み
                                                  ▲
                       tools/preview.sh ──────→ tools/muse/make_gifs.py --src … ─→ 状態ごとの GIF
```

### 5.2 リポジトリ構成

```
hayato-gadget/
├── docs/DESIGN.md
├── config/sdkconfig.hayato         追加の設定（§5.6）
├── avatar/
│   ├── art/                        元絵の PNG
│   ├── art.json                    フレームの対応と色、タイミング
│   └── generated/muse_pixel.c      変換ツールの出力。コミットする（作り手判断：差分でレビューできるように）
├── tools/
│   ├── png2pixel.py                PNG と art.json から muse_pixel.c を作る
│   ├── preview.sh                  SDK の make_gifs.py で GIF を作る
│   └── build.sh                    SDK 取得、キャラのコピー、ビルド
├── tests/                          変換ツールのテスト
└── third_party/muse-gadget-sdk/    SDK の clone（gitignore）
```

### 5.3 キャラ素材の仕様

素材は 64×64 の PNG（RGBA）。

- **透過**：アルファ値 128 未満の画素は背景（番号 0、黒）になる。
- **色数**：全フレームを合わせた不透明色が 31 色まで（背景と合わせて 32 色）。
  - 超えたら変換ツールはエラーで止まり、色数を表示する。
  - 自動で減色はしない（作り手判断：絵柄を勝手に変えないため）。
- **黒について**：純黒（#000000）の不透明画素は背景と区別できない。輪郭線は #000000 以外の暗い色で描く。変換ツールは警告を出す。
- **位置**：全フレームでキャラの位置をそろえる（元記事の助言と同じ）。

| フレーム名 | 必須 | 内容 |
|---|---|---|
| `idle` | 必須 | 基本の絵。目は開き、口は閉じる |
| `blink` | 必須 | `idle` の目を閉じたもの |
| `mouth_mid` | 必須 | `idle` の口を半開きにしたもの |
| `mouth_open` | 必須 | `idle` の口を大きく開けたもの |
| `listen` | 必須 | 聞いているポーズ |
| `think` | 必須 | 考えているポーズ |
| `error` | 必須 | 困った顔 |
| `happy` | 必須 | 喜んだ顔 |
| `gesture_1`, `gesture_2` | 任意 | 返答中に挟む身振り（口は閉じた状態で描く） |

`art.json` の内容（例）:

```json
{
  "name": "（キャラ名）",
  "frames": { "idle": "art/idle.png", "blink": "art/blink.png", "...": "..." },
  "accent": { "idle": "#4FC3F7", "listening": "#81C784", "thinking": "#FFB74D",
              "speaking": "#4FC3F7", "error": "#E57373", "boot": "#4FC3F7", "off": "#4FC3F7" }
}
```

### 5.4 状態ごとの動き

`muse_pixel_render` が毎フレーム、`pose` を見て (1) 使うフレーム (2) 縦のずらし量 (3) 明るさ を決め、64×64 のバッファに描く。

| 状態 | フレーム | 動き（数値は初期値。プレビューを見て調整する） |
|---|---|---|
| BOOT | `idle` | `mode_t` 0〜0.8 秒で黒からフェードイン |
| IDLE | `idle` / `blink` | 3〜5 秒の不規則な間隔で `blink` を 0.12 秒。3 秒周期で 1 px 上下（呼吸） |
| LISTENING | `listen` | `level` に比例して 0〜2 px 弾む |
| THINKING | `think` | 2 秒周期で 1 px 上下。`working=1` の時は `muse_pixel_working_accent` の色 |
| SPEAKING | `idle` / `mouth_mid` / `mouth_open`（＋`gesture_*`） | 下記 |
| ERROR | `error` | 状態に入った直後 0.4 秒だけ左右に 1 px 揺れる |
| OFF | `idle` | `mode_t` 0〜0.6 秒で黒へフェードアウト |
| 喜び（重ねる） | `happy` | `happy > 0.05` の間は、どの状態でも `happy` を表示し、`happy × 4 px` 上に跳ねる |

返答中（SPEAKING）の口:
1. `level` をなめらかにする（時定数 60 ms 程度）。
2. しきい値で口を選ぶ。初期値は 0.08 未満で閉、0.30 未満で中、それ以上で開。チラつき防止のため、しきい値には上下で差を付ける（ヒステリシス）。
3. 状態に入ってから 0.5 秒以上 `level` がずっと 0 の場合（声なしの字幕再生）は、時間で口を切り替える（閉→中→開→中を 0.15 秒ずつ）。SDK にも声なしの字幕再生がある（`docs/speaking-animations.md`）。
4. `gesture_*` がある時は、約 1.5 秒ごとに、口が閉じている瞬間だけ身振りのフレームを 0.4 秒挟む。

明るさのフェードは、パレットの各色に係数を掛けて RGB565 に変換して行う。これは1フレームに1回だけ計算する。

### 5.5 変換ツール `tools/png2pixel.py`

- 入力は `avatar/art.json` と PNG。出力は `avatar/generated/muse_pixel.c` の1ファイル。
- 処理の流れ:
  1. 必須フレームがそろっているか、全部 64×64 かを確かめる。
  2. 全フレームの不透明色を集めてパレットにする（32 色を超えたらエラー）。
  3. 各フレームをパレット番号の `const uint8_t[64*64]` として出力する。
  4. §5.4 の動きの部分は、手で書いた C のテンプレート（`tools/templates/` など、場所は作り手判断）に埋め込む。
- 出力は決定的にする。同じ入力からは同じバイト列ができ、色の順番は最初に現れた順とする。
- 依存は Python 3 と Pillow（make_gifs.py も Pillow を使う）。
- テスト（`tests/`）で確かめること:
  - 色数の上限
  - 透過の扱い
  - 必須フレームが欠けた時のエラー
  - 出力が `cc -O2 -Wall -Werror` で通ること
  - 出力が決定的であること

### 5.6 ビルド

`tools/muse/board.sh` には任意の設定ファイルを足す仕組みがない。そのため `tools/build.sh` から `idf.py` を直接呼ぶ（SDK `README.md` の Build にある手作業のビルド方法）。

設定を積む順番（後のものが前を上書きする）:

```
sdkconfig.defaults
devices/sdkconfig.muse
devices/sdkconfig.muse-m5stack-sticks3
devices/sdkconfig.muse-cjk        （M1 の結果で -cjk-noto に替える場合あり）
<repo>/config/sdkconfig.hayato
~/.config/muse-gadgets/sdkconfig.sdk_token   （ファイルがある時だけ。最後に足す）
```

`config/sdkconfig.hayato`:

```
# 返答中もキャラを表示し、字幕は下部の帯に出す（§3.2）
CONFIG_MUSE_SMALL_FULL_REPLY=n
```

`build.sh` の動作:
1. SDK を `third_party/` に固定 commit で clone する。済んでいれば commit が合っているか確かめる。
2. `avatar/generated/muse_pixel.c` を SDK の `components/muse/avatar/` にコピーする。
3. `idf.py -B <build dir> -DIDF_TARGET=esp32s3 -DSDKCONFIG_DEFAULTS="…" build` を実行する。
4. アプリ bin のサイズとアプリ領域（0x3E0000）を比べて表示する。

注意点:
- ESP-IDF は **v6.0.3 に固定する**（SDK `AGENTS.md`：「Other versions are unsupported」）。
- SDK トークンの値は、リポジトリ、チャット、ログに入れない（SDK `AGENTS.md`）。トークンなしのビルドでも bin はできるかは M1 で確かめる。実機で Muse とつなぐにはトークン入りのビルドが要る。

### 5.7 プレビュー

`tools/preview.sh` は SDK の `tools/muse/make_gifs.py --src avatar/generated/muse_pixel.c <出力先>` を呼ぶ。
make_gifs.py はファームと同じレンダラーを PC 上でコンパイルし、状態ごとの GIF を描く（`AVATAR_RECIPE.md`）。
出てくる GIF は boot, idle, listening, thinking, working, speaking, happy, off, error と、`speaking_*`（長い返答・短い返答・途中の間・割り込み・声なし）。**キャラの確認は実機を待たずにこれで行う。**

## 6. 安全と運用

- 書き込みの前に、純正のフラッシュ全体をバックアップし、SHA-256 を記録する。
- バックアップには Wi-Fi やペアリングの情報が含まれうる。クラウドで同期されないローカルのフォルダに保存し、コミットしない（`.gitignore` で `*.bin` と `backups/` を除外済み）。
- SDK トークンと Wi-Fi のパスワードはコミットしない。

## 7. 作業計画

| # | 内容 | 実機 | 完了条件 |
|---|---|---|---|
| M1 | ESP-IDF v6.0.3 と SDK を用意し、StickS3 ＋ CJK ＋ `sdkconfig.hayato` でビルドする（キャラは SDK 既定のまま） | 不要 | アプリ bin がアプリ領域に収まる。収まらなければ Noto 版で再ビルドし、結果を記録する |
| M2 | 変換ツールとテスト、仮キャラの PNG（設計者が描く単純な図形）を作る | 不要 | テストが通る。make_gifs.py で全状態の GIF が出る |
| M3 | M2 のキャラを入れてファームをビルドする | 不要 | ビルドが通り、ログに `Custom avatar:` が出る |
| M4 | 本人がキャラの絵を描き、差し替えてプレビューを詰める | 不要 | 本人がキャラの見た目を確認する |
| M5 | 実機の純正バックアップ、Muse の書き込み、ペアリング、自作キャラ版の書き込み | **必要** | G1〜G3 を満たす。字幕帯のレイアウトと喜ぶ反応の頻度を記録する |

M1〜M4 はこの開発環境で進められる。M5 は実機、本人の Muse アカウント、SDK トークン（`mgst_…`）が要る。

## 8. 未確定事項

| 項目 | 決め方 |
|---|---|
| ~~CJK が 8 MB 構成に収まるか~~ | **解決（2026-12-20）**：Unifont 版で収まる。既定キャラで 3,608,576 B（88%）、仮キャラで 3,674,112 B（90%）。Unifont 版を採用し、Noto 版は試していない |
| ~~開発環境から ESP-IDF のダウンロード元に届くか~~ | **解決**：dl.espressif.com と components-file.espressif.com の通信許可を追加して、ビルドできた |
| ~~返事を声で聞けるか~~ | **解決（2026-12-27）**。SDK は返事を字幕だけで返す（§3.2.1）。ライブ通話にすると、日本語の声で返事が聞こえ、音量もちょうどよく、声に合わせて口が動いた（実機）。通話は 0.9 秒でつながった。通話の始め方は、パッチで「押して話す」に変えた。実機で試し、押した瞬間に通話がつながり（0.9〜1.0 秒）、声で答え、45 秒黙ると自動で切れることを確かめた。側面のボタンで切れることは、本人の確認だけで、ログには残っていない |
| 2行の字幕帯とキャラが 135×240 に収まって読めるか | M5 |
| 喜ぶ反応がどの程度出るか | M5 |
| 電池容量（200 mAh か 250 mAh か） | 実機かメーカー資料 |
