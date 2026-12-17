"""The plumbing: open the files, decode, match contacts, filter. No metrics here.

The one function metrics code needs is load(). It returns a Data object holding plain
lists that are already filtered: date range, excluded people and blocked keywords
are applied before anything can be counted.

Message text is read only long enough to count TikTok links and spot laugh words, then
dropped. A Text object has no text in it. read_message() is the single exception, for
the one funniest message.

Standard library only, so it can run in the browser with Pyodide.
"""

import re
import sqlite3
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path

APPLE_EPOCH = 978307200  # 2001-01-01 in Unix seconds
ME = "me"

# --- Editable definitions -----------------------------------------------------

FUNNY_EMOJI = {"😂", "🤣", "😭", "💀", "😹", "😆"}
LAUGH_PATTERN = re.compile(
    r"\b(?:a?(?:ha){2,}h?|ha(?:[ -]ha)+|l(?:o+l+)+|lma+o+|lmfa+o+|rofl)\b|[😂🤣💀😭]", re.IGNORECASE
)
TIKTOK_PATTERN = re.compile(r"\b(?:\w+\.)?tiktok\.com/", re.IGNORECASE)

LAUGHED_AT, CUSTOM_EMOJI = 2003, 2006
CALL_KINDS = {1: "phone", 8: "facetimeVideo", 16: "facetimeAudio"}


# --- What metrics code works with ---------------------------------------------


@dataclass(frozen=True)
class Text:
    """One real message. Deliberately has no field for what it says."""

    guid: str
    when: datetime  # local time
    sender: str | None  # a person id, "me", or None if the database doesn't say
    person: str | None  # one-on-one chats: the other person's id, whoever sent it
    group: str | None  # group chats: the group id
    is_green: bool  # SMS or RCS
    tiktok_links: int
    is_laugh: bool

    @property
    def from_me(self) -> bool:
        return self.sender == ME


@dataclass(frozen=True)
class Reaction:
    """One reaction that was not taken back."""

    text: Text  # the message it landed on
    reactor: str | None
    kind: int  # 2000 to 2006
    emoji: str | None

    @property
    def is_funny(self) -> bool:
        return self.kind == LAUGHED_AT or (
            self.kind == CUSTOM_EMOJI and self.emoji in FUNNY_EMOJI
        )


@dataclass(frozen=True)
class Call:
    when: datetime  # local time
    person: str | None  # None for a hidden caller
    outgoing: bool
    seconds: float
    kind: str  # "phone", "facetimeVideo" or "facetimeAudio"

    @property
    def connected(self) -> bool:
        # ZANSWERED can be 0 for outgoing calls that connected, so go by talk time.
        return self.seconds > 0


@dataclass(frozen=True)
class Group:
    id: str
    name: str
    member_count: int  # includes the user


@dataclass(frozen=True)
class Data:
    texts: list[Text]  # oldest first
    reactions: list[Reaction]
    calls: list[Call]  # oldest first
    groups: dict[str, Group]
    people: "AddressBook"


# --- Contacts -----------------------------------------------------------------


def address_key(address: str) -> str:
    """Make different spellings match: lowercase email, or last 10 digits of a phone."""
    if "@" in address:
        return address.strip().lower()
    digits = re.sub(r"\D", "", address)
    return digits[-10:] or address.strip().lower()


