// Dates are plain calendar days, so parse AND print them in UTC.
// Otherwise "2026-07-18" could show up as Jul 17 in US time zones.
export function parseDay(day: string): Date {
  return new Date(`${day}T00:00:00Z`);
}

export function formatDay(
  day: string,
  options: Intl.DateTimeFormatOptions = { month: "short", day: "numeric" },
): string {
  return parseDay(day).toLocaleDateString("en-US", { ...options, timeZone: "UTC" });
}

export function formatNumber(value: number): string {
  return value.toLocaleString("en-US");
}
