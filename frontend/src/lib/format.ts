const CURRENCY = import.meta.env.VITE_CURRENCY ?? "PLN";

const moneyFormat = new Intl.NumberFormat(undefined, { style: "currency", currency: CURRENCY });
const dateTimeFormat = new Intl.DateTimeFormat(undefined, {
  dateStyle: "medium",
  timeStyle: "short",
});

/** Money from the API is a decimal string; work in integer cents to avoid float drift. */
export function toCents(amount: string): number {
  return Math.round(Number(amount) * 100);
}

export function formatMoney(amount: string | number): string {
  const cents = typeof amount === "number" ? amount : toCents(amount);
  return moneyFormat.format(cents / 100);
}

export function formatDateTime(iso: string): string {
  return dateTimeFormat.format(new Date(iso));
}

export function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong.";
}
