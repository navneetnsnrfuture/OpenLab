"""Experimental scoped read-only collection metadata review on trusted local Qdrant."""
import argparse
import base64
import binascii
import http.client
import json
import os
import re
import ssl
import stat
import sys
import time

MAX_RESPONSE=1_048_576
MAX_COLLECTIONS=20
NAME=re.compile(r"[A-Za-z0-9_-]{1,64}\Z",re.ASCII)
B64=re.compile(r"[A-Za-z0-9_-]+\Z",re.ASCII)
MAX_INT=(1<<64)-1


class InspectError(Exception):
    pass


def validate(port):
    if type(port) is not int or not 1<=port<=65535:
        raise InspectError("Port must be in 1..65535.")
    if any(k.upper().startswith(("QDRANT","SSL_CERT","SSLKEYLOGFILE")) for k in os.environ):
        raise InspectError("Clear Qdrant and TLS environment overrides.")


def _read_protected_file(path, limit):
    """Read only an explicit local POSIX owner-only file; never print path or content."""
    try:
        if (not isinstance(path, str) or not os.path.isabs(path)
                or os.path.realpath(path) != path or not hasattr(os, "O_NOFOLLOW")
                or not hasattr(os, "getuid")):
            raise ValueError()
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        try:
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or stat.S_IMODE(info.st_mode) not in {0o600, 0o400}
                    or info.st_nlink != 1 or not 1 <= info.st_size <= limit):
                raise ValueError()
            raw = os.read(fd, limit + 1)
            after = os.fstat(fd)
            if (len(raw) != info.st_size or after.st_size != info.st_size
                    or after.st_mtime_ns != info.st_mtime_ns):
                raise ValueError()
        finally:
            os.close(fd)
        return raw
    except (OSError, ValueError, UnicodeError):
        raise InspectError("Use absolute regular POSIX credential/CA files owned by you, mode 0600 or 0400.") from None


def read_token_file(path):
    raw = _read_protected_file(path, 4096).removesuffix(b"\n")
    if not raw or any(c in raw for c in (b"\n",b"\r",b"\x00")):
        raise InspectError("Invalid single-line token file.")
    try:
        return raw.decode("utf-8")
    except UnicodeError:
        raise InspectError("Invalid token file encoding.") from None


def make_tls_context(ca_file):
    # Only the explicitly supplied CA is trusted; no system trust fallback.
    try:
        ca = _read_protected_file(ca_file, 65536).decode("ascii")
        if "-----BEGIN CERTIFICATE-----" not in ca or "PRIVATE KEY" in ca:
            raise ValueError()
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.verify_mode = ssl.CERT_REQUIRED
        context.check_hostname = True
        context.hostname_checks_common_name = False
        context.load_verify_locations(cadata=ca)
        return context
    except InspectError:
        raise
    except (ValueError, UnicodeError, ssl.SSLError):
        raise InspectError("Invalid trusted CA certificate file.") from None



def _unique(pairs):
    data={}
    for key,value in pairs:
        if key in data:
            raise InspectError("Duplicate JSON field.")
        data[key]=value
    return data


def _invalid_constant(value):
    raise InspectError("Invalid JSON numeric value.")


def _json(raw):
    try:
        return json.loads(raw,object_pairs_hook=_unique,parse_constant=_invalid_constant)
    except (ValueError,UnicodeError,RecursionError):
        raise InspectError("Invalid structured response.") from None


def _segment(raw):
    if not B64.fullmatch(raw):
        raise InspectError("Use a canonical scoped JWT.")
    try:
        decoded=base64.urlsafe_b64decode(raw+"="*(-len(raw)%4))
    except (ValueError,binascii.Error):
        raise InspectError("Use a canonical scoped JWT.") from None
    if base64.urlsafe_b64encode(decoded).decode("ascii").rstrip("=")!=raw:
        raise InspectError("Use a canonical scoped JWT.")
    return decoded


