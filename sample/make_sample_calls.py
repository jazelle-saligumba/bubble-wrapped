"""Build a FAKE call history and contacts file, matching the people in make_sample_db.py.

Run from the repo root:
    python3 sample/make_sample_calls.py

Writes three files and reads none:
    sample/CallHistory.storedata   same table and column names as the real one
    sample/contacts.vcf            a contacts export
    sample/calls.expected.json     the right answers, to test metrics against

For tests, skip the files: `conn, vcf_text, expected = build()`.

Edge cases planted on purpose, calls:
  - Connected outgoing calls with ZANSWERED = 0 (use ZDURATION > 0 instead)
  - Missed and unanswered calls, including the very first row
  - One friend's address written three ways, sometimes stored as bytes
  - A FaceTime address that is an email
  - A number with no contact, and hidden callers with no address at all
  - Calls at exactly 1:00:00, 3:59:59 and 4:00:00 AM
  - Rows that are not in date order
Contacts:
  - Phone numbers in many formats, and an email with capital letters
  - Two handles on one person, a company, and contacts you never talk to
  - A long line folded onto the next one, and a note that mentions a phone number
"""

import json
import random
import sqlite3
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

from make_sample_db import APPLE_EPOCH, PEOPLE, local

HERE = Path(__file__).resolve().parent
DB_PATH = HERE / "CallHistory.storedata"
VCF_PATH = HERE / "contacts.vcf"
EXPECTED_PATH = HERE / "calls.expected.json"

FIRST_DAY, LAST_DAY = date(2026, 9, 5), date(2026, 12, 16)
PHONE, VIDEO, AUDIO = 1, 8, 16
KINDS = {PHONE: "phone", VIDEO: "facetimeVideo", AUDIO: "facetimeAudio"}
PIZZA, STRANGER, HIDDEN = "Fake Pizza Palace", "+15550109999", None

# How often each person calls per day, and which kinds of call
HABITS = {
    "Moss": (0.32, [PHONE, PHONE, PHONE, AUDIO]),
    "Disco Dana": (0.42, [PHONE, VIDEO, VIDEO, VIDEO, AUDIO]),
    "Pixel Pat": (0.36, [PHONE, PHONE, VIDEO, AUDIO]),
    "Cousin Beep": (0.22, [PHONE]),
    "Captain Glitter": (0.12, [PHONE, VIDEO]),
    "Sir Naps": (0.06, [PHONE, AUDIO]),
    PIZZA: (0.05, [PHONE]),
    STRANGER: (0.07, [PHONE]),
    HIDDEN: (0.05, [PHONE]),
}

CONTACTS = r"""
BEGIN:VCARD
VERSION:3.0
N:Pat;Pixel;;;
FN:Pixel Pat
TEL;type=CELL;type=VOICE;type=pref:+1 (555) 010-0001
END:VCARD
BEGIN:VCARD
VERSION:3.0
N:Dana;Disco;;;
FN:Disco Dana
EMAIL;type=INTERNET;type=HOME;type=pref:Dana@Example.com
TEL;type=CELL;type=VOICE:555-010-0002
END:VCARD
BEGIN:VCARD
VERSION:3.0
N:Glitter;Captain;;;
FN:Captain Glitter
item1.TEL;type=pref:(555) 010 0003
item1.X-ABLabel:_$!<Other>!$_
NOTE:Met at karaoke\, sings everything in the wrong key. Old number was TEL
 :555-010-0001 but do not use it.
END:VCARD
BEGIN:VCARD
VERSION:3.0
N:;Moss;;;
FN:Moss
TEL;type=HOME;type=VOICE:1.555.010.0004
TEL;type=CELL;type=VOICE;type=pref:5550100004
END:VCARD
BEGIN:VCARD
VERSION:3.0
N:Beep;Cousin;;;
FN:Cousin Beep
TEL;type=CELL:+15550100005
END:VCARD
BEGIN:VCARD
VERSION:3.0
N:Naps;Sir;;;
FN:Sir Naps
TEL;type=WORK;type=VOICE:+1 555 010 0006
END:VCARD
BEGIN:VCARD
VERSION:3.0
N:;;;;
FN:Fake Pizza Palace
ORG:Fake Pizza Palace;
TEL;type=MAIN:(555) 010-0777
X-ABShowAs:COMPANY
END:VCARD
BEGIN:VCARD
VERSION:3.0
N:Ñandú;José;;;
FN:José Ñandú 🐢
TEL;type=CELL:+1 (555) 010-0888
END:VCARD
BEGIN:VCARD
VERSION:3.0
N:Email;Only;;;
FN:Only Email
EMAIL;type=INTERNET:only@example.com
END:VCARD
"""

