export interface JsonFormatResult {
  kind:"json_format";
  formatted:string;
  compact:string;
  top_level_type:"object"|"array"|"string"|"number"|"boolean"|"null";
  assumptions:string[];
}
export interface JwtDecodeResult {
  kind:"jwt_decode_only";
  header:string;
  payload:string;
  signature_present:boolean;
  notice:string;
  limitations:string[];
}
export interface UuidValidationResult {
  kind:"uuid_validation";
  format_valid:boolean;
  valid:boolean;
  normalized:string|null;
  version:number|null;
  variant:"nil"|"max"|"rfc9562"|"ncs_reserved"|"microsoft_reserved"|"future_reserved"|"invalid";
  notice:string;
}
export interface UuidGenerationResult {
  kind:"uuid_v4_generation";
  uuids:string[];
  notice:string;
}
export interface CronField {
  field:string;
  expression:string;
  matches:number[];
  description:string;
}
export interface CronResult {
  kind:"cron_explanation";
  fields:CronField[];
  day_semantics:string;
  limitations:string[];
}
export interface StaticFinding {
  code:string;
  severity:"review"|"info";
  title:string;
  explanation:string;
  recommendation:string;
  line:number|null;
}
export interface StaticReview {
  findings:StaticFinding[];
  total_findings:number;
  findings_truncated:boolean;
  limitations:string[];
}
export interface DockerfileReview extends StaticReview {
  kind:"static_dockerfile_review";
  instruction_count:number;
  stage_count:number;
}
export interface HttpHeaderReview extends StaticReview {
  kind:"static_http_header_review";
  header_count:number;
  status_code:number|null;
}
export function formatJson(text:string,indent?:2|4):JsonFormatResult;
export function decodeJwt(text:string):JwtDecodeResult;
export function validateUuid(value:unknown):UuidValidationResult;
export function generateUuid(count?:number):UuidGenerationResult;
export function explainCron(text:string):CronResult;
export function reviewDockerfile(text:string):DockerfileReview;
export function reviewHttpHeaders(text:string):HttpHeaderReview;
