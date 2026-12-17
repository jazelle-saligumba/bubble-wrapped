# Bubble Wrapped

A Spotify-Wrapped-style, swipeable year-in-review for iMessage, FaceTime and phone call data. Desktop-first. Built by Jazelle (data scientist) as a portfolio piece, used by her and 1-2 friends. Repo: jazellesaligumba/bubble-wrapped

Working style: 50/50. Jazelle owns the Python metric logic. The AI drafts the frontend and explains each piece in plain language as it goes. Make one small change at a time, tell me what to run to check it, and never touch real data.

## Hard privacy rules (never break these)

1. Everything runs in the user's browser. Nothing is uploaded to a server. No database in v1.
2. NEVER read, open, print, log, or index files in `data/` (real chat.db, CallHistory.storedata, contacts.vcf). Develop only against `sample/` fake data.
3. No message text is stored or shown anywhere, with ONE exception: the single "funniest message", revealed on tap, on the user's own screen only. It is excluded from image exports and anything shared.
4. The parser may read message text in memory only to count things (TikTok links, laugh words). It keeps counts and discards the text.
5. Excluded people and blocked keywords are removed BEFORE any stats are computed.
6. Claude API: only aggregate numbers and labels like "Friend A", never message text. Exception: an opt-in toggle (off by default) that sends the top ~20 most-reacted messages for humor judgement, behind a consent screen showing exactly what will be sent, with names replaced by labels.
7. Provide "clear my data" (wipes browser memory) and a privacy page.

## Tech stack

- Frontend: Next.js (TypeScript), Tailwind CSS, Framer Motion
- Data engine: Python running in the browser via Pyodide (fallback: TypeScript + sql.js if too slow)
- AI captions: Claude API behind one tiny serverless route that hides the API key
- Hosting: Vercel free tier (budget under $5/month)
- Later, only if blends get built: Supabase

## Input

Drag-and-drop: `chat.db` (plus `chat.db-wal`), `CallHistory.storedata`, and a contacts `.vcf`. The user picks a date range (default: calendar 2026), people to exclude, and blocked keywords on the Press Start screen.

## Verified facts about the data (from real exploration, do not re-derive)

- Message dates: nanoseconds since 2001-01-01. Unix seconds = date/1e9 + 978307200. Display in local time. To filter "2026", compute local midnight Jan 1 with a UTC conversion, as a CAST to INTEGER (comparing a number to strftime text silently returns zero rows).
- ~87% of message text is NOT in `message.text`; it is in the binary `attributedBody` field. Decoder: find b"NSString", skip 5 bytes, read length (0x81 = 2-byte LE, 0x82 = 4-byte LE, else 1 byte), then UTF-8 decode. Tested: 100% decoded, 32 garbled (ignore), ~3,100 attachment-only messages (single placeholder character).
- `associated_message_type`: 0 = real message; 2000 love, 2001 like, 2002 dislike, 2003 laughed at, 2004 emphasized, 2005 question, 2006 custom emoji reaction (emoji in `associated_message_emoji`); 3000-3006 = a reaction later removed (cancel it against the original).
- Reactions link to their target via `associated_message_guid` with a prefix like `p:0/` or `bp:` that must be stripped. 100% of reactions resolved to a target message.
- "Funny" reaction = tapback 2003 OR custom emoji in {😂, 🤣, 😭, 💀, 😹, 😆}. All weighted equally (1.0). Keep this as one editable set.
- Laugh words: ha-ha runs, "lol", "lmao/lmfao", "rofl", plus 😂🤣💀😭.
- Service: iMessage = blue bubbles; SMS and RCS = green bubbles.
- Group chat = a chat with more than one handle. In group chats, the sender of a received message is `message.handle_id`. More than half of messages are in group chats.
- Call history (`ZCALLRECORD`): ZDATE (seconds since 2001), ZDURATION, ZORIGINATED (1 = outgoing), ZANSWERED, ZCALLTYPE: 1 = phone, 8 = FaceTime video, 16 = FaceTime audio.
- COVERAGE: calls only go back to Sep 5, 2026; texts go back years. Every slide shows a coverage sticker (e.g. "Calls since Sep 5"). Never imply a stat covers a period the data does not.
- Contacts: match the last 10 digits of phone numbers and lowercase emails against the .vcf. About 97% of received messages resolved to names, so unmatched handles are mostly businesses; show the raw number for those. Include a rename/merge step in the UI.

## Slides (20, desktop-first)

1. Press Start (date range, exclusions, blocked keywords, AI opt-in toggle)
2. Loading screen
3. Year overview (total texts, call minutes)
4. Busiest day (calendar heatmap)
5. Most texted (one-on-one chats only)
   - 5b. Most texted group chats
6. Most called
7. Most FaceTimes
8. Longest call
9. Longest text thread
10. First text and first call of the year
11. 2AM Club (ONE slide, four tabs: who calls you, who you call, who texts you, who you text; 2AM = 1:00 to 3:59 AM local time, configurable)
12. Fastest replier and left-on-read champion (median reply time)
13. Longest daily texting streak
14. TikTok link champion
15. Funniest by reactions (group chat picker)
16. Funniest per-text ratio (funny reactions received / messages sent)
17. Funniest by combined score (reactions + laugh words weighted highest; Claude judgement only if opted in)
18. Funniest message of the year (tap to reveal, the only message text anywhere)
19. Texting personality title (Claude, from numbers only)
20. Recap card with image export

Bench (optional swaps): double-text king, hype person, photo dealer, comeback friend, who carries the convo, emoji MVP.

Nice-to-have, later: blends between two people (both must consent; only aggregate stats shared).

## Design direction

Name: Bubble Wrapped. iMessage-bubble themed, Y2K and old-internet aesthetic, Spotify-Wrapped-ish energy, 10-15 min total feel.

- Palette: sky blue, aqua, lime/chartreuse, butter yellow, hot pink/magenta accents; periwinkle-to-mint grain gradients; glossy translucent soap-bubble glass; film grain overlay.
- Whole app lives inside a fake retro desktop window (title bar, minimize/close).
- "PRESS START" pixel-style intro with chunky beveled buttons.
- Media-player controls (previous / play / next) for navigating slides; progress bar.
- Slides built from chat bubbles: blue (you), green (SMS/RCS), gray (them).
- iMessage touches: typing indicator before reveals, tapback badges popping onto bubbles, "Delivered / Read" receipts.
- Details: glitter-star and heart stickers (draggable), pixel mascot, marquee text, visitor counter.
- Use ORIGINAL art only. The reference images are mood boards; do not copy copyrighted artwork, logos, or characters.
- Tone: playful and wholesome, hype copy like Spotify Wrapped.

## Project structure

```
bubble-wrapped/
  PROJECT.md
  parser/            Python engine (core.py, metrics.py, tests/)
  sample/            FAKE data generator + fake chat.db and contacts (public demo mode)
  web/               Next.js app
  data/              REAL data. Gitignored AND cursor-ignored. Never read.
```

The contract between engine and website is one stats JSON file (schema to be defined first, shared by sample data, parser, and UI).

## Build order (about one week)

1. Scaffold repo, stats JSON schema, fake sample database
2. Python parser + metrics, tested against the fake data
3. UI shell: theme, window chrome, slide engine, mock stats JSON
4. Slides 1-11 with real flow: drag-and-drop, date range, exclusions
5. Group chat picker, funny metrics, Claude caption route
6. Polish, demo mode, image export, deploy to Vercel
7. Test with friends; write the portfolio case study (privacy-by-design story)
