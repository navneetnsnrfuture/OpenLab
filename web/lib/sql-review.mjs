/** Local lexical SQL review. User SQL is never executed, returned, persisted or transmitted. */
const DIALECTS = new Set(["standard", "postgresql", "mysql", "sqlite"]);
const MAX_SQL = 100_000;
const MAX_TOKENS = 20_000;
const MAX_STATEMENTS = 200;
const MAX_DEPTH = 100;
const KEYWORDS = new Set((
  "SELECT FROM WHERE HAVING GROUP BY ORDER LIMIT OFFSET FETCH FIRST NEXT TOP UNION INTERSECT EXCEPT " +
  "DISTINCT ALL INTO AS WITH RECURSIVE UPDATE DELETE INSERT MERGE SET USING VALUES RETURNING " +
  "CREATE DROP ALTER TRUNCATE TABLE INDEX PRIMARY KEY FOREIGN REFERENCES UNIQUE CONSTRAINT " +
  "TEMP TEMPORARY VIEW MATERIALIZED IF EXISTS ONLY CASCADE RESTRICT COLUMN " +
  "JOIN CROSS INNER LEFT RIGHT FULL OUTER ON NATURAL LATERAL " +
  "LOWER UPPER DATE CAST COALESCE SUBSTRING STRFTIME YEAR MONTH EXTRACT " +
  "EXPLAIN ANALYZE PRAGMA ATTACH DETACH VACUUM COPY OUTFILE DUMPFILE " +
  "CALL EXECUTE DO GRANT REVOKE BEGIN COMMIT ROLLBACK LOCK UNLOCK " +
  "PROCEDURE FUNCTION TRIGGER EVENT DELIMITER GO FOR COUNT OVER WINDOW QUALIFY"
).split(" "));
const MAIN = new Set(["SELECT","UPDATE","DELETE","INSERT","MERGE","CREATE","DROP","ALTER","TRUNCATE",
  "EXPLAIN","PRAGMA","ATTACH","DETACH","VACUUM","COPY","CALL","EXECUTE","DO","GRANT","REVOKE",
  "BEGIN","COMMIT","ROLLBACK","LOCK","UNLOCK"]);
const DML = new Set(["SELECT","UPDATE","DELETE","INSERT","MERGE"]);
const STOP_PROJECTION = new Set(["FROM","WHERE","HAVING","GROUP","ORDER","LIMIT","OFFSET","FETCH","UNION","INTERSECT","EXCEPT","INTO","WINDOW","QUALIFY"]);
const FILTER_END = new Set(["GROUP","ORDER","LIMIT","OFFSET","FETCH","HAVING","RETURNING","UNION","INTERSECT","EXCEPT"]);
const FILTER_FUNCTIONS = new Set(["LOWER","UPPER","DATE","CAST","COALESCE","SUBSTRING","STRFTIME","YEAR","MONTH","EXTRACT"]);
const QUOTED = "_QUOTED_";
const IDENT = "_IDENT_";
const NUMBER = "_NUMBER_";

function unsupported() {
  throw new Error("Unsupported or ambiguous SQL quoting, comment or script syntax. No review performed.");
}
function malformed() {
  throw new Error("Incomplete quoted text, comment or unmatched parentheses. No review performed.");
}
function bounded() {
  throw new Error("SQL exceeds the local review token, statement or nesting limit. Split into smaller statements.");
}
function isSpace(ch) {
  return ch === undefined || /\s/.test(ch);
}
function isWordStart(ch) {
  return ch !== undefined && (/[A-Za-z_]/.test(ch) || ch.charCodeAt(0) >= 128);
}
function isWordPart(ch) {
  return isWordStart(ch) || (ch !== undefined && /[0-9$]/.test(ch));
}

/**
 * Produce only allowlisted keywords, punctuation, and opaque markers.
 * The original quoted text and identifier values are not copied to review output.
 * This conservative bounded lexer deliberately rejects uncertain dialect extensions.
 */
