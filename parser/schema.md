# Stats JSON schema (version 1)

The one file the Python parser outputs and the website reads.

- TypeScript version: `web/src/lib/stats.ts`. Change both together.
- Full fake example: `sample/stats.sample.json`, written by `sample/make_sample_stats.py`.

## Ground rules

1. **Numbers and labels only.** The single exception is `funniestMessage.text`.
2. **Filter first.** Excluded people and blocked keywords are removed before anything is counted, including an excluded person's texts in group chats. The file never lists who or what was excluded.
3. **A "text" is a real message** (`associated_message_type` 0 and `item_type` 0). Reactions are not texts, and neither are system rows such as group renames. A reaction that was later removed does not count.
4. **Names appear once**, in `people` and `groups`. Everything else uses ids such as `p1` or `g1`, so a rename is one edit and Claude can be sent labels instead of names. `me` is reserved for the user and is not listed in `people`.
5. **Times are local.** Days are `YYYY-MM-DD`. Moments are `YYYY-MM-DDTHH:MM`.
6. **Lists are sorted best first.** Break ties by id so results are repeatable.
7. **Missing data:** lists are `[]`, totals are `0`, single winners are `null`. Every key is always present.

## Setup sections

| Key | Contents |
|---|---|
| `schemaVersion` | `1` |
| `isSample` | `true` only for fake data |
| `coverage.texts` | `from` and `to`: first and last day in the chosen range that the text data covers |
| `coverage.calls` | Same for calls, or `null` with no call history. Often starts much later than texts |
| `rules` | The adjustable numbers listed below |
| `people[]` | `id`, `name`. Unmatched contacts use the raw number as the name |
| `groups[]` | `id`, `name`, `memberCount` (includes the user). Unnamed chats need a made-up label, such as member names |

### `rules`

| Key | Default | Meaning |
|---|---|---|
| `nightStartHour`, `nightEndHour` | 1, 4 | 2AM Club window. The end is not included, so 1:00 to 3:59 |
| `threadMaxGapMinutes` | 60 | A longer silence ends a text thread |
| `minRepliesForReplyTime` | 20 | Fewer replies than this and a person is not ranked on speed |
| `minTextsForFunnyRatio` | 200 | Fewer texts than this in a group and `funnyPerText` is `null` |
| `funnyReactionWeight`, `laughReplyWeight` | 1.0, 1.0 | Used in `combinedScore` |

## Slide sections

| Slide | Key | Contents |
|---|---|---|
| 1 Press Start, 2 Loading | none | No stats needed |
| 3 Year overview | `yearOverview` | `texts`: `total`, `sent`, `received`, `blue` (iMessage), `green` (SMS and RCS). `calls`: `count`, `minutes` |
| 4 Busiest day | `dailyTexts[]` | `date`, `count` for every covered day, zeros included, oldest first |
| 5 Most texted | `mostTexted[]` | Top 10: `personId`, `sent`, `received`. One-on-one chats only |
| 5b Most texted groups | `mostTextedGroups[]` | Top 10: `groupId`, `sent` (by you), `received` (from everyone else) |
| 6 Most called | `mostCalled[]` | Top 10: `personId`, `outgoing`, `incoming`, `minutes`. Phone calls only |
| 7 Most FaceTimes | `mostFaceTimed[]` | Top 10: `personId`, `videoCalls`, `audioCalls`, `minutes` |
| 8 Longest call | `longestCall` | `personId`, `startedAt`, `seconds`, `kind`, `outgoing` |
| 9 Longest text thread | `longestThread` | `personId`, `startedAt`, `endedAt`, `texts` |
| 10 Firsts | `firstText`, `firstCall` | `personId`, `at`, `outgoing`; calls also have `kind` |
| 11 2AM Club | `twoAmClub` | Four lists of up to 10 (`personId`, `count`): `theyCall`, `youCall`, `theyText`, `youText` |
| 12 Reply speed | `replyTimes` | Two lists of up to 5 (`personId`, `medianSeconds`, `replies`): `fastest`, `leftOnRead` |
| 13 Streak | `streaks[]` | Up to 5: `personId`, `days`, `from`, `to`. Longest streak per person |
| 14 TikTok champion | `tiktokSenders[]` | Top 10: `personId`, `count`. Can include `me` |
| 15, 16, 17 Funniest | `funnyByGroup[]` | Per `groupId`, a `people` table (columns below). Can include `me` |
| 18 Funniest message | `funniestMessage` | `text`, `personId`, `groupId` (`null` if one-on-one), `sentAt`, `funnyReactions` |
| 19 Personality title | `textingStyle` | Numbers about the user (below) |
| 20 Recap card | none | Reuses the sections above, never `funniestMessage` |

`kind` is `phone`, `facetimeVideo` or `facetimeAudio`.

### `funnyByGroup[].people[]`

One table feeds three slides. The parser sorts by `funnyReactions`; the website re-sorts for slides 16 and 17.

| Column | Meaning | Slide |
|---|---|---|
| `texts` | Texts this person sent in the group | |
| `funnyReactions` | Funny reactions their texts received | 15 |
| `funnyPerText` | `funnyReactions / texts`, or `null` if too few texts | 16 |
| `laughReplies` | Texts with a laugh word credited to them | |
| `combinedScore` | `funnyReactions * funnyReactionWeight + laughReplies * laughReplyWeight` | 17 |

### `textingStyle`

`textsSentPerDay`, `groupChatShare`, `lateNightShare`, `weekendShare`, `busiestHour` (0 to 23), `medianReplySeconds`, `laughWordsPer100Texts`, `reactionsGiven`, `funnyReactionsReceived`.

Shares are 0 to 1 and describe texts the user sent. Late night uses the 2AM Club window.

## Counting rules

Confirmed by Jazelle:

- `mostTexted` counts one-on-one chats only. Groups get their own list.
- **Streak day:** both people sent at least one text that day.
- **Left on read:** the slowest median reply time to you. Read receipts are not used.
- **Laugh reply:** a text with a laugh word is credited to the most recent earlier sender in that group who is someone else. Used only in `combinedScore` (slide 17).
- **Slide 15 uses reactions only:** `funnyReactions` counts "laughed at" tapbacks and the funny emoji reactions, never laugh words. Slide 16 uses the same count.

Proposed defaults, to confirm while writing the metrics:

- **Connected call:** `ZDURATION` above 0. Do not rely on `ZANSWERED`, which may be 0 for outgoing calls that did connect.
- **Calls:** totals, rankings, `longestCall` and `firstCall` use connected calls only. Rankings go by number of calls. The 2AM call lists also count missed calls.
- **Call minutes:** add up the seconds first, then divide by 60 and round once.
- **Hidden callers** (no address) count in the `yearOverview` totals but never appear in a ranking.
- **2AM texts, reply times, threads, streaks, first text:** one-on-one chats only.
- **Thread:** back-and-forth with no gap over `threadMaxGapMinutes`. Longest means most texts.
- **Reply time:** measured from the last text in your run of texts to their first text back.
- **TikTok:** number of links sent, in any chat.
- **Funniest message:** most funny reactions in any chat. Ties go to the earliest.

## Privacy

- `funniestMessage` is shown on tap, on the user's own screen. Remove it before any image export, share, log, or Claude request.
- `people` and `groups` contain real names. Send Claude labels like "Friend A" instead.
- Claude's results are not in this file. The website keeps them separately.
