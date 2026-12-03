# 2026-12-03 モーター不動作の実機記録

## 構成と報告

Pico 2 W、DRV8874×2、Pololu #3202×2、単3アルカリ6本＋D36V50F5、サーボなし。回路図Rev4.1とファームウェアv2.0を使用。ユーザーは回路図どおりに接続したと報告。

新しい#3202は2台とも直結で回転。DRV8874経由の`run m1`では一定の音だけで回転せず。90%・1 kHzに設定しても同じ。`m1 -90`による逆方向試験でも音だけで回転しない。測定器なし。

## ユーザー提供ログ原文

```text
TIMEOUT: m1
STOP: user
QUEUED: m1; 100 ms coast + 2 ms wake.
CMD_RUN: m1 | M1=90% M2=0% HEAT_GPIO9=LOW. Actual motion/heat is not measured.
TIMEOUT: m1
STOP: user
STATE=IDLE select=m1,m2,led active_commands=none queued=none
M1=90% invert=0 time=1000 ms | M2=100% invert=0 time=3000 ms | PWM=1000 Hz
LED=on time=2500 ms | HEATER configured=enabled GPIO9=LOW time=3000 ms armed=0 rest=0 ms
Limits: heater=5000 ms, arm=10000 ms, rest=1000 ms, watchdog=2000 ms | dropped_logs=0
Commands only: voltage/current/temperature/SW2/fault/actual motion are NOT measured.
```

Arduino IDEの表示：Raspberry Pi Pico 2W、COM5。ポート名はこのPCでの値。

## 解釈の限界

指令の処理と設定値は確認できたが、端子電圧・電流・FAULT・実際の回転はコードで計測していない。ログだけでは原因を特定できない。逆方向試験の結果はユーザーの動作報告であり、その試験の別ログは未収録。
