import { formatDay, formatNumber } from "@/lib/format";
import type { Stats } from "@/lib/stats";
import { ChatBubble, TypingReveal } from "../ChatBubble";
import { CountUp } from "../CountUp";
import { SlideFrame } from "./SlideFrame";

export function YearOverview({ stats }: { stats: Stats }) {
  const { texts, calls } = stats.yearOverview;
  const { coverage } = stats;

  return (
    <SlideFrame
      title="Your year, inflated"
      coverage={`Texts ${formatDay(coverage.texts.from)} to ${formatDay(coverage.texts.to)}${coverage.calls ? ` / Calls since ${formatDay(coverage.calls.from)}` : ""}`}
    >
      <TypingReveal>
        <div className="grid items-center gap-8 md:grid-cols-[1.1fr_1fr]">
          <div>
            <p className="text-6xl font-black tracking-tight sm:text-7xl">
              <CountUp value={texts.total} />
            </p>
            <p className="mt-1 text-xl font-semibold">texts flew through your phone</p>
            <p className="mt-4 flex flex-wrap gap-x-5 gap-y-1 text-sm">
              <Dot className="bg-bubble-you" label={`${formatNumber(texts.blue)} blue bubbles`} />
              <Dot className="bg-[#34c759]" label={`${formatNumber(texts.green)} green bubbles`} />
            </p>
          </div>
          <div className="flex flex-col gap-4">
            <ChatBubble from="them" delay={0.2}>
              You got <strong>{formatNumber(texts.received)}</strong>
            </ChatBubble>
            <ChatBubble from="you" delay={0.5} tapback="💖">
              and sent <strong>{formatNumber(texts.sent)}</strong>
            </ChatBubble>
            {coverage.calls && (
              <ChatBubble from="them" delay={0.9}>
                Plus <strong>{formatNumber(calls.minutes)} minutes</strong> on{" "}
                {formatNumber(calls.count)} calls since {formatDay(coverage.calls.from)}
              </ChatBubble>
            )}
          </div>
        </div>
      </TypingReveal>
    </SlideFrame>
  );
}

function Dot({ className, label }: { className: string; label: string }) {
  return (
    <span className="flex items-center gap-2">
      <span aria-hidden className={`h-3 w-3 rounded-full ${className}`} />
      {label}
    </span>
  );
}
