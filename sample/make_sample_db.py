"""Build a FAKE iMessage database for developing and testing the parser.

Run from the repo root:
    python3 sample/make_sample_db.py

Writes two files and reads none:
    sample/chat.db              same tables and column names as a real chat.db
    sample/chat.expected.json   the right answers for 2026, to test metrics against

For tests, skip the file: `conn, expected = build()` gives an in-memory copy.

Edge cases planted on purpose:
  - About 87% of texts are only in attributedBody, some over 127 bytes long
  - Attachment-only messages (a single placeholder character)
  - Reactions removed later, and one removed and then added again
  - Reaction rows whose own text quotes a laugh word or a TikTok link
  - Custom emoji reactions, some funny and some not
  - Words that only look like laughs ("lollipop", "omaha")
  - One text containing two TikTok links
  - One person with two handles (phone + email, or iMessage + SMS)
  - A business number with no contact name, and a group with no name
  - Group renames, which are rows in `message` but are not texts
  - Texts at exactly midnight on Jan 1, and one second before it
  - Night texts at exactly 1:00:00, 3:59:59 and 4:00:00
  - ROWIDs that are not in date order
"""

import json
import random
import sqlite3
import uuid
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB_PATH = HERE / "chat.db"
EXPECTED_PATH = HERE / "chat.expected.json"

APPLE_EPOCH = 978307200  # 2001-01-01 in Unix seconds
FIRST_DAY, LAST_DAY = date(2026, 1, 1), date(2026, 12, 16)
BUSINESS = "729725"

# Every handle belongs to one person: (address, service)
# reply_seconds: they ALWAYS take exactly this long, so the median is known.
PEOPLE = {
    "Pixel Pat": {"handles": [("+15550100001", "iMessage"), ("+15550100001", "SMS")],
                  "reply_seconds": 58, "chattiness": 0.30},
    "Disco Dana": {"handles": [("+15550100002", "iMessage"), ("dana@example.com", "iMessage")],
                   "reply_seconds": 41, "chattiness": 0.27},
    "Captain Glitter": {"handles": [("+15550100003", "iMessage")],
                        "reply_seconds": 1140, "chattiness": 0.17},
    "Moss": {"handles": [("+15550100004", "iMessage")],
             "reply_seconds": 205, "chattiness": 0.15},
    "Cousin Beep": {"handles": [("+15550100005", "RCS")],
                    "reply_seconds": 2400, "chattiness": 0.12},
    "Sir Naps": {"handles": [("+15550100006", "iMessage")],
                 "reply_seconds": 10800, "chattiness": 0.10},
}
GROUPS = {
    "Snack Council": {"service": "iMessage", "chance": 0.30,
                      "members": ["Pixel Pat", "Disco Dana", "Moss", "Sir Naps"]},
    "Karaoke Emergency": {"service": "iMessage", "chance": 0.18,
                          "members": ["Disco Dana", "Captain Glitter"]},
    "": {"service": "RCS", "chance": 0.08, "members": ["Cousin Beep", "Moss"]},
}

PLAIN_TEXTS = [
    "on my way", "did you eat yet", "ok leaving now", "what time works for you?",
    "got you a lollipop", "my flight to omaha is delayed", "call me when you can",
    "can you send me the address", "that sandwich changed me as a person",
    "I have twelve tabs open and one of them is singing", "tell me everything ✨",
    "café at 3?", "the printer knows what it did",
    "okay so first the bus was late, then the other bus was early, and somehow I "
    "ended up at the aquarium with a stranger's umbrella and a really good pretzel",
]
LAUGH_TEXTS = ["haha", "HAHAHAHA", "lol", "lmao stop", "LMFAO", "rofl", "😂😂", "im 💀", "😭😭😭"]
TIKTOK_TEXTS = [
    "https://www.tiktok.com/@fake.account/video/1234567890123456789",
    "this is so you https://vm.tiktok.com/ZMfake123/",
    "https://www.tiktok.com/t/ZTfake456/",
]
PHOTO = "\ufffc"
FUNNIEST = "update: the raccoon has accepted the job offer"

