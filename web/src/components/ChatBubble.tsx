"use client";

import { motion } from "framer-motion";
import { useEffect, useState, type ReactNode } from "react";

type From = "you" | "them";

/** Blue = you, gray = them, just like iMessage. */
export function ChatBubble({
  from,
  children,
  tapback,
  delay = 0,
}: {
  from: From;
  children: ReactNode;
  tapback?: string;
  delay?: number;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 16, scale: 0.85 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ type: "spring", stiffness: 320, damping: 20, delay }}
      className={`chat-bubble ${from === "you" ? "chat-bubble-you self-end" : "chat-bubble-them self-start"}`}
    >
      {children}
      {tapback && (
        <motion.span
          aria-hidden
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ type: "spring", stiffness: 500, damping: 14, delay: delay + 0.6 }}
          className={`absolute -top-4 grid h-8 w-8 place-items-center rounded-full border-2 border-white bg-[#e6e6ee] text-sm ${from === "you" ? "-left-4" : "-right-4"}`}
        >
          {tapback}
        </motion.span>
      )}
    </motion.div>
  );
}

/** Shows the "..." typing bubble for a moment, then reveals its children. */
export function TypingReveal({ children }: { children: ReactNode }) {
  const [typing, setTyping] = useState(true);

  useEffect(() => {
    const timer = setTimeout(() => setTyping(false), 900);
    return () => clearTimeout(timer);
  }, []);

  return typing ? <TypingDots /> : children;
}

export function TypingDots() {
  return (
    <div role="status" aria-label="Typing" className="chat-bubble chat-bubble-them flex gap-1.5 self-start">
      {[0, 1, 2].map((dot) => (
        <motion.span
          key={dot}
          className="h-2.5 w-2.5 rounded-full bg-bubble-ink/60"
          animate={{ y: [0, -5, 0] }}
          transition={{ duration: 0.7, delay: dot * 0.14, repeat: Infinity }}
        />
      ))}
    </div>
  );
}
