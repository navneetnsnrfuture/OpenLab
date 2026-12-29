"""Offline structural readiness comparison of explicit OpenLab metadata reports."""
import argparse
import hashlib
import json
import os
import stat
import sys
from collections import Counter

LIMIT=1_048_576
MAX_TABLES=100
MAX_COLUMNS=5000
MODES={
    "local_metadata_only":"postgresql",
    "local_mysql_metadata_only":"mysql",
    "local_mariadb_metadata_only":"mariadb",
    "local_duckdb_snapshot_metadata_only":"duckdb",
    "local_clickhouse_metadata_only":"clickhouse",
}
DETAILED={"sqlite","postgresql","mysql","mariadb"}


class CompareError(Exception):
    pass


def _fail():
    raise CompareError("Unsupported or malformed metadata report.")


def _unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:
            raise CompareError("Duplicate JSON field.")
        out[k]=v
    return out


def _bad_constant(_):
    raise CompareError("Invalid JSON constant.")


def read_report(path):
    fd=None
    try:
        if (not isinstance(path,str) or not os.path.isabs(path) or os.path.realpath(path)!=path
                or not hasattr(os,"O_NOFOLLOW") or not hasattr(os,"getuid")):
            raise ValueError()
        fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1 or not 1<=st.st_size<=LIMIT:
            raise ValueError()
        raw=os.read(fd,LIMIT+1)
        after=os.fstat(fd)
        fingerprint=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode,s.st_nlink)
        if len(raw)!=st.st_size or fingerprint(st)!=fingerprint(after) or fingerprint(st)!=fingerprint(os.lstat(path)):
            raise ValueError()
        return json.loads(raw,object_pairs_hook=_unique,parse_constant=_bad_constant),hashlib.sha256(raw).hexdigest()
    except CompareError:
        raise
    except (OSError,ValueError,UnicodeError,RecursionError):
        raise CompareError("Use an explicit stable owned regular JSON file, absolute canonical path, at most 1 MiB.") from None
    finally:
        if fd is not None:
            os.close(fd)


def _mapping(value):
    if not isinstance(value,dict):
        _fail()
    return value


def _bounded(value,limit):
    if not isinstance(value,list) or len(value)>limit:
        _fail()
    return value


def _name(value):
    if (not isinstance(value,str) or not value or len(value.encode("utf-8"))>512
            or any(ord(c)<32 or ord(c)==127 for c in value)):
        _fail()
    return value


def _bool(value):
    if type(value) is not bool:
        _fail()
    return value


def _identity(schema,name):
    return (None if schema is None else _name(schema),_name(name))


def _id(key):
    return {"schema":key[0],"name":key[1]}


def _sort_key(key):
    return (key[0] or "",key[1])


TYPE_GROUPS={
    "integer":set("tinyint smallint mediumint int integer bigint hugeint utinyint usmallint uinteger ubigint uhugeint int2 int4 int8 serial bigserial smallserial".split())|
              {prefix+str(bits) for prefix in ("int","uint") for bits in (8,16,32,64,128,256)},
    "decimal":set("numeric decimal money".split()),
    "floating":set("real float float4 float8 float32 float64 double double precision".split()),
    "text":set("text varchar char character varying character bpchar tinytext mediumtext longtext string fixedstring".split()),
    "binary":set("blob bytea binary varbinary tinyblob mediumblob longblob".split()),
    "boolean":{"boolean","bool"},
    "date":{"date","date32"},
    "datetime":set("timestamp timestamptz datetime datetime64 timestamp_s timestamp_ms timestamp_ns".split())|{"timestamp with time zone"},
    "time":{"time","time_ns","time with time zone","timetz"},
    "interval":{"interval"},
    "uuid":{"uuid"},
    "json":{"json","jsonb"},
    "enum":{"enum","enum8","enum16","set"},
    "structured":{"array","list","map","struct","tuple","union","nested","variant","dynamic"},
}


def _type(engine,col):
    if engine=="sqlite":
        affinity=col.get("type_affinity_hint")
        if not isinstance(col.get("declared_type"),str) or not col["declared_type"]:
            return None
        return {"INTEGER":"integer","NUMERIC":"decimal","REAL":"floating","TEXT":"text",
                "BLOB":"binary"}.get(affinity) if isinstance(affinity,str) else None
    if engine=="postgresql" and col.get("type_schema")!="pg_catalog":
        return None
    value=col.get("type_family" if engine in {"duckdb","clickhouse"} else "type")
    if not isinstance(value,str) or len(value)>512:
        return None
    val=value.lower()
    return next((group for group,values in TYPE_GROUPS.items() if val in values),None)


