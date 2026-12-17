/**
 * The contract between the Python parser and the website.
 * Plain-language version, with every counting rule: parser/schema.md.
 * Change both files together.
 *
 * Days are local "YYYY-MM-DD". Moments are local "YYYY-MM-DDTHH:MM".
 * Lists are sorted best first. "me" is the reserved person id for the user.
 */
export type DateRange = { from: string; to: string };
export type CallKind = "phone" | "facetimeVideo" | "facetimeAudio";

type PersonCount = { personId: string; count: number };
type ReplyTime = { personId: string; medianSeconds: number; replies: number };

export type Stats = {
  schemaVersion: 1;
  /** true for fake demo data, so the UI can say so. */
  isSample: boolean;

  /** What the data really covers. calls is null when there is no call history. */
  coverage: { texts: DateRange; calls: DateRange | null };

  /** The adjustable numbers the parser used, so slides can explain themselves. */
  rules: {
    /** 2AM Club window: start included, end not included. 1 and 4 = 1:00 to 3:59. */
    nightStartHour: number;
    nightEndHour: number;
    threadMaxGapMinutes: number;
    minRepliesForReplyTime: number;
    minTextsForFunnyRatio: number;
    funnyReactionWeight: number;
    laughReplyWeight: number;
  };

  /** Names live only here. Everything below points at them by id. */
  people: { id: string; name: string }[];
  /** memberCount includes the user. */
  groups: { id: string; name: string; memberCount: number }[];

  /** Slide 3. sent + received = total, and blue + green = total. */
  yearOverview: {
    texts: { total: number; sent: number; received: number; blue: number; green: number };
    calls: { count: number; minutes: number };
  };

  /** Slide 4. Every day in coverage.texts, oldest first, zero days included. */
  dailyTexts: { date: string; count: number }[];

  /** Slide 5. Top 10, one-on-one chats only. */
  mostTexted: { personId: string; sent: number; received: number }[];
  /** Slide 5b. Top 10 group chats. */
  mostTextedGroups: { groupId: string; sent: number; received: number }[];

  /** Slide 6. Top 10 by number of connected phone calls. */
  mostCalled: { personId: string; outgoing: number; incoming: number; minutes: number }[];
  /** Slide 7. Top 10 by number of connected FaceTimes. */
  mostFaceTimed: {
    personId: string;
    videoCalls: number;
    audioCalls: number;
    minutes: number;
  }[];
  /** Slide 8. */
  longestCall: {
    personId: string;
    startedAt: string;
    seconds: number;
    kind: CallKind;
    outgoing: boolean;
  } | null;

  /** Slide 9. */
  longestThread: {
    personId: string;
    startedAt: string;
    endedAt: string;
    texts: number;
  } | null;

  /** Slide 10. First in the covered period, which may not be January 1. */
  firstText: { personId: string; at: string; outgoing: boolean } | null;
  firstCall: { personId: string; at: string; outgoing: boolean; kind: CallKind } | null;

  /** Slide 11. Up to 10 people per tab. */
  twoAmClub: {
    theyCall: PersonCount[];
    youCall: PersonCount[];
    theyText: PersonCount[];
    youText: PersonCount[];
  };

  /** Slide 12. Up to 5 each. fastest is quickest first, leftOnRead is slowest first. */
  replyTimes: { fastest: ReplyTime[]; leftOnRead: ReplyTime[] };

  /** Slide 13. Up to 5. Each person's longest streak. */
  streaks: { personId: string; days: number; from: string; to: string }[];

  /** Slide 14. Top 10 by TikTok links sent, all chats. May include "me". */
  tiktokSenders: PersonCount[];

  /** Slides 15 to 17. One entry per group; the website sorts by the slide's column. */
  funnyByGroup: {
    groupId: string;
    people: {
      personId: string;
      texts: number;
      funnyReactions: number;
      laughReplies: number;
      /** funnyReactions / texts, or null when there are too few texts to be fair. */
      funnyPerText: number | null;
      combinedScore: number;
    }[];
  }[];

  /**
   * Slide 18. PRIVATE: the only message text in this file.
   * Show on tap only. Never export, share, log, or send it anywhere.
   */
  funniestMessage: {
    text: string;
    personId: string;
    /** null when it came from a one-on-one chat. */
    groupId: string | null;
    sentAt: string;
    funnyReactions: number;
  } | null;

  /** Slide 19. Numbers about the user for the personality title. Shares are 0 to 1. */
  textingStyle: {
    textsSentPerDay: number;
    groupChatShare: number;
    lateNightShare: number;
    weekendShare: number;
    busiestHour: number;
    medianReplySeconds: number | null;
    laughWordsPer100Texts: number;
    reactionsGiven: number;
    funnyReactionsReceived: number;
  };
};

export function personName(stats: Stats, id: string): string {
  if (id === "me") return "You";
  return stats.people.find((person) => person.id === id)?.name ?? "Unknown";
}
