"""Experimental aggregate-only inspector for a trusted direct-loopback Redis server."""
import argparse
import json
import os
import re
import stat
import sys

IDENT = re.compile(r"[a-z_][a-z0-9_]{0,63}\Z", re.ASCII)
UINT = re.compile(rb"[0-9]{1,20}\Z")
DB_KEY = re.compile(rb"db(?:0|[1-9][0-9]{0,9})\Z")
MAX_RESPONSE = 65536
MAX_LINES = 512
MAX_DATABASES = 128
MAX_INT = (1 << 64) - 1
COMMANDS = (("PING",), ("ACL", "WHOAMI"), ("INFO", "memory"), ("INFO", "stats"), ("INFO", "keyspace"))
MEMORY = ("used_memory", "used_memory_rss", "used_memory_peak", "maxmemory")
STATS = ("keyspace_hits", "keyspace_misses", "evicted_keys", "expired_keys",
         "total_commands_processed", "total_connections_received")


class InspectError(Exception):
    pass


def validate(user, port):
    if not isinstance(user, str) or not IDENT.fullmatch(user) or user == "default":
        raise InspectError("Use a dedicated simple lowercase ACL account, not default.")
    if type(port) is not int or not 1 <= port <= 65535:
        raise InspectError("Port must be in 1..65535.")
    # Check environment names only; never inspect values.
    if any(k.upper().startswith("REDIS") for k in os.environ):
        raise InspectError("Clear REDIS environment overrides.")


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


def _integer(raw):
    if not isinstance(raw, bytes) or not UINT.fullmatch(raw):
        raise InspectError("Invalid numeric Redis aggregate.")
    value = int(raw)
    if value > MAX_INT:
        raise InspectError("Numeric Redis aggregate exceeds supported bounds.")
    return value


def _section(raw, header):
    # Trusted local server only: this bound applies to received response before parsing.
    if not isinstance(raw, bytes) or len(raw) > MAX_RESPONSE:
        raise InspectError("Aggregate response exceeded supported size or format.")
    lines = raw.splitlines()
    if len(lines) > MAX_LINES:
        raise InspectError("Aggregate response has too many fields.")
    if not lines or lines[0] != b"# " + header:
        raise InspectError("Requested INFO section was unavailable or malformed.")
    fields = {}
    for line in lines[1:]:
        if not line:
            continue
        if line.startswith(b"#") or b":" not in line:
            raise InspectError("Unexpected INFO section format.")
        key, value = line.split(b":", 1)
        if key in fields:
            raise InspectError("Duplicate INFO field.")
        fields[key] = value
    return fields


def _selected(raw, header, names):
    fields = _section(raw, header)
    return {name: _integer(fields[name.encode("ascii")]) if name.encode("ascii") in fields else None
            for name in names}


def _keyspace(raw):
    fields = _section(raw, b"Keyspace")
    if len(fields) > MAX_DATABASES:
        raise InspectError("Too many database aggregates.")
    total_keys, total_expirations = 0, 0
    keys_known, expires_known = True, True
    for key, raw_values in fields.items():
        if not DB_KEY.fullmatch(key):
            raise InspectError("Unexpected keyspace aggregate field.")
        parts = {}
        for item in raw_values.split(b","):
            if b"=" not in item:
                raise InspectError("Invalid keyspace aggregate format.")
            name, value = item.split(b"=", 1)
            if name in parts:
                raise InspectError("Duplicate keyspace aggregate field.")
            parts[name] = value
        keys = _integer(parts[b"keys"]) if b"keys" in parts else None
        expires = _integer(parts[b"expires"]) if b"expires" in parts else None
        if keys is not None and expires is not None and expires > keys:
            raise InspectError("Inconsistent keyspace aggregate.")
        if keys is None:
            keys_known = False
        else:
            total_keys += keys
        if expires is None:
            expires_known = False
        else:
            total_expirations += expires
        if total_keys > MAX_INT or total_expirations > MAX_INT:
            raise InspectError("Keyspace aggregate exceeds supported bounds.")
    return {"reported_db_entries": len(fields), "reported_key_count": total_keys if keys_known else None,
            "reported_keys_with_expiry": total_expirations if expires_known else None}


def _command(connection, args):
    if args not in COMMANDS:
        raise InspectError("Unsupported inspector command.")
    connection.send_command(*args, check_health=False)
    return connection.read_response()


def inspect_server(user, password_file, port=6379):
    validate(user, port)
    try:
        from redis.connection import Connection
        from redis.retry import Retry
        from redis.backoff import NoBackoff
    except ImportError:
        raise InspectError("Install the optional Redis inspector requirements.") from None
    password = read_password_file(password_file)
    connection = None
    try:
        # No Redis URI, TLS, client metadata, DB selection, cluster discovery or retries.
        connection = Connection(host="127.0.0.1", port=port, username=user,
            password=password, db=0, protocol=2, decode_responses=False,
            driver_info=None, health_check_interval=0, socket_connect_timeout=3,
            socket_timeout=4, retry=Retry(NoBackoff(), 0))
        connection.connect()
        if _command(connection, ("PING",)) != b"PONG":
            raise InspectError("Unexpected Redis PING response.")
        if _command(connection, ("ACL", "WHOAMI")) != user.encode("ascii"):
            raise InspectError("Expected dedicated ACL account was not confirmed.")
        memory = _selected(_command(connection, ("INFO", "memory")), b"Memory", MEMORY)
        stats = _selected(_command(connection, ("INFO", "stats")), b"Stats", STATS)
        keyspace = _keyspace(_command(connection, ("INFO", "keyspace")))
    except InspectError:
        raise
    except Exception:
        raise InspectError("Local Redis authentication or aggregate review failed; check server and ACL.") from None
    finally:
        if connection is not None:
            try:
                connection.disconnect()
            except Exception:
                pass
        del password
    return {
        "version":1,
        "mode":"local_redis_aggregates_only",
        "memory_bytes":memory,
        "maxmemory_configured":None if memory["maxmemory"] is None else memory["maxmemory"] > 0,
        "cumulative_stats":stats,
        "keyspace":keyspace,
        "limitations":[
            "Server-wide reported aggregates, not tenant-specific; no key names or values.",
            "Separate instantaneous samples; counters may reset. Zero maxmemory is not unlimited physical capacity.",
            "ACL WHOAMI verifies identity only; it does not audit privilege restrictions.",
        ],
    }


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Error: invalid command arguments. See --help.\n")


def main(argv=None):
    parser=SafeParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--user",required=True)
    parser.add_argument("--password-file",required=True)
    parser.add_argument("--port",type=int,default=6379)
    args=parser.parse_args(argv)
    try:
        report=inspect_server(args.user,args.password_file,args.port)
    except InspectError as exc:
        print("Error: "+str(exc),file=sys.stderr)
        return 2
    payload=json.dumps(report,ensure_ascii=True,separators=(",",":"))
    if len(payload.encode("ascii")) > 8192:
        print("Error: aggregate output exceeded limit.",file=sys.stderr)
        return 2
    print(payload)
    return 0


if __name__=="__main__":
    raise SystemExit(main())
