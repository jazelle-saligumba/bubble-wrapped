import { formatDay } from "@/lib/format";
import { personName, type Stats } from "@/lib/stats";
import { TypingReveal } from "../ChatBubble";
import { RankedBars } from "../RankedBars";
import { SlideFrame } from "./SlideFrame";

export function MostTexted({ stats }: { stats: Stats }) {
  const { from, to } = stats.coverage.texts;
  const rows = stats.mostTexted.map((row) => ({
    ...row,
    id: row.personId,
    name: personName(stats, row.personId),
  }));

  return (
    <SlideFrame
      title="Most texted"
      coverage={`One-on-one texts ${formatDay(from)} to ${formatDay(to)}`}
    >
      {rows.length === 0 ? (
        <p>No one-on-one texts in this date range.</p>
      ) : (
        <TypingReveal>
          <RankedBars
            headline={`${rows[0].name} is your number one 🏆`}
            receivedLabel="They sent"
            rows={rows}
          />
        </TypingReveal>
      )}
    </SlideFrame>
  );
}
