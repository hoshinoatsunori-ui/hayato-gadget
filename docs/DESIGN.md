# 持ち歩けるAIキャラ端末 設計書（M5StickS3 版）

- 版: v0.1（設計のみ。実機・ビルドは未検証）
- 作成日: 2026-12-20
- 参照元: note「VIVANT映画化記念で、Museをエンジンとした持ち歩けるAIハヤトを7000円で作ってみたｗ」（ziki_works, 2026-12-16 公開、V0.4 の記録）
- 参照 SDK: [facebookincubator/muse-gadget-sdk](https://github.com/facebookincubator/muse-gadget-sdk) commit `8dc5508a6942bbadd88c2e8cd77f230300dc5678`（2026-12-19）

本書の記述は、上記の記事と SDK の文書・設定ファイル、販売店ページに基づく。
根拠の場所は各節に示す。**「未検証」と書いた項目は、ビルドか実機で確かめるまで決まらない。**

---

## 1. コンセプト（元記事から引き継ぐもの）

| 項目 | 元記事（V0.4） | 本設計 |
|---|---|---|
| 会話エンジン | Meta の AI「Muse」 | 同じ（Muse Gadget SDK） |
| 操作 | ボタンを押しながら話し、離すと返答 | 同じ（前面ボタン） |
| 返答 | 本体スピーカーから日本語音声 | 同じ |
| キャラ | 自作キャラ（AIハヤト）。返答中だけ動く | **自作キャラ**。待機・聞き取り・考え中・返答中で動きを変える |
| UI 言語 | 日本語の設定画面 | 日本語の字幕表示（CJK フォント）。メニュー文言の日本語化は後の段階 |
| 携帯性 | 円形 1.75" 端末 | 小型スティック端末（48×24×15 mm、20 g） |

## 2. ハードウェア

### 2.1 採用機種と選定理由

**M5Stack M5StickS3**（スイッチサイエンス SKU 10921、税込 ¥4,334、2026-12-20 時点で在庫あり）

選定条件は「国内で入手できる」「市販の筐体に入っている」「Muse SDK が押して話す・スピーカー／マイク・電池残量に対応済み」の3つ。
比較した候補（CoreS3、スタックチャン、SenseCAP Watcher、StopWatch など）の価格と在庫は会話ログに記録した。

### 2.2 仕様（根拠付き）

| 項目 | 値 | 根拠 |
|---|---|---|
| SoC | ESP32-S3-PICO-1-N8R8 | SDK `devices/sdkconfig.muse-m5stack-sticks3` |
| Flash / PSRAM | 8 MB / 8 MB（octal） | 同上 |
| 画面 | 1.14" 135×240 LCD、タッチなし | SDK `devices/README.md` のボード表 |
| ボタン | 前面（話す）、側面（メニュー）、電源 | SDK `devices/README.md` 機能表の Buttons 行 |
| オーディオ | ES8311 | SDK `devices/README.md`（StopWatch の節に「the StickS3's ES8311 audio」とある） |
| 電池 | 内蔵（販売ページに 200 mAh と 250 mAh の両方の記載があり、容量は未確定） | スイッチサイエンス商品ページ |
| 寸法・重量 | 48.0×24.0×15.0 mm、20.0 g | 同上 |
| 未使用の部品 | IMU、IR、Grove ポート（SDK 側でまだ使っていない） | SDK `devices/README.md` StickS3 の節 |

### 2.3 調達リスト

| 品目 | 数量 | 価格（税込） | 備考 |
|---|---|---|---|
| M5StickS3 | 1 | ¥4,334 | 1会員2個まで |
| USB Type-C データケーブル | 1 | 手持ち品 | 充電専用ケーブルは不可 |
| （任意）ストラップ等 | — | — | 携帯方法は実機を見て決める |

ハードの改造やはんだ付けはしない。

## 3. 元記事のボードとの違いと、設計への影響

### 3.1 フラッシュ 8 MB

- SDK の StickS3 用設定は `partitions_muse_8mb.csv` を使う。アプリ領域は `ota_0` と `ota_1` が各 `0x3E0000`（約 3.9 MB）。
- オフライン音声クリップは使えない（SDK `devices/README.md`：「Offline clips need `partitions_muse.csv`, so the StickS3 … don't offer them」）。
- 日本語字幕用の CJK フォントで増える量は、Unifont が約 1.2 MB、Noto Sans SC が約 910 KB（SDK `devices/README.md`「CJK captions」）。
  **StickS3 のアプリ領域に収まるかは未検証。** M1 のビルドで確かめる（§6）。
  - Noto 版は「kana and GB2312's hanzi」なので、GB2312 に含まれない日本の漢字は表示できない可能性がある。字幕の品質は Unifont 版と比べて決める。

### 3.2 小さい画面での返答表示

StickS3 の標準設定には `CONFIG_MUSE_SMALL_FULL_REPLY=y` がある。この設定では、返答中にキャラが退き、文字が画面全体に出る。
これでは「返答中にキャラが動く」というコンセプトを満たせない。

- **本設計では `CONFIG_MUSE_SMALL_FULL_REPLY=n` にする。**
  Kconfig のヘルプによると、無効にした場合は「keeps the avatar and pages replies two lines at a time in a band along the bottom」（キャラを残し、返答を下部の帯に2行ずつ表示する）。
- 135×240 の画面で、帯2行とキャラが無理なく収まるかは実機で確かめる（M3）。読みにくければ、オン・オフをビルド構成で切り替えられるようにしておく。

### 3.3 自作キャラの形式

元記事は 512×512 の PNG や 8 フレームの GIF を USB で転送していた。SDK の標準的な自作キャラの方法はこれとは違う。

- キャラは **64×64 ドットのドット絵を描く C ファイル** `components/muse/avatar/muse_pixel.c` として実装する（SDK `tools/muse/AVATAR_RECIPE.md`）。
- このファイルが守る API は `components/muse/muse_pixel.h` に定義されている。
  - `muse_pixel_render(const muse_pose_t *pose)`：64×64 の枠に1フレームを描く
  - `muse_pixel_scale(...)`：画面サイズに拡大して RGB565 で出力する
  - `muse_pixel_accent(mode)`：状態ごとの差し色
- `muse_pose_t` には、状態（`mode`）、経過時間、音声レベル（`level`、0〜1）、なでた時の反応（`happy`）が入る。
- 守るべき制約（SDK `tools/muse/avatar_prompt.md`）:
  - パレットは32色まで。添字0は黒の背景。
  - S3 では1フレームの描画を 10 ms 未満に収める（`AVATAR_RECIPE.md`）。
  - include してよいのは指定されたヘッダーだけ。
- SDK の既定キャラは Meta のキャラクターで、Apache License はその権利を許諾していない（`AVATAR_RECIPE.md`）。**既定キャラの絵は流用しない。**
- `components/muse/avatar/` は SDK 側で gitignore されている。そのため、本リポジトリでキャラの元データを管理し、ビルド時に SDK へコピーする（§4.2）。

参考：Muse に登録したキャラ画像を同期する機能（`CONFIG_MUSE_AVATAR_SYNC`）もある。ただし Experimental で、実機確認は Waveshare 1.75C だけである。他のボードではメモリと表示の検証が要る（SDK `docs/avatar-sources.md`）。
また、静止画を表示するだけで、口や手は動かない。**本設計では使わない**（将来の検討課題）。

### 3.4 タッチなし

設定の操作は側面ボタンのメニューで行う（SDK の標準動作）。元記事にあった、タッチで操作する日本語設定画面は作らない。

### 3.5 初回の書き込み

出荷時の UiFlow2 は USB シリアルを止めているので、そのままでは esptool から見えない。
SDK `devices/README.md` の StickS3 の節に手順がある。UiFlow2 の REPL で USB シリアルを有効にし、`--after no-reset` で純正のフラッシュをバックアップしてから Muse を書き込む。
**純正バックアップは必ず取る**（UiFlow2 に戻すときに使う）。

## 4. ソフトウェア構成

### 4.1 方針

- SDK のソースは改変しない。本リポジトリが追加するのは次の3つだけ。
  - ビルド設定の追加分（overlay）
  - 自作キャラの C ファイル
  - キャラの元データを C に変換するツール
- SDK は commit を固定して取得する（submodule かスクリプトで clone。M1 で決める）。

### 4.2 リポジトリ構成（予定）

```
hayato-gadget/
├── docs/DESIGN.md              本書
├── config/
│   └── sdkconfig.hayato        追加の設定（§4.3）
├── avatar/
│   ├── art/                    キャラ元絵（64×64 PNG、状態ごと）
│   ├── art.json                状態ごとのフレーム並びと表示時間
│   └── generated/muse_pixel.c  変換ツールの出力（ビルド時に SDK へコピー）
├── tools/
│   ├── png2pixel.py            PNG → muse_pixel.c 変換
│   └── build.sh                SDK 取得・コピー・ビルド
└── README.md
```

### 4.3 ビルド構成

SDK のビルドでは、overlay を後に書いたものが前の設定を上書きする。次の順に積む。

```
sdkconfig.defaults
devices/sdkconfig.muse
devices/sdkconfig.muse-m5stack-sticks3
devices/sdkconfig.muse-cjk            （または -cjk-noto。§3.1）
<本リポジトリ>/config/sdkconfig.hayato
~/.config/muse-gadgets/sdkconfig.sdk_token   （SDK のスクリプトが自動で末尾に付ける）
```

`config/sdkconfig.hayato` の中身（初版）:

```
# 返答中もキャラを表示し、字幕は下部の帯に出す（§3.2）
CONFIG_MUSE_SMALL_FULL_REPLY=n
```

- ESP-IDF は **v6.0.3** に固定する（SDK `AGENTS.md`：「Other versions are unsupported」）。
- SDK トークン（`mgst_…`）はリポジトリの外の `~/.config/muse-gadgets/sdkconfig.sdk_token` に置く。**リポジトリ、チャット、ログには入れない**（SDK `AGENTS.md`）。

### 4.4 キャラの状態と動き

`muse_mode_t` の状態ごとに、どう見せるかを決める。

| 状態 | 見せ方（案） | 使う入力 |
|---|---|---|
| BOOT | 登場（フェードイン） | `mode_t` |
| IDLE | 待機。呼吸と瞬き | `t` |
| LISTENING | 耳を傾けるポーズ。マイク音量に合わせて小さく揺れる | `level` |
| THINKING | 考え中のポーズ。`working` が1の時は作業中の表示 | `working` |
| SPEAKING | 口パク。音量で口の開き（閉／中／開）を選ぶ。待機フレームと身振りフレームを交互に出す | `level`, `mode_t` |
| ERROR | 困った顔 | — |
| OFF | 退場 | `mode_t` |
| （なでた時） | 喜ぶ。`happy` の値で重ねる | `happy` |

SDK 文書にある補足:
- 口パクは音素に合わせた口の形ではなく、音声の大きさに追従するもの（`docs/speaking-animations.md`）。
- 独自のレンダラーは、動きを自分で実装する必要がある（同上：「Custom avatar renderers remain responsible for their own movement」）。

### 4.5 キャラ素材の仕様と変換ツール

元記事の「元絵を用意して、口と目だけ差し替える」作り方は活かし、出力を SDK の形式に合わせる。

- **素材**: 64×64 の PNG。背景は透過（変換時に添字0の黒になる）。使う色は全フレーム合わせて31色以内（背景を含めて32色以内）。
- **フレーム**（最小構成の案）:
  - 待機 ×2（目を開けた／閉じた）
  - 口 ×3（閉／中／開）
  - 聞き取り ×1
  - 考え中 ×1
  - エラー ×1
  - 喜び ×1
- **`png2pixel.py` の処理**:
  1. PNG を読み込み、パレットを作る（32色を超えたらエラー）。
  2. 各フレームを `uint8_t` 添字の配列として C に出力する。
  3. `muse_pixel_render` の中で、`muse_pose_t` に応じてフレームを選び、上下の揺れを付ける。
- **確認**: SDK の `tools/muse/make_gifs.py` を使うと、実機なしで状態ごとの GIF を描画できる（`AVATAR_RECIPE.md`）。
  キャラは実機が届く前に作り込める。
- 64×64 の枠を 135 px 幅の画面に拡大して表示する。1ドットが約2 px になる。

## 5. 安全と運用のルール

- 書き込みの前に、純正のフラッシュ全体をバックアップする。SHA-256 と `verify-flash` の結果を記録する（元記事の手順2と同じ考え方）。
- バックアップには Wi-Fi やペアリングの情報が含まれうる。クラウドで同期されないローカルのフォルダに保存する。
- SDK トークン、Wi-Fi のパスワード、バックアップの bin はコミットしない（`.gitignore` で除外する）。
- キャラ素材は自作か、利用許諾のあるものに限る。既存の作品のキャラクターは使わない。

## 6. 作業計画（マイルストーン）

| # | 内容 | 実機 | 完了条件 |
|---|---|---|---|
| M1 | SDK 取得、ESP-IDF v6.0.3、StickS3 の標準構成でビルド | 不要 | アプリの bin ができる |
| M2 | `sdkconfig.hayato` と CJK を追加してビルド | 不要 | アプリ領域（0x3E0000）に収まる。収まらなければ Noto 版を試すか、構成を見直す |
| M3 | 変換ツールと仮キャラを作り、`make_gifs.py` でプレビュー | 不要 | 全状態の GIF が出る。描画時間の見積もり |
| M4 | 自作キャラの素材を入れ替えて、プレビューを詰める | 不要 | 本人がキャラを確認する |
| M5 | 実機の純正バックアップ、Muse の書き込み、ペアリング | **必要** | 押して話すと本体から日本語で返答がある |
| M6 | 自作キャラ版を書き込み、表示と動作を確認 | **必要** | 待機・聞き取り・考え中・返答中でキャラの動きが変わる。字幕が読める |
| M7 | 電池の持ち時間、携帯方法、追加機能の検討 | **必要** | 結果を README に記録する |

M1〜M4 はこの開発環境で進められる。M5 以降は実機と、本人の Muse アカウント・SDK トークンが要る。

## 7. 未確定事項・リスク

| 項目 | 内容 | 決め方 |
|---|---|---|
| CJK の容量 | 8 MB 構成のアプリ領域に収まるか | M2 のビルド |
| 漢字の範囲 | Noto 版（GB2312）で日本語の漢字がどこまで出るか | M2 以降、実際の字幕で確かめる |
| 小画面のレイアウト | キャラと字幕帯2行が 135×240 に収まり、読めるか | M6 の実機確認 |
| 電池容量 | 販売ページに 200 mAh と 250 mAh の両方の記載がある | 実機かメーカー資料で確かめる |
| 電池駆動時の音量 | 販売ページに、電池駆動時はスピーカー音量を 75% 以下にするよう推奨とある | M7 |
| SDK の更新 | SDK は頻繁に更新されている | commit を固定し、更新する時はビルドから確かめ直す |
