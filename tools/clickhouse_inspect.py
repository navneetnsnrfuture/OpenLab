"""Experimental metadata-only inspector for a trusted local ClickHouse server."""
import argparse
import base64
import http.client
import json
import os
import re
import ssl
import stat
import sys
from urllib.parse import urlencode

IDENT=re.compile(r"[a-z_][a-z0-9_]{0,62}\Z",re.ASCII)
MAX_OUTPUT=1_048_576
MAX_TABLES=100
MAX_COLUMNS=5000
ENGINES="'MergeTree','ReplacingMergeTree','SummingMergeTree','AggregatingMergeTree','CollapsingMergeTree','VersionedCollapsingMergeTree','GraphiteMergeTree','Memory','Log','TinyLog','StripeLog'"
QUERIES={
 "identity":"""SELECT currentUser() AS user, version() AS version,
 getSetting('readonly') AS readonly, getSetting('max_execution_time') AS seconds,
 getSetting('max_result_rows') AS rows, getSetting('max_result_bytes') AS bytes,
 getSetting('max_memory_usage') AS memory, getSetting('max_threads') AS threads,
 getSetting('result_overflow_mode') AS result_mode, getSetting('timeout_overflow_mode') AS timeout_mode,
 getSetting('timeout_before_checking_execution_speed') AS timeout_delay""",
 "roles":"SHOW ENABLED ROLES",
 "grants":"SHOW GRANTS",
 "tables":f"""SELECT name,engine FROM system.tables WHERE database={{db:String}}
 AND is_temporary=0 AND engine IN ({ENGINES}) ORDER BY name LIMIT 101""",
 "columns":f"""SELECT c.table,c.name,c.position,c.type,c.default_kind,c.is_in_primary_key,c.is_in_sorting_key
 FROM system.columns AS c INNER JOIN system.tables AS t ON c.database=t.database AND c.table=t.name
 WHERE c.database={{db:String}} AND t.is_temporary=0 AND t.engine IN ({ENGINES})
 ORDER BY c.table,c.position LIMIT 5001""",
}


class InspectError(Exception):
    pass


def validate(database,user,port):
    if any(not isinstance(x,str) or not IDENT.fullmatch(x) for x in (database,user)):
        raise InspectError("Use simple lowercase database and account identifiers.")
    if database in {"system","information_schema","default"} or user=="default":
        raise InspectError("Use a dedicated application database and named inspection account.")
    if type(port) is not int or not 1 <= port <= 65535:
        raise InspectError("Port must be in 1..65535.")
    if any(k.upper().startswith(("CLICKHOUSE","SSL_CERT","SSLKEYLOGFILE")) for k in os.environ):
        raise InspectError("Clear ClickHouse and TLS environment overrides.")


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


def read_password_file(path):
    raw = _read_protected_file(path, 4096).removesuffix(b"\n")
    if not raw or any(c in raw for c in (b"\n",b"\r",b"\x00")):
        raise InspectError("Invalid single-line password file.")
    try:
        return raw.decode("utf-8")
    except UnicodeError:
        raise InspectError("Invalid password file encoding.") from None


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
    result={}
    for key,value in pairs:
        if key in result:
            raise InspectError("Duplicate response field.")
        result[key]=value
    return result


class Transport:
    def __init__(self,user,password,context,port,database):
        self.authorization="Basic "+base64.b64encode((user+":"+password).encode("utf-8")).decode("ascii")
        self.context=context
        self.port=port
        self.database=database

    def query(self,key,cap):
        if key not in QUERIES:
            raise InspectError("Unsupported inspector operation.")
        conn=http.client.HTTPSConnection("127.0.0.1",self.port,context=self.context,timeout=6)
        try:
            path="/?"+urlencode({"param_db":self.database}) if key in {"tables","columns"} else "/"
            conn.request("POST",path,(QUERIES[key]+" FORMAT JSONEachRow").encode("utf-8"),
                         {"Authorization":self.authorization,"Content-Type":"text/plain; charset=utf-8",
                          "Accept-Encoding":"identity","Connection":"close"})
            response=conn.getresponse()
            if response.status!=200 or response.getheader("Content-Encoding") not in (None,"identity"):
                raise InspectError("Local ClickHouse query or authorization failed.")
            raw=response.read(MAX_OUTPUT+1)
            if len(raw)>MAX_OUTPUT:
                raise InspectError("Metadata response exceeds byte bound.")
            lines=raw.splitlines()
            if len(lines)>cap:
                raise InspectError("Metadata row limit exceeded.")
            result=[json.loads(line,object_pairs_hook=_unique) for line in lines]
            if any(not isinstance(row,dict) for row in result):
                raise InspectError("Unexpected metadata response.")
            return result
        except InspectError:
            raise
        except Exception:
            raise InspectError("Local ClickHouse TLS or metadata request failed.") from None
        finally:
            conn.close()


def _int(value):
    if isinstance(value,bool) or not re.fullmatch(r"[0-9]{1,15}",str(value)):
        raise InspectError("Unexpected numerical metadata.")
    return int(value)


