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
.\tools\build.ps1                               # ファーム。-Cjk unifont|noto|none、-StockAvatar、-NoOverlay
.\tools\flash.ps1 -Port COM4                     # 書き込み。初回は -Backup、-Monitor でログ表示
.\tools\send_token.ps1 -Port COM4                # SDK トークンをシリアルで本体へ（入力は表示されない）
```

M5StickS3 に初めて書き込むとき（工場出荷の UiFlow2 から）:

1. USB でつなぐと、UiFlow2 の COM ポートが出る（`VID_303A&PID_832B`）。
2. `.\.venv\Scripts\mpremote.exe connect COMx resume run tools\sticks3_usb_serial.py` を実行する。応答は止まるが、それで正常。UiFlow2 が起動中で REPL に入れないときは、`Ctrl+C` で割り込み、`Ctrl+B` で通常の REPL に戻してから実行する。
3. 電源は切らずに USB を抜き差しする。USB JTAG/serial のポートが出る（`VID_303A&PID_1001`）。
4. `.\tools\flash.ps1 -Port COMy -Backup` を実行する。純正フラッシュを `%LOCALAPPDATA%\muse-gadgets\backups` に保存し、SHA-256 を表示してから、Muse を書き込む。
5. `.\tools\send_token.ps1 -Port COMy` を実行し、iPhone の Muse アプリでペアリングする（Settings → Devices → Allow community devices）。

使い方（ライブ通話、`docs/DESIGN.md` §3.2.1）:

- **話す:** 正面のボタンを押している間に話し、離すと Muse が声で答える。最初に押した瞬間に通話が始まる。
- **切る:** 側面のボタンを押すと、通話が切れる。45 秒黙っていても切れる。
- **パッチ:** この動きは SDK へのパッチ `patches/0001-sticks3-push-to-talk-calls.patch` で足している。`tools/sdk.ps1` が自動で当てる。

- テストとプレビューで使う C コンパイラは `$env:CC`、なければ `cc` → `gcc` → `clang` の順に探す。Windows では `tools/compat/win_compat.h` を自動で読み込み、SDK のプレビュー用プログラムを MinGW でコンパイルできるようにしている。
- SDK とビルド結果は `%LOCALAPPDATA%\hayato-gadget\` に置く（`muse-gadget-sdk\` と `build-sticks3-*\`）。ウイルスバスターのフォルダシールドなど、「ドキュメント」を守るセキュリティソフトが、ドキュメント配下でのコンパイラの書き込みを止めるため。場所は `HAYATO_SDK_DIR` と `HAYATO_BUILD_ROOT`（または `build.ps1 -BuildRoot`）で変えられる。
- ビルドは、設定（overlay の一覧と中身）が前回と同じなら、変わったファイルだけを作り直す（数秒〜数分）。設定が変わったときだけ `sdkconfig` を作り直して、全体をビルドする（約 6 分）。判定には、ビルドフォルダの `hayato-overlays.sha256` を使う。
- 自分の絵は `avatar\local\`（Git の管理外）に置く。`avatar\local\art.json` があれば、プレビューとビルドは仮キャラの代わりにそれを使う。
- SDK トークンは `$HOME\.config\muse-gadgets\sdkconfig.sdk_token` に置くとビルドに入る。置かずにビルドした場合は、書き込み後にシリアルから `>sdk_token=mgst_…` で設定できる（SDK README の Build）。トークンの値はこのリポジトリに入れない。

Linux / macOS / Git Bash では、同じ処理を `tools/sdk.sh`、`tools/preview.sh`、`tools/build.sh`（`IDF_PATH` が必要）で行える。

## ライセンス

このリポジトリのコードと文書は [MIT License](LICENSE) で公開する。次のものは MIT の対象外。

- `patches/*.patch`：Muse Gadget SDK（Apache License 2.0）のファイルを書き換えるパッチ。パッチと、パッチを当てた SDK のファイルは Apache License 2.0 のまま。
- Muse Gadget SDK 本体と ESP-IDF：`tools/sdk.ps1` / `sdk.sh` と `setup.ps1` がダウンロードする。それぞれのライセンスに従う。
- `avatar\local\` の自分の絵：Git の管理外なので、配布しない。
