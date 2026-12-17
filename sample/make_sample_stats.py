"""Write sample/stats.sample.json: FAKE stats in the shape of parser/schema.md.

Reads no input files. Run from the repo root:
    python3 sample/make_sample_stats.py
"""

import json
import random
from datetime import date, timedelta
from pathlib import Path

OUTPUT = Path(__file__).resolve().parent / "stats.sample.json"
FIRST_DAY, LAST_DAY = date(2026, 1, 1), date(2026, 12, 16)
CALLS_START = date(2026, 9, 5)
BIG_DAY = date(2026, 7, 18)

# A fixed seed means the same "random" numbers every run.
rng = random.Random(2026)

# id, made-up name, sent and received as a share of all texts (one-on-one only)
FRIENDS = [
    ("p1", "Pixel Pat", 0.048, 0.052),
    ("p2", "Disco Dana", 0.043, 0.038),
    ("p3", "Captain Glitter", 0.026, 0.035),
    ("p4", "Moss", 0.026, 0.024),
    ("p5", "Cousin Beep", 0.012, 0.026),
    ("p6", "Juniper Zap", 0.016, 0.015),
    ("p7", "Waffles", 0.011, 0.014),
    ("p8", "Sir Naps", 0.013, 0.007),
    ("p9", "Auntie Byte", 0.006, 0.010),
    ("p10", "Lucky Lou", 0.006, 0.005),
]

# id, made-up name, share of all texts, {member: share of that group's texts}
GROUPS = [
    ("g1", "Snack Council", 0.24,
     {"me": 0.28, "p1": 0.26, "p2": 0.22, "p4": 0.16, "p7": 0.08}),
    ("g2", "Karaoke Emergency", 0.13,
     {"me": 0.31, "p2": 0.34, "p3": 0.24, "p6": 0.11}),
    ("g3", "The Beep Family", 0.08,
     {"me": 0.18, "p5": 0.37, "p9": 0.45}),
    ("g4", "Trip That Never Happens", 0.05,
     {"me": 0.25, "p1": 0.30, "p3": 0.20, "p8": 0.15, "p10": 0.10}),
]

# Funny reactions and laugh replies per text, by person
HUMOR = {
    "me": (0.041, 0.030), "p1": (0.052, 0.034), "p2": (0.038, 0.041),
    "p3": (0.071, 0.048), "p4": (0.089, 0.052), "p5": (0.022, 0.015),
    "p6": (0.064, 0.020), "p7": (0.031, 0.060), "p8": (0.110, 0.045),
    "p9": (0.027, 0.019), "p10": (0.035, 0.028),
}

RULES = {
    "nightStartHour": 1,
    "nightEndHour": 4,
    "threadMaxGapMinutes": 60,
    "minRepliesForReplyTime": 20,
    "minTextsForFunnyRatio": 200,
    "funnyReactionWeight": 1.0,
    "laughReplyWeight": 1.0,
}


def make_daily():
    daily = []
    day = FIRST_DAY
    while day <= LAST_DAY:
        weekend_boost = 1.4 if day.weekday() >= 4 else 1.0
        summer_boost = 1.3 if day.month in (6, 7, 8) else 1.0
        count = int(rng.gammavariate(3, 25) * weekend_boost * summer_boost)
        if day == BIG_DAY:
            count = 612
        daily.append({"date": day.isoformat(), "count": count})
        day += timedelta(days=1)
    return daily


def make_funny(group_id, texts_by_person):
    people = []
    for person_id, texts in texts_by_person.items():
        reaction_rate, laugh_rate = HUMOR[person_id]
        reactions, laughs = round(texts * reaction_rate), round(texts * laugh_rate)
        enough = texts >= RULES["minTextsForFunnyRatio"]
        people.append({
            "personId": person_id,
            "texts": texts,
            "funnyReactions": reactions,
            "laughReplies": laughs,
            "funnyPerText": round(reactions / texts, 4) if enough else None,
            "combinedScore": reactions * RULES["funnyReactionWeight"]
            + laughs * RULES["laughReplyWeight"],
        })
    people.sort(key=lambda p: -p["funnyReactions"])
    return {"groupId": group_id, "people": people}


def counts(**by_person):
    return [{"personId": p, "count": n} for p, n in by_person.items()]


