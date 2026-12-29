export type RecipeSignatureResult={
 manifest_schema_version:1;
 manifest_sha256:string;
 public_key_spki_sha256:string;
 signature_status:"valid_for_operator_selected_public_key";
 schema_status:"valid_closed_planning_manifest_v1";
 publisher_security:"not_verified";
 execution_status:"not_executed";
};
export function verifyRecipeSignature(manifestBytes:Uint8Array,signatureBytes:Uint8Array,pemBytes:Uint8Array,trustedFingerprint:string):Promise<RecipeSignatureResult>;