def _claims(token,now=None):
    # This is a structural/local scope check, not independent signature verification.
    if not isinstance(token,str) or len(token)>4096 or token.count(".")!=2:
        raise InspectError("Only a protected scoped JWT file is accepted.")
    head,body,sig=token.split(".")
    if len(_segment(sig))!=32:
        raise InspectError("Invalid HS256 JWT signature format.")
    header=_json(_segment(head))
    payload=_json(_segment(body))
    if header!={"alg":"HS256","typ":"JWT"} or not isinstance(payload,dict) or set(payload)!={"exp","access"}:
        raise InspectError("Only the exact exp/access HS256 JWT profile is accepted.")
    now=int(time.time()) if now is None else now
    exp=payload["exp"]
    if type(exp) is not int or not now < exp <= now+86400:
        raise InspectError("Use an unexpired token with no more than 24 hours remaining.")
    access=payload["access"]
    if not isinstance(access,list) or not 1<=len(access)<=MAX_COLLECTIONS:
        raise InspectError("Use bounded collection-scoped read-only access, not global access.")
    names=set()
    for item in access:
        if (not isinstance(item,dict) or set(item)!={"collection","access"}
                or item["access"]!="r" or not isinstance(item["collection"],str)
                or not NAME.fullmatch(item["collection"]) or item["collection"] in names):
            raise InspectError("Only unique explicit collection read-only claims are accepted.")
        names.add(item["collection"])
    return names


class Transport:
    def __init__(self,token,context,port,names):
        self.token=token
        self.context=context
        self.port=port
        self.names=names
        self.deadline=time.monotonic()+25

    def get(self,operation,collection=None):
        if operation=="anonymous_list" and collection is None:
            path,authenticated,want,status_only="/collections",False,401,True
        elif operation=="version" and collection is None:
            path,authenticated,want,status_only="/",True,200,False
        elif operation=="scope_list" and collection is None:
            path,authenticated,want,status_only="/collections",True,200,False
        elif operation=="global_denial" and collection is None:
            path,authenticated,want,status_only="/cluster",True,403,True
        elif operation=="collection" and isinstance(collection,str) and NAME.fullmatch(collection) and collection in self.names:
            path,authenticated,want,status_only="/collections/"+collection,True,200,False
        else:
            raise InspectError("Unsupported or out-of-scope metadata request.")
        remaining=self.deadline-time.monotonic()
        if remaining<=0:
            raise InspectError("Local metadata review deadline exceeded.")
        conn=http.client.HTTPSConnection("127.0.0.1",self.port,context=self.context,timeout=min(5,remaining))
        try:
            headers={"Accept":"application/json","Accept-Encoding":"identity","Connection":"close"}
            if authenticated:
                headers["Authorization"]="Bearer "+self.token
            conn.request("GET",path,headers=headers)
            response=conn.getresponse()
            if response.status!=want:
                # Status-only authorization probes never read a response body.
                raise InspectError("Local authentication/scope or metadata response could not be verified.")
            if status_only:
                return None
            if response.getheader("Content-Encoding") not in (None,"identity"):
                raise InspectError("Unsupported metadata encoding.")
            raw=response.read(MAX_RESPONSE+1)
            if len(raw)>MAX_RESPONSE:
                raise InspectError("Metadata response exceeds byte bound.")
            return _json(raw)
        except InspectError:
            raise
        except Exception:
            raise InspectError("Local Qdrant TLS or metadata request failed.") from None
        finally:
            conn.close()


def _result(response):
    if not isinstance(response,dict) or response.get("status")!="ok" or not isinstance(response.get("result"),dict):
        raise InspectError("Unexpected Qdrant metadata response.")
    return response["result"]


