"use client";

import { AnimatePresence, MotionConfig, motion } from "framer-motion";
import { useCallback, useEffect, useState, type ComponentType } from "react";
import type { Stats } from "@/lib/stats";
import { SoapBubble, Sticker } from "./Decor";
import { DesktopWindow } from "./DesktopWindow";
import { MediaPlayer } from "./MediaPlayer";
import { BusiestDay } from "./slides/BusiestDay";
import { Loading } from "./slides/Loading";
import { MostTexted } from "./slides/MostTexted";
import { MostTextedGroups } from "./slides/MostTextedGroups";
import { PressStart } from "./slides/PressStart";
import { YearOverview } from "./slides/YearOverview";

// To add a slide: build its component, then add one line here.
const SLIDES: { title: string; Slide: ComponentType<{ stats: Stats }> }[] = [
  { title: "Year overview", Slide: YearOverview },
  { title: "Busiest day", Slide: BusiestDay },
  { title: "Most texted", Slide: MostTexted },
  { title: "Group chats", Slide: MostTextedGroups },
];
const TITLES = SLIDES.map((slide) => slide.title);
const LAST = SLIDES.length - 1;
const AUTOPLAY_MS = 9000;
const SWIPE_PX = 80;

const slideMotion = {
  enter: (direction: number) => ({ x: direction * 80, opacity: 0 }),
  center: { x: 0, opacity: 1 },
  exit: (direction: number) => ({ x: direction * -80, opacity: 0 }),
};

type Screen = "start" | "loading" | "slides";

export function BubbleWrappedApp({ stats }: { stats: Stats }) {
  const [screen, setScreen] = useState<Screen>("start");
  const [{ index, direction }, setPosition] = useState({ index: 0, direction: 1 });
  const [playing, setPlaying] = useState(false);
  const { Slide } = SLIDES[index];

  const goTo = useCallback((target: number) => {
    setPosition({ index: target, direction: 1 });
  }, []);

  const step = useCallback((amount: 1 | -1) => {
    setPosition((current) => ({
      index: Math.min(LAST, Math.max(0, current.index + amount)),
      direction: amount,
    }));
  }, []);

  const showSlides = useCallback(() => setScreen("slides"), []);

  function reset() {
    setScreen("start");
    setPlaying(false);
    goTo(0);
  }

  function togglePlay() {
    if (!playing && index === LAST) goTo(0); // replay from the top
    setPlaying(!playing);
  }

  // Autoplay: move on after a few seconds, and stop at the end.
  useEffect(() => {
    if (!playing) return;
    const timer = setTimeout(() => {
      if (index === LAST) setPlaying(false);
      else step(1);
    }, AUTOPLAY_MS);
    return () => clearTimeout(timer);
  }, [playing, index, step]);

  useEffect(() => {
    if (screen !== "slides") return;
    function onKeyDown(event: KeyboardEvent) {
      if (event.metaKey || event.ctrlKey || event.altKey) return;
      if (event.key === "ArrowRight") step(1);
      if (event.key === "ArrowLeft") step(-1);
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [screen, step]);

  return (
    <MotionConfig reducedMotion="user">
      <main className="desktop-wallpaper relative flex min-h-dvh items-center justify-center overflow-hidden px-4 py-8">
        <SoapBubble className="left-[4%] top-[14%] h-28 w-28" />
        <SoapBubble className="bottom-[10%] right-[4%] h-40 w-40" delay={0.4} />
        <SoapBubble className="right-[9%] top-[12%] h-16 w-16" delay={0.8} />
        <SoapBubble className="bottom-[16%] left-[9%] h-12 w-12" delay={1.2} />
        <Sticker shape="star" className="bottom-[34%] left-[3%] h-16 w-16" />
        <Sticker shape="heart" className="right-[4%] top-[38%] h-14 w-14" />

        <DesktopWindow
          title={stats.isSample ? "Bubble Wrapped (demo data)" : "Bubble Wrapped"}
          marquee={[
            "Welcome to your year in bubbles",
            "Everything stays in this browser",
            "No uploads, ever",
            "Drag the stickers around",
          ]}
          onClose={reset}
          footer={
            screen === "slides" && (
              <MediaPlayer
                titles={TITLES}
                index={index}
                playing={playing}
                onSelect={(target) => setPosition({ index: target, direction: target < index ? -1 : 1 })}
                onPrevious={() => step(-1)}
                onNext={() => step(1)}
                onTogglePlay={togglePlay}
              />
            )
          }
        >
          {screen === "start" && <PressStart onStart={() => setScreen("loading")} />}
          {screen === "loading" && <Loading onDone={showSlides} />}
          {screen === "slides" && (
            <AnimatePresence mode="wait" initial={false} custom={direction}>
              <motion.div
                key={index}
                custom={direction}
                variants={slideMotion}
                initial="enter"
                animate="center"
                exit="exit"
                transition={{ duration: 0.22 }}
                onPanEnd={(_, info) => {
                  const sideways = Math.abs(info.offset.x) > Math.abs(info.offset.y);
                  if (sideways && info.offset.x < -SWIPE_PX) step(1);
                  if (sideways && info.offset.x > SWIPE_PX) step(-1);
                }}
                className="touch-pan-y"
              >
                <Slide stats={stats} />
              </motion.div>
            </AnimatePresence>
          )}
        </DesktopWindow>
      </main>
    </MotionConfig>
  );
}
