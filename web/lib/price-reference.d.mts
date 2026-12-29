export interface PriceReference{provider:string;kind:string;identity:Record<string,string|boolean|null>;currency:string;source_url:string;checked_date:string;sha256_declared:string;dimensions:Record<string,string|boolean|null>[];flat_candidate:{unit:string;rate:string}|null;notes:string[]}
export interface NativeEstimate{kind:string;provider:string;currency:string;native_unit:string;quantity:string;rate:string;total:string;checked_date:string;source_url:string;sha256_declared:string;notes:string[]}
export function inspectPriceReference(text:string):PriceReference;
export function estimateNativeReference(text:string,quantity:string,unit:string,confirmed:boolean):NativeEstimate;
