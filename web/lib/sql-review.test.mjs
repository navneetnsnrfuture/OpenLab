import test from "node:test";
import assert from "node:assert/strict";
import { reviewSql } from "./sql-review.mjs";

const codes = result => result.findings.map(f => f.code);

test("finds focused review prompts without returning SQL or identifiers", () => {
  const sql = "SELECT sensitive_table.*, COUNT(*) FROM sensitive_table CROSS JOIN secondary_table WHERE LOWER(sensitive_column) = 'private-user-note' OFFSET 10; UPDATE sensitive_table SET sensitive_column = 'WHERE hidden'; DELETE FROM sensitive_table WHERE id=1;";
  const result = reviewSql(sql, "postgresql");
  assert.equal(result.statement_count,3);
  assert.deepEqual(result.statements.map(s=>s.kind), ["SELECT","UPDATE","DELETE"]);
  assert.deepEqual(codes(result),["select_star","cross_join","offset_pagination","filter_function","mutation_no_where"]);
  assert.equal(result.findings.at(-1).statement_index,2);
  const serialized=JSON.stringify(result);
  for (const text of ["sensitive_table","secondary_table","sensitive_column","private-user-note","WHERE hidden",sql]) {
    assert.ok(!serialized.includes(text));
  }
  assert.ok(result.limitations.some(line=>line.includes("No findings does not establish safety")));
});

test("distinguishes projection wildcard from count and multiplication", () => {
  assert.ok(codes(reviewSql("SELECT * FROM sample")).includes("select_star"));
  assert.ok(codes(reviewSql("SELECT DISTINCT sample.* FROM sample")).includes("select_star"));
  assert.ok(!codes(reviewSql("SELECT COUNT(*), a * b FROM sample")).includes("select_star"));
  assert.ok(codes(reviewSql("SELECT a FROM sample")).includes("outer_query_unfiltered"));
  assert.ok(!codes(reviewSql("SELECT a FROM sample LIMIT 10")).includes("outer_query_unfiltered"));
  assert.ok(codes(reviewSql("SELECT a FROM (SELECT * FROM sample LIMIT 10) x")).includes("outer_query_unfiltered"));
});

test("ordinary quoted literals and comments are opaque and semicolons do not split them", () => {
  const result=reviewSql("SELECT 'DROP TABLE private; SELECT * FROM secret' AS value; -- UPDATE secret SET field=1\n/* TRUNCATE hidden; */ SELECT 'it''s fine';","standard");
  assert.equal(result.statement_count,2);
  assert.deepEqual(codes(result),[]);
  assert.ok(!JSON.stringify(result).includes("secret"));
  assert.ok(codes(reviewSql("SELECT \"WHERE\" FROM sample","postgresql")).includes("outer_query_unfiltered"));
  assert.ok(codes(reviewSql("UPDATE sample SET note='this says WHERE id=2'","postgresql")).includes("mutation_no_where"));
});

test("PostgreSQL dollar strings, explicit escape strings and nested comments are opaque", () => {
  const sql="/* outer /* nested DROP TABLE hidden */ end */ SELECT $tag$DROP TABLE confidential; SELECT * FROM concealed$tag$, E'escaped\\' WHERE inside', $$UPDATE sensitive SET x=1$$;";
  const result=reviewSql(sql,"postgresql");
  assert.equal(result.statement_count,1);
  assert.deepEqual(codes(result),[]);
  assert.ok(!JSON.stringify(result).includes("confidential"));
  assert.throws(()=>reviewSql(sql,"standard"),/Unsupported|ambiguous/);
  assert.throws(()=>reviewSql("SELECT $bad$unclosed","postgresql"),/Incomplete|unmatched/);
  assert.throws(()=>reviewSql("SELECT $é$unrecognized$é$","postgresql"),/Unsupported|ambiguous/);
});