def replies(*rows):
    return [{"personId": p, "medianSeconds": s, "replies": n} for p, s, n in rows]


def make_stats():
    daily = make_daily()
    total = sum(d["count"] for d in daily)  # totals come from the daily counts

    most_texted = [
        {"personId": pid, "sent": round(total * s), "received": round(total * r)}
        for pid, _, s, r in FRIENDS
    ]
    most_texted.sort(key=lambda row: -(row["sent"] + row["received"]))

    groups, funny = [], []
    for group_id, _, share, members in GROUPS:
        texts = {pid: round(total * share * part) for pid, part in members.items()}
        sent = texts["me"]
        groups.append({"groupId": group_id, "sent": sent,
                       "received": sum(texts.values()) - sent})
        funny.append(make_funny(group_id, texts))

    group_sent = sum(g["sent"] for g in groups)
    # The last bit is texts to people outside the top 10.
    sent = sum(row["sent"] for row in most_texted) + group_sent + round(total * 0.02)
    green = round(total * 0.12)
    my_reactions = sum(p["funnyReactions"] for g in funny for p in g["people"]
                       if p["personId"] == "me")

    return {
        "schemaVersion": 1,
        "isSample": True,
        "coverage": {
            "texts": {"from": FIRST_DAY.isoformat(), "to": LAST_DAY.isoformat()},
            "calls": {"from": CALLS_START.isoformat(), "to": LAST_DAY.isoformat()},
        },
        "rules": RULES,
        "people": [{"id": pid, "name": name} for pid, name, _, _ in FRIENDS],
        "groups": [{"id": gid, "name": name, "memberCount": len(members)}
                   for gid, name, _, members in GROUPS],
        "yearOverview": {
            "texts": {"total": total, "sent": sent, "received": total - sent,
                      "blue": total - green, "green": green},
            "calls": {"count": 214, "minutes": 3187},
        },
        "dailyTexts": daily,
        "mostTexted": most_texted,
        "mostTextedGroups": groups,
        "mostCalled": [
            {"personId": p, "outgoing": o, "incoming": i, "minutes": m}
            for p, o, i, m in [
                ("p9", 14, 21, 402), ("p5", 12, 9, 188), ("p1", 10, 8, 241),
                ("p2", 7, 6, 96), ("p4", 5, 4, 71), ("p7", 3, 4, 38),
                ("p3", 2, 3, 29), ("p8", 2, 1, 12), ("p10", 1, 1, 6), ("p6", 1, 0, 3),
            ]
        ],
        "mostFaceTimed": [
            {"personId": p, "videoCalls": v, "audioCalls": a, "minutes": m}
            for p, v, a, m in [
                ("p2", 26, 5, 804), ("p1", 17, 8, 611), ("p3", 9, 4, 287),
                ("p9", 8, 0, 164), ("p6", 4, 3, 93), ("p4", 3, 1, 58),
            ]
        ],
        "longestCall": {"personId": "p2", "startedAt": "2026-10-24T21:12",
                        "seconds": 11642, "kind": "facetimeVideo", "outgoing": True},
        "longestThread": {"personId": "p1", "startedAt": "2026-07-18T18:04",
                          "endedAt": "2026-07-19T01:37", "texts": 318},
        "firstText": {"personId": "p2", "at": "2026-01-01T00:00", "outgoing": False},
        "firstCall": {"personId": "p9", "at": "2026-09-05T10:26",
                      "outgoing": False, "kind": "phone"},
        "twoAmClub": {
            "theyCall": counts(p2=6, p1=4, p8=1),
            "youCall": counts(p2=5, p3=2),
            "theyText": counts(p1=143, p2=118, p8=64, p3=41, p6=12),
            "youText": counts(p1=131, p2=126, p8=39, p3=22, p6=9),
        },
        "replyTimes": {
            "fastest": replies(("p2", 41, 702), ("p1", 58, 866), ("p6", 132, 251),
                               ("p4", 205, 390), ("p7", 318, 204)),
            "leftOnRead": replies(("p8", 30960, 88), ("p10", 14520, 61),
                                  ("p5", 6240, 173), ("p9", 2880, 129), ("p3", 1140, 407)),
        },
        "streaks": [
            {"personId": p, "days": n, "from": start.isoformat(),
             "to": (start + timedelta(days=n - 1)).isoformat()}
            for p, n, start in [
                ("p1", 87, date(2026, 5, 2)), ("p2", 52, date(2026, 8, 11)),
                ("p3", 19, date(2026, 3, 6)), ("p4", 14, date(2026, 6, 20)),
                ("p6", 9, date(2026, 11, 1)),
            ]
        ],
        "tiktokSenders": counts(p3=412, p2=367, me=298, p7=154, p1=96,
                                p6=71, p5=33, p4=18, p10=7, p9=2),
        "funnyByGroup": funny,
        "funniestMessage": {
            "text": "update: the raccoon has accepted the job offer",
            "personId": "p4", "groupId": "g1",
            "sentAt": "2026-07-18T22:47", "funnyReactions": 4,
        },
        "textingStyle": {
            "textsSentPerDay": round(sent / len(daily), 1),
            "groupChatShare": round(group_sent / sent, 3),
            "lateNightShare": 0.031,
            "weekendShare": 0.34,
            "busiestHour": 21,
            "medianReplySeconds": 94,
            "laughWordsPer100Texts": 11.8,
            "reactionsGiven": 2140,
            "funnyReactionsReceived": my_reactions + 57,  # plus one-on-one chats
        },
    }


