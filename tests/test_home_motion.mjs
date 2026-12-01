import test from 'node:test';
import assert from 'node:assert/strict';
import {assemblyProgress} from '../portfolio_web/static/home-motion.mjs';

test('desktop starts separated and closes with scroll',()=>{
  assert.equal(assemblyProgress(0,200,500,800),0);
  assert.equal(assemblyProgress(325,200,500,800),1);
});
test('reversing scroll restores the same spacing',()=>{
  const down=[0,80,160,325].map(y=>assemblyProgress(y,200,500,800));
  assert.ok(down.every((v,i)=>i===0||v>=down[i-1]));
  const up=[325,160,80,0].map(y=>assemblyProgress(y,200,500,800));
  assert.deepEqual(up,down.toReversed());
});
test('mobile assembly waits until the lower sculpture is visible',()=>{
  assert.equal(assemblyProgress(0,650,288,812),0);
  assert.equal(assemblyProgress(200,650,288,812),0);
  assert.ok(assemblyProgress(300,650,288,812)>0);
  assert.equal(assemblyProgress(500,650,288,812),1);
});
test('progress is bounded even with overscroll or zero-sized stage',()=>{
  assert.equal(assemblyProgress(-100,200,500,800),0);
  assert.equal(assemblyProgress(10000,200,0,800),1);
});
