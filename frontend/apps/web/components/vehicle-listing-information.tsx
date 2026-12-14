import type { Vehicle } from "@carsharing/api-client/vehicles";
import { listingExplanation } from "../lib/vehicles";
import { Card } from "./ui";
import { VehicleStatus } from "./vehicle-summary";

export function VehicleListingInformation({ car }: { car: Vehicle }) {
  return <Card className="grid min-w-0 gap-5 border border-border" role="region" aria-label="Listing information">
    <h2 className="text-xl font-semibold">Listing information</h2>
    <div className="grid gap-2"><h3 className="text-sm font-medium">Review status</h3><VehicleStatus car={car} /></div>
    <div className="grid gap-2"><h3 className="text-sm font-medium">Rental visibility</h3>
      <p className={car.publication.is_public ? "text-success" : "text-muted"}>
        {car.publication.is_public ? "Available for rental · Visible to renters" : car.is_paused ? "Paused · Hidden from renters" : "Not available for rental · Hidden from renters"}
      </p><p className="text-sm text-muted">This is listing visibility, not availability for particular dates.</p>
    </div>
    <p className="text-sm text-muted">{listingExplanation(car)}</p>
    {car.review_note && <div className="rounded-xl bg-band p-4"><h3 className="text-sm font-semibold">Admin feedback</h3><p className="mt-2 whitespace-pre-wrap break-words text-sm">{car.review_note}</p></div>}
    <div className="grid gap-3 border-t border-border pt-4"><h3 className="text-sm font-medium">What needs attention</h3>
      {car.publication.requirements.length ? <ul className="list-disc space-y-2 pl-5 text-sm text-muted">{car.publication.requirements.map((item) => <li key={item}>{item}</li>)}</ul> : <p className="text-sm text-success">No outstanding listing requirements.</p>}
    </div>
  </Card>;
}
