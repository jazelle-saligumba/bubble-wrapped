"use client";

import { motion } from "framer-motion";

export function SoapBubble({ className, delay = 0 }: { className: string; delay?: number }) {
  return (
    <motion.div
      aria-hidden
      className={`soap-bubble pointer-events-none absolute rounded-full ${className}`}
      animate={{ y: [0, -14, 0] }}
      transition={{ duration: 5.5, delay, repeat: Infinity, ease: "easeInOut" }}
    />
  );
}

/** A sticker you can drag around the desktop. Original SVG art. */
export function Sticker({ shape, className }: { shape: "star" | "heart"; className: string }) {
  return (
    <motion.div
      aria-hidden
      drag
      dragMomentum={false}
      whileHover={{ scale: 1.1, rotate: 8 }}
      whileDrag={{ scale: 1.2 }}
      className={`absolute cursor-grab touch-none active:cursor-grabbing ${className}`}
    >
      <svg viewBox="0 0 48 48" className="h-full w-full drop-shadow-[3px_3px_0_rgb(36_27_69_/_0.35)]">
        <path
          d={
            shape === "star"
              ? "M24 3 L29 18 L45 24 L29 30 L24 45 L19 30 L3 24 L19 18 Z"
              : "M24 43 C4 29 3 17 8 10 C13 4 21 6 24 13 C27 6 35 4 40 10 C45 17 44 29 24 43 Z"
          }
          className={shape === "star" ? "fill-bubble-butter" : "fill-bubble-pink"}
          stroke="#241b45"
          strokeWidth="2.5"
          strokeLinejoin="round"
        />
        <circle cx="17" cy="17" r="2.5" fill="white" />
      </svg>
    </motion.div>
  );
}

export function PixelMascot() {
  return (
    <motion.div
      aria-hidden
      animate={{ y: [0, -6, 0] }}
      transition={{ duration: 1.6, repeat: Infinity, ease: "easeInOut" }}
      className="relative grid h-20 w-20 place-items-center rounded-full border-[3px] border-bubble-ink bg-bubble-sky shadow-[inset_-6px_-6px_0_#3eecd8,4px_4px_0_#241b45]"
    >
      <span className="absolute left-3 top-2.5 h-2 w-4 rounded-full bg-white/80" />
      <span className="flex flex-col items-center gap-1.5">
        <span className="flex gap-3">
          <span className="h-2.5 w-2.5 bg-bubble-ink" />
          <span className="h-2.5 w-2.5 bg-bubble-ink" />
        </span>
        <span className="h-1.5 w-4 bg-bubble-pink" />
      </span>
    </motion.div>
  );
}
