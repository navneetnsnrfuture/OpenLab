import test from "node:test";
import assert from "node:assert/strict";
import {AI_GPU_DIRECTORY,AI_GPU_DIRECTORY_NOTICE,searchAiGpuDirectory} from "./devtools-model-directory.mjs";
test("directory has 14 unique primary-source references and no generated prices or memory fit claims",()=>{
  assert.equal(AI_GPU_DIRECTORY.length,14);
  assert.equal(new Set(AI_GPU_DIRECTORY.map(entry=>entry.id)).size,14);
  assert.equal(new Set(AI_GPU_DIRECTORY.map(entry=>entry.source_url)).size,14);
  for(const entry of AI_GPU_DIRECTORY){
    assert.equal(new URL(entry.source_url).protocol,"https:");
    assert.equal(Object.hasOwn(entry,"price"),false);
    assert.equal(Object.hasOwn(entry,"available_vram"),false);
    assert.ok(entry.memory_note&&entry.cost_note&&entry.purpose);
    assert.ok(Object.isFrozen(entry));
  }
  assert.ok(AI_GPU_DIRECTORY_NOTICE.includes("No provider calls"));
});
test("bounded local directory search by category and text",()=>{
  assert.equal(searchAiGpuDirectory("","gpu").length,4);
  assert.equal(searchAiGpuDirectory("","model").length,7);
  assert.equal(searchAiGpuDirectory("","hosted").length,2);
  assert.equal(searchAiGpuDirectory("","runtime").length,1);
  assert.equal(searchAiGpuDirectory(" Qwen3 ")[0].id,"qwen3");
  assert.equal(searchAiGpuDirectory("<script>").length,0);
  assert.throws(()=>searchAiGpuDirectory("x".repeat(121)));
  assert.throws(()=>searchAiGpuDirectory("","unknown"));
});
