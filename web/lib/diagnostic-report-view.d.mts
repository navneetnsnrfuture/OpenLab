export type CertificateMetadata={
 version:1;kind:"offline_public_certificate_metadata";sha256_der_fingerprint:string;sha256_input_bytes:string;
 checked_at_utc:string;not_before_utc:string;not_after_utc:string;
 declared_interval_state:"not_yet_valid"|"expired"|"within_declared_interval";remaining_seconds_to_not_after:number;
 public_key_algorithm:"RSA"|"EC"|"DSA"|"Ed25519"|"Ed448"|"Unknown";public_key_bits:number|null;
 signature_algorithm_oid:string;ca_flag_declared:boolean|null;san_dns_count:number;san_ip_count:number;
 wildcard_dns_entries:number;exact_san_match_for_supplied_identity:boolean|null;limitations:string[];
};
export type LocalHttpMetadata={
 kind:"local_loopback_http_smoke";method:"HEAD"|"GET";observed_status:number;elapsed_to_headers_ms:string;
 redirect_not_followed:boolean;header_presence:Record<"content-type"|"content-security-policy"|"x-content-type-options"|"referrer-policy"|"x-frame-options",boolean>;
 response_body_read:false;credentials_sent:false;limitations:string[];
};
export type HardwareMetadata={
 kind:"local_hardware_capacity_snapshot";os_family:string;architecture:string;
 logical_cpu_count:number|null;physical_memory_bytes:string|null;gpu_model:null;gpu_vram_bytes:null;
 disk_capacity_bytes:string|null;measured_average_watts:null;limitations:string[];
};
export type DiagnosticReport=CertificateMetadata|LocalHttpMetadata|HardwareMetadata;
export const LIMITATIONS:Readonly<Record<"certificate"|"http"|"hardware",readonly string[]>>;
export function parseDiagnosticReport(text:string):DiagnosticReport;
