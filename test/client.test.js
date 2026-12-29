import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'

const read = path => readFileSync(new URL('../'+path,import.meta.url),'utf8')
const code = read('client.js')
const scope = {module:{exports:{}}}
runInNewContext(code,scope)
const {analyze,demo} = scope.module.exports
const sample = () => JSON.parse(read('example.json'))
const api = () => ({
  schema:'inferfit-compare-v1',plan:{mode:'api',model:'Test',repeats:1,output:50},
  targets:['A','B'].map(label=>({label,trials:[{run:1,first_ms:0,duration_s:2,end_tps:25,decode_tps:null,
    prompt_tokens:10,output_tokens:50,finish:'length',cached_tokens:null,prompt_evaluated:10}]}))
})

test('bundle registers a Web tab with a matching client ID',()=>{
  const manifest=JSON.parse(read('package.json'))
  assert.match(read(manifest.dsh.bundle.patch),/name: dsh-inferfit/)
  let entry, registered
  runInNewContext(code,{window:{__ModuleLoader__:{load:v=>{entry=v}}}})
  assert.equal(entry.id,manifest.name)
  entry.factory(()=>({})).apply({slots:{inject:(k,fn)=>fn(),register:o=>{registered=o}}})
  assert.equal(registered.name,'plugins.tab')
  assert.equal(registered.label(),'InferFit')
})
test('sample medians and sample CV',()=>{
  const d=analyze(sample())
  assert.equal(d.matched,true)
  assert.equal(d.rows[0].stats.decode_tps.median,24)
  assert.equal(d.rows[0].stats.decode_tps.cv,100/24)
  assert.equal(demo().rows[0].stats.end_tps.median,20)
})
test('even median',()=>{
  const d=sample()
  d.plan.repeats=2
  d.targets.forEach(t=>t.trials.pop())
  assert.equal(analyze(d).rows[0].stats.decode_tps.median,23.5)
})
test('missing API decode and single trial stay unavailable',()=>{
  const s=analyze(api()).rows[0].stats
  assert.equal(s.decode_tps,null)
  assert.equal(s.first_ms.cv,null)
})
test('different workloads and backends disable comparison',()=>{
  const d=sample()
  d.targets[1].backend.flash_attn=true
  assert.equal(analyze(d).matched,false)
  for(const diff of [{prompt_tokens:99},{cached_tokens:1},{finish:'stop'}]){
    const a=api()
    Object.assign(a.targets[1].trials[0],diff)
    assert.equal(analyze(a).matched,false)
  }
})
test('reject malformed or inconsistent records',()=>{
  for(const fn of [d=>d.schema='unknown',d=>d.plan.repeats=4,d=>d.targets[0].label='Birch',
    d=>d.identity.size=-1,d=>d.targets[1].trials[1].run=9,d=>d.targets[0].trials[0].decode_tps=Infinity]){
    const d=sample();fn(d);assert.throws(()=>analyze(d))
  }
  const a=api()
  a.targets[0].trials[0].end_tps=90
  assert.throws(()=>analyze(a))
})
