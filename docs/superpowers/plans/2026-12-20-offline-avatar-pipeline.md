# 実機不要範囲（M1〜M3＋M4準備）実装計画

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** StickS3 向け Muse ファームを自作キャラ入りでビルドでき、PNG を差し替えるだけでプレビュー・再ビルドできる状態にする。

**Architecture:**
- `tools/png2pixel.py` が PNG と `art.json` から `muse_pixel.c` を生成する。動きのロジックは C テンプレート側に持つ。
- `tools/preview.sh` は SDK の `make_gifs.py` を呼ぶ。`tools/build.sh` は SDK を固定 commit で用意し、`idf.py` で設定を重ねてビルドする。

**Tech Stack:** Python 3 + Pillow、pytest、C99（cc / ESP-IDF GCC）、ESP-IDF v6.0.3、Muse Gadget SDK `8dc5508a6942bbadd88c2e8cd77f230300dc5678`

**Spec:** `docs/DESIGN.md`（v0.2）

## Global Constraints

- SDK commit: `8dc5508a6942bbadd88c2e8cd77f230300dc5678`。ESP-IDF: v6.0.3、target `esp32s3`。
- 設定を積む順: `sdkconfig.defaults;devices/sdkconfig.muse;devices/sdkconfig.muse-m5stack-sticks3;devices/sdkconfig.muse-cjk;<repo>/config/sdkconfig.hayato`。トークンのファイルは、存在する時だけ最後に足す。
- `config/sdkconfig.hayato` には `CONFIG_MUSE_SMALL_FULL_REPLY=n` を入れる。
- アプリ領域の上限は 0x3E0000 バイト。
- フレームは 64×64。パレットは背景（番号 0、#000000）を含めて 32 色まで。アルファ値 128 未満は背景にする。
- 必須フレーム: `idle blink mouth_mid mouth_open listen think error happy`。任意フレーム: `gesture_1 gesture_2`。
- 生成する C で include してよいのは `<math.h> <stdbool.h> <stdint.h> <stdlib.h> <string.h> "muse_pixel.h"` だけ。`cc -O2 -Wall -Werror` で警告なしに通ること。
- 生成 C は Meta の著作権表記を含めない。既定キャラのコードも流用しない。
- SDK トークンの値、`*.bin`、バックアップはコミットしない。

## Review Focus

1. 64×64 以外の PNG や、パレット・グレースケール形式の PNG が来た時 → RGBA に変換して扱う。サイズが違えばファイル名付きでエラーにする（Task 1 の `test_rejects_wrong_size`、`test_accepts_palette_png`）。
2. アンチエイリアスで半透明の縁がある時 → 128 を境に背景か不透明に分ける（Task 1 の `test_alpha_threshold`）。
3. 不透明な純黒の画素がある時 → 背景と区別できないので警告を出す。変換は続ける（Task 1 の `test_warns_pure_black`）。
4. 返答中に `level` が小刻みに揺れる時 → ヒステリシスで口がチラつかない（Task 2 の `test_mouth_hysteresis`）。
5. 任意の `gesture_*` がない時 → 返答中も落ちずに口だけで動く（Task 2 の `test_no_gestures_ok`）。

---

### Task 1: 変換ツールの入力処理（読み込み・検証・パレット）

**Files:**
- Create: `tools/png2pixel.py`、`tests/test_png2pixel.py`、`tests/conftest.py`（PNG を作るテスト用ヘルパー）、`requirements-dev.txt`（`Pillow`, `pytest`）

**Interfaces:**
- Produces:
  - `class ArtError(Exception)`
  - `load_art(art_json: pathlib.Path) -> Art`
  - `Art` は dataclass。項目は `name: str`、`palette: list[tuple[int,int,int]]`（`palette[0] == (0,0,0)`）、`frames: dict[str, bytes]`（各 4096 バイトのパレット番号）、`accent: dict[str, int]`（キーは `boot idle listening thinking speaking error off`、値は 0xRRGGBB）、`warnings: list[str]`
  - `art.json` の形式は DESIGN §5.3 のとおり。`frames` のパスは `art.json` からの相対パス。`accent` にないキーは `idle` の値を使う。

