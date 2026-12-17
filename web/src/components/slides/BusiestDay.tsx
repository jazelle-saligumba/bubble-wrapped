"use client";

import { useMemo, useState } from "react";
import { formatDay, formatNumber, parseDay } from "@/lib/format";
import type { Stats } from "@/lib/stats";
import { TypingReveal } from "../ChatBubble";
import { CountUp } from "../CountUp";
import { SlideFrame } from "./SlideFrame";

type Day = Stats["dailyTexts"][number];

// One color, light to dark: darker always means more texts.
const SHADES = ["#ffe1ef", "#ffb0d5", "#ff6fb2", "#d92a80", "#8a0c4d"];

export function BusiestDay({ stats }: { stats: Stats }) {
  const { from, to } = stats.coverage.texts;
  const days = stats.dailyTexts;

  return (
    <SlideFrame title="Your busiest day" coverage={`Texts ${formatDay(from)} to ${formatDay(to)}`}>
      {days.length === 0 ? (
        <p>No texts in this date range.</p>
      ) : (
        <TypingReveal>
          <Heatmap days={days} />
        </TypingReveal>
      )}
    </SlideFrame>
  );
}

function Heatmap({ days }: { days: Day[] }) {
  const { busiest, months, cutoffs, offset, weeks } = useMemo(() => summarize(days), [days]);
  const [hovered, setHovered] = useState<Day | null>(null);
  const shown = hovered ?? busiest;

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <p className="text-4xl font-black tracking-tight sm:text-5xl">
          {formatDay(busiest.date, { weekday: "long", month: "long", day: "numeric" })}
        </p>
        <p className="text-xl">
          <strong className="text-3xl">
            <CountUp value={busiest.count} />
          </strong>{" "}
          texts in one day
        </p>
      </div>

      <div className="overflow-x-auto rounded-xl border-2 border-bubble-ink bg-white p-4">
        <div
          role="img"
          aria-label={`Calendar of texts per day. Monthly totals are listed below. Busiest: ${formatDay(busiest.date)}, ${busiest.count} texts.`}
          onPointerLeave={() => setHovered(null)}
          className="grid min-w-[40rem]"
          style={{
            gridTemplateColumns: `repeat(${weeks}, minmax(0, 1fr))`,
            gridTemplateRows: "1.25rem repeat(7, auto)",
          }}
        >
          {months.map((month) => (
            <span
              key={month.key}
              className="whitespace-nowrap text-xs text-bubble-ink/75"
              style={{ gridRow: 1, gridColumn: `${month.week} / span 4` }}
            >
              {month.label}
            </span>
          ))}
          {days.map((day, i) => {
            const slot = i + offset;
            const shade = cutoffs.filter((cutoff) => day.count > cutoff).length;
            return (
              <span
                key={day.date}
                onPointerEnter={() => setHovered(day)}
                className="group aspect-square p-px"
                style={{ gridRow: (slot % 7) + 2, gridColumn: Math.floor(slot / 7) + 1 }}
              >
                <span
                  className={`block h-full w-full rounded-[3px] group-hover:outline-2 group-hover:outline-bubble-ink ${day === busiest ? "outline-2 outline-bubble-ink" : ""}`}
                  style={{ background: day.count === 0 ? "#efedf5" : SHADES[shade] }}
                />
              </span>
            );
          })}
        </div>
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3 text-sm">
          <p>
            <strong>{formatNumber(shown.count)} texts</strong>{" "}
            {formatDay(shown.date, { weekday: "short", month: "short", day: "numeric" })}
          </p>
          <p aria-hidden className="flex items-center gap-1 text-xs">
            Fewer
            {SHADES.map((shade) => (
              <span key={shade} className="h-3 w-3 rounded-[3px]" style={{ background: shade }} />
            ))}
            More
          </p>
        </div>
      </div>

      <details className="text-sm">
        <summary className="w-fit cursor-pointer font-semibold">Monthly totals</summary>
        <dl className="mt-3 grid grid-cols-3 gap-x-8 gap-y-1 sm:grid-cols-4">
          {months.map((month) => (
            <div key={month.key} className="flex justify-between border-b border-bubble-ink/20">
              <dt>{month.label}</dt>
              <dd className="tabular-nums">{formatNumber(month.total)}</dd>
            </div>
          ))}
        </dl>
      </details>
    </div>
  );
}

function summarize(days: Day[]) {
  const busiest = days.reduce((best, day) => (day.count > best.count ? day : best));

  // Blank cells before day one, so each row is always the same weekday (Sunday on top).
  const offset = parseDay(days[0].date).getUTCDay();

  const months: { key: string; label: string; week: number; total: number }[] = [];
  days.forEach((day, i) => {
    const key = day.date.slice(0, 7);
    if (months.at(-1)?.key !== key) {
      months.push({
        key,
        label: formatDay(day.date, { month: "short" }),
        week: Math.floor((i + offset) / 7) + 1,
        total: 0,
      });
    }
    months[months.length - 1].total += day.count;
  });

  // Shade by rank (five equal-sized groups) so one huge day doesn't wash out the rest.
  const sorted = days.map((day) => day.count).sort((a, b) => a - b);
  const cutoffs = [0.2, 0.4, 0.6, 0.8].map((q) => sorted[Math.floor(q * (sorted.length - 1))]);

  return { busiest, months, cutoffs, offset, weeks: Math.ceil((days.length + offset) / 7) };
}