def _column(engine,col):
    col=_mapping(col)
    name=_name(col.get("name"))
    if engine=="sqlite":
        nullable=not _bool(col.get("not_null"))
        pk=col.get("primary_key_position")
        if type(pk) is not int or pk<0:
            _fail()
        if pk and nullable:
            nullable=None  # SQLite rowid/PK rules make declaration-only flag ambiguous.
        kind=col.get("column_kind")
        generated= True if kind in ("generated_virtual","generated_stored") else False if kind=="ordinary" else None
    elif engine=="clickhouse":
        nullable=True if col.get("type_family")=="Nullable" else None
        kind=col.get("default_kind")
        generated=True if kind in ("MATERIALIZED","ALIAS","EPHEMERAL") else None
    else:
        nullable=_bool(col.get("nullable"))
        generated=_bool(col.get("generated"))
    return name,{"family":_type(engine,col),"type_basis":"sqlite_affinity_hint" if engine=="sqlite" else "coarse_reported_type",
                 "nullable_declaration":nullable,"generated_reported":generated}


def _index_shapes(engine,table,columns):
    if engine not in DETAILED:
        return None,0,len(_bounded(table.get("secondary_indexes",[]),128)) if engine=="duckdb" else None
    indexes=_bounded(table.get("indexes"),128)
    shapes=Counter()
    unknown=0
    for raw in indexes:
        row=_mapping(raw)
        unique=_bool(row.get("unique"))
        parts=_bounded(row.get("columns" if engine=="sqlite" else "keys"),128)
        if (engine=="sqlite" and row.get("partial") is not False
                or engine=="postgresql" and (row.get("partial") is not False or row.get("valid") is not True)):
            unknown+=1
            continue
        fields=[]
        complex_index=False
        for part in parts:
            part=_mapping(part)
            if engine=="sqlite":
                if not _bool(part.get("key_column")):
                    continue
                if part.get("kind")!="column":
                    complex_index=True
                name=part.get("column")
            elif engine=="postgresql":
                if _bool(part.get("included")):
                    continue
                if part.get("expression") is not False:
                    complex_index=True
                name=part.get("column")
            else:
                if part.get("prefix_length") is not None or part.get("expression",False) is not False:
                    complex_index=True
                name=part.get("column")
            if not isinstance(name,str) or name not in columns:
                complex_index=True
            else:
                fields.append(name)
        if complex_index or not fields:
            unknown+=1
        else:
            shapes[(tuple(fields),unique)]+=1
    return shapes,unknown,len(indexes)


def _relationships(engine,table,key,columns):
    if engine not in DETAILED:
        return None,0
    rows=_bounded(table.get("foreign_keys"),128)
    signatures=[]
    unknown=0
    if engine=="sqlite":
        groups={}
        for row in rows:
            row=_mapping(row)
            ident=row.get("id")
            seq=row.get("sequence")
            if type(ident) is not int or ident<0 or type(seq) is not int or seq<0:
                _fail()
            groups.setdefault(ident,[]).append(row)
        for group in groups.values():
            group.sort(key=lambda row:row["sequence"])
            target=group[0].get("referenced_table")
            ordered=[row["sequence"] for row in group]
            if (ordered!=list(range(len(group))) or not isinstance(target,str)
                    or any(row.get("target_in_scope") is not True or row.get("referenced_table")!=target
                           or not isinstance(row.get("from_column"),str)
                           or row["from_column"] not in columns
                           or not isinstance(row.get("to_column"),str) for row in group)):
                unknown+=1
                continue
            signatures.append((_identity(key[0],target),tuple(_name(row["from_column"]) for row in group),
                               tuple(_name(row["to_column"]) for row in group)))
    else:
        for row in rows:
            row=_mapping(row)
            src=_bounded(row.get("columns"),128)
            dst=_bounded(row.get("target_columns"),128)
            target=row.get("target")
            if (not isinstance(target,str) or not src or len(src)!=len(dst)
                    or any(not isinstance(v,str) or v not in columns for v in src)
                    or any(not isinstance(v,str) for v in dst)):
                unknown+=1
                continue
            signatures.append((_identity(key[0],target),tuple(map(_name,src)),tuple(map(_name,dst))))
    return signatures,unknown


def _engine_features(engine,table):
    if engine=="sqlite":
        return {"storage_engine":None,"sqlite_strict":_bool(table.get("strict")),
                "sqlite_without_rowid":_bool(table.get("without_rowid"))}
    if engine in {"mysql","mariadb"}:
        return {"storage_engine":"InnoDB" if table.get("engine")=="InnoDB" else None}
    if engine=="duckdb":
        return {"storage_engine":None,"duckdb_reported_primary_key":_bool(table.get("has_primary_key"))}
    if engine=="clickhouse":
        allowed={"MergeTree","ReplacingMergeTree","SummingMergeTree","AggregatingMergeTree",
                 "CollapsingMergeTree","VersionedCollapsingMergeTree","GraphiteMergeTree",
                 "Memory","Log","TinyLog","StripeLog"}
        value=table.get("engine")
        return {"storage_engine":value if isinstance(value,str) and value in allowed else None}
    return {"storage_engine":None}