LOVE, LAUGHED, CUSTOM = 2000, 2003, 2006
REMOVED = 1000  # a removal's type is the original type plus 1000
FUNNY_EMOJI = {"😂", "🤣", "😭", "💀", "😹", "😆"}
REACTION_WORDS = {2000: "Loved", 2001: "Liked", 2003: "Laughed at", 2004: "Emphasized"}

# The real tables have many more columns. These are the ones the parser needs.
TABLES = """
CREATE TABLE handle (
    ROWID INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT NOT NULL, service TEXT NOT NULL,
    UNIQUE (id, service));
CREATE TABLE chat (
    ROWID INTEGER PRIMARY KEY AUTOINCREMENT, guid TEXT UNIQUE NOT NULL, style INTEGER,
    chat_identifier TEXT, service_name TEXT, display_name TEXT);
CREATE TABLE message (
    ROWID INTEGER PRIMARY KEY AUTOINCREMENT, guid TEXT UNIQUE NOT NULL, text TEXT,
    attributedBody BLOB, handle_id INTEGER DEFAULT 0, service TEXT, date INTEGER,
    is_from_me INTEGER DEFAULT 0, item_type INTEGER DEFAULT 0, group_title TEXT,
    cache_has_attachments INTEGER DEFAULT 0, associated_message_guid TEXT,
    associated_message_type INTEGER DEFAULT 0, associated_message_emoji TEXT);
CREATE TABLE chat_handle_join (
    chat_id INTEGER, handle_id INTEGER, UNIQUE (chat_id, handle_id));
CREATE TABLE chat_message_join (
    chat_id INTEGER, message_id INTEGER, message_date INTEGER,
    PRIMARY KEY (chat_id, message_id));
"""


def encode_attributed_body(text):
    """Wrap text the way Messages does, in Apple's old "typedstream" format."""
    raw = text.encode("utf-8")
    if len(raw) < 128:
        length = bytes([len(raw)])
    else:
        length = b"\x81" + len(raw).to_bytes(2, "little")
    return (
        b"\x04\x0bstreamtyped\x81\xe8\x03\x84\x01@\x84\x84\x84\x12NSAttributedString\x00"
        b"\x84\x84\x08NSObject\x00\x85\x92\x84\x84\x84\x08NSString\x01\x94\x84\x01+"
        + length + raw
        + b"\x86\x84\x02iI\x01\x01\x92\x84\x84\x84\x0cNSDictionary\x00\x94\x84\x01i\x00\x86\x86"
    )


def local(day, hour=0, minute=0, second=0):
    """A local clock time as Unix seconds."""
    return datetime(day.year, day.month, day.day, hour, minute, second).timestamp()


