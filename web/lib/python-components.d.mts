export interface PythonInventory{kind:string;packages:{name:string;version:string;declarations:number;hint:string|null}[];identified_declarations:number;unique_components:number;blank_or_comment_lines:number;omitted_lines:Record<string,number>;conflicting_names:string[];assumptions:string[]}
export interface PythonOsvReport{kind:string;matches:{advisory_id:string;name:string;version:string}[];explicit_versions_reviewed:number;unsupported_or_unchecked_entries:number;assumptions:string[]}
export function inventoryPython(text:string):PythonInventory;
export function matchPythonOsv(inventory:PythonInventory,text:string):PythonOsvReport;