class AddressBook:
    """Turns phone numbers and emails into person ids (p1, p2, ...) and names."""

    def __init__(self, vcf_text: str = ""):
        self._card_names: list[str] = []
        self._card_by_key: dict[str, int] = {}
        self._ids: dict[object, str] = {}
        self._names: dict[str, str] = {ME: "You"}
        self._read_cards(vcf_text)

    def _read_cards(self, vcf_text: str) -> None:
        # Long lines are folded: a line starting with a space continues the last one.
        unfolded = re.sub(r"\r?\n[ \t]", "", vcf_text)
        name, addresses = "", []
        for line in unfolded.splitlines():
            label, _, value = line.partition(":")
            # "item1.TEL;type=CELL" -> "TEL"
            field = label.split(";")[0].split(".")[-1].upper()
            if field == "BEGIN":
                name, addresses = "", []
            elif field == "FN":
                name = re.sub(r"\\(.)", r"\1", value).strip()
            elif field in ("TEL", "EMAIL"):
                addresses.append(value)
            elif field == "END" and name:
                self._card_names.append(name)
                for address in addresses:
                    # If two cards share a number, the first card wins.
                    self._card_by_key.setdefault(address_key(address), len(self._card_names) - 1)

    def person_id(self, address: str | None) -> str | None:
        """The same person always gets the same id, whichever address they use."""
        if not address:
            return None
        key = address_key(address)
        card = self._card_by_key.get(key)
        identity = key if card is None else card
        if identity not in self._ids:
            new_id = f"p{len(self._ids) + 1}"
            self._ids[identity] = new_id
            self._names[new_id] = address if card is None else self._card_names[card]
        return self._ids[identity]

    def name(self, person_id: str) -> str:
        """Contact name, or the raw number when there is no contact."""
        return self._names[person_id]


# --- Message text -------------------------------------------------------------


def decode_attributed_body(blob: bytes | None) -> str | None:
    """Pull the text out of attributedBody, where most messages keep it."""
    if not blob:
        return None
    marker = blob.find(b"NSString")
    if marker == -1:
        return None
    start = marker + len(b"NSString") + 5
    size = blob[start : start + 1]
    if size == b"\x81":
        begin, end = start + 1, start + 3
    elif size == b"\x82":
        begin, end = start + 1, start + 5
    else:
        begin, end = start, start + 1
    length = int.from_bytes(blob[begin:end], "little")
    return blob[end : end + length].decode("utf-8", errors="replace")


def read_message(chat_db: sqlite3.Connection, guid: str) -> str | None:
    """PRIVATE: the actual words. Only for the single funniest message."""
    row = chat_db.execute(
        "SELECT text, attributedBody FROM message WHERE guid = ?", (guid,)
    ).fetchone()
    return (row[0] or decode_attributed_body(row[1])) if row else None


# --- Loading ------------------------------------------------------------------


def open_database(path: str | Path) -> sqlite3.Connection:
    """Open read-only, so the original file can never be changed."""
    return sqlite3.connect(f"{Path(path).resolve().as_uri()}?mode=ro", uri=True)


def load(
    chat_db: sqlite3.Connection,
    calls_db: sqlite3.Connection | None = None,
    vcf_text: str = "",
    *,
    start: date,
    end: date,
    exclude: tuple[str, ...] = (),
    blocked_keywords: tuple[str, ...] = (),
) -> Data:
    """Read everything between two local days, both included.

    exclude: contact names (or raw numbers when there is no contact). Removes their
        calls, your one-on-one chat with them, and their texts and reactions in groups.
    blocked_keywords: any text containing one is dropped, along with its reactions.
    """
    people = AddressBook(vcf_text)
    excluded_names = {name.casefold() for name in exclude}
    window = (
        datetime.combine(start, time()).timestamp() - APPLE_EPOCH,
        datetime.combine(end + timedelta(days=1), time()).timestamp() - APPLE_EPOCH,
    )

    def is_excluded(person: str | None) -> bool:
        return person is not None and people.name(person).casefold() in excluded_names

    texts, reactions, groups = _load_messages(
        chat_db, people, window, is_excluded, [word.casefold() for word in blocked_keywords if word]
    )
    calls = _load_calls(calls_db, people, window, is_excluded) if calls_db else []
    return Data(texts, reactions, calls, groups, people)


