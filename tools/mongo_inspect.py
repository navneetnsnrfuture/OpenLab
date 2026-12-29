"""Experimental ordinary-collection metadata inspector for trusted local MongoDB."""
import argparse
import json
import os
import re
import stat
import sys
from collections.abc import Mapping

IDENT = re.compile(r"[a-z_][a-z0-9_]{0,62}\Z", re.ASCII)
MAX_COLLECTIONS = 100
MAX_INDEXES = 64
MAX_TOTAL_INDEXES = 1000
MAX_OUTPUT = 1_048_576
KEY_TYPES = {"hashed", "text", "2d", "2dsphere", "geoHaystack", "wildcard", "columnstore"}


class InspectError(Exception):
    pass


def validate(database, user, port):
    if any(not isinstance(s, str) or not IDENT.fullmatch(s) for s in (database, user)):
        raise InspectError("Use simple lowercase database and user identifiers.")
    if database in {"admin", "local", "config"}:
        raise InspectError("Select a dedicated application database.")
    if type(port) is not int or not 1 <= port <= 65535:
        raise InspectError("Port must be in 1..65535.")
    # Check only environment variable names, never inspect their values.
    if any(k.upper().startswith(("MONGO", "PYMONGO")) for k in os.environ):
        raise InspectError("Clear MONGO and PYMONGO environment overrides.")


def read_password_file(path):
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
                    or info.st_nlink != 1 or not 1 <= info.st_size <= 4096):
                raise ValueError()
            raw = os.read(fd, 4097)
            after = os.fstat(fd)
            if (len(raw) != info.st_size or after.st_size != info.st_size
                    or after.st_mtime_ns != info.st_mtime_ns):
                raise ValueError()
        finally:
            os.close(fd)
        raw = raw.removesuffix(b"\n")
        if not raw or any(b in raw for b in (b"\n", b"\r", b"\x00")):
            raise ValueError()
        return raw.decode("utf-8")
    except (OSError, ValueError, UnicodeError):
        raise InspectError("Use an absolute regular POSIX password file owned by you, mode 0600 or 0400.") from None


def _name(value):
    if (not isinstance(value, str) or not value or len(value.encode("utf-8")) > 512
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in value)):
        raise InspectError("Unsupported metadata name.")
    return value


def _verify_identity(result, database, user):
    auth = result.get("authInfo")
    if not isinstance(auth, Mapping):
        raise InspectError("Could not verify authenticated identity and role.")
    if (auth.get("authenticatedUsers") != [{"user":user,"db":database}]
            or auth.get("authenticatedUserRoles") != [{"role":"read","db":database}]
            or "authenticatedUserPrivileges" in auth):
        raise InspectError("Use exactly one authenticated account with only the database read role.")


def _batch(result, limit):
    cursor = result.get("cursor")
    if not isinstance(cursor, Mapping):
        raise InspectError("Unexpected metadata cursor.")
    rows = cursor.get("firstBatch")
    ident = cursor.get("id")
    if not isinstance(rows, list) or isinstance(ident, bool) or not isinstance(ident, int):
        raise InspectError("Unexpected metadata cursor.")
    # Do not issue getMore or recurse. A non-exhausted batch is not a complete report.
    if ident != 0 or len(rows) > limit:
        raise InspectError("Metadata limit or server batch bound exceeded; select a smaller database.")
    if any(not isinstance(row, Mapping) for row in rows):
        raise InspectError("Unexpected metadata row.")
    return rows


def _index_summary(meta):
    name = _name(meta.get("name"))
    pattern = meta.get("key")
    if not isinstance(pattern, Mapping) or not 1 <= len(pattern) <= 32:
        raise InspectError("Unsupported index key structure.")
    keys = []
    for field, value in pattern.items():
        field = _name(field)
        if type(value) is int and value in (-1, 1):
            kind = "ascending" if value == 1 else "descending"
        elif isinstance(value, str) and value in KEY_TYPES:
            kind = value
        else:
            # Do not emit unknown expressions or values.
            kind = "other"
        keys.append({"field":field,"kind":kind})
    return {"name":name,"keys":keys}


def _collect(db, database, user):
    _verify_identity(db.command({"connectionStatus":1,"showPrivileges":False}), database, user)
    rows = _batch(db.command({"listCollections":1,"nameOnly":True,"authorizedCollections":True,
        "filter":{"type":"collection","name":{"$not":{"$regex":r"^system\."}}},
        "cursor":{"batchSize":MAX_COLLECTIONS+1},"maxTimeMS":4000}), MAX_COLLECTIONS)
    names = set()
    for row in rows:
        name = _name(row.get("name"))
        if row.get("type") != "collection" or name.startswith("system."):
            continue
        if name in names:
            raise InspectError("Duplicate collection metadata.")
        names.add(name)
    summaries = []
    total = 0
    for name in sorted(names):
        raw = _batch(db.command({"listIndexes":name,"cursor":{"batchSize":MAX_INDEXES+1},
                                "maxTimeMS":4000}), MAX_INDEXES)
        total += len(raw)
        if total > MAX_TOTAL_INDEXES:
            raise InspectError("Total index metadata limit exceeded.")
        indexes = [_index_summary(meta) for meta in raw]
        if len({item["name"] for item in indexes}) != len(indexes):
            raise InspectError("Duplicate index metadata.")
        summaries.append({"name":name,"indexes":sorted(indexes,key=lambda item:item["name"])})
    return summaries


def inspect_database(database, user, password_file, port=27017):
    validate(database,user,port)
    try:
        import pymongo
    except ImportError:
        raise InspectError("Install the optional MongoDB inspector requirements.") from None
    password=read_password_file(password_file)
    try:
        # Direct numeric TCP endpoint only; no URI, SRV, replica tracking, retry or TLS.
        with pymongo.MongoClient(host="127.0.0.1", port=port, username=user, password=password,
                authSource=database, authMechanism="SCRAM-SHA-256", directConnection=True,
                tls=False, connect=False, retryReads=False, retryWrites=False, maxPoolSize=1,
                serverSelectionTimeoutMS=3000, connectTimeoutMS=3000, socketTimeoutMS=5000,
                appname="openlab-metadata-inspector") as client:
            with pymongo.timeout(15):
                collections=_collect(client[database], database, user)
    except InspectError:
        raise
    except Exception:
        # Do not expose raw server messages, credentials, names, or connection details.
        raise InspectError("Local MongoDB authentication or metadata review failed; check role, server and limits.") from None
    finally:
        del password
    result={"version":1,"mode":"local_mongodb_metadata_only","collections":collections,
            "limitations":["Ordinary collections only. Views, time-series and system collections excluded.",
                "Index names and key kinds only; not a full index definition or document schema.",
                "No application documents or raw definitions; independent metadata snapshots, not an audit."]}
    if len(json.dumps(result,ensure_ascii=True).encode("ascii"))>MAX_OUTPUT:
        raise InspectError("Metadata report exceeds output limit.")
    return result


class SafeParser(argparse.ArgumentParser):
    def error(self,message):
        self.exit(2,"Error: invalid command arguments. See --help.\n")


def main(argv=None):
    parser=SafeParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--database",required=True)
    parser.add_argument("--user",required=True)
    parser.add_argument("--password-file",required=True)
    parser.add_argument("--port",type=int,default=27017)
    args=parser.parse_args(argv)
    try:
        report=inspect_database(args.database,args.user,args.password_file,args.port)
    except InspectError as exc:
        print("Error: "+str(exc),file=sys.stderr)
        return 2
    print(json.dumps(report,ensure_ascii=True,separators=(",",":")))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