def _list_names(response):
    entries=_result(response).get("collections")
    if not isinstance(entries,list) or len(entries)>MAX_COLLECTIONS:
        raise InspectError("Collection list exceeds supported scope.")
    names=set()
    for entry in entries:
        if not isinstance(entry,dict) or not isinstance(entry.get("name"),str) or not NAME.fullmatch(entry["name"]):
            raise InspectError("Unsupported collection metadata.")
        if entry["name"] in names:
            raise InspectError("Duplicate collection metadata.")
        names.add(entry["name"])
    return names


def _number(value):
    if value is None:
        return None
    if type(value) is not int or not 0<=value<=MAX_INT:
        raise InspectError("Invalid numerical collection metadata.")
    return value


def _config_count(value, dense=False):
    if value is None:
        return None
    if not isinstance(value,dict) or len(value)>1000:
        raise InspectError("Unsupported collection configuration size.")
    if dense and "size" in value and type(value["size"]) is int:
        return 1
    return len(value)


def _summary(name,response):
    data=_result(response)
    config=data.get("config")
    params=config.get("params") if isinstance(config,dict) else None
    if params is not None and not isinstance(params,dict):
        raise InspectError("Unexpected collection parameters.")
    params=params or {}
    status=data.get("status")
    if status not in ("green","yellow","red","grey"):
        status=None
    payload=data.get("payload_schema")
    if payload is not None and (not isinstance(payload,dict) or len(payload)>1000):
        raise InspectError("Unsupported payload index metadata size.")
    return {"name":name,"status":status,
            "reported_points_count":_number(data.get("points_count")),
            "reported_indexed_vectors_count":_number(data.get("indexed_vectors_count")),
            "reported_segments_count":_number(data.get("segments_count")),
            "shard_number":_number(params.get("shard_number")),
            "replication_factor":_number(params.get("replication_factor")),
            "dense_vector_config_count":_config_count(params.get("vectors"),True),
            "sparse_vector_config_count":_config_count(params.get("sparse_vectors")),
            "payload_index_field_count":None if payload is None else len(payload)}


def inspect_metadata(token_file,ca_file,port=6333):
    validate(port)
    context=make_tls_context(ca_file)
    token=read_token_file(token_file)
    names=_claims(token)
    t=Transport(token,context,port,names)
    try:
        t.get("anonymous_list")
        version=t.get("version")
        if not isinstance(version,dict) or version.get("version")!="1.21.0":
            raise InspectError("Use the exact tested trusted Qdrant 1.21.0 server.")
        if _list_names(t.get("scope_list"))!=names:
            raise InspectError("Server collection listing does not match exact JWT scope.")
        t.get("global_denial")
        collections=[_summary(name,t.get("collection",name)) for name in sorted(names)]
    finally:
        del token
    return {"version":1,"mode":"local_qdrant_metadata_only","collections":collections,
        "limitations":["Trusts local Qdrant TLS-authenticated server signature enforcement; not independent JWT signature or human identity verification.",
           "Exact collection-read claims, authenticated scope list and global-scope denial checked; not a general permission audit.",
           "Counts are reported metadata estimates, not exact queries; no points, payloads or vector values accessed."]}


class SafeParser(argparse.ArgumentParser):
    def error(self,message):
        self.exit(2,"Error: invalid command arguments. See --help.\n")


def main(argv=None):
    parser=SafeParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--token-file",required=True)
    parser.add_argument("--ca-file",required=True)
    parser.add_argument("--port",type=int,default=6333)
    args=parser.parse_args(argv)
    try:
        report=inspect_metadata(args.token_file,args.ca_file,args.port)
    except InspectError as exc:
        print("Error: "+str(exc),file=sys.stderr)
        return 2
    output=json.dumps(report,ensure_ascii=True,separators=(",",":"))
    if len(output.encode("ascii"))>MAX_RESPONSE:
        print("Error: metadata output exceeds byte bound.",file=sys.stderr)
        return 2
    print(output)
    return 0


if __name__=="__main__":
    raise SystemExit(main())
