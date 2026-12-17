"use client";

import { AnimatePresence, motion } from "framer-motion";
import { useState, type ReactNode } from "react";

/** The fake retro window: title bar, scrolling marquee, content, footer. */
export function DesktopWindow({
  title,
  marquee,
  onClose,
  footer,
  children,
}: {
  title: string;
  marquee: string[];
  onClose: () => void;
  footer?: ReactNode;
  children: ReactNode;
}) {
  const [minimized, setMinimized] = useState(false);

  return (
    <motion.section
      aria-label={title}
      className="retro-window relative z-10 w-full max-w-4xl overflow-hidden rounded-[1.25rem]"
      initial={{ opacity: 0, y: 18, scale: 0.98 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ type: "spring", stiffness: 220, damping: 22 }}
    >
      <header className="title-bar flex items-center gap-3 px-3 py-2.5">
        <span aria-hidden className="h-4 w-4 rounded-full border-2 border-bubble-ink bg-bubble-mint" />
        <p className="flex-1 truncate font-pixel text-[10px] tracking-wide sm:text-xs">{title}</p>
        <div className="flex items-center gap-2">
          <button
            type="button"
            aria-label={minimized ? "Restore window" : "Minimize window"}
            onClick={() => setMinimized((current) => !current)}
            className="chrome-button bg-bubble-butter"
          >
            {minimized ? "□" : "_"}
          </button>
          <button
            type="button"
            aria-label="Close and return to Press Start"
            title="Back to Press Start"
            onClick={onClose}
            className="chrome-button bg-bubble-pink"
          >
            ×
          </button>
        </div>
      </header>

      <AnimatePresence initial={false}>
        {!minimized && (
          <motion.div
            key="body"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.28 }}
            className="overflow-hidden"
          >
            <Marquee items={marquee} />
            {children}
            {footer}
          </motion.div>
        )}
      </AnimatePresence>
    </motion.section>
  );
}

function Marquee({ items }: { items: string[] }) {
  // Two identical halves: sliding by exactly one half makes the loop seamless.
  return (
    <div className="marquee overflow-hidden border-b-[3px] border-bubble-ink bg-bubble-ink py-2 text-bubble-lime">
      <div className="marquee-track flex w-max">
        {[0, 1].map((half) => (
          <p key={half} aria-hidden={half === 1} className="flex shrink-0 font-pixel text-[10px]">
            {items.map((item) => (
              <span key={item} className="whitespace-nowrap px-6">
                ✦ {item}
              </span>
            ))}
          </p>
        ))}
      </div>
    </div>
  );
}
