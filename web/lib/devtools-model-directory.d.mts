export type AiGpuCategory="model"|"hosted"|"gpu"|"runtime";
export interface AiGpuEntry {
  readonly id:string;
  readonly name:string;
  readonly category:AiGpuCategory;
  readonly provider:string;
  readonly source_url:string;
  readonly purpose:string;
  readonly memory_note:string;
  readonly cost_note:string;
}
export const AI_GPU_DIRECTORY:readonly AiGpuEntry[];
export const AI_GPU_DIRECTORY_NOTICE:string;
export function searchAiGpuDirectory(query?:string,category?:AiGpuCategory|"all"):AiGpuEntry[];
