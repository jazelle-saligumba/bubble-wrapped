"use client";

import { motion } from "framer-motion";
import { PixelMascot } from "../Decor";

export function PressStart({ onStart }: { onStart: () => void }) {
  return (
    <div className="flex min-h-[34rem] flex-col items-center justify-center gap-8 px-6 py-12 text-center">
      <PixelMascot />
      <div className="space-y-5">
        <h1 className="chunky-title font-pixel text-3xl leading-tight sm:text-5xl">
          Bubble
          <br />
          Wrapped
        </h1>
        <p className="mx-auto max-w-md text-base leading-7 text-bubble-ink/85">
          Your year in texts and calls, popped one bubble at a time.
        </p>
      </div>
      <motion.button
        type="button"
        onClick={onStart}
        whileHover={{ y: -3 }}
        className="bevel-button rounded-md px-8 py-5 font-pixel text-sm"
      >
        PRESS START
      </motion.button>
      <p className="text-sm text-bubble-ink/75">
        Demo mode: every name and number is made up.
      </p>
    </div>
  );
}
