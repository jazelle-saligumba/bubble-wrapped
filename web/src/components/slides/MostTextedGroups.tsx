import { formatDay } from "@/lib/format";
import type { Stats } from "@/lib/stats";
import { TypingReveal } from "../ChatBubble";
import { RankedBars } from "../RankedBars";
import { SlideFrame } from "./SlideFrame";

export function MostTextedGroups({ stats }: { stats: Stats }) {
  const { from, to } = stats.coverage.texts;
  const rows = stats.mostTextedGroups.map((row) => {
    const group = stats.groups.find((candidate) => candidate.id === row.groupId);
    return {
      ...row,
      id: row.groupId,
      name: group?.name ?? "Unknown group",
      detail: group && `${group.memberCount} people`,
    };
  });

  return (
    <SlideFrame
      title="Loudest group chats"
      coverage={`Group texts ${formatDay(from)} to ${formatDay(to)}`}
    >
      {rows.length === 0 ? (
        <p>No group chats in this date range.</p>
      ) : (
        <TypingReveal>
          <RankedBars
            headline={`${rows[0].name} never sleeps 📣`}
            receivedLabel="Everyone else sent"
            rows={rows}
          />
        </TypingReveal>
      )}
    </SlideFrame>
  );
}