def _load_messages(chat_db, people, window, is_excluded, blocked):
    handles = {
        row_id: people.person_id(address)
        for row_id, address in chat_db.execute("SELECT ROWID, id FROM handle ORDER BY ROWID")
    }
    members = defaultdict(list)
    for chat_id, handle_id in chat_db.execute(
        "SELECT chat_id, handle_id FROM chat_handle_join ORDER BY chat_id, handle_id"
    ):
        members[chat_id].append(handles.get(handle_id))

    direct, groups = {}, {}  # chat row id -> person id, or -> Group
    for chat_id, identifier, display_name in chat_db.execute(
        "SELECT ROWID, chat_identifier, display_name FROM chat ORDER BY ROWID"
    ):
        in_chat = members[chat_id]
        if len(in_chat) > 1:
            distinct = list(dict.fromkeys(p for p in in_chat if p))
            shown = [people.name(p) for p in distinct if not is_excluded(p)]
            name = display_name or ", ".join(shown) or "Unnamed group"
            groups[chat_id] = Group(f"g{len(groups) + 1}", name, len(distinct) + 1)
        else:
            direct[chat_id] = in_chat[0] if in_chat else people.person_id(identifier)

    first, last = (int(seconds) * 1_000_000_000 for seconds in window)
    texts: list[Text] = []
    by_guid: dict[str, Text] = {}
    # What each person's reaction to each message ended up being.
    final: dict[tuple, tuple[int, str | None] | None] = {}

    # Group renames and other system rows have a nonzero item_type.
    for guid, text, body, handle_id, service, when, from_me, target, kind, emoji, chat_id in (
        chat_db.execute("""
            SELECT m.guid, m.text, m.attributedBody, m.handle_id, m.service, m.date,
                   m.is_from_me, m.associated_message_guid, m.associated_message_type,
                   m.associated_message_emoji, j.chat_id
            FROM message AS m
            JOIN (SELECT message_id, MIN(chat_id) AS chat_id
                  FROM chat_message_join GROUP BY message_id) AS j ON j.message_id = m.ROWID
            WHERE m.item_type = 0 AND m.date >= ?
            ORDER BY m.date, m.ROWID
            """, (first,))
    ):
        group = groups.get(chat_id)
        person = None if group else direct.get(chat_id)
        # Check is_from_me first: your one-on-one texts carry THEIR handle.
        sender = ME if from_me else person or handles.get(handle_id)
        if is_excluded(person) or is_excluded(sender):
            continue

        if kind and 2000 <= kind < 4000:
            target_guid = re.sub(r"^(p:\d+/|bp:)", "", target or "")
            removed = kind >= 3000
            # A person has one reaction per message, so the latest row wins.
            final[target_guid, sender] = None if removed else (kind, emoji)
            continue
        if kind or when >= last:
            continue

        words = text if text is not None else decode_attributed_body(body) or ""
        if any(word in words.casefold() for word in blocked):
            continue
        message = Text(
            guid=guid,
            when=datetime.fromtimestamp(when / 1e9 + APPLE_EPOCH),
            sender=sender,
            person=person,
            group=group.id if group else None,
            is_green=service != "iMessage",
            tiktok_links=len(TIKTOK_PATTERN.findall(words)),
            is_laugh=bool(LAUGH_PATTERN.search(words)),
        )
        texts.append(message)
        by_guid[guid] = message

    reactions = [
        Reaction(by_guid[guid], reactor, *state)
        for (guid, reactor), state in final.items()
        if state and guid in by_guid
    ]
    return texts, reactions, {group.id: group for group in groups.values()}


def _load_calls(calls_db, people, window, is_excluded):
    calls = []
    for when, seconds, outgoing, kind, address in calls_db.execute(
        """
        SELECT ZDATE, ZDURATION, ZORIGINATED, ZCALLTYPE, ZADDRESS
        FROM ZCALLRECORD WHERE ZDATE >= ? AND ZDATE < ? ORDER BY ZDATE, Z_PK
        """,
        window,
    ):
        if isinstance(address, bytes):
            address = address.decode("utf-8", errors="replace")
        person = people.person_id(address)
        if kind not in CALL_KINDS or is_excluded(person):
            continue
        calls.append(
            Call(
                when=datetime.fromtimestamp(when + APPLE_EPOCH),
                person=person,
                outgoing=bool(outgoing),
                seconds=seconds or 0,
                kind=CALL_KINDS[kind],
            )
        )
    return calls