class FakeYear:
    """Makes up a year of texts and reactions, as plain Python dictionaries."""

    def __init__(self, seed=2026):
        self.rng = random.Random(seed)  # same seed, same "random" year
        self.texts, self.reactions, self.renames = [], [], []

    def text(self, chat, sender, when, body, funny_limit=2):
        """chat is ("direct", person, handle number) or ("group", group name)."""
        message = {
            "guid": self.new_guid(), "chat": chat, "sender": sender, "when": when, "body": body,
        }
        self.texts.append(message)
        self.maybe_react(message, funny_limit)
        return message

    def new_guid(self):
        return str(uuid.UUID(int=self.rng.getrandbits(128), version=4)).upper()

    def random_body(self, can_laugh):
        roll = self.rng.random()
        if can_laugh and roll < 0.14:
            return self.rng.choice(LAUGH_TEXTS)
        if roll > 0.97:
            return PHOTO
        if roll > 0.93:
            return self.rng.choice(TIKTOK_TEXTS)
        return self.rng.choice(PLAIN_TEXTS)

    def react(self, message, reactor, kind, emoji=None, steps=("add",)):
        self.reactions.append({
            "target": message, "reactor": reactor, "kind": kind, "emoji": emoji,
            "steps": steps,
            "funny": kind == LAUGHED or (kind == CUSTOM and emoji in FUNNY_EMOJI),
            "kept": steps[-1] == "add",
        })

    def maybe_react(self, message, funny_limit):
        kind_of_chat, name = message["chat"][:2]
        members = GROUPS[name]["members"] if kind_of_chat == "group" else [name]
        funny = 0
        for reactor in ["me", *members]:
            if reactor == message["sender"] or name == BUSINESS or self.rng.random() > 0.12:
                continue
            kind, emoji = self.rng.choice([
                (LOVE, None), (2001, None), (2004, None), (LAUGHED, None), (LAUGHED, None),
                (CUSTOM, "💀"), (CUSTOM, "😭"), (CUSTOM, "🔥"),
            ])
            is_funny = kind == LAUGHED or emoji in FUNNY_EMOJI
            if is_funny and funny >= funny_limit:
                continue
            funny += is_funny
            removed = self.rng.random() < 0.10
            self.react(message, reactor, kind, emoji, ("add", "remove") if removed else ("add",))

    def conversation(self, person, start, rounds, handle=0):
        """Each round, you text and they answer. They always get the last word,
        so no reply time ever stretches across two conversations."""
        chat = ("direct", person, handle)
        when, count = start, 0
        for _ in range(rounds):
            for sender in ("me", person):
                if sender == person:
                    when += PEOPLE[person]["reply_seconds"]
                elif count:
                    when += self.rng.randint(45, 240)
                for extra in range(self.rng.choice([1, 1, 2])):
                    when += 12 if extra else 0
                    self.text(chat, sender, when, self.random_body(can_laugh=count > 0))
                    count += 1
        return {"startedAt": start, "endedAt": when, "texts": count}

    def group_burst(self, group, start, length):
        people = ["me", *GROUPS[group]["members"]]
        when = start
        for i in range(length):
            self.text(("group", group), self.rng.choice(people), when, self.random_body(i > 0))
            when += self.rng.randint(8, 90)

    def make(self):
        rng = self.rng
        streak_days = [date(2026, 6, 1) + timedelta(days=n) for n in range(40)]
        thread_day = date(2026, 8, 14)
        # Days with no random chats, so the planted streak and thread stay exact.
        quiet = {
            "Pixel Pat": {date(2026, 5, 31), date(2026, 7, 11)},
            "Disco Dana": {thread_day, thread_day + timedelta(days=1)},
        }

        # 2025: real-looking texts that a 2026 filter must leave out.
        for n, person in enumerate(PEOPLE):
            self.conversation(person, local(date(2025, 12, 10 + n), 12), 3)
        self.text(("direct", "Pixel Pat", 0), "Pixel Pat", local(date(2025, 12, 31), 23, 59, 59),
                  "last text of the year")
        self.text(("direct", "Disco Dana", 0), "Disco Dana", local(FIRST_DAY), "happy new year!!")

        day = FIRST_DAY
        while day <= LAST_DAY:
            for person, info in PEOPLE.items():
                in_streak = person == "Pixel Pat" and day in streak_days
                if day in quiet.get(person, ()):
                    continue
                if in_streak or day == LAST_DAY or rng.random() < info["chattiness"]:
                    slow = info["reply_seconds"] > 1000
                    self.conversation(
                        person, local(day, rng.randint(9, 18), rng.randint(0, 59)),
                        rounds=1 if slow else rng.randint(1, 5),
                        handle=int(len(info["handles"]) > 1 and rng.random() < 0.25),
                    )
            for group, info in GROUPS.items():
                if rng.random() < info["chance"]:
                    self.group_burst(group, local(day, rng.randint(9, 20), rng.randint(0, 59)),
                                     rng.randint(6, 30))
            if day.day == 3:
                self.text(("direct", BUSINESS, 0), BUSINESS, local(day, 11),
                          "Your fake package has shipped.")
            day += timedelta(days=1)

        # Late nights. May to August avoids clock changes, when 2AM can not exist.
        for n in range(12):
            night = date(2026, 5, 4) + timedelta(days=9 * n)
            if night in quiet["Pixel Pat"] | quiet["Disco Dana"]:
                continue
            person = "Pixel Pat" if n % 3 else "Disco Dana"
            self.conversation(person, local(night, 1, rng.randint(5, 59)), 4)
            self.group_burst("Snack Council", local(night, 2, 10), 8)
        edge = date(2026, 8, 20)
        for clock in [(0, 59, 59), (1, 0, 0), (3, 59, 59), (4, 0, 0)]:
            self.text(("direct", "Sir Naps", 0), "Sir Naps", local(edge, *clock), "are you up")

        self.thread = self.conversation("Disco Dana", local(thread_day, 18, 30), 60)
        self.streak = {"days": len(streak_days), "from": streak_days[0].isoformat(),
                       "to": streak_days[-1].isoformat()}

        self.text(("direct", "Captain Glitter", 0), "Captain Glitter", local(date(2026, 2, 14), 8),
                  " ".join(TIKTOK_TEXTS[::2]))  # two links in one text

        council = ("group", "Snack Council")
        raccoon = self.text(council, "Moss", local(date(2026, 7, 18), 22, 47), FUNNIEST,
                            funny_limit=0)
        self.reactions = [r for r in self.reactions if r["target"] is not raccoon]
        self.react(raccoon, "me", LAUGHED)
        self.react(raccoon, "Pixel Pat", LAUGHED, steps=("add", "remove", "add"))
        self.react(raccoon, "Disco Dana", CUSTOM, "💀")
        self.react(raccoon, "Sir Naps", CUSTOM, "😹")

        for month in (2, 9):
            self.renames.append({"group": "Snack Council", "by": "Disco Dana",
                                 "when": local(date(2026, month, 2), 13)})
        self.texts.sort(key=lambda t: t["when"])
        return self