# Core Data adds the Z prefixes. The real table has more columns.
TABLE = """
CREATE TABLE ZCALLRECORD (
    Z_PK INTEGER PRIMARY KEY, Z_ENT INTEGER, Z_OPT INTEGER, ZANSWERED INTEGER,
    ZCALLTYPE INTEGER, ZORIGINATED INTEGER, ZDATE TIMESTAMP, ZDURATION FLOAT,
    ZADDRESS VARCHAR, ZUNIQUE_ID VARCHAR);
"""


class FakeCalls:
    def __init__(self, seed=905):
        self.rng = random.Random(seed)
        self.calls = []

    def call(self, person, when, seconds, outgoing, kind=PHONE):
        """seconds = 0 means nobody picked up."""
        self.calls.append({"person": person, "when": when, "seconds": seconds,
                           "outgoing": outgoing, "kind": kind,
                           "address": self.address(person, kind)})

    def address(self, person, kind):
        if person is HIDDEN:
            return self.rng.choice([None, ""])
        if person == STRANGER:
            return STRANGER
        if person == PIZZA:
            return "+15550100777"
        if person == "Disco Dana" and kind != PHONE:
            return "dana@example.com"
        number = PEOPLE[person]["handles"][0][0]
        if person == "Cousin Beep":
            return self.rng.choice([number, number[2:], "(555) 010-0005"])
        return number

    def make(self):
        rng = self.rng
        self.call("Pixel Pat", local(FIRST_DAY, 8, 50), 0, outgoing=False)  # missed
        self.call("Moss", local(FIRST_DAY, 9, 26), 412.6, outgoing=False)
        self.call("Moss", local(LAST_DAY, 23, 5), 128.4, outgoing=True)
        self.call("Disco Dana", local(date(2026, 10, 24), 21, 12), 11642.3, True, VIDEO)

        day = FIRST_DAY
        while day <= LAST_DAY:
            for person, (chance, kinds) in HABITS.items():
                if rng.random() > chance:
                    continue
                connected = rng.random() < 0.72
                outgoing = person not in (STRANGER, HIDDEN) and rng.random() < 0.5
                typical = {PHONE: 420, VIDEO: 1500, AUDIO: 900}[kind := rng.choice(kinds)]
                seconds = min(rng.expovariate(1 / typical) + 4, 7200) if connected else 0
                self.call(person, local(day, rng.randint(10, 22), rng.randint(0, 59),
                                        rng.randint(0, 59)), seconds, outgoing, kind)
            day += timedelta(days=1)

        # Late nights, on dates when no country changes its clocks.
        nights = [date(2026, 9, 10), date(2026, 9, 18), date(2026, 11, 14),
                  date(2026, 11, 21), date(2026, 12, 5), date(2026, 12, 12)]
        for n, night in enumerate(nights):
            self.call("Disco Dana", local(night, 1, 15 + n), 900.5 + n, n % 2 == 0, VIDEO)
            self.call("Pixel Pat", local(night, 2, 40 + n), 0, outgoing=n == 3)
        edge = date(2026, 11, 28)
        for clock in [(0, 59, 59), (1, 0, 0), (3, 59, 59), (4, 0, 0)]:
            self.call("Sir Naps", local(edge, *clock), 33.2, outgoing=False)
        self.call(HIDDEN, local(edge, 2, 30), 12.1, outgoing=False)

        self.calls.sort(key=lambda c: c["when"])
        return self