def _verify_identity(rows,user):
    if len(rows)!=1:
        raise InspectError("Could not verify local identity.")
    r=rows[0]
    if (r.get("user")!=user or not isinstance(r.get("version"),str)
            or not r["version"].startswith("25.8.")):
        raise InspectError("Use the dedicated account on tested ClickHouse 25.8.")
    expected={"readonly":1,"seconds":4,"rows":5001,"bytes":MAX_OUTPUT,
              "memory":134217728,"threads":1,"timeout_delay":0}
    if any(_int(r.get(k))!=v for k,v in expected.items()) or r.get("result_mode")!="throw" or r.get("timeout_mode")!="throw":
        raise InspectError("Required read-only resource settings could not be verified.")


def _verify_grants(rows,database,user):
    def quoted(s):
        return r"(?:\x60"+re.escape(s)+r"\x60|"+re.escape(s)+r")"
    grant=re.compile(r"GRANT (SHOW TABLES|SHOW COLUMNS|SHOW TABLES, SHOW COLUMNS|SHOW COLUMNS, SHOW TABLES) ON "
                    +quoted(database)+r"\.\* TO "+quoted(user)+r"\Z")
    seen=set()
    for row in rows:
        if len(row)!=1:
            raise InspectError("Unexpected grant output.")
        line=next(iter(row.values()))
        match=grant.fullmatch(line) if isinstance(line,str) else None
        if not match:
            raise InspectError("Unsupported grant profile; use only SHOW TABLES and SHOW COLUMNS in chosen database.")
        seen.update(match.group(1).split(", "))
    if seen!={"SHOW TABLES","SHOW COLUMNS"}:
        raise InspectError("Required dedicated metadata grants are missing.")


def _name(value):
    if not isinstance(value,str) or not value or len(value.encode("utf-8"))>512:
        raise InspectError("Unsupported catalog name.")
    return value


def _type_family(raw):
    # Enum labels, aggregate expressions and tuple field names are not exported.
    if not isinstance(raw,str) or not raw or len(raw)>4096:
        return "Other"
    for name in ("Nullable","LowCardinality","Array","Tuple","Map","Enum8","Enum16","Nested",
                 "AggregateFunction","SimpleAggregateFunction","FixedString","Decimal",
                 "DateTime64","DateTime","Variant","Dynamic","JSON","Object"):
        if raw==name or raw.startswith(name+"("):
            return name
    if re.fullmatch(r"(?:U?Int(?:8|16|32|64|128|256)|Float(?:32|64)|String|Bool|Date|Date32|UUID|IPv4|IPv6|Nothing)",raw):
        return raw
    return "Other"


def inspect_database(database,user,password_file,ca_file,port=8443):
    validate(database,user,port)
    context=make_tls_context(ca_file)
    password=read_password_file(password_file)
    try:
        t=Transport(user,password,context,port,database)
        _verify_identity(t.query("identity",1),user)
        if t.query("roles",10):
            raise InspectError("Active roles are not accepted.")
        _verify_grants(t.query("grants",10),database,user)
        tables={}
        for row in t.query("tables",MAX_TABLES):
            name=_name(row.get("name"))
            engine=_name(row.get("engine"))
            if name in tables or "'"+engine+"'" not in ENGINES.split(","):
                raise InspectError("Unexpected table metadata.")
            tables[name]={"name":name,"engine":engine,"columns":[]}
        for row in t.query("columns",MAX_COLUMNS):
            table=_name(row.get("table"))
            if table not in tables:
                raise InspectError("Catalog changed or metadata table scope is invalid.")
            pk=_int(row.get("is_in_primary_key"))
            sort=_int(row.get("is_in_sorting_key"))
            if pk not in (0,1) or sort not in (0,1):
                raise InspectError("Unexpected key flag.")
            kind=row.get("default_kind")
            tables[table]["columns"].append({"name":_name(row.get("name")),"ordinal":_int(row.get("position")),
                "type_family":_type_family(row.get("type")),"primary_key":bool(pk),"sorting_key":bool(sort),
                "default_kind":kind if kind in ("DEFAULT","MATERIALIZED","ALIAS","EPHEMERAL") else None})
    finally:
        del password
    report={"version":1,"mode":"local_clickhouse_metadata_only","tables":list(tables.values()),
        "limitations":["Local base-table engines only; no views, distributed or external engines.",
          "Coarse type family and key flags only; no rows, defaults, SQL expressions or full schema.",
          "Independent system catalog samples and narrow grants check, not a full audit."]}
    if len(json.dumps(report,ensure_ascii=True).encode("ascii"))>MAX_OUTPUT:
        raise InspectError("Metadata report exceeds output limit.")
    return report


class SafeParser(argparse.ArgumentParser):
    def error(self,message):
        self.exit(2,"Error: invalid command arguments. See --help.\n")


def main(argv=None):
    parser=SafeParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--database",required=True)
    parser.add_argument("--user",required=True)
    parser.add_argument("--password-file",required=True)
    parser.add_argument("--ca-file",required=True)
    parser.add_argument("--port",type=int,default=8443)
    args=parser.parse_args(argv)
    try:
        report=inspect_database(args.database,args.user,args.password_file,args.ca_file,args.port)
    except InspectError as exc:
        print("Error: "+str(exc),file=sys.stderr)
        return 2
    print(json.dumps(report,ensure_ascii=True,separators=(",",":")))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