- [ ] **Step 1: テストを書く**
  - `test_loads_minimal_set`：必須8フレームを 2 色で作る → `len(palette)==3`、`frames["idle"][0]==0`（透明の隅）
  - `test_missing_required_frame`：`happy` を外す → `ArtError`。メッセージに `happy` を含む
  - `test_rejects_wrong_size`：65×64 の PNG → `ArtError`。メッセージにファイル名を含む
  - `test_accepts_palette_png`：`mode="P"` で保存した PNG が読める
  - `test_alpha_threshold`：アルファ 127 の画素は番号 0、128 の画素は 0 以外
  - `test_too_many_colors`：不透明色 32 色 → `ArtError`。メッセージに `32` を含む。31 色なら通る
  - `test_warns_pure_black`：不透明の #000000 → `warnings` が空でない。画素は番号 0
  - `test_palette_order_deterministic`：色はフレームを必須の順、その後 `gesture_1` `gesture_2` の順に走査し、行優先で最初に出た順に並ぶ
- [ ] **Step 2:** `pytest tests/test_png2pixel.py -q` → 失敗することを確認（未定義）
- [ ] **Step 3:** `load_art` を実装する。Pillow の `Image.open(...).convert("RGBA")` を使う
- [ ] **Step 4:** `pytest tests/test_png2pixel.py -q` → 全部通る
- [ ] **Step 5:** コミット `add png2pixel art loader`

### Task 2: C 生成とレンダラー

**Files:**
- Create: `tools/templates/muse_pixel.c.in`、`tests/test_renderer.py`、`tests/c/probe.c`
- Modify: `tools/png2pixel.py`（`emit_c` と CLI を追加）

**Interfaces:**
- Consumes: Task 1 の `load_art`、`Art`
- Produces:
  - `emit_c(art: Art) -> str`
  - CLI: `python3 tools/png2pixel.py <art.json> -o <out.c>`。警告は stderr、エラーは終了コード 1
  - 生成 C は muse_pixel.h の必須関数をすべて定義する：`muse_pixel_render` `muse_pixel_set_size` `muse_pixel_scale` `muse_pixel_accent` `muse_pixel_working_accent` `muse_pixel_cell_rgb565` `muse_pixel_set_background`
  - テスト用に、外部リンクの `int hayato_debug_frame(void)` を出す。直前の render で選んだフレームの番号を返し、番号は生成 C の `enum` で `FRAME_<NAME>` とする。テスト側では、生成 C の enum の並びを `emit_c` と同じ規則（必須の順、その後に存在する gesture）で解釈する

- [ ] **Step 1: テストを書く**
  `tests/c/probe.c` は、標準入力の `mode t mode_t level happy working` を1行ずつ読む。各行で `muse_pixel_render` を呼び、`hayato_debug_frame()` と `muse_pixel_cell_rgb565(32,32)` を出力する。
  テストでは生成 C と probe を `cc -O2 -Wall -Werror -I <SDK>/components/muse` でコンパイルして流す。SDK のパスは環境変数 `MUSE_SDK`（未設定なら `third_party/muse-gadget-sdk/esp32`）。
  - `test_compiles_clean`：警告ゼロでコンパイルできる
  - `test_idle_and_blink`：IDLE で 0〜10 秒を 40 ms 刻みで流す → `blink` が出る。連続する時間は 0.2 秒以下
  - `test_mouth_by_level`：SPEAKING で `level` を 0.0 / 0.2 / 0.6 にそれぞれ 0.5 秒保つ → 最後のフレームが idle / mouth_mid / mouth_open
  - `test_mouth_hysteresis`：SPEAKING で `level` が 0.29〜0.31 を交互に変化 → 口のフレームの切り替わりが 1 秒あたり 2 回以下
  - `test_silent_caption_mouth`：SPEAKING で `level=0` を 2 秒 → 0.5 秒以降に mouth_mid と mouth_open が両方出る
  - `test_happy_overrides`：IDLE で `happy=0.5` → `happy`。LISTENING で `happy=0.5` → `happy`
  - `test_boot_fades_in`：BOOT で `mode_t=0` → (32,32) の色が 0。`mode_t=1.0` → idle の (32,32) の色
  - `test_no_gestures_ok`：gesture なしの art で SPEAKING を 5 秒流してもクラッシュせず、gesture のフレームが出ない
  - `test_gestures_used`：gesture ありで SPEAKING `level=0`（口が閉じる瞬間がある）を 6 秒 → gesture が出る
  - `test_output_deterministic`：同じ入力からの `emit_c` の出力が一致する
