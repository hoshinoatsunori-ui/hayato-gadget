# hayato-gadget

Muse Gadget SDK を使った、家で使うAIキャラ端末（M5Stack M5StickS3 版）。

ボタンを押しながら話しかけると、本体のスピーカーから日本語で返事があり、画面の自作キャラが状態に合わせて動く。

- 設計書: [docs/DESIGN.md](docs/DESIGN.md)
- キャラの描き方と差し替え: [avatar/README.md](avatar/README.md)

## 状態（2026-12-20）

| マイルストーン | 結果 |
|---|---|
| M1 標準構成＋日本語フォントのビルド | 成功。既定キャラ、Unifont で 3,608,576 B（アプリ領域 0x3E0000 の 88%）。SDK トークンなし |
| M2 変換ツールとプレビュー | 成功。テスト 23 件が通る。仮キャラで全状態の GIF が出る |
| M3 自作キャラ入りのビルド | 成功。仮キャラで 3,674,112 B（90%）。`Custom avatar:` を確認 |
| M4 本人のキャラに差し替え | 絵の到着待ち |
| M5 実機での確認 | 実機待ち（未検証） |

## 使い方

```sh
pip install -r requirements-dev.txt       # Pillow, pytest
source tools/sdk.sh && python3 -m pytest tests -q   # SDK を固定 commit で取得してからテスト
tools/preview.sh                          # avatar/preview/ に状態ごとの GIF
IDF_PATH=<esp-idf v6.0.3> tools/build.sh  # ファーム。--cjk unifont|noto|none、--stock-avatar
```

ESP-IDF v6.0.3 のインストール時に Espressif のサーバーへ届かない場合は、
`IDF_PYTHON_CHECK_CONSTRAINTS=no` を付けると、Python の依存制約ファイルの取得を省略できる。

SDK トークンは `~/.config/muse-gadgets/sdkconfig.sdk_token` に置くとビルドに入る。
置かずにビルドした場合は、書き込み後にシリアルから `>sdk_token=mgst_…` で設定できる（SDK README の Build）。
トークンの値はこのリポジトリに入れない。