def normalize(report):
    report=_mapping(report)
    if report.get("kind")=="trusted_local_sqlite_snapshot_metadata":
        if report.get("row_values_included") is not False or report.get("preview","bad") is not None:
            raise CompareError("SQLite report must be metadata-only; row previews are not accepted.")
        engine="sqlite"
    else:
        if type(report.get("version")) is not int or report["version"]!=1:
            _fail()
        mode=report.get("mode")
        if not isinstance(mode,str) or mode not in MODES:
            _fail()
        engine=MODES[mode]
        if any(k in report for k in ("preview","row_values_included","rows","documents","points","vectors")):
            raise CompareError("Only metadata reports are accepted.")
    tables={}
    total=0
    for table in _bounded(report.get("tables"),MAX_TABLES):
        table=_mapping(table)
        schema="main" if engine=="sqlite" else report.get("schema") if engine=="postgresql" else table.get("schema") if engine=="duckdb" else None
        if engine in {"postgresql","duckdb"} and schema is None:
            _fail()
        key=_identity(schema,table.get("name"))
        if key in tables:
            _fail()
        columns={}
        for col in _bounded(table.get("columns"),128):
            name,info=_column(engine,col)
            if name in columns:
                _fail()
            columns[name]=info
        total+=len(columns)
        if total>MAX_COLUMNS:
            _fail()
        shapes,uncertain_indexes,index_count=_index_shapes(engine,table,columns)
        fks,uncertain_fks=_relationships(engine,table,key,columns)
        tables[key]={"columns":columns,"shapes":shapes,"uncertain_indexes":uncertain_indexes,
            "reported_index_count":index_count,"fks":fks,"uncertain_fks":uncertain_fks,
            "engine_features":_engine_features(engine,table)}
    # Out-of-report FK target detail is not evidence of a complete relationship.
    for table in tables.values():
        if table["fks"] is not None:
            known=[]
            for fk in table["fks"]:
                target,_,dst=fk
                if target not in tables or any(col not in tables[target]["columns"] for col in dst):
                    table["uncertain_fks"]+=1
                else:
                    known.append(fk)
            table["fks"]=known
    scope={"reported_tables":len(tables),"coverage":"bounded_report_only"}
    if engine=="sqlite":
        total_tables=report.get("ordinary_table_count")
        inspected=report.get("inspected_table_count")
        if type(total_tables) is not int or type(inspected) is not int or inspected!=len(tables) or not inspected<=total_tables<=MAX_TABLES:
            _fail()
        scope.update({"source_snapshot_ordinary_table_count":total_tables,"partial_table_selection":inspected<total_tables})
    return engine,tables,scope


def pair_tables(source,target,mapping=None):
    pairs={}
    used=set()
    if mapping is not None:
        for row in _bounded(mapping,MAX_TABLES):
            row=_mapping(row)
            if set(row)!={"source","target"}:
                _fail()
            left,right=_mapping(row["source"]),_mapping(row["target"])
            if set(left)!={"schema","name"} or set(right)!={"schema","name"}:
                _fail()
            s,t=_identity(left["schema"],left["name"]),_identity(right["schema"],right["name"])
            if s not in source or t not in target or s in pairs or t in used:
                raise CompareError("Mappings must identify distinct existing reported source and target tables.")
            pairs[s]=(t,"explicit")
            used.add(t)
    for s in sorted(source,key=_sort_key):
        if s[0] is not None and s not in pairs and s in target and s not in used:
            pairs[s]=(s,"exact_name")
            used.add(s)
    return pairs,used


def _compare_value(a,b):
    if a is None or b is None:
        return "unknown_review"
    return "same_reported_value_not_equivalence" if a==b else "different_reported_value_review"


def _shapes(a,b):
    if a["shapes"] is None or b["shapes"] is None:
        return {"status":"unknown_key_shapes","source_reported_count":a["reported_index_count"],
                "target_reported_count":b["reported_index_count"]}
    x,y=a["shapes"],b["shapes"]
    def out(counter):
        return [{"columns":list(cols),"unique":unique,"count":count}
                for (cols,unique),count in sorted(counter.items())]
    return {"status":"known_simple_key_shapes_only_not_semantic_equivalence",
        "source_uncompared_complex_indexes":a["uncertain_indexes"],
        "target_uncompared_complex_indexes":b["uncertain_indexes"],
        "source_shapes_not_reported_in_target":out(x-y),"target_shapes_not_reported_in_source":out(y-x),
        "matching_shape_count":sum((x&y).values())}


