"use client";

import { motion } from "framer-motion";
import { formatNumber } from "@/lib/format";

export type RankedRow = {
  id: string;
  name: string;
  detail?: string;
  sent: number;
  received: number;
};

/** A ranked list of sent/received bars. Rows arrive sorted, biggest first. */
export function RankedBars({
  headline,
  receivedLabel,
  rows,
}: {
  headline: string;
  receivedLabel: string;
  rows: RankedRow[];
}) {
  const topTotal = rows[0].sent + rows[0].received;

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <p className="text-2xl font-bold sm:text-3xl">{headline}</p>
        <p className="flex gap-4 text-sm">
          <Key className="bg-bubble-you" label="You sent" />
          <Key className="bg-bubble-them" label={receivedLabel} />
        </p>
      </div>
      <ol className="flex flex-col gap-2">
        {rows.map((row, rank) => {
          const total = row.sent + row.received;
          return (
            <li
              key={row.id}
              className="grid grid-cols-[1fr_auto] items-center gap-x-4 sm:grid-cols-[13rem_1fr_11rem]"
            >
              <p className="min-w-0 break-words font-bold leading-snug">
                {rank + 1}. {row.name}
                {row.detail && <span className="block text-xs font-normal">{row.detail}</span>}
              </p>
              <div aria-hidden className="order-last col-span-2 sm:order-none sm:col-span-1">
                <motion.div
                  className="flex h-4 origin-left gap-0.5"
                  style={{ width: `${(total / topTotal) * 100}%` }}
                  initial={{ scaleX: 0 }}
                  animate={{ scaleX: 1 }}
                  transition={{ duration: 0.6, delay: rank * 0.06, ease: "easeOut" }}
                >
                  <span className="bg-bubble-you" style={{ flexGrow: row.sent }} />
                  <span className="rounded-r bg-bubble-them" style={{ flexGrow: row.received }} />
                </motion.div>
              </div>
              <p className="text-right text-sm tabular-nums">
                <strong>{formatNumber(total)}</strong>{" "}
                <span className="text-xs">
                  ({formatNumber(row.sent)} / {formatNumber(row.received)})
                </span>
              </p>
            </li>
          );
        })}
      </ol>
    </div>
  );
}

function Key({ className, label }: { className: string; label: string }) {
  return (
    <span className="flex items-center gap-2">
      <span aria-hidden className={`h-3 w-3 rounded-sm ${className}`} />
      {label}
    </span>
  );
}
