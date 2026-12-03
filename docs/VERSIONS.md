# 回路とプログラムの対応

| 区分 | 回路 | 対応するプログラム | 電源・負荷の違い |
|---|---|---|---|
| 現行 Rev4.1 | `hardware/rev4_1/` | `firmware/BBM_Rev4_Control/`、v2.0 | 6AA→DRV8874、6AA→D36V50F5→5 Vヒーター。Pololu #3202×2、HCT245N、サーボなし |
| 旧 5 V・USB版 | `archive/hardware/5v_usb/` | `archive/firmware/servo_custom/` | 6AA→D36V50F5→5 Vで旧モーター・サーボ。PicoはUSB |
| 旧 手持ち部品版 | `archive/hardware/stock_only/` | `archive/firmware/all_together/` | 動力3AA。電圧余裕不足の試験構成。サーボあり |
| 旧 統合初期版 | `archive/hardware/integrated/` | 専用ファームウェアはこの資料群では未確定 | 追加部品・試験用抵抗負荷を含む初期の統合回路 |
| ユーザー提供ソース | `archive/firmware/user_snapshot/` | `BBM_Rev4_UserSnapshot` | Rev4系v2.0の履歴。ヘッダーは旧バッファ名のまま |
| 初期の回路画像 | `archive/early_schematic/` | 対応は未確定 | 初期検討用。現行の配線資料として使わない |

アーカイブの並びは回路構成ごとの分類です。各ファイルの作成日時や版名がすべて連番で一意にそろっているわけではありません。

## 整理時の扱い

- 既存の`.ino`の動作ロジック、既存の回路図、部品値は今回変更していません。
- ユーザー提供のテキスト形式ソースを、Arduino IDEで開ける同名フォルダー・同名`.ino`へ収録しました。元の改行と内容を維持しています。
- 配布ZIPと単独PDFで内容が異なる場合は、取り出して読む場所には取得した単独PDFを配置し、配布ZIPは`archive/releases/`に原本のまま残しています。
- `.kicad_prl`、ロック、Pythonキャッシュ、開発用ツールチェーンなど、配布資料ではない一時ファイルは収録していません。
- 各KiCadプロジェクトの`BBM.kicad_sym`と`sym-lib-table`はプロジェクトと同じディレクトリに置いています。

## 重要な履歴上の注意

手持ち3AA版の説明にあるVREF–GNDの抵抗は、当時の電流制限設定です。現行Rev4.1ではVREFは外部未接続です。値だけを現行回路へ持ち込まないでください。

旧バッファのSN74AHCT125Nと現行のSN74HCT245Nはピン配置が異なります。現行版はHCT245Nの20ピン、DIR固定、/OE有効の構成です。
