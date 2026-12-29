export interface Detail{name:string;detail:string}
export interface MetadataView{kind:string;engine:string;metadata:{name:string;columns:Detail[];indexes:Detail[];foreign_keys:Detail[]}[];aggregates:{group:string;name:string;value:string}[];limitations:string[]}
export function inspectMetadata(text:string):MetadataView;