def write_table(conn, calls):
    rng = random.Random(1)
    conn.executescript(TABLE)
    for call in rng.sample(calls, len(calls)):  # shuffled
        address = call["address"]
        if address and rng.random() < 0.25:
            address = address.encode()
        # Phones only fill in ZANSWERED for calls that came in.
        answered = int(call["seconds"] > 0 and not call["outgoing"])
        conn.execute(
            "INSERT INTO ZCALLRECORD (Z_ENT, Z_OPT, ZANSWERED, ZCALLTYPE, ZORIGINATED,"
            " ZDATE, ZDURATION, ZADDRESS, ZUNIQUE_ID) VALUES (2, 1, ?, ?, ?, ?, ?, ?, ?)",
            (answered, call["kind"], int(call["outgoing"]), call["when"] - APPLE_EPOCH,
             call["seconds"], address, f"FAKE-{rng.getrandbits(64):016X}"))
    conn.commit()


def make_expected(calls):
    """The right answers, tallied from the fake calls, not from the database."""
    connected = [c for c in calls if c["seconds"] > 0]

    def minutes(some_calls):
        return round(sum(c["seconds"] for c in some_calls) / 60)

    def by_person(kinds, describe):
        rows = []
        for person in HABITS:
            theirs = [c for c in connected if c["person"] == person and c["kind"] in kinds]
            if theirs and person is not HIDDEN:
                rows.append({"name": person, **describe(theirs), "minutes": minutes(theirs)})
        return sorted(rows, key=lambda r: (-sum(v for k, v in r.items()
                                                if k not in ("name", "minutes")), r["name"]))

    def moment(call):
        return datetime.fromtimestamp(call["when"]).strftime("%Y-%m-%dT%H:%M")

    def night_list(outgoing):
        tally = Counter(c["person"] for c in calls
                        if c["outgoing"] == outgoing and c["person"] is not HIDDEN
                        and 1 <= datetime.fromtimestamp(c["when"]).hour < 4)
        return [{"name": name, "count": n} for name, n in
                sorted(tally.items(), key=lambda kv: (-kv[1], kv[0]))]

    longest = max(connected, key=lambda c: c["seconds"])
    first = connected[0]
    return {
        "note": "Fake data. Uses names where the stats JSON uses ids. Ties are in name order.",
        "handles": {**{address: name for name, p in PEOPLE.items()
                       for address, _ in p["handles"]}, "+15550100777": PIZZA},
        "coverage": {"from": FIRST_DAY.isoformat(), "to": LAST_DAY.isoformat()},
        "rowsIncludingMissed": len(calls),
        "calls": {"count": len(connected), "minutes": minutes(connected)},
        "mostCalled": by_person({PHONE}, lambda cs: {
            "outgoing": sum(c["outgoing"] for c in cs),
            "incoming": sum(not c["outgoing"] for c in cs)}),
        "mostFaceTimed": by_person({VIDEO, AUDIO}, lambda cs: {
            "videoCalls": sum(c["kind"] == VIDEO for c in cs),
            "audioCalls": sum(c["kind"] == AUDIO for c in cs)}),
        "longestCall": {"name": longest["person"], "startedAt": moment(longest),
                        "seconds": round(longest["seconds"]), "kind": KINDS[longest["kind"]],
                        "outgoing": longest["outgoing"]},
        "firstCall": {"name": first["person"], "at": moment(first),
                      "outgoing": first["outgoing"], "kind": KINDS[first["kind"]]},
        "twoAmClub": {"theyCall": night_list(False), "youCall": night_list(True)},
    }


def build():
    """Returns (in-memory call database, contacts text, expected answers)."""
    calls = FakeCalls().make().calls
    # A call on the last day keeps the coverage dates exact.
    assert datetime.fromtimestamp(calls[-1]["when"]).date() == LAST_DAY
    conn = sqlite3.connect(":memory:")
    write_table(conn, calls)
    vcf_text = CONTACTS.lstrip().replace("\n", "\r\n")  # the vCard standard line ending
    return conn, vcf_text, make_expected(calls)


if __name__ == "__main__":
    memory_db, contacts, expected = build()
    DB_PATH.unlink(missing_ok=True)
    with sqlite3.connect(DB_PATH) as file_db:
        memory_db.backup(file_db)
    file_db.close()
    VCF_PATH.write_bytes(contacts.encode("utf-8"))
    EXPECTED_PATH.write_text(json.dumps(expected, indent=1, ensure_ascii=False) + "\n")
    print(f"Wrote {DB_PATH.name}, {VCF_PATH.name} and {EXPECTED_PATH.name}: "
          f"{expected['calls']['count']} connected fake calls")