- [ ] **Step 2:** `pytest tests/test_renderer.py -q` → 失敗することを確認
- [ ] **Step 3:** テンプレートと `emit_c` を実装する。値は DESIGN §5.4 による
  - レベルの平滑化：時定数 60 ms
  - 口のしきい値：閉→中 0.08 以上、中→開 0.30 以上。戻る時は各しきい値の −0.03
  - 声なしの判定：0.5 秒。口は閉→中→開→中を各 0.15 秒
  - 瞬き：3〜5 秒間隔で 0.12 秒。乱数は自前の LCG（決定的にするため）
  - 呼吸：IDLE は 3 秒周期で ±1 px、THINKING は 2 秒周期
  - LISTENING：0〜2 px（`level` に比例）
  - ERROR：0.4 秒だけ ±1 px
  - BOOT：0.8 秒でフェードイン。OFF：0.6 秒でフェードアウト
  - 喜び：`happy > 0.05` で happy フレームを出し、`happy × 4` px 上へ
  - gesture：約 1.5 秒ごと、口が閉じている時に 0.4 秒
  - `muse_pixel_scale` は最近傍で拡大する。縦のずらしは render の段階で 64×64 バッファに反映する。dt は `t` の差分から求め、0〜0.2 秒に制限する
- [ ] **Step 4:** `pytest -q` → 全部通る
- [ ] **Step 5:** コミット `generate muse_pixel.c from art`

### Task 3: 仮キャラとプレビュー

**Files:**
- Create: `tools/make_placeholder_art.py`、`avatar/art.json`、`avatar/art/*.png`（生成物をコミット）、`avatar/generated/muse_pixel.c`、`tools/preview.sh`、`tools/sdk.sh`（SDK を固定 commit で `third_party/` に用意する。build.sh と共用）

**Interfaces:**
- Consumes: Task 2 の CLI
- Produces:
  - `tools/sdk.sh` を source すると `MUSE_SDK=<repo>/third_party/muse-gadget-sdk/esp32` が入る。commit が違えば終了コード 1
  - `tools/preview.sh [out_dir]`（既定は `avatar/preview/`、gitignore する）は変換してから `make_gifs.py --src` を呼ぶ

- [ ] **Step 1:** `make_placeholder_art.py` で単純な図形の仮キャラ（丸い顔、目、口）を必須8枚と gesture 2 枚分描く。色は 8 色以内で、純黒は使わない
- [ ] **Step 2:** `tools/preview.sh` を実行 → boot, idle, listening, thinking, working, speaking, happy, off, error と `speaking_*` の GIF ができる
- [ ] **Step 3:** GIF を目で確認する（idle の瞬き、speaking の口、happy の跳ね）。結果を本人に送る
- [ ] **Step 4:** コミット `add placeholder avatar and preview`

### Task 4: ファームのビルド（M1・M3）

**Files:**
- Create: `config/sdkconfig.hayato`、`tools/build.sh`
- Modify: `.gitignore`（`avatar/preview/` を追加）

**Interfaces:**
- Consumes: `tools/sdk.sh`、`avatar/generated/muse_pixel.c`
- Produces: `tools/build.sh [--cjk unifont|noto|none] [--stock-avatar]`
  - ビルドディレクトリは `third_party/build-sticks3-<cjk>`
  - 終了時に `app bin: <size> / 0x3E0000 (<percent>%)` を表示し、超えていれば終了コード 1
  - ESP-IDF は `IDF_PATH` の `export.sh` を source する
  - `--stock-avatar` の時は、SDK 側の `components/muse/avatar/muse_pixel.c` を消してからビルドする

- [ ] **Step 1:** `tools/build.sh --stock-avatar --cjk unifont` を実行 → 結果のサイズを記録する（M1）。収まらなければ `--cjk noto` でも実行して記録する
- [ ] **Step 2:** `tools/build.sh --cjk <M1 で収まった方>` を実行 → ログに `Custom avatar:` が出て、サイズ内に収まる（M3）
- [ ] **Step 3:** 結果（サイズ、CJK の選択、トークンなしでビルドできたか）を DESIGN §8 と README に書く
- [ ] **Step 4:** コミット `add firmware build script and record M1/M3 results`

### Task 5: 本人の絵に差し替える手順（M4 準備）

**Files:**
- Create: `avatar/README.md`

- [ ] **Step 1:** 描き方の仕様（DESIGN §5.3 の要約）、差し替えの手順（`avatar/art/` を置き換え → `tools/preview.sh` → `tools/build.sh`）、よくあるエラーと対処（色数オーバー、サイズ違い、純黒の警告）を書く
- [ ] **Step 2:** 手順どおりに仮キャラの1枚を描き替えて、プレビューまで通ることを確かめる（変更は戻す）
- [ ] **Step 3:** コミット `document avatar replacement workflow`
