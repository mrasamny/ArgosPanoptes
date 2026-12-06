/** Exact decimals for raw scores (AC-17.5): never floating point. A value is held as a
 * BigInt of millionths, the precision of the database's DECIMAL(14,6). */
const PATTERN = /^-?\d{1,8}(\.\d{1,6})?$/;
const SCALE = 1_000_000n;

export function parseDecimal(text: string): bigint | null {
  const value = text.trim();
  if (!PATTERN.test(value)) return null;
  const negative = value.startsWith("-");
  const [whole = "0", fraction = ""] = value.replace("-", "").split(".");
  const scaled = BigInt(whole) * SCALE + BigInt((fraction + "000000").slice(0, 6));
  return negative ? -scaled : scaled;
}

/** One string per value, as the server writes it: "7.50" → "7.5", "-0" → "0". */
export function formatDecimal(scaled: bigint): string {
  const negative = scaled < 0n;
  const abs = negative ? -scaled : scaled;
  const whole = abs / SCALE;
  const fraction = (abs % SCALE).toString().padStart(6, "0").replace(/0+$/, "");
  const text = fraction ? `${whole}.${fraction}` : `${whole}`;
  return negative && abs !== 0n ? `-${text}` : text;
}
