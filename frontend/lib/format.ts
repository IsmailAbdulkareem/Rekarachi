export const MATERIALS: Record<string, string> = {
  plastic: "Plastic bottles",
  paper: "Paper and cardboard",
  metal: "Metal",
  glass: "Glass",
  ewaste: "Electronics",
  other: "Other",
};

export const STATUS: Record<string, string> = {
  pending: "Pending",
  assigned: "Assigned",
  in_progress: "In Progress",
  resolved: "Resolved",
  open: "Open",
  accepted: "Accepted",
  weight_proposed: "Weight proposed",
  sold: "Sold",
  declined: "Declined",
};

export type Area = { id: string; name: string; lat: number; lng: number };

export const when = (iso: string) =>
  new Intl.DateTimeFormat("en-PK", { dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Karachi" }).format(new Date(iso));

/** Decimal strings from the API, e.g. "950.00" to "PKR 950.00". */
export const pkr = (value: string | number) =>
  "PKR " + Number(value).toLocaleString("en-PK", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export const weight = (min: string | null, max: string | null) =>
  !min ? "Weight unknown" : min === max || !max ? `${Number(min)} kg` : `${Number(min)}–${Number(max)} kg`;