function tokenize(sql, dialect) {
  let i = 0, depth = 0, count = 0;
  let current = [];
  const statements = [];
  function emit(value, tokenDepth = depth) {
    if (++count > MAX_TOKENS) bounded();
    current.push({value, depth: tokenDepth});
  }
  function flush() {
    if (current.length) {
      if (statements.length >= MAX_STATEMENTS) bounded();
      statements.push(current);
      current = [];
    }
  }
  function quote(open, close, escapeBackslash = false) {
    // i points at opening quote. Handle doubled delimiters, never keep content.
    i++;
    while (i < sql.length) {
      const char = sql[i++];
      if (char === "\\") {
        if (!escapeBackslash) unsupported();
        if (i >= sql.length) malformed();
        i++;
      } else if (char === close) {
        if (open !== "[" && sql[i] === close) i++;
        else {
          emit(QUOTED);
          return;
        }
      }
    }
    malformed();
  }
  function lineComment() {
    while (i < sql.length && sql[i] !== "\n" && sql[i] !== "\r") i++;
  }
  function blockComment() {
    // MySQL/MariaDB versioned comments may execute and are not ordinary comments.
    if (sql[i + 2] === "!" || sql.slice(i + 2, i + 4).toUpperCase() === "M!") unsupported();
    i += 2;
    let nesting = 1;
    while (i < sql.length) {
      if (sql[i] === "/" && sql[i + 1] === "*") {
        if (dialect !== "postgresql") unsupported();
        if (++nesting > MAX_DEPTH) bounded();
        i += 2;
      } else if (sql[i] === "*" && sql[i + 1] === "/") {
        i += 2;
        if (--nesting === 0) return;
      } else i++;
    }
    malformed();
  }
  while (i < sql.length) {
    const char = sql[i], next = sql[i + 1];
    if (/\s/.test(char)) { i++; continue; }
    if (char === "-" && next === "-" && (dialect !== "mysql" || isSpace(sql[i + 2]))) {
      i += 2; lineComment(); continue;
    }
    if (dialect === "mysql" && char === "#") { i++; lineComment(); continue; }
    if (char === "/" && next === "*") { blockComment(); continue; }
    // PostgreSQL explicit escape strings have known escape semantics. Other backslash quotes
    // are rejected because server modes can change their meaning.
    if ((char === "e" || char === "E") && next === "'" && dialect === "postgresql") {
      i++; quote("'", "'", true); continue;
    }
    if (((char === "q" || char === "Q") && next === "'") ||
        ((char === "u" || char === "U") && next === "&" && ["'", '"'].includes(sql[i + 2]))) unsupported();
    if (char === "'" || char === '"') { quote(char, char); continue; }
    if (char === "\x60") {
      if (dialect !== "mysql" && dialect !== "sqlite") unsupported();
      quote(char, char); continue;
    }
    if (char === "[" && dialect === "sqlite") { quote("[", "]"); continue; }
    if (char === "$") {
      const delimiter = /^\$(?:[A-Za-z_][A-Za-z_0-9]{0,62})?\$/.exec(sql.slice(i, i + 65))?.[0];
      if (delimiter !== undefined) {
        if (dialect !== "postgresql") unsupported();
        const ending = sql.indexOf(delimiter, i + delimiter.length);
        if (ending === -1) malformed();
        i = ending + delimiter.length;
        emit(QUOTED);
        continue;
      }
      // An unrecognized dollar delimiter is ambiguous; numeric bind parameters are safe markers.
      if (next !== undefined && /[0-9]/.test(next)) {
        i += 2;
        while (i < sql.length && /[0-9]/.test(sql[i])) i++;
        emit(QUOTED);
        continue;
      }
      if (dialect === "postgresql") unsupported();
    }
    if (isWordStart(char)) {
      const start = i++;
      while (isWordPart(sql[i])) i++;
      const raw = sql.slice(start, i);
      const word = /^[A-Za-z]+$/.test(raw) ? raw.toUpperCase() : IDENT;
      emit(KEYWORDS.has(word) ? word : IDENT);
      continue;
    }
    if (/[0-9]/.test(char)) {
      // Numeric values are opaque; no value is inspected or reported.
      i++;
      while (i < sql.length && /[0-9.]/.test(sql[i])) i++;
      emit(NUMBER); continue;
    }
    if (char === "(") {
      emit("(");
      if (++depth > MAX_DEPTH) bounded();
      i++;
      continue;
    }
    if (char === ")") {
      if (depth === 0) malformed();
      depth--;
      emit(")");
      i++;
      continue;
    }
    if (char === ";") {
      if (depth !== 0) unsupported();
      flush(); i++; continue;
    }
    if (char === "\\") unsupported();
    // Only punctuation needed by rules is retained. Everything else is opaque.
    emit("*,.".includes(char) ? char : "_PUNCT_");
    i++;
  }
  if (depth !== 0) malformed();
  flush();
  return statements;
}

