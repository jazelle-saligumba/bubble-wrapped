"use client";

import { motion } from "framer-motion";
import { useEffect } from "react";
import { TypingDots } from "../ChatBubble";

const LOADING_SECONDS = 2.4;

export function Loading({ onDone }: { onDone: () => void }) {
  useEffect(() => {
    const timer = setTimeout(onDone, LOADING_SECONDS * 1000);
    return () => clearTimeout(timer);
  }, [onDone]);

  return (
    <div className="flex min-h-[34rem] flex-col items-center justify-center gap-8 px-6">
      <div>
        <TypingDots />
      </div>
      <p className="font-pixel text-sm">Inflating bubbles...</p>
      <div className="h-7 w-72 border-[3px] border-bubble-ink bg-white p-1">
        <motion.div
          className="loading-blocks h-full origin-left"
          initial={{ clipPath: "inset(0 100% 0 0)" }}
          animate={{ clipPath: "inset(0 0% 0 0)" }}
          transition={{ duration: LOADING_SECONDS - 0.2, ease: "linear" }}
        />
      </div>
    </div>
  );
}
