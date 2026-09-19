import type { AvailabilityUpdate, VehicleAvailability } from "@carsharing/api-client/vehicles";

export const weekdayNames = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
export const availabilityModes = [
  { value: "every_day", label: "Every day" },
  { value: "weekends", label: "Weekends only" },
  { value: "selected_days", label: "Selected weekdays" },
] as const;

export function availabilityPayload(value: VehicleAvailability): AvailabilityUpdate {
  return { revision: value.revision, mode: value.mode,
    weekdays: value.mode === "selected_days" ? [...new Set(value.weekdays)].sort((a, b) => a - b) : [],
    blocked_dates: [...new Set(value.blocked_dates)].sort() };
}

export function calendarMonth(year: number, month: number) {
  const count = new Date(Date.UTC(year, month + 1, 0)).getUTCDate();
  const offset = (new Date(Date.UTC(year, month, 1)).getUTCDay() + 6) % 7;
  return { offset, dates: Array.from({ length: count }, (_, i) => `${year}-${String(month + 1).padStart(2, "0")}-${String(i + 1).padStart(2, "0")}`) };
}

// datetime-local deliberately represents Ethiopia time, not the browser's timezone.
export function ethiopiaInput(value: string): string {
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(value)) throw new Error("Choose a pickup date and time.");
  return `${value}:00+03:00`;
}

export function ethiopiaDisplay(value: string): string {
  return new Intl.DateTimeFormat("en-GB", { timeZone: "Africa/Addis_Ababa", dateStyle: "medium", timeStyle: "short" }).format(new Date(value));
}
