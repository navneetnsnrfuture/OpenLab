# OpenLab Phase 5 — local SQL query and schema review

Status: bounded browser-side static review starter. This is **not a connected database manager, profiler, SQL firewall, injection scanner, RLS auditor or query execution engine**. It does not request connection strings, passwords, database hosts or API tokens. The module has no network or storage access. Do not paste credentials, private datasets or production customer records; review redacted SQL locally when possible.

## Use cases

1. Review a query selecting many columns or lacking an outer filter before asking a developer to inspect the real execution plan.
2. Review a draft UPDATE/DELETE or DROP/TRUNCATE migration for visibly broad or potentially destructive scope.
3. Review a table declaration for a visible primary-key clause.
4. Discuss an explicit cross join, OFFSET pagination or common functions in WHERE before testing performance with representative data.
5. Recognize potentially side-effecting operational commands and EXPLAIN ANALYZE; request appropriate staging/DBA review instead of running them automatically.

No finding implies neither vulnerability nor safe execution; the utility must not label a statement "secure", "valid", "read only", "optimized" or predict savings based solely on these rules.

## Library API

    import { reviewSql } from "../web/lib/sql-review.mjs";
    const report = reviewSql("SELECT * FROM example_table WHERE active = 1;", "postgresql");

Supported dialect labels: standard, postgresql, mysql, sqlite. These configure a conservative lexical subset, not a complete parser for those dialects or versions.

Input bounds: 1–100,000 JS characters, at most 20,000 lexical tokens, 200 nonempty lexical statement segments, 100 parenthesis/comment nesting levels. Empty/comment-only queries, malformed quotes/comments, unbalanced parentheses and unsupported/ambiguous script syntax may throw sanitized validation errors. Never print the user's original SQL or arbitrary exception data.

Output:

    {
      kind: "static_sql_review",
      dialect: "postgresql",
      statement_count: 1,
      statements: [{
        index: 1,
        kind: "SELECT",
        findings: [{
          code: "select_star",
          severity: "review",
          title: "...",
          explanation: "...",
          recommendation: "..."
        }]
      }],
      findings: [{
        statement_index: 1,
        code: "select_star",
        severity: "review",
        title: "...",
        explanation: "...",
        recommendation: "..."
      }],
      limitations: ["..."]
    }

Indexes are one-based. The statement kinds and rule messages are fixed allowlisted text, not copied from SQL. Results contain no query text, identifier/literal values, credentials, execution plan or database row output. They can be downloaded as generic review JSON only if a user intentionally requests an export. Never submit the source SQL to an API, analytics or local storage.

## Rules and boundaries

- select_star: visible projection wildcard; excludes obvious COUNT(*) and multiplication. This limited rule does not recognize every projection form.
- outer_query_unfiltered: outer SELECT with visible FROM and no visible outer WHERE/LIMIT/FETCH/TOP. It may scan many rows, including legitimate aggregates; presence of a filter does not establish a selective scan.
- mutation_no_where: outer UPDATE/DELETE with no visible WHERE. Some joins or other dialect constructs restrict scope; presence of WHERE does not establish safe scope.
- destructive_ddl: visible DROP/TRUNCATE and ALTER with DROP; this is not a complete migration risk detector.
- schema_no_visible_pk: visible CREATE TABLE definition without visible PRIMARY KEY. Unique constraints, row IDs, later migrations or intentional designs can vary.
- cross_join: explicit CROSS JOIN; cardinality depends on actual data.
- offset_pagination: OFFSET or visible numeric comma-LIMIT; no magnitude is inspected.
- filter_function: a small allowlist of common functions in a visible WHERE segment. Expression/functional indexes or other optimizer capabilities may apply.
- nested_write: possible nested mutation keyword immediately after opening parenthesis; not a guarantee of actual data modification.
- explain_analyze: EXPLAIN including ANALYZE may execute the underlying statement, depending on engine/options.
- operational_command: selected operational, privilege, transaction, command-execution or export constructs require independent review.
- unreviewed_kind: unidentified outer statement type; explicitly not reviewed.

Comments, quoted identifiers and string literals are treated as opaque. Ordinary doubled SQL quotes, PostgreSQL nested comments and common dollar-quoted/explicit E escape strings are handled. MySQL ordinary comments (including its whitespace-sensitive double-dash syntax) and backtick identifiers, plus SQLite bracket/backtick identifiers, are supported conservatively. MySQL/MariaDB executable comments, ambiguous ordinary backslash quoting, unsupported quoting modes, custom delimiter/procedural scripts and malformed lexical structures are rejected where recognized. SQL grammar and server modes differ. Unsupported or invalid syntax may still evade rules; lexical success is not syntax validation. No rules inspect the contents of quoted strings for SQL injection or secrets, and no automatic rewrite/index SQL is generated.

References:
- [PostgreSQL lexical structure](https://www.postgresql.org/docs/current/sql-syntax-lexical.html)
- [PostgreSQL EXPLAIN documentation](https://www.postgresql.org/docs/current/sql-explain.html), including the execution implications of ANALYZE
- [MySQL comment syntax](https://dev.mysql.com/doc/refman/8.4/en/comments.html), [string literals](https://dev.mysql.com/doc/refman/8.4/en/string-literals.html) and [server SQL modes](https://dev.mysql.com/doc/refman/8.4/en/sql-mode.html)
- [SQLite query planning](https://www.sqlite.org/queryplanner.html)

Future connected database review requires explicit authorization, least-privilege read-only scopes, credential isolation, supported server-version parsers, query plan redaction, data residency controls and independent security review. No such capability is activated here.

## Verify

From web/: npm run test:unit (Node tests). Synthetic SQL fixtures cover quotes, comments, dollar strings, nested comments, MySQL executable comments, malformed structures, bounds, generic findings and no raw SQL in outputs/errors. Tests do not create databases or execute SQL.
