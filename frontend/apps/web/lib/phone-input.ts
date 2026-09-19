// Compose the two UI controls into the API's existing single string field.
// Do not normalize or attempt to verify a real telephone number.
export function phoneInput(countryCode: string, input: string): { value: string; error?: string } {
  const number = input.trim();
  if (!number) return { value: "" };
  if ((number.match(/\p{Decimal_Number}/gu) || []).length < 2) {
    return { value: "", error: "Enter at least two digits in the phone number, or leave it blank." };
  }
  const value = countryCode + number;
  if (value.length > 64) return { value: "", error: "Country code and phone number must fit within 64 characters." };
  return { value };
}