const RULES = Object.freeze({
  select_star: {
    severity: "review", title: "Wildcard projection",
    explanation: "A visible SELECT projection uses a wildcard. It may retrieve unnecessary columns or broaden data exposure.",
    recommendation: "List needed columns and measure actual row/byte volume; a wildcard is not inherently unsafe."
  },
  outer_query_unfiltered: {
    severity: "review", title: "No visible outer filter or row limit",
    explanation: "An outer SELECT includes FROM but no visible WHERE or row-limit clause. It may scan a large relation; aggregation can also scan many rows.",
    recommendation: "Check execution plan and actual cardinality in a safe environment. Add selective predicates or a limit only if correct for the workload."
  },
  mutation_no_where: {
    severity: "review", title: "Write without visible outer WHERE",
    explanation: "An UPDATE or DELETE has no visible WHERE at its own statement depth. Other conditions may restrict it; broad writes remain possible.",
    recommendation: "Verify the intended affected rows, permissions, backup and recovery path. Never run a change solely because this reviewer has no other findings."
  },
  destructive_ddl: {
    severity: "review", title: "Potentially destructive schema change",
    explanation: "A DROP, TRUNCATE or ALTER with DROP is visible. It may remove data or schema objects when executed by the database.",
    recommendation: "Use a reviewed migration with backups and a rollback/recovery plan. Test against disposable data first."
  },
  schema_no_visible_pk: {
    severity: "review", title: "No visible primary-key definition",
    explanation: "A visible CREATE TABLE definition lacks a visible PRIMARY KEY clause. A later migration, another constraint or a workload-specific design may be intentional.",
    recommendation: "Verify identity, uniqueness and access-pattern requirements in the complete schema; consider a key where appropriate."
  },
  cross_join: {
    severity: "review", title: "Explicit cross join",
    explanation: "CROSS JOIN is visible. A Cartesian product may generate many rows, although it can be intentional.",
    recommendation: "Check expected cardinality and join purpose; avoid rewriting a correct cross join without a measured plan."
  },
  offset_pagination: {
    severity: "info", title: "Offset-based navigation",
    explanation: "OFFSET or comma-style LIMIT is visible. Large offsets can involve skipped rows depending on the engine and plan.",
    recommendation: "Measure late-page latency. Consider a stable unique ordering and keyset pagination if the interface and consistency requirements allow it."
  },
  filter_function: {
    severity: "info", title: "Function in a visible filter",
    explanation: "A common scalar function appears in a WHERE segment. Applying functions to a filtered column can sometimes affect conventional index access.",
    recommendation: "Check the actual execution plan and expression indexes; no index absence or performance problem is established."
  },
  nested_write: {
    severity: "review", title: "Possible nested data-changing expression",
    explanation: "A data-changing keyword follows an opening parenthesis. Data-modifying CTEs or dialect-specific statements may have side effects.",
    recommendation: "Review the complete statement and transaction boundaries manually. This reviewer does not establish read-only safety."
  },
  explain_analyze: {
    severity: "review", title: "EXPLAIN with ANALYZE",
    explanation: "An EXPLAIN statement includes ANALYZE. In supported engines this may execute the underlying statement, including possible side effects.",
    recommendation: "Check engine documentation, use a safe read-only or disposable environment, and do not assume ANALYZE is non-executing."
  },
  operational_command: {
    severity: "review", title: "Operational or external-effect statement",
    explanation: "An operational, privilege, transaction, command-execution or export keyword appears at the statement start, or an export target is visible.",
    recommendation: "Review exact dialect semantics, credentials, destinations, transaction effects and authorization manually; no execution is attempted here."
  },
  unreviewed_kind: {
    severity: "info", title: "Statement kind not covered",
    explanation: "The outer statement kind was not identified by this limited lexical review.",
    recommendation: "Use a dialect-aware parser and review the actual statement before relying on it."
  }
});

function statementKind(tokens) {
  const outer = tokens.filter(t => t.depth === 0);
  const first = outer[0]?.value;
  if (first === "WITH") {
    return outer.find((t, i) => i > 0 && DML.has(t.value))?.value ?? "WITH";
  }
  return MAIN.has(first) ? first : "OTHER";
}
function hasAdjacent(tokens, a, b) {
  return tokens.some((t, i) => t.value === a && tokens[i + 1]?.value === b && tokens[i + 1].depth === t.depth);
}
function wildcardProjection(tokens) {
  // At most MAX_DEPTH simultaneous projection states; linear bounded traversal.
  const active = new Map();
  for (const token of tokens) {
    for (const depth of active.keys()) if (depth > token.depth) active.delete(depth);
    if (token.value === "SELECT") { active.set(token.depth,"SELECT"); continue; }
    if (!active.has(token.depth)) continue;
    if (STOP_PROJECTION.has(token.value)) { active.delete(token.depth); continue; }
    if (token.value === "*" && ["SELECT","DISTINCT","ALL",",","."].includes(active.get(token.depth))) return true;
    active.set(token.depth,token.value);
  }
  return false;
}
function filterFunction(tokens) {
  const whereDepths = new Set();
  for (let i = 0; i < tokens.length; i++) {
    const t = tokens[i];
    for (const depth of whereDepths) if (depth > t.depth) whereDepths.delete(depth);
    if (t.value === "WHERE") whereDepths.add(t.depth);
    if (FILTER_END.has(t.value)) whereDepths.delete(t.depth);
    if (FILTER_FUNCTIONS.has(t.value) && tokens[i + 1]?.value === "(" && whereDepths.has(t.depth)) return true;
  }
  return false;
}
function commaLimit(tokens) {
  return tokens.some((t, i) => t.value === "LIMIT" &&
    tokens[i + 1]?.value === NUMBER && tokens[i + 2]?.value === "," &&
    tokens[i + 2].depth === t.depth);
}