def reaction_rows(reaction, rng):
    """One reaction can be several rows: added, then maybe removed."""
    target = reaction["target"]
    prefix = "bp:" if target["body"] == PHOTO or "http" in target["body"] else "p:0/"
    for step, action in enumerate(reaction["steps"], start=1):
        word = REACTION_WORDS.get(reaction["kind"], f"Reacted {reaction['emoji']} to")
        if action == "remove":
            word = "Removed a reaction from"
        yield {
            "chat": target["chat"], "sender": reaction["reactor"],
            "when": target["when"] + 5 * step + rng.random(),
            "body": f"{word} “{target['body']}”",
            "associated_message_guid": prefix + target["guid"],
            "associated_message_type": reaction["kind"] + (REMOVED if action == "remove" else 0),
            "associated_message_emoji": reaction["emoji"],
        }


def write_tables(conn, year):
    rng = random.Random(1)
    conn.executescript(TABLES)

    handle_ids = {}
    for address, service in [h for p in PEOPLE.values() for h in p["handles"]] + [(BUSINESS, "SMS")]:
        handle_ids[address, service] = conn.execute(
            "INSERT INTO handle (id, service) VALUES (?, ?)", (address, service)).lastrowid

    def handle_for(person, number=0):
        address, service = (BUSINESS, "SMS") if person == BUSINESS else PEOPLE[person]["handles"][number]
        return handle_ids[address, service], address, service

    chats = {}  # chat -> (chat row id, service)

    def add_chat(key, style, identifier, service, name, members):
        symbol = "+" if style == 43 else "-"
        chat_id = conn.execute(
            "INSERT INTO chat (guid, style, chat_identifier, service_name, display_name)"
            " VALUES (?, ?, ?, ?, ?)",
            (f"{service};{symbol};{identifier}", style, identifier, service, name)).lastrowid
        conn.executemany("INSERT INTO chat_handle_join VALUES (?, ?)",
                         [(chat_id, h) for h in members])
        chats[key] = (chat_id, service)

    for person in [*PEOPLE, BUSINESS]:
        for number in range(len(PEOPLE[person]["handles"]) if person != BUSINESS else 1):
            handle_id, address, service = handle_for(person, number)
            add_chat(("direct", person, number), 45, address, service, "", [handle_id])
    for n, (group, info) in enumerate(GROUPS.items(), start=1):
        add_chat(("group", group), 43, f"chat10000000000{n}", info["service"], group,
                 [handle_for(m)[0] for m in info["members"]])

    rows = list(year.texts)
    for reaction in year.reactions:
        rows.extend(reaction_rows(reaction, rng))
    for rename in year.renames:
        rows.append({"chat": ("group", rename["group"]), "sender": rename["by"],
                     "when": rename["when"], "body": None, "item_type": 2,
                     "group_title": rename["group"]})
    rng.shuffle(rows)  # synced messages arrive out of order in real databases too

    for row in rows:
        chat_id, service = chats[row["chat"]]
        from_me = row["sender"] == "me"
        if row["chat"][0] == "direct":
            # In one-on-one chats, your own texts still carry THEIR handle.
            handle_id = handle_for(*row["chat"][1:])[0]
        else:
            handle_id = 0 if from_me else handle_for(row["sender"])[0]
        body = row["body"]
        in_text_column = body is not None and rng.random() < 0.13
        apple_date = round(row["when"] - APPLE_EPOCH) * 1_000_000_000 \
            + int(row["when"] % 1 * 1_000_000_000)
        message_id = conn.execute(
            "INSERT INTO message (guid, text, attributedBody, handle_id, service, date,"
            " is_from_me, item_type, group_title, cache_has_attachments,"
            " associated_message_guid, associated_message_type, associated_message_emoji)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (row.get("guid") or str(uuid.UUID(int=rng.getrandbits(128), version=4)).upper(),
             body if in_text_column else None,
             encode_attributed_body(body) if body is not None and not in_text_column else None,
             handle_id, service, apple_date, int(from_me), row.get("item_type", 0),
             row.get("group_title"), int(body == PHOTO), row.get("associated_message_guid"),
             row.get("associated_message_type", 0), row.get("associated_message_emoji")),
        ).lastrowid
        conn.execute("INSERT INTO chat_message_join VALUES (?, ?, ?)",
                     (chat_id, message_id, apple_date))
    conn.commit()


