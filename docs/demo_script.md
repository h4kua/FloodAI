# deFlood.ai demo script (3 minutes)

For the final-project presentation on 22 December 2026. Open both tabs before you start:

- Tab A, live: https://deflood.vercel.app/ (switch to EN with the "EN" button if the class should see English)
- Tab B, replay: https://deflood.vercel.app/?replay=2026-12-13

Check `https://floodai-8eclra.fly.dev/readyz` shortly before the talk. It should say `"status":"ready"` and
`"daily_model":"ok"`. If it does not, use the fallback below from the start.

## 0:00 to 0:30, the live status (tab A)

Click: nothing yet, point at the status card.

Say: "This is Jakarta right now. The site reads 20 official river posts from the city water agency every 15
minutes, plus satellite rain and BMKG warnings, and turns them into one word: Low, Medium, High or Very high.
The time under the title is when the data came in."

## 0:30 to 1:15, why this status (tab A)

Click: "See details" under the map. The "AI analysis" tab opens first; scroll to "Where this status comes from".

Say: "First the fixed safety rules: is any post at Siaga 1, is a high post rising fast, is there a severe BMKG
warning? If none fires, a small learned model combines the rain and the posts into one chance. The bar shows
where each level starts. The note under it says this chance is an estimate and is not calibrated: on the test
years it was off by about 8 percentage points on average. We show that on purpose."

## 1:15 to 2:15, a real flood, replayed (tab B)

Click: switch to tab B. Point at the "Replay data, not live data" banner at the top.

Say: "This is the stored snapshot of 13 December, 15:58 WIB, played back through the same code. Two posts on
Kali Krukut reached Siaga 1, so the safety rule set Very high on its own, from 14:28 WIB. BPBD later reported
32 RT flooded in South Jakarta. The first news came at about 16:00, so the site was ahead of the news, but BPBD
says the water started rising at 13:50, so it was about 40 minutes late for the first homes."

## 2:15 to 3:00, the honest record (tab A)

Click: "History" in the top bar. Click the tile for 13 December, then scroll to "Was the site right?".

Say: "Every 15-minute decision is logged. Here we check the site against flood reports in the news. It caught
the floods of 1 and 13 December, but it also showed Very high on seven days in December with no reported flood,
all from one upstream post. That false-alarm problem is the main thing we would fix next."

## Fallback when live data is down

Signs: tab A shows "Failed to load data", or a yellow "data came in ... ago" banner.

1. Say: "The live server is not answering, so I will show a stored snapshot instead."
2. Click "Play sample data (13 Dec replay)" on the error screen, or go to tab B.
3. Do 1:15 to 2:15 as written. Skip the History step: it needs the live API.
4. Say what the live page would have shown, and point to the slide with the History screenshot.

Run the site locally if the internet is down (no API needed for the replay):

```powershell
cd "D:\FloodAI - Copy\frontend"; npm run dev
```

Then open http://localhost:3000/?replay=2026-12-13.

To rebuild the replay file from another stored snapshot (needs `.env`; reads Supabase, writes nothing there):

```powershell
.venv\Scripts\python.exe scripts\build_demo_replay.py --at 2026-12-13T08:58 --name 2026-12-13
```
