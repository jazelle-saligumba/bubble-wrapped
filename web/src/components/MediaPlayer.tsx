"use client";

export function MediaPlayer({
  titles,
  index,
  playing,
  onSelect,
  onPrevious,
  onNext,
  onTogglePlay,
}: {
  titles: string[];
  index: number;
  playing: boolean;
  onSelect: (index: number) => void;
  onPrevious: () => void;
  onNext: () => void;
  onTogglePlay: () => void;
}) {
  return (
    <nav aria-label="Slide player" className="player-bar flex items-center gap-4 px-4 py-3 sm:px-6">
      <div className="flex items-center gap-2">
        <button
          type="button"
          aria-label="Previous slide"
          disabled={index === 0}
          onClick={onPrevious}
          className="player-button h-10 w-10"
        >
          <PlayerIcon path="M3 3h3v14H3z M17 3v14L7 10z" />
        </button>
        <button
          type="button"
          aria-label={playing ? "Pause" : "Play"}
          onClick={onTogglePlay}
          className="player-button player-button-main h-13 w-13"
        >
          <PlayerIcon path={playing ? "M4 3h4v14H4z M12 3h4v14h-4z" : "M5 2v16l13-8z"} />
        </button>
        <button
          type="button"
          aria-label="Next slide"
          disabled={index === titles.length - 1}
          onClick={onNext}
          className="player-button h-10 w-10"
        >
          <PlayerIcon path="M14 3h3v14h-3z M3 3v14l10-7z" />
        </button>
      </div>

      <div className="min-w-0 flex-1 rounded-lg border-2 border-bubble-ink bg-bubble-ink px-3 py-2 text-bubble-lime shadow-[inset_2px_2px_0_#000]">
        <div className="flex justify-between gap-3 font-pixel text-[9px] leading-4 sm:text-[10px]">
          <p aria-live="polite" className="truncate">
            {titles[index]}
          </p>
          <p>
            {index + 1}/{titles.length}
          </p>
        </div>
        <div className="flex gap-1.5">
          {titles.map((title, slide) => (
            <button
              key={title}
              type="button"
              aria-label={`Go to ${title}`}
              aria-current={slide === index ? "step" : undefined}
              onClick={() => onSelect(slide)}
              className="group flex-1 py-1.5"
            >
              <span
                className={`block h-2 rounded-full transition-colors ${slide <= index ? "bg-bubble-lime" : "bg-white/25 group-hover:bg-white/50"}`}
              />
            </button>
          ))}
        </div>
      </div>
    </nav>
  );
}

function PlayerIcon({ path }: { path: string }) {
  return (
    <svg aria-hidden viewBox="0 0 20 20" className="h-4 w-4 fill-current">
      <path d={path} />
    </svg>
  );
}
