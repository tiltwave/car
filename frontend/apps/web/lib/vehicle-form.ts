import type { SearchOptions, Vehicle, VehicleInput, VehicleOptions } from "@carsharing/api-client/vehicles";

export type VehicleFormValues = {
  make: string; model: string; model_year: string; category: string; condition: string;
  seats: string; transmission: string; fuel_type: string; city: string; neighborhood: string;
  offers_without_driver: boolean; offers_with_driver: boolean;
  price_without_driver: string; price_with_driver: string;
};
export const carSteps = ["Car details", "Location", "Rental options", "Review"] as const;
// Offered by the web form; extend this list when more cities are supported.
// Existing API/database city strings are not rewritten by this UI choice list.
export const cityOptions = ["Addis Ababa"];

export function selectedCity(city: string): string {
  return cityOptions.includes(city) ? city : "";
}

// Use the same active records as renter search. Keep an existing text value
// explicitly selectable for this car only; never guess or replace its location.
export function neighborhoodChoices(neighborhoods: SearchOptions["neighborhoods"], saved = "") {
  const choices = neighborhoods.map(({ name }) => ({ value: name, label: name }));
  if (saved && !choices.some(choice => choice.value === saved)) {
    choices.unshift({ value: saved, label: `${saved} (current saved location)` });
  }
  return choices;
}
export const stepFields = [
  ["make", "model", "model_year", "category", "condition", "seats", "transmission", "fuel_type"],
  ["city", "neighborhood"],
  ["offers_without_driver", "offers_with_driver", "price_without_driver", "price_with_driver"],
] as const;

export function initialCarValues(car?: Vehicle): VehicleFormValues {
  return {
    make: car?.make ?? "", model: car?.model ?? "", model_year: car ? String(car.model_year) : "",
    category: car?.category ?? "", condition: car?.condition ?? "", seats: car ? String(car.seats) : "",
    transmission: car?.transmission ?? "", fuel_type: car?.fuel_type ?? "",
    city: car?.city ?? cityOptions[0], neighborhood: car?.neighborhood ?? "",
    offers_without_driver: car?.offers_without_driver ?? true, offers_with_driver: car?.offers_with_driver ?? false,
    price_without_driver: car?.price_without_driver ?? "", price_with_driver: car?.price_with_driver ?? "",
  };
}

// Presentation conversion only. Choice validity, pricing and lifecycle rules are
// enforced by Django. Omitted prices mean admin pricing, never zero/free.
export function carPayload(values: VehicleFormValues): VehicleInput {
  return {
    make: values.make.trim(), model: values.model.trim(), model_year: Number(values.model_year),
    category: values.category as VehicleInput["category"], condition: values.condition as VehicleInput["condition"],
    seats: Number(values.seats), transmission: values.transmission as VehicleInput["transmission"],
    fuel_type: values.fuel_type as VehicleInput["fuel_type"], city: values.city.trim(), neighborhood: values.neighborhood.trim(),
    offers_without_driver: values.offers_without_driver, offers_with_driver: values.offers_with_driver,
    price_without_driver: values.offers_without_driver && values.price_without_driver.trim() ? values.price_without_driver.trim() : null,
    price_with_driver: values.offers_with_driver && values.price_with_driver.trim() ? values.price_with_driver.trim() : null,
  };
}

export function firstErrorStep(fields: Record<string, string>): number {
  const index = stepFields.findIndex((keys) => keys.some((key) => fields[key]));
  return index < 0 ? 3 : index;
}

export function choiceLabel(options: VehicleOptions, group: "categories" | "conditions" | "transmissions" | "fuel_types", value: string) {
  return options[group].find((choice) => choice.value === value)?.label ?? value;
}
