const INDIA = "en-IN";
const RUPEES = { style: "currency", currency: "INR" } as const;

export const { format: rupees } = new Intl.NumberFormat(INDIA, RUPEES);

export const { format: wholeRupees } = new Intl.NumberFormat(INDIA, {
  ...RUPEES,
  maximumFractionDigits: 0,
});

export const { format: rupeeChange } = new Intl.NumberFormat(INDIA, {
  ...RUPEES,
  signDisplay: "exceptZero",
});

export const { format: percent } = new Intl.NumberFormat(INDIA, {
  style: "percent",
  maximumFractionDigits: 1,
});

export const { format: tablePercent } = new Intl.NumberFormat(INDIA, {
  style: "percent",
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});

export const { format: count } = new Intl.NumberFormat(INDIA);

const MONTH = new Intl.DateTimeFormat(INDIA, { month: "long" });
const WEEKDAY = new Intl.DateTimeFormat(INDIA, { weekday: "long" });

export const monthName = (month: number) => MONTH.format(new Date(2024, month - 1));

export const weekdayName = (daysAfterMonday: number) =>
  WEEKDAY.format(new Date(2024, 0, 1 + daysAfterMonday));
