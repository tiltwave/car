import type { Reservation } from "@carsharing/api-client/reservations";
import { reservationNotices } from "../lib/reservation-notices";

const noticeStyles = {
  warning: "border-warning bg-warning-surface text-warning",
  success: "border-success bg-success-surface text-success",
  error: "border-error bg-error-surface text-error",
  info: "border-info bg-info-surface text-info",
};

export function ReservationNotices({ row }: { row: Reservation }) {
  return <div className="mb-3 grid gap-2" role="status" aria-label={`Reservation ${row.number} status`} aria-atomic="true">
    {reservationNotices(row).map(notice => <div key={notice.title} className={`min-w-0 rounded-xl border-l-4 px-3 py-2 ${noticeStyles[notice.tone]}`}>
      <p className="break-words text-sm">
        <span className="font-semibold">{notice.title}</span>
        {notice.message && <>: <span>{notice.message}</span></>}
      </p>
    </div>)}
  </div>;
}
