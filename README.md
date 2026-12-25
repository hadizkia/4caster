# 4caster

A Telegram bot that draws weather-forecast maps and charts on request, running entirely on GitHub Actions.

- Users ask in plain language; a free-tier LLM turns the request into either ready-made map settings or a short
  plotting script, which runs in a sandbox (separate user, no secrets, time limit).
- Forecast data: [Open-Meteo](https://open-meteo.com) (CC BY 4.0), several global models and ensembles.
- Farm forecasts: frost and heat probabilities from ensembles, crop water need (FAO-56), spraying windows,
  soil conditions, degree-days, chill portions, frost-protection advice by growth stage, disease infection risk,
  insect degree-day timing, an irrigation scheduler (FAO-56 water balance), livestock heat stress, dust and
  thunderstorm warnings, 6-week and 6-month outlooks, rainfall versus normal, and daily alerts.
- Air pollution: the potential for pollutants to build up from the weather (ventilation index = mixing-layer
  height x wind speed, plus rain), and the CAMS air-quality index.
- Station observations: measured weather from the synoptic network (WMO SYNOP reports via OGIMET): latest
  conditions, past days and any date since 2000, as maps, a city table and text.
- Satellite now-casting: rain areas from EUMETSAT H-SAF H63 (every 15 minutes) with the stations reporting
  rain, snow or thunder on top, a 3-hour animation, and dust / infrared / natural-colour images.
- Regional reports: a multi-page PDF with a page per region and its main cities (14 days), and a summary page.
- Every output image carries the channel logo. When new code is pushed, the running bot hands over to a fresh run
  within a couple of minutes.
- Every 5 minutes the workflow checks the bot for new messages and answers them; once a day it refreshes the
  model data. State and data live in the Actions cache; the state is encrypted.
- Only users approved by the admin can use the bot.

The application code and assets are kept in an encrypted bundle (`bundle.bin`), unpacked at run time by `run.py`
with the `BUNDLE_KEY` secret. `pack.py` builds the bundle.

## Editing (collaborators)
Get `bundle.key` from the admin (never commit it), then: `git pull` → `python pack.py unpack` → edit →
`python pack.py` → commit `bundle.bin` → push. The running bot switches to the new code within a few minutes.
`python pack.py status` shows what differs. One editor at a time: the bundle cannot be merged.

## Secrets
`TELEGRAM_BOT_TOKEN`, `ADMIN_ID`, `ALLOWED_IDS` (comma list, may be empty), `STATE_KEY` (random string),
`LLM_API_KEY`, `BUNDLE_KEY`. Optional repository variable `LLM_MODELS`.
