export function validRepo(name:unknown):name is string;
export type MetadataResult={requested:string;status:"error";message:string}|{requested:string;status:"ok";name:string;description:string|null;stars:number;last_update:string|null;last_push:string|null;archived:boolean;disabled:boolean;license:string|null;url:string;source:string;retrieved_at:string;working_status:"Not tested"};
export function getMetadata(name:string,fetcher?:typeof fetch,clock?:()=>string):Promise<MetadataResult>;