export function reviewSql(sql, dialect = "standard") {
  if (typeof sql !== "string" || sql.length < 1 || sql.length > MAX_SQL ||
      Array.from(sql).some(ch => (ch.charCodeAt(0) < 32 && !["\t","\n","\r"].includes(ch)) || ch.charCodeAt(0) === 127) ||
      !DIALECTS.has(dialect)) {
    throw new Error("Provide 1–100000 characters of SQL and a supported dialect; invalid controls are not accepted.");
  }
  const segments = tokenize(sql, dialect);
  if (!segments.length) throw new Error("No reviewable SQL tokens were provided.");
  const statements = segments.map((tokens, position) => {
    const outer = tokens.filter(t => t.depth === 0);
    const words = new Set(outer.map(t => t.value));
    const kind = statementKind(tokens);
    if (kind === "OTHER" && ["DELIMITER","GO"].includes(outer[0]?.value)) unsupported();
    // Stored-procedure bodies and custom delimiters need a full dialect parser.
    if (kind === "CREATE" && ["PROCEDURE","FUNCTION","TRIGGER","EVENT"].some(w => words.has(w))) unsupported();
    const codes = new Set();
    if (wildcardProjection(tokens)) codes.add("select_star");
    if (kind === "SELECT" && words.has("FROM") && !["WHERE","LIMIT","FETCH","TOP"].some(w => words.has(w))) codes.add("outer_query_unfiltered");
    if (["UPDATE","DELETE"].includes(kind) && !words.has("WHERE")) codes.add("mutation_no_where");
    if (["DROP","TRUNCATE"].includes(kind) || (kind === "ALTER" && words.has("DROP"))) codes.add("destructive_ddl");
    if (kind === "CREATE" && words.has("TABLE") && words.has("(") && !words.has("SELECT") && !hasAdjacent(tokens,"PRIMARY","KEY")) codes.add("schema_no_visible_pk");
    if (hasAdjacent(tokens,"CROSS","JOIN")) codes.add("cross_join");
    if (tokens.some(t => t.value === "OFFSET") || commaLimit(tokens)) codes.add("offset_pagination");
    if (filterFunction(tokens)) codes.add("filter_function");
    if (tokens.some((t,i) => i > 0 && t.depth > 0 && ["UPDATE","DELETE","INSERT","MERGE"].includes(t.value) && tokens[i-1].value === "(")) codes.add("nested_write");
    if (kind === "EXPLAIN" && tokens.some(t => t.value === "ANALYZE")) codes.add("explain_analyze");
    if (["COPY","ATTACH","DETACH","PRAGMA","VACUUM","CALL","EXECUTE","DO","GRANT","REVOKE",
        "BEGIN","COMMIT","ROLLBACK","LOCK","UNLOCK"].includes(kind) ||
        (kind === "SELECT" && (words.has("OUTFILE") || words.has("DUMPFILE") || words.has("INTO")))) codes.add("operational_command");
    if (kind === "OTHER" || kind === "WITH") codes.add("unreviewed_kind");
    return {index: position + 1, kind, findings: [...codes].map(code => ({code, ...RULES[code]}))};
  });
  return {
    kind: "static_sql_review", dialect,
    statement_count: statements.length,
    statements,
    findings: statements.flatMap(s => s.findings.map(f => ({statement_index:s.index,...f}))),
    limitations: [
      "Local bounded lexical heuristics only; not a full SQL parser, execution plan, database permission test, vulnerability scanner or correctness proof.",
      "Statements are lexical segments; comments, quoted text and literal values are opaque. Malformed or unsupported quoting is rejected.",
      "No SQL is executed, transmitted or included in results. No table names, column names, data, plan, credentials or execution results are reported.",
      "Findings are review prompts, not measured bottlenecks or evidence of vulnerability. No findings does not establish safety, performance or read-only behavior.",
      "Validate engine/version, server modes, full schema, data size, actual query plan, workload and transaction effects with qualified review before changing anything."
    ]
  };
}
