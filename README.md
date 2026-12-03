# CanSat BBM — Pico 2 W・DRV8874・モーター・ヒーター

BBMの回路図、PDF、Arduinoプログラム、試験記録、電源選定資料を版ごとに整理したリポジトリです。

**状態：実機デバッグ中。2026-12-03の時点で、Pololu #3202は2台とも直結では回転する一方、DRV8874経由では正逆とも音だけで回りません。実機動作確認済みの完成設計ではありません。**

## 最初に開くファイル

| 用途 | ファイル |
|---|---|
| 現行プログラムをArduino IDEで開く | [BBM_Rev4_Control.ino](firmware/BBM_Rev4_Control/BBM_Rev4_Control.ino) |
| Arduino IDEの導入・書き込み手順 | [ARDUINO_IDE.md](docs/ARDUINO_IDE.md) |
| 現行KiCadプロジェクト | [BBM_Pololu_6AA_Heater.kicad_pro](hardware/rev4_1/BBM_Pololu_6AA_Heater.kicad_pro) |
| 現行回路図PDF | [BBM_Pololu_6AA_Heater.pdf](hardware/rev4_1/BBM_Pololu_6AA_Heater.pdf) |
| 配線・部品表・設計説明 | [回路README](hardware/rev4_1/README_JA.md) |
| コマンドの詳細 | [BBM_Rev4_Usage_JA.md](firmware/BBM_Rev4_Usage_JA.md) |
| 未解決事項と実機ログ | [KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md) |
| 版ごとの組み合わせ | [VERSIONS.md](docs/VERSIONS.md) |
| 収録した原本と不足分 | [資料目録](docs/inventory/README.md) |

## ディレクトリ

| ディレクトリ | 内容 |
|---|---|
| `hardware/rev4_1/` | 現行のKiCad一式、PDF・PNG・SVG、BOM、ピン表、接続検証、生成スクリプト |
| `firmware/` | 現行スケッチ、配布時UF2、操作説明、ホスト試験 |
| `docs/` | 導入手順、版の対応表、未解決事項、試験記録、資料目録 |
| `docs/power/` | 電池・電源の選定計算、調達案。以前の要件に基づく検討資料 |
| `archive/hardware/` | 統合初期版、手持ち3AA版、5 V・サーボ付き版 |
| `archive/firmware/` | 一括動作版、サーボ付きカスタム版、ユーザー提供スナップショット |
| `archive/releases/` | 過去に配布したZIP原本。内容を変更せず保存 |
| `archive/early_schematic/` | 初期の回路画像・SVG・描画スクリプト |
| `tools/` | 収録チェックと、過去の生成スクリプト |

現行回路は単3アルカリ6本から、DRV8874×2へ電池電源を供給し、D36V50F5でヒーター系の5 Vを作る構成です。マイコンはPico 2 W、走行モーターはPololu #3202×2、ヒーターのレベル変換は**SN74HCT245N**です。サーボ・エンコーダーは使いません。

**旧版と現行版の電源・GPIOを混ぜないでください。** 3AA版の回路にそのまま6本を接続する使い方はできません。3S LiPoの検討資料はありますが、現行BBMをそのまま3Sへ変更してよいという意味ではありません。

## Arduino IDEで開く

1. リポジトリ全体をダウンロードし、ZIPなら展開します。
2. `firmware/BBM_Rev4_Control/BBM_Rev4_Control.ino` を開きます。
3. Earle F. Philhower版Arduino-Picoの **Raspberry Pi Pico 2 W** を選びます。
4. 対象のポートを選び、書き込みます。
5. シリアルモニターを115200 bps、改行ありにして `status` または `help` を送ります。

すべての`.ino`は親フォルダーと同じ名前にそろえています。`.ino`だけを別の場所へ移さず、フォルダーごと扱ってください。

## 検証の範囲

回路のERC・ネットリスト確認、ホスト上のソフトウェア試験、Pico 2 W向けコンパイルと、実機での動作確認は別です。整理後の確認結果は [VALIDATION.md](docs/VALIDATION.md) に記録します。過去の`VERIFICATION`ファイルは当時の検証記録として残しています。

操作ログの`CMD_RUN`は指令が出たことを示し、電流が流れたことやモーターが回ったことを保証しません。`TIMEOUT`は設定時間の経過による停止です。

ニクロム線の試験では物理スイッチSW2を管理し、配線変更時にはUSBと電池を外してください。ソフトウェアのタイマーは温度監視や独立した電源遮断器ではありません。

## 原本と権利

取得できた原本はハッシュで照合し、旧ZIPもそのまま保存しています。一部の初期資料は取得エラーのため未収録で、[資料目録](docs/inventory/README.md) に名前を記載しています。このリポジトリの整理に伴う公開ライセンスの新規付与は行っていません。
