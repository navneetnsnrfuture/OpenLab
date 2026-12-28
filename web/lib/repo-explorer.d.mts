export function validRepo(name:unknown):name is string;
export type MetadataResult={requested:string;status:"error";message:string}|{requested:string;status:"ok";name:string;description:string|null;stars:number;last_update:string|null;last_push:string|null;archived:boolean;disabled:boolean;license:string|null;url:string;source:string;retrieved_at:string;working_status:"Not tested"};
export function getMetadata(name:string,fetcher?:typeof fetch,clock?:()=>string):Promise<MetadataResult>;
export type SearchQuery={keyword:string;topic:string;sort:"stars"|"updated";page:number};
export type SearchResult={status:"error";message:string}|{status:"ok";total_count:number;incomplete:boolean;query:string;page:number;sort:string;retrieved_at:string;source:string;results:MetadataResult[]};
export function validSearch(input:unknown):input is SearchQuery;
export function searchRepositories(input:SearchQuery,fetcher?:typeof fetch,clock?:()=>string):Promise<SearchResult>;
