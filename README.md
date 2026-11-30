# Profit isn't cash · IAS 7 × Lufthansa

Interactive presentation for the course *Accounting for Finance* (Frankfurt UAS, winter term 2026/27): IAS 7 *Statement of Cash Flows*, explained with Lufthansa's cash flows in the COVID-19 crisis. Built with Streamlit.

- **App:** https://ias7-lufthansa.streamlit.app
- **Voting page for the audience:** https://ias7-lufthansa.streamlit.app/?vote (the QR code on slide 3 opens it)

## What's inside
- 15 slides: departure-board intro, IAS 7 basics, a classification game, Lufthansa's 2020 cash flow bridge, the Mini Air exercise, 2019–2022 and the takeaways.
- **Live poll on slide 3:** the audience scans the QR code and taps A, B, C or D. The bars on the slide update within a second. There is no login and no name: the app only keeps the tapped letter, in memory, until it restarts. Each phone counts once, and changing the answer moves the vote.
- **Live calculator on slide 9:** change a Mini Air number and the operating cash flow and chart update.
- All figures come from the Lufthansa Group annual reports 2020–2022 (page references on every slide) and the text of IAS 7 as adopted in the EU (Regulation (EU) 2023/1803).

## Controls
| Key | Action |
|---|---|
| → / PageDown / Space | next step (clickers send PageDown) |
| ← / PageUp | previous step |
| 1 – 4 | slide 3: add a hand vote (people without a phone) |
| 0 | slide 3: reset the poll (phones and hands) |
| `?slide=8` in the URL | open a slide directly |
| sidebar (top-left arrow) | speaker notes, poll reset, jump to any slide |

Press one key at a time: every click reloads the page for a moment, and presses made while it reloads are ignored.

## Before presenting
1. Open the app about 5 minutes early. Free Streamlit apps go to sleep when nobody uses them and take a minute to wake up.
2. If you tried the poll yourself, press **0** on slide 3 once, so test votes don't count.
3. The audience needs mobile data or Wi-Fi on their phones. Without it, count hands with keys 1–4.

## Run it on your own computer
```bash
pip install -r requirements.txt
streamlit run app.py
```
Phones can't reach a copy running on your computer, so the live poll only works in the online app.

Presentation by Leon Ye.
