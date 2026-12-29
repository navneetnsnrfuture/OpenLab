/** Precise local manual rate catalog and comparison. No provider rate fetch or storage. */
const FIELDS = Object.freeze(["provider","sku","region","currency","unit","unit_price","source_url","as_of"]);
const DECIMAL = /^(0|[1-9][0-9]{0,13})(\.[0-9]{1,12})?$/;
const DIGITS = 12;
const MAX_LIBRARY = 100;

function plainData(value, fields, label) {
  if (value === null || typeof value !== "object" || Array.isArray(value) ||
      ![Object.prototype, null].includes(Object.getPrototypeOf(value))) {
    throw new Error(label + " must be a plain data object.");
  }
  const ownKeys = Reflect.ownKeys(value);
  if (ownKeys.length !== fields.length || ownKeys.some(k => typeof k !== "string" || !fields.includes(k))) {
    throw new Error(label + " must contain exactly the documented fields.");
  }
  const result = Object.create(null);
  for (const field of fields) {
    const descriptor = Object.getOwnPropertyDescriptor(value, field);
    if (!descriptor || !Object.prototype.hasOwnProperty.call(descriptor,"value")) {
      throw new Error(label + " must contain ordinary data fields.");
    }
    result[field] = descriptor.value;
  }
  return result;
}
function text(value, field, max) {
  if (typeof value !== "string") throw new Error(field + " must be text.");
  const cleaned = value.trim();
  if (!cleaned || cleaned.length > max || Array.from(value).some(c => { const code=c.charCodeAt(0); return code<32 || code===127 || (code>=0x202a && code<=0x202e) || (code>=0x2066 && code<=0x2069); })) {
    throw new Error(field + " is required and must not contain control characters.");
  }
  return cleaned;
}
function decimal(value, field) {
  if (typeof value !== "string" || value.trim() !== value || !DECIMAL.test(value)) {
    throw new Error(field + " must be a nonnegative decimal string (up to 14 whole and 12 fractional digits).");
  }
  return value;
}
function dateKey(value) {
  if (typeof value !== "string" || value.trim() !== value || !/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(value)) {
    throw new Error("As-of date must use YYYY-MM-DD.");
  }
  const [year, month, day] = value.split("-").map(Number);
  const leap = year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
  const lengths = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  if (year < 1 || month < 1 || month > 12 || day < 1 || day > lengths[month - 1]) {
    throw new Error("As-of date must be a valid calendar date.");
  }
  return value;
}

/**
 * Return canonical public-domain-shaped HTTPS metadata URL, or null.
 * Never fetch or verify the destination. Reject query strings to avoid
 * accidentally keeping signed access parameters or account tokens.
 */
export function safeRateSource(value) {
  if (typeof value !== "string" || value.length > 2048 || !/^https:\/\//i.test(value) ||
      /[%](?:00|0a|0d)/i.test(value) ||
      value.includes("\\") || value.includes("?") ||
      Array.from(value).some(c => /\s/.test(c) || c.charCodeAt(0) < 32 || c.charCodeAt(0) === 127)) return null;
  try {
    const authority = value.slice(8).split(/[\/#]/, 1)[0];
    if (authority.includes("@")) return null;
    const url = new URL(value);
    if (url.protocol !== "https:" || url.username || url.password || url.port || url.search ||
        !/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*\.[a-z]{2,63}$/.test(url.hostname) ||
        url.hostname.endsWith(".localhost") || url.hostname.endsWith(".local") ||
        url.hostname.endsWith(".internal") || url.hostname.length > 253) return null;
    return url.href;
  } catch {
    return null;
  }
}

export function validateRate(rate) {
  const data = plainData(rate, FIELDS, "Rate");
  const provider = text(data.provider,"Provider",120);
  const sku = text(data.sku,"SKU",240);
  const region = text(data.region,"Region",120);
  const unit = text(data.unit,"Billing unit",80);
  if (typeof data.currency !== "string" || data.currency.trim() !== data.currency || !/^[A-Z]{3}$/.test(data.currency)) {
    throw new Error("Currency must be a three-letter uppercase billing code.");
  }
  const source_url = safeRateSource(data.source_url);
  if (source_url === null) {
    throw new Error("Source must be a public HTTPS documentation/pricing URL without credentials or query parameters.");
  }
  const as_of = dateKey(data.as_of);
  return {provider, sku, region, currency:data.currency, unit, unit_price:decimal(data.unit_price,"Unit price"), source_url, as_of};
}

export function validateRateLibrary(rates) {
  if (!Array.isArray(rates) || rates.length > MAX_LIBRARY) throw new Error("A local rate library may contain up to 100 rates.");
  // Reject gaps, custom properties and accessors before reading entries.
  const ownKeys = Reflect.ownKeys(rates);
  if (ownKeys.length !== rates.length + 1) throw new Error("Rate library must be a dense data array.");
  const result = [];
  for (let index = 0; index < rates.length; index++) {
    const item = Object.getOwnPropertyDescriptor(rates, String(index));
    if (!item || !Object.prototype.hasOwnProperty.call(item,"value")) throw new Error("Rate library must be a dense data array.");
    result.push(validateRate(item.value));
  }
  return result;
}

function scaled(value) {
  const [whole, frac = ""] = value.split(".");
  return BigInt(whole + frac.padEnd(DIGITS,"0"));
}
function formatScaled(number, scale) {
  if (number === BigInt(0)) return "0";
  const digits = number.toString().padStart(scale + 1,"0");
  const whole = digits.slice(0,-scale);
  const fraction = digits.slice(-scale).replace(/0+$/,"");
  return whole + (fraction ? "." + fraction : "");
}

/**
 * Compare only user-confirmed equivalent rates in the same currency/unit.
 * BigInt charges use a fixed-point exact representation, preserving up to
 * 24 product decimal places. Never convert amounts through Number.
 */
export function calculateRateComparison(data) {
  const input = plainData(data, ["quantity","acknowledge_equivalence","options"], "Comparison");
  if (input.acknowledge_equivalence !== true) {
    throw new Error("Confirm that the options use comparable service scope and billing units.");
  }
  const quantity = decimal(input.quantity,"Quantity");
  if (!Array.isArray(input.options) || input.options.length < 2 || input.options.length > 20) {
    throw new Error("Compare 2–20 manual rate options.");
  }
  const options = validateRateLibrary(input.options);
  const {currency, unit} = options[0];
  if (options.some(option => option.currency !== currency || option.unit !== unit)) {
    throw new Error("Comparison requires identical currency and billing unit. No conversion is performed.");
  }
  const values = options.map(option => scaled(quantity) * scaled(option.unit_price));
  const lowest = values.reduce((a,b) => a < b ? a : b);
  return {
    kind: "manual_rate_comparison",
    currency, unit, quantity,
    options: options.map((option,index) => ({...option, cost:formatScaled(values[index],2*DIGITS),
                                         delta_from_lowest:formatScaled(values[index]-lowest,2*DIGITS)})),
    lowest_cost: formatScaled(lowest,2*DIGITS),
    lowest_option_indices: values.flatMap((value,index) => value === lowest ? [index] : []),
    assumptions: [
      "User-entered rates and provenance, not independently verified provider prices.",
      "Exact quantity × listed unit price; only one unit and one currency per comparison. No exchange rate, taxes, tiers, commitments or other charges inferred.",
      "You confirmed scope and unit comparability. Equal units alone do not establish equivalent performance, regions, availability or service levels.",
      "Lowest listed calculation is not a cloud recommendation or procurement decision; verify current rates and all workload costs."
    ]
  };
}