def find_values(node, key):
    """Every value stored under `key`, however deeply nested."""
    if isinstance(node, dict):
        for name, value in node.items():
            if name == key:
                yield value
            yield from find_values(value, key)
    elif isinstance(node, list):
        for item in node:
            yield from find_values(item, key)


def check(stats):
    """The promises made in parser/schema.md that code can verify."""
    texts, calls = stats["yearOverview"]["texts"], stats["yearOverview"]["calls"]
    assert texts["sent"] + texts["received"] == texts["total"]
    assert texts["blue"] + texts["green"] == texts["total"]
    assert sum(d["count"] for d in stats["dailyTexts"]) == texts["total"]

    chats = stats["mostTexted"] + stats["mostTextedGroups"]
    assert sum(c["sent"] for c in chats) <= texts["sent"]
    assert sum(c["received"] for c in chats) <= texts["received"]

    call_rows = stats["mostCalled"] + stats["mostFaceTimed"]
    assert sum(r["minutes"] for r in call_rows) <= calls["minutes"]
    called = sum(r["outgoing"] + r["incoming"] for r in stats["mostCalled"])
    facetimed = sum(r["videoCalls"] + r["audioCalls"] for r in stats["mostFaceTimed"])
    assert called + facetimed <= calls["count"]

    person_ids = {p["id"] for p in stats["people"]} | {"me"}
    group_ids = {g["id"] for g in stats["groups"]} | {None}
    assert set(find_values(stats, "personId")) <= person_ids
    assert set(find_values(stats, "groupId")) <= group_ids
    assert len(list(find_values(stats, "text"))) <= 1  # one message text, at most

    def is_sorted(rows, score):
        scores = [score(r) for r in rows]
        return scores == sorted(scores, reverse=True)

    assert is_sorted(stats["mostTexted"], lambda r: r["sent"] + r["received"])
    assert is_sorted(stats["mostTextedGroups"], lambda r: r["sent"] + r["received"])
    assert is_sorted(stats["mostCalled"], lambda r: r["outgoing"] + r["incoming"])
    assert is_sorted(stats["mostFaceTimed"], lambda r: r["videoCalls"] + r["audioCalls"])
    assert is_sorted(stats["tiktokSenders"], lambda r: r["count"])
    assert is_sorted(stats["streaks"], lambda r: r["days"])
    assert is_sorted(stats["replyTimes"]["fastest"], lambda r: -r["medianSeconds"])
    assert is_sorted(stats["replyTimes"]["leftOnRead"], lambda r: r["medianSeconds"])
    for tab in stats["twoAmClub"].values():
        assert is_sorted(tab, lambda r: r["count"])


if __name__ == "__main__":
    sample = make_stats()
    check(sample)
    OUTPUT.write_text(json.dumps(sample, indent=1) + "\n")
    print(f"Wrote {OUTPUT.name}: {sample['yearOverview']['texts']['total']:,} fake texts")
