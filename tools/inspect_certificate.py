"""Inspect one explicit trusted public X.509 certificate offline; never connect or validate a TLS endpoint."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib
import ipaddress
import json
import re
import sys
from tools.recipe_signature_verify import _read_local, VerificationError
MAX=128*1024
class CertificateError(Exception): pass

def expected_identity(value):
    if value is None:return None
    if not isinstance(value,str) or not 1<=len(value)<=253 or not value.isascii():
        raise CertificateError("Use an exact ASCII DNS name or IP literal, not URL, wildcard or port.")
    try:return ("ip",ipaddress.ip_address(value))
    except ValueError:pass
    if value.endswith("."):value=value[:-1]
    parts=value.split(".")
    if len(parts)<2 or any(not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?",p) for p in parts):
        raise CertificateError("Use an exact ASCII DNS name or IP literal, not URL, wildcard or port.")
    return ("dns",value.lower())

def inspect(raw, expected=None, checked=None):
    ident=expected_identity(expected)
    if not isinstance(raw,bytes) or not 1<=len(raw)<=MAX or not re.fullmatch(rb"-----BEGIN CERTIFICATE-----\r?\n(?:[A-Za-z0-9+/=]{1,76}\r?\n)+-----END CERTIFICATE-----\r?\n?",raw):
        raise CertificateError("Provide exactly one public certificate PEM; private keys and bundles refused.")
    checked=datetime.now(timezone.utc) if checked is None else checked
    if not isinstance(checked,datetime) or checked.tzinfo is None:
        raise CertificateError("Use timezone-aware UTC check time.")
    checked=checked.astimezone(timezone.utc)
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import rsa,ec,ed25519,ed448,dsa
        cert=x509.load_pem_x509_certificate(raw)
        key=cert.public_key()
        if isinstance(key,rsa.RSAPublicKey):algorithm,bits="RSA",key.key_size
        elif isinstance(key,ec.EllipticCurvePublicKey):algorithm,bits="EC",key.key_size
        elif isinstance(key,ed25519.Ed25519PublicKey):algorithm,bits="Ed25519",256
        elif isinstance(key,ed448.Ed448PublicKey):algorithm,bits="Ed448",456
        elif isinstance(key,dsa.DSAPublicKey):algorithm,bits="DSA",key.key_size
        else:algorithm,bits="Unknown",None
        try:san=cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        except x509.ExtensionNotFound:san=None
        dns=san.get_values_for_type(x509.DNSName) if san else []
        ips=san.get_values_for_type(x509.IPAddress) if san else []
        if len(dns)+len(ips)>1000:raise CertificateError("Certificate SAN metadata exceeds supported bounds.")
        try:ca=cert.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
        except x509.ExtensionNotFound:ca=None
        exact=None
        if ident:
            exact=ident[1] in ips if ident[0]=="ip" else any(name.lower().rstrip(".")==ident[1] for name in dns)
        nb,na=cert.not_valid_before_utc,cert.not_valid_after_utc
        if nb>na:raise CertificateError("Certificate validity interval invalid.")
        state="not_yet_valid" if checked<nb else "expired" if checked>na else "within_declared_interval"
        return {"version":1,"kind":"offline_public_certificate_metadata","sha256_der_fingerprint":cert.fingerprint(hashes.SHA256()).hex(),
            "sha256_input_bytes":hashlib.sha256(raw).hexdigest(),"checked_at_utc":checked.isoformat(),
            "not_before_utc":nb.isoformat(),"not_after_utc":na.isoformat(),"declared_interval_state":state,
            "remaining_seconds_to_not_after":int((na-checked).total_seconds()),
            "public_key_algorithm":algorithm,"public_key_bits":bits,"signature_algorithm_oid":cert.signature_algorithm_oid.dotted_string,
            "ca_flag_declared":ca,"san_dns_count":len(dns),"san_ip_count":len(ips),
            "wildcard_dns_entries":sum(name.startswith("*.") for name in dns),
            "exact_san_match_for_supplied_identity":exact,
            "limitations":["Metadata from explicit trusted public certificate file only. No endpoint connection, chain/signature/trust/revocation validation or current server certificate check.",
                "Exact ASCII requested SAN matching only; wildcard, IDNA conversion, CN fallback and full hostname verification unsupported. No actual SAN/subject/issuer names, serial number or identity value exported.",
                "Time/key metadata and exact match do not establish TLS security, certificate ownership, CA trust or correct deployment. Clock accuracy and source provenance depend on operator."]}
    except CertificateError:raise
    except Exception:raise CertificateError("Public certificate parsing failed; confirm single valid PEM and supported algorithm.") from None

class SafeParser(argparse.ArgumentParser):
    def error(self,message):self.exit(2,"Invalid arguments. See --help.\n")
def main(argv=None):
    p=SafeParser(description=__doc__);p.add_argument("--certificate",required=True);p.add_argument("--expected-identity",help="Optional exact ASCII DNS or IP (not full hostname verification).")
    a=p.parse_args(argv)
    try:result=inspect(_read_local(a.certificate,1,MAX),a.expected_identity)
    except (CertificateError,VerificationError):
        print("Offline public certificate inspection refused. Supply a trusted regular single certificate PEM and valid explicit identity.",file=sys.stderr);return 2
    print(json.dumps(result,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
