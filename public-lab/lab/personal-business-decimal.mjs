/** Bounded, exact internal decimal arithmetic. All public amounts are strings or null. */
const DECIMAL = /^(0|[1-9][0-9]{0,13})(\.[0-9]{1,12})?$/;
const INTEGER = /^(0|[1-9][0-9]{0,13})$/;
const ZERO = BigInt(0);
const ONE = BigInt(1);
const TWO = BigInt(2);
const TEN = BigInt(10);
const HUNDRED = BigInt(100);

export const zero = Object.freeze({n:ZERO,s:0});
export const one = Object.freeze({n:ONE,s:0});
const pow10 = n => TEN ** BigInt(n);

export function inputs(value, allowed, required, label) {
  if (value === null || typeof value !== "object" || Array.isArray(value) ||
      ![Object.prototype,null].includes(Object.getPrototypeOf(value))) {
    throw new Error(label + " must be an ordinary data object.");
  }
  const own = Reflect.ownKeys(value);
  if (own.some(k => typeof k !== "string" || !allowed.includes(k))) {
    throw new Error(label + " contains unsupported fields.");
  }
  const result = Object.create(null);
  for (const field of allowed) {
    const desc = Object.getOwnPropertyDescriptor(value,field);
    if (!desc) {
      if (required.includes(field)) throw new Error("A required " + label.toLowerCase() + " field is missing.");
      result[field] = null;
    } else {
      if (!Object.prototype.hasOwnProperty.call(desc,"value")) throw new Error(label + " must contain ordinary data fields.");
      result[field] = desc.value === undefined ? null : desc.value;
    }
  }
  return result;
}
export function currency(value) {
  if (typeof value !== "string" || value.trim() !== value || !/^[A-Z]{3}$/.test(value)) {
    throw new Error("Currency must be a three-letter uppercase billing code.");
  }
  return value;
}
export function amount(value, field, integer = false) {
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || value.trim() !== value || !(integer ? INTEGER : DECIMAL).test(value)) {
    throw new Error(field + (integer ? " must be a nonnegative whole-number string (up to 14 digits)." :
      " must be a nonnegative decimal string (up to 14 whole and 12 fractional digits)."));
  }
  const [whole,fraction=""] = value.split(".");
  return {n:BigInt(whole + fraction), s:fraction.length};
}
export function out(value) {
  if (value === null || value === undefined) return null;
  if (value.n === ZERO) return "0";
  const negative = value.n < ZERO;
  const raw = (negative ? -value.n : value.n).toString().padStart(value.s+1,"0");
  if (!value.s) return (negative ? "-" : "") + raw;
  const whole = raw.slice(0,-value.s);
  const frac = raw.slice(-value.s).replace(/0+$/,"");
  return (negative ? "-" : "") + whole + (frac ? "."+frac : "");
}
export function sign(value) {
  return value.n < ZERO ? -1 : value.n > ZERO ? 1 : 0;
}
export function compare(a,b) {
  const scale = Math.max(a.s,b.s);
  const an = a.n*pow10(scale-a.s), bn = b.n*pow10(scale-b.s);
  return an < bn ? -1 : an > bn ? 1 : 0;
}
export function add(a,b) {
  const scale = Math.max(a.s,b.s);
  return {n:a.n*pow10(scale-a.s)+b.n*pow10(scale-b.s),s:scale};
}
export function neg(a) { return {n:-a.n,s:a.s}; }
export function subtract(a,b) { return add(a,neg(b)); }
export function multiply(a,b) { return {n:a.n*b.n,s:a.s+b.s}; }
export function dividePower10(a,n) { return {n:a.n,s:a.s+n}; }
/** Exact division by 2**exponent: multiply by 5**exponent and shift base-10 scale. */
export function dividePower2(a,exponent) {
  return {n:a.n*(BigInt(5)**BigInt(exponent)),s:a.s+exponent};
}
export function divideRound(a,b,scale=6) {
  if (sign(b) <= 0) return null;
  const negative = sign(a)<0;
  const n = (negative ? -a.n : a.n)*pow10(b.s+scale);
  const d = b.n*pow10(a.s);
  let quotient = n/d;
  const remainder = n%d;
  if (remainder*TWO>d || (remainder*TWO===d && quotient%TWO!==ZERO)) quotient+=ONE;
  return {n:negative ? -quotient : quotient,s:scale};
}
export function percent(a,b) {
  return divideRound(multiply(a,{n:HUNDRED,s:0}),b,6);
}
export function ceilDivideNonnegative(a,b) {
  if (sign(a)<0 || sign(b)<=0) return null;
  const n=a.n*pow10(b.s), d=b.n*pow10(a.s);
  return {n:n/d+(n%d===ZERO?ZERO:ONE),s:0};
}
export function sumKnown(values) {
  const known=values.filter(value=>value!==null);
  return known.length ? known.reduce(add,zero) : null;
}
export function sumComplete(values) {
  return values.some(value=>value===null) ? null : values.reduce(add,zero);
}
export function hourBound(value,field) {
  if (value!==null && compare(value,{n:BigInt(744),s:0})>0) throw new Error(field+" must be 0–744 hours per month.");
  return value;
}
export function energy(watts,hours,tariff) {
  const kwh = watts!==null && hours!==null ? dividePower10(multiply(watts,hours),3) : null;
  const cost = kwh!==null && tariff!==null ? multiply(kwh,tariff) : null;
  return {kwh,cost};
}
export function component(key,name,value) { return {key,name,cost:out(value)}; }
