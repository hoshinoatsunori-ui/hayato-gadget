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

## 使い方（Windows / PowerShell）

初回だけ、開発環境を整える。winget で Python 3.13・gcc（WinLibs）・ESP-IDF v6.0.3（EIM で `C:\Espressif`）を入れ、`.venv` と SDK を用意する。何度実行してもよい。

```powershell
.\tools\setup.ps1 -Install      # 足りないものを入れる（-Install なしなら確認だけ）
```

普段の作業:

```powershell
. .\tools\sdk.ps1                               # SDK を固定 commit で取得し、$env:MUSE_SDK を設定
.\.venv\Scripts\python.exe -m pytest tests -q   # 変換ツールとレンダラーのテスト
.\tools\preview.ps1                             # avatar\preview\ に状態ごとの GIF
.\tools\build.ps1                               # ファーム。-Cjk unifont|noto|none、-StockAvatar
```

- テストとプレビューで使う C コンパイラは `$env:CC`、なければ `cc` → `gcc` → `clang` の順に探す。Windows では `tools/compat/win_compat.h` を自動で読み込み、SDK のプレビュー用プログラムを MinGW でコンパイルできるようにしている。
- SDK とビルド結果は `%LOCALAPPDATA%\hayato-gadget\` に置く（`muse-gadget-sdk\` と `build-sticks3-*\`）。ウイルスバスターのフォルダシールドなど、「ドキュメント」を守るセキュリティソフトが、ドキュメント配下でのコンパイラの書き込みを止めるため。場所は `HAYATO_SDK_DIR` と `HAYATO_BUILD_ROOT`（または `build.ps1 -BuildRoot`）で変えられる。
- 自分の絵は `avatar\local\`（Git の管理外）に置く。`avatar\local\art.json` があれば、プレビューとビルドは仮キャラの代わりにそれを使う。
- SDK トークンは `$HOME\.config\muse-gadgets\sdkconfig.sdk_token` に置くとビルドに入る。置かずにビルドした場合は、書き込み後にシリアルから `>sdk_token=mgst_…` で設定できる（SDK README の Build）。トークンの値はこのリポジトリに入れない。

Linux / macOS / Git Bash では、同じ処理を `tools/sdk.sh`、`tools/preview.sh`、`tools/build.sh`（`IDF_PATH` が必要）で行える。
