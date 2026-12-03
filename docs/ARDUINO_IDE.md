# Arduino IDEで開く・書き込む

## ボードの準備

対象は **Raspberry Pi Pico 2 W** です。Raspberry Pi Zero 2 WやPico Wとは別のボードです。

Arduino IDEの「設定 → 追加のボードマネージャのURL」に次を追加します。

```text
https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json
```

ボードマネージャからEarle F. Philhower版のArduino-Picoをインストールし、`Raspberry Pi Pico 2 W`を選択します。収録時の確認対象コアは **6.4.0** です。Servoを使う旧版では、このコアに同梱された`Servo.h`を使います。現行版はServoを使いません。Arduino Mbed系の別コアとの互換性は確認していません。

## 開くスケッチ

| 構成 | 開くファイル | 備考 |
|---|---|---|
| 現行・サーボなし | [BBM_Rev4_Control.ino](../firmware/BBM_Rev4_Control/BBM_Rev4_Control.ino) | `hardware/rev4_1`に対応 |
| 旧・サーボ付き任意組み合わせ | [BBM_Custom_Control.ino](../archive/firmware/servo_custom/BBM_Custom_Control/BBM_Custom_Control.ino) | 旧5 V構成に対応 |
| 旧・全機器一括 | [BBM_AllTogether.ino](../archive/firmware/all_together/BBM_AllTogether/BBM_AllTogether.ino) | 手持ち3AA版。現行回路用ではない |
| ユーザー提供の実行ソース | [BBM_Rev4_UserSnapshot.ino](../archive/firmware/user_snapshot/BBM_Rev4_UserSnapshot/BBM_Rev4_UserSnapshot.ino) | 元のヘッダーはAHCT125/Rev4.0表記。履歴保存用 |

各スケッチは独立しています。複数の`.ino`を1つのスケッチフォルダーへまとめないでください。`tests/Arduino.h`などはPC上の試験用スタブであり、Arduino IDEのライブラリへコピーしません。

## 書き込みと操作

1. 電池側を切り、SW2を開きます。PicoをUSBでPCに接続します。
2. 上表のスケッチを開き、ボードと対象ポートを選びます。以前の環境はCOM5でしたが、接続先はPCごとに変わります。
3. 検証・書き込みを行います。通常の書き込みができない場合はBOOTSELで接続する手順を確認します。
4. シリアルモニターを115200 bps、LFまたはCRLFにします。半角・小文字のコマンドを1行ずつ送ります。
5. 最初は `status` と `help` でプログラムと設定を確認します。

現行版の主なコマンドは次のとおりです。

| コマンド | 意味 |
|---|---|
| `status` | 現在の設定を表示 |
| `help` | コマンド一覧 |
| `stop` | 全出力の停止指令 |
| `run m1` / `run m2` | 対応するモーターだけに指令 |
| `run m1 m2 led` | ヒーターを含まない組み合わせ |
| `m1 90` | M1の次回指令を正方向90%に設定 |
| `pwm 1000` | 次回のモーターPWM周波数を設定 |

現行の実機はモーター不動作を調査中です。上表の操作で回転することは未確認です。`run all`はヒーターを含むため、動作確認の最初のコマンドにはしません。

## 配布済みUF2

`firmware/BBM_Rev4_Control.uf2`と`archive/firmware/`のUF2は以前配布したバイナリの原本です。今回の整理のために新しい挙動へ変更したバイナリではありません。どのハードウェア向けかは[版の対応表](VERSIONS.md)を参照してください。

## CLIで再確認する場合

Arduino CLIと対象コアを導入済みの環境では、リポジトリのルートで実行します。

```sh
arduino-cli compile --fqbn rp2040:rp2040:rpipico2w --warnings all firmware/BBM_Rev4_Control
```

このコマンドはコンパイルだけを行い、接続した機器への書き込みは行いません。