def _fks(a,b,pairs):
    if a["fks"] is None or b["fks"] is None:
        return {"status":"unknown_relation_metadata"}
    remapped=[]
    unmapped=a["uncertain_fks"]
    for target,src,dst in a["fks"]:
        if target not in pairs:
            unmapped+=1
            continue
        remapped.append((pairs[target][0],src,dst))
    x,y=Counter(remapped),Counter(b["fks"])
    def out(counter):
        return [{"target_table":_id(target),"columns":list(src),"referenced_columns":list(dst),"count":count}
                for (target,src,dst),count in sorted(counter.items(),key=lambda item:(_sort_key(item[0][0]),item[0][1],item[0][2]))]
    return {"status":"reported_relation_shapes_only_not_semantic_equivalence",
            "source_uncompared_relationships":unmapped,"target_uncompared_relationships":b["uncertain_fks"],
            "source_relationships_not_reported_in_target":out(x-y),"target_relationships_not_reported_in_source":out(y-x),
            "matching_shape_count":sum((x&y).values())}


def compare_reports(source_report,target_report,mapping=None):
    source_engine,source,source_scope=normalize(source_report)
    target_engine,target,target_scope=normalize(target_report)
    pairs,used=pair_tables(source,target,mapping)
    comparisons=[]
    for left,(right,method) in sorted(pairs.items(),key=lambda item:_sort_key(item[0])):
        a,b=source[left],target[right]
        ac,bc=a["columns"],b["columns"]
        common=[]
        for name in sorted(set(ac)&set(bc)):
            source_col,target_col=ac[name],bc[name]
            common.append({"name":name,"source":source_col,"target":target_col,
                "family_status":_compare_value(source_col["family"],target_col["family"]),
                "nullable_status":_compare_value(source_col["nullable_declaration"],target_col["nullable_declaration"]),
                "generated_status":_compare_value(source_col["generated_reported"],target_col["generated_reported"])})
        comparisons.append({"source":_id(left),"target":_id(right),"mapping":method,
            "source_only_reported_columns":sorted(set(ac)-set(bc)),
            "target_only_reported_columns":sorted(set(bc)-set(ac)),
            "common_columns":common,"source_engine_features":a["engine_features"],
            "target_engine_features":b["engine_features"],"indexes":_shapes(a,b),"foreign_keys":_fks(a,b,pairs)})
    report={"version":1,"mode":"offline_metadata_migration_readiness_review",
            "status":"manual_review_required","source_engine":source_engine,"target_engine":target_engine,
            "source_reported_table_count":len(source),"target_reported_table_count":len(target),
            "source_scope":source_scope,"target_scope":target_scope,
            "paired_table_count":len(pairs),
            "source_tables_not_paired":[_id(k) for k in sorted(set(source)-set(pairs),key=_sort_key)],
            "target_tables_not_paired":[_id(k) for k in sorted(set(target)-used,key=_sort_key)],
            "tables":comparisons,
            "limitations":["Compares only reported metadata; absent/unknown is not proof of absence or safety.",
                "Exact names and explicit mappings only. Same coarse type/key/relation shape is not compatibility.",
                "SQLite types are affinity hints; wrappers/custom types and unavailable fields remain unknown.",
                "Precision/range/collation/defaults/constraints/engine semantics/data conversion/row contents never verified.",
                "No database connection, SQL generation, migration, backup, restore or execution."]}
    if len(json.dumps(report,ensure_ascii=True).encode("ascii"))>LIMIT:
        raise CompareError("Comparison report exceeds output limit; use smaller metadata reports.")
    return report


class SafeParser(argparse.ArgumentParser):
    def error(self,message):
        self.exit(2,"Error: invalid command arguments. See --help.\n")


def main(argv=None):
    parser=SafeParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--source",required=True)
    parser.add_argument("--target",required=True)
    parser.add_argument("--mapping")
    args=parser.parse_args(argv)
    try:
        source,source_hash=read_report(args.source)
        target,target_hash=read_report(args.target)
        mapping,mapping_hash=read_report(args.mapping) if args.mapping else (None,None)
        if args.mapping and mapping is None:
            _fail()
        result=compare_reports(source,target,mapping)
        result["input_sha256"]={"source":source_hash,"target":target_hash,"mapping":mapping_hash}
        payload=json.dumps(result,ensure_ascii=True,separators=(",",":"))
        if len(payload.encode("ascii"))>LIMIT:
            raise CompareError("Comparison report exceeds output limit.")
    except CompareError as exc:
        print("Error: "+str(exc),file=sys.stderr)
        return 2
    except (ValueError,TypeError,UnicodeError,RecursionError):
        print("Error: malformed metadata report.",file=sys.stderr)
        return 2
    print(payload)
    return 0


if __name__=="__main__":
    raise SystemExit(main())