def make_expected(year):
    """The right answers for 2026, tallied from the fake year, not from the database."""
    start = local(FIRST_DAY)
    texts = [t for t in year.texts if t["when"] >= start]

    def clock(when):
        return datetime.fromtimestamp(when)

    def ranked(counter, *names):
        return [dict(zip(names, (name, n))) for name, n in
                sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))]

    def sent_received(kind):
        table = {}
        for t in texts:
            if t["chat"][0] == kind:
                row = table.setdefault(t["chat"][1], {"sent": 0, "received": 0})
                row["sent" if t["sender"] == "me" else "received"] += 1
        return [{"name": name, **row} for name, row in
                sorted(table.items(), key=lambda kv: -sum(kv[1].values()))]

    def is_green(t):
        if t["chat"][0] == "group":
            return GROUPS[t["chat"][1]]["service"] != "iMessage"
        _, person, number = t["chat"]
        return person == BUSINESS or PEOPLE[person]["handles"][number][1] != "iMessage"

    funny_reactions = Counter()
    for r in year.reactions:
        if r["funny"] and r["kept"] and r["target"]["when"] >= start:
            funny_reactions[r["target"]["guid"]] += 1

    funny_by_group = []
    for group in GROUPS:
        people = {}
        previous = []  # senders so far, newest last
        for t in (t for t in texts if t["chat"] == ("group", group)):
            row = people.setdefault(t["sender"], Counter())
            row["texts"] += 1
            row["funnyReactions"] += funny_reactions[t["guid"]]
            if t["body"] in LAUGH_TEXTS:
                credit = next((s for s in reversed(previous) if s != t["sender"]), None)
                if credit:
                    people[credit]["laughReplies"] += 1
            previous.append(t["sender"])
        funny_by_group.append({"group": group, "people": [
            {"name": name, "texts": row["texts"], "funnyReactions": row["funnyReactions"],
             "laughReplies": row["laughReplies"]}
            for name, row in sorted(people.items(), key=lambda kv: -kv[1]["funnyReactions"])]})

    night = [t for t in texts if t["chat"][0] == "direct" and 1 <= clock(t["when"]).hour < 4]
    tiktoks = Counter()
    for t in texts:
        if "tiktok.com" in t["body"]:
            tiktoks[t["sender"]] += t["body"].count("tiktok.com")

    daily = Counter(clock(t["when"]).date().isoformat() for t in texts)
    sent, green = sum(t["sender"] == "me" for t in texts), sum(map(is_green, texts))
    best = max(texts, key=lambda t: funny_reactions[t["guid"]])
    first = texts[0]
    moment = "%Y-%m-%dT%H:%M"

    return {
        "note": "Fake data. Covers 2026 only. Uses names where the stats JSON uses ids.",
        "handles": {address: name for name, p in PEOPLE.items() for address, _ in p["handles"]},
        "totals": {"total": len(texts), "sent": sent, "received": len(texts) - sent,
                   "blue": len(texts) - green, "green": green},
        "busiestDay": ranked(daily, "date", "count")[0],
        "daysWithTexts": len(daily),
        "mostTexted": sent_received("direct"),
        "mostTextedGroups": sent_received("group"),
        "longestThread": {
            "name": "Disco Dana", "texts": year.thread["texts"],
            "startedAt": clock(year.thread["startedAt"]).strftime(moment),
            "endedAt": clock(year.thread["endedAt"]).strftime(moment)},
        "firstText": {"name": first["sender"], "at": clock(first["when"]).strftime(moment),
                      "outgoing": first["sender"] == "me"},
        "twoAmClub": {
            "theyText": ranked(Counter(t["sender"] for t in night if t["sender"] != "me"),
                               "name", "count"),
            "youText": ranked(Counter(t["chat"][1] for t in night if t["sender"] == "me"),
                              "name", "count")},
        "medianReplySeconds": {name: p["reply_seconds"] for name, p in PEOPLE.items()},
        "longestStreak": {"name": "Pixel Pat", **year.streak},
        "tiktokSenders": ranked(tiktoks, "name", "count"),
        "funnyByGroup": funny_by_group,
        "funniestMessage": {
            "text": best["body"], "name": best["sender"], "group": best["chat"][1],
            "sentAt": clock(best["when"]).strftime(moment),
            "funnyReactions": funny_reactions[best["guid"]]},
    }


def build():
    """Returns (in-memory database connection, expected answers)."""
    year = FakeYear().make()
    conn = sqlite3.connect(":memory:")
    write_tables(conn, year)
    return conn, make_expected(year)


if __name__ == "__main__":
    memory_db, expected = build()
    DB_PATH.unlink(missing_ok=True)
    with sqlite3.connect(DB_PATH) as file_db:
        memory_db.backup(file_db)
    file_db.close()
    EXPECTED_PATH.write_text(json.dumps(expected, indent=1, ensure_ascii=False) + "\n")
    print(f"Wrote {DB_PATH.name} and {EXPECTED_PATH.name}: "
          f"{expected['totals']['total']:,} fake texts in 2026")
