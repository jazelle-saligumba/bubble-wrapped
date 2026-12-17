"use client";

import { AnimatePresence, motion } from "framer-motion";
import { useState } from "react";

export function PressStartScreen() {
  const [minimized, setMinimized] = useState(false);
  const [started, setStarted] = useState(false);

  return (
    <main className="desktop-wallpaper relative flex min-h-dvh items-center justify-center overflow-hidden px-4 py-10">
      <SoapBubble className="left-[8%] top-[14%] h-24 w-24" delay={0} />
      <SoapBubble className="right-[10%] bottom-[12%] h-36 w-36" delay={0.4} />
      <SoapBubble className="right-[18%] top-[18%] h-14 w-14" delay={0.8} />

      <motion.section
        aria-label="Bubble Wrapped"
        className="retro-window relative z-10 w-full max-w-2xl overflow-hidden rounded-[1.25rem]"
        initial={{ opacity: 0, y: 18, scale: 0.98 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ type: "spring", stiffness: 220, damping: 22 }}
      >
        <header className="title-bar flex items-center gap-3 px-3 py-2">
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              aria-label="Close"
              title="This window stays open"
              className="chrome-button rounded-sm bg-bubble-pink"
            />
            <button
              type="button"
              aria-label={minimized ? "Restore window" : "Minimize window"}
              aria-pressed={minimized}
              onClick={() => setMinimized((open) => !open)}
              className="chrome-button rounded-sm bg-bubble-butter"
            />
          </div>
          <p className="flex-1 text-center font-pixel text-[10px] tracking-wide text-bubble-ink sm:text-xs">
            Bubble Wrapped
          </p>
          <span className="w-12" aria-hidden />
        </header>

        <AnimatePresence initial={false}>
          {!minimized && (
            <motion.div
              key="desktop"
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.28 }}
              className="overflow-hidden"
            >
              <div className="flex flex-col items-center gap-8 px-6 py-12 text-center sm:px-12">
                <PixelMascot />
                <div className="space-y-4">
                  <h1 className="font-pixel text-2xl leading-relaxed text-bubble-ink sm:text-3xl">
                    PRESS START
                  </h1>
                  <p className="mx-auto max-w-md text-sm leading-6 text-bubble-ink/80 sm:text-base">
                    {started
                      ? "Date range, people to skip, and blocked words will live on this screen."
                      : "A year of bubbles, still on your computer."}
                  </p>
                </div>
                <motion.button
                  type="button"
                  onClick={() => setStarted(true)}
                  whileHover={{ y: -2 }}
                  whileTap={{ y: 2, x: 2 }}
                  className="bevel-button font-pixel rounded-md px-6 py-4 text-[11px] leading-relaxed text-bubble-ink sm:text-xs"
                >
                  {started ? "READY" : "PRESS START"}
                </motion.button>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </motion.section>
    </main>
  );
}

function SoapBubble({ className, delay }: { className: string; delay: number }) {
  return (
    <motion.div
      aria-hidden
      className={`pointer-events-none absolute rounded-full border border-white/70 bg-white/20 shadow-[inset_-8px_-10px_0_rgb(255_255_255_/_0.35),inset_8px_10px_0_rgb(183_192_255_/_0.35)] ${className}`}
      animate={{ y: [0, -12, 0] }}
      transition={{ duration: 5.5, delay, repeat: Infinity, ease: "easeInOut" }}
    />
  );
}

function PixelMascot() {
  return (
    <div
      aria-hidden
      className="grid h-16 w-16 place-items-center rounded-full border-[3px] border-bubble-ink bg-bubble-sky shadow-[inset_-6px_-6px_0_#3eecd8,4px_4px_0_#241b45]"
    >
      <span className="flex gap-2">
        <span className="h-2.5 w-2.5 bg-bubble-ink" />
        <span className="h-2.5 w-2.5 bg-bubble-ink" />
      </span>
    </div>
  );
}
