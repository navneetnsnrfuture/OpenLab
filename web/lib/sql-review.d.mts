export type SqlDialect = "standard" | "postgresql" | "mysql" | "sqlite";
export type SqlFindingCode =
  | "select_star" | "outer_query_unfiltered" | "mutation_no_where" | "destructive_ddl"
  | "schema_no_visible_pk" | "cross_join" | "offset_pagination" | "filter_function"
  | "nested_write" | "explain_analyze" | "operational_command" | "unreviewed_kind";
export interface SqlFinding {
  code: SqlFindingCode;
  severity: "review" | "info";
  title: string;
  explanation: string;
  recommendation: string;
}
export interface SqlStatementReview {
  index: number;
  kind: string;
  findings: SqlFinding[];
}
export interface SqlReviewResult {
  kind: "static_sql_review";
  dialect: SqlDialect;
  statement_count: number;
  statements: SqlStatementReview[];
  findings: (SqlFinding & {statement_index:number})[];
  limitations: string[];
}
export function reviewSql(sql: string, dialect?: SqlDialect): SqlReviewResult;
