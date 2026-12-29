export type DnsType="A"|"AAAA"|"CNAME"|"MX"|"NS"|"TXT"|"CAA";
export type DnsPromptCode="invalid_shape"|"unsupported_type"|"invalid_owner"|"invalid_ttl"|"invalid_value"|"duplicate_record"|"rrset_ttl_mismatch"|"cname_multiple_targets"|"cname_coexistence"|"cname_self_target"|"null_mx_coexistence"|"caa_reserved_flags";
export type DnsScreening={
 kind:"offline_dns_record_screening_v1";record_count:number;supported_syntax_count:number;invalid_count:number;unsupported_count:number;
 supported_type_counts:Record<DnsType,number>;
 rows:{row:number;type_label:DnsType|"unknown"|"unsupported";status:"supported_syntax"|"invalid"|"unsupported"}[];
 review_prompts:{code:DnsPromptCode;rows:number[]}[];
 status:"manual_review_required";authoritative_dns:"not_checked";propagation:"not_checked";tls:"not_checked";changes:"not_executed";
};
export function reviewDnsRecords(text:string):DnsScreening;
