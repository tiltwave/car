import type { Reservation } from "@carsharing/api-client/reservations";

export type ReservationNotice = {
  tone: "warning" | "success" | "error" | "info";
  title: string;
  message: string;
};

export function handoverTime(value: string): string {
  return new Intl.DateTimeFormat("en-GB", { timeZone: "Africa/Addis_Ababa", dateStyle: "medium", timeStyle: "short", hour12: false }).format(new Date(value));
}

// Presentation only: status, permissions and return verification come from the API.
export function reservationNotices(row: Pick<Reservation, "status" | "canceled_role" | "cancellation_reason" | "cancellation_explanation" | "actual_return_at" | "can_cancel">): ReservationNotice[] {
  const notices: ReservationNotice[] = [];
  switch (row.status) {
    case "pending":
      notices.push({ tone: "warning", title: "Pending admin approval", message: "Request received. This is not a confirmed reservation yet." });
      break;
    case "approved":
      notices.push({ tone: "success", title: "Confirmed", message: "This reservation is confirmed." });
      break;
    case "canceled":
      notices.push({ tone: "error", title: row.canceled_role ? `Canceled by ${row.canceled_role}` : "Canceled", message: [row.cancellation_reason, row.cancellation_explanation].filter(Boolean).join(" — ") });
      break;
    case "declined":
      notices.push({ tone: "error", title: "Declined", message: "This reservation request was declined by the admin." });
      break;
    case "completed":
      notices.push({ tone: "info", title: "Completed · Return verified", message: row.actual_return_at ? `Returned ${handoverTime(row.actual_return_at)}.` : "The car’s return has been verified." });
      break;
  }
  // A canceled rental can still have a separately verified physical return.
  if (row.actual_return_at && row.status !== "completed") {
    notices.push({ tone: "info", title: "Return verified", message: `Returned ${handoverTime(row.actual_return_at)}.` });
  }
  if (!row.can_cancel && (row.status === "pending" || row.status === "approved")) {
    notices.push({ tone: "info", title: "Contact the office for changes", message: "For changes after collection or outside the cancellation deadline, please contact the office." });
  }
  return notices;
}
