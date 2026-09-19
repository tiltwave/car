import type { VehicleInput, VehicleOptions } from "@carsharing/api-client/vehicles";
import { choiceLabel } from "../lib/vehicle-form";

export function VehicleFacts({ car, options }: { car: VehicleInput; options: VehicleOptions }) {
  const facts = [
    ["Make", car.make], ["Model", car.model], ["Model year", car.model_year],
    ["Category", choiceLabel(options, "categories", car.category)],
    ["Condition", choiceLabel(options, "conditions", car.condition)], ["Seats", car.seats],
    ["Transmission", choiceLabel(options, "transmissions", car.transmission)],
    ["Fuel type", choiceLabel(options, "fuel_types", car.fuel_type)],
    ["City", car.city], ["Neighborhood", car.neighborhood],
  ];
  return <dl className="grid grid-cols-1 gap-x-8 gap-y-5 text-sm sm:grid-cols-2">
    {facts.map(([label, value]) => <div key={label}><dt className="text-muted">{label}</dt><dd className="mt-1 font-medium break-words">{value}</dd></div>)}
  </dl>;
}
