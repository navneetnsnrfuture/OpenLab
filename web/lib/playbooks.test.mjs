import test from "node:test";import assert from "node:assert/strict";
// TypeScript is validated in tsc; import TS via Node's type stripping on Node 22.
import {playbooks,databaseProfiles,findPlaybooks} from "./playbooks.ts";
test("use cases and database profiles provide explicit tradeoffs",()=>{assert.equal(playbooks.length,10);assert.equal(Object.keys(databaseProfiles).length,24);assert.equal(findPlaybooks("video","Creative").length,1);assert.equal(findPlaybooks("nonexistent","All").length,0);for(const p of playbooks){assert(p.stack.length>=3);assert(p.flow.length>=3);assert(p.risks.length>=3);assert(p.costs.length>=3);assert(p.questions.length>=3)}for(const db of Object.values(databaseProfiles)){assert(db.recovery);assert(db.security);assert(db.cost);assert(db.index)}});
