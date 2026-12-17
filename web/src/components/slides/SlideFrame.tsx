import type { ReactNode } from "react";

/** Shared slide layout. Coverage is required so no slide can forget it. */
export function SlideFrame({
  title,
  coverage,
  children,
}: {
  title: string;
  coverage: string;
  children: ReactNode;
}) {
  return (
    <div className="flex min-h-[30rem] flex-col gap-6 px-6 py-7 sm:px-10">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <h2 className="font-pixel text-base leading-relaxed sm:text-xl">{title}</h2>
        <p className="coverage-sticker">{coverage}</p>
      </div>
      <div className="flex flex-1 flex-col justify-center">{children}</div>
    </div>
  );
}
