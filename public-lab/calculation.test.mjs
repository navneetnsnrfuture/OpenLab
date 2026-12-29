import test from 'node:test';import assert from 'node:assert/strict';import {estimate,formatCents} from './lab/calculation.mjs';
test('transparent compute total',()=>assert.deepEqual(estimate({rate:'0.10',hours:'730',count:'3',fixed:'5.99'}),{variable:'21900',fixed:'599',total:'22499'}));
test('exact small decimals round correctly',()=>assert.deepEqual(estimate({rate:'0.000001',hours:'1.5',count:'10000',fixed:'0.00'}),{variable:'2',fixed:'0',total:'2'}));
test('zero allowed',()=>assert.deepEqual(estimate({rate:'0',hours:'0',count:'0',fixed:'0'}),{variable:'0',fixed:'0',total:'0'}));
test('bounds invalid data',()=>{for(const change of [{rate:'-1'},{rate:'0.0000001'},{rate:'1e2'},{hours:'745'},{count:'1.2'},{count:'1000001'},{fixed:'<script>'},{rate:''}])assert.throws(()=>estimate({rate:'1',hours:'1',count:'1',fixed:'0',...change}));});
test('decimal display',()=>assert.equal(formatCents('22499','USD'),'USD 224.99'));