test("dialect-specific identifiers and comments do not become SQL keywords", () => {
  const mysql=reviewSql("SELECT \x60WHERE\x60 FROM sample # DELETE FROM secret;\nLIMIT 1","mysql");
  assert.deepEqual(codes(mysql),[]);
  const sqlite=reviewSql("SELECT [WHERE] FROM sample","sqlite");
  assert.deepEqual(codes(sqlite),["outer_query_unfiltered"]);
  assert.throws(()=>reviewSql("SELECT \x60name\x60 FROM sample","standard"),/Unsupported|ambiguous/);
  assert.throws(()=>reviewSql("SELECT 1 /*!50000 DROP TABLE hidden */","mysql"),/Unsupported|ambiguous/);
  assert.throws(()=>reviewSql("SELECT 1 /*M! DROP TABLE hidden */","mysql"),/Unsupported|ambiguous/);
  assert.equal(reviewSql("SELECT 1 -- ordinary comment\n; UPDATE sample SET x=1;","mysql").statement_count,2);
  assert.equal(reviewSql("SELECT ſelect","standard").statement_count,1);
  assert.equal(reviewSql("ſelect 1","standard").statements[0].kind,"OTHER");
});

test("DDL and nested writes are review prompts, not execution claims", () => {
  assert.ok(codes(reviewSql("CREATE TABLE sample (id integer);")).includes("schema_no_visible_pk"));
  assert.ok(!codes(reviewSql("CREATE TABLE sample (id integer PRIMARY KEY);")).includes("schema_no_visible_pk"));
  assert.ok(!codes(reviewSql("CREATE TABLE sample AS SELECT id FROM source;")).includes("schema_no_visible_pk"));
  assert.ok(codes(reviewSql("DROP TABLE sample;")).includes("destructive_ddl"));
  assert.ok(codes(reviewSql("ALTER TABLE sample DROP COLUMN x;")).includes("destructive_ddl"));
  assert.ok(codes(reviewSql("TRUNCATE TABLE sample;")).includes("destructive_ddl"));
  const nested=reviewSql("WITH c AS (UPDATE sample SET x=1 RETURNING id) SELECT id FROM c","postgresql");
  assert.equal(nested.statements[0].kind,"SELECT");
  assert.ok(codes(nested).includes("nested_write"));
  assert.ok(codes(reviewSql("WITH c AS (SELECT id FROM other WHERE id=1) DELETE FROM sample","postgresql")).includes("mutation_no_where"));
  assert.ok(codes(reviewSql("EXPLAIN (ANALYZE, BUFFERS) SELECT id FROM sample","postgresql")).includes("explain_analyze"));
  assert.ok(codes(reviewSql("SELECT id INTO OUTFILE 'path' FROM sample","mysql")).includes("operational_command"));
});

test("rejects ambiguous scripts and malformed input without exposing source", () => {
  for (const [sql,dialect] of [
    ["SELECT 'private-token","standard"],
    ["SELECT 'secret\\value'","mysql"],
    ["SELECT q'[private'quote]'","standard"],
    ["SELECT U&'secret'","postgresql"],
    ["SELECT (1","sqlite"],
    ["SELECT 1)","standard"],
    ["SELECT 1 /* private comment","postgresql"],
    ["CREATE PROCEDURE sample() BEGIN SELECT 1; END","mysql"],
    ["DELIMITER //","mysql"],
    ["SELECT 1; GO","standard"],
    ["SELECT 1;\u0000","standard"],
  ]) {
    assert.throws(()=>reviewSql(sql,dialect),err => !err.message.includes("private") && !err.message.includes("secret") && !err.message.includes(sql));
  }
  assert.throws(()=>reviewSql("/* just a comment */"),/No reviewable/);
  assert.throws(()=>reviewSql("SELECT 1","unsupported-dialect"),/supported dialect/);
});

test("hard bounds on text, tokens, statements and nesting", () => {
  assert.throws(()=>reviewSql("x".repeat(100001)),/100000/);
  assert.throws(()=>reviewSql("x ".repeat(20001)),/limit/);
  assert.throws(()=>reviewSql("SELECT 1;".repeat(201)),/limit/);
  assert.throws(()=>reviewSql("SELECT "+"(".repeat(101)+"1"+")".repeat(101)),/limit/);
  assert.equal(reviewSql("SELECT 1;".repeat(200)).statement_count,200);
});
