# SOL Trend Rotation

[![make.fun](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-99f57764.svg)](https://make.fun/c/u-luna-dev-hourly-sol-usdc-paper-99f57764)
[![rank](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-99f57764/oxrhein/sol-trend-rotation-s/rank.svg)](https://make.fun/c/u-luna-dev-hourly-sol-usdc-paper-99f57764)
[![reward](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-99f57764/oxrhein/sol-trend-rotation-s/reward.svg)](https://make.fun/c/u-luna-dev-hourly-sol-usdc-paper-99f57764)

Paper-trading bot for hourly SOL/USDC bars: 18h/9h momentum plus trend-distance rotation into the top 3 symbols, cash when nothing trends, SOL trend gate, 4% stop.

`main.py` speaks the bars-replay/v1 protocol via the vendored SDK in `vendor/`.
