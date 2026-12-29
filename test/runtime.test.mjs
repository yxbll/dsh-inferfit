import test from 'node:test'
import assert from 'node:assert/strict'
import {join,delimiter} from 'node:path'
import {tmpdir} from 'node:os'
import {candidates,childEnv} from '../runtime.js'
import {studioRoute} from '../index.js'

test('the worker receives OS settings without inherited chat keys, launch URLs or profile variables',()=>{
 const copy=childEnv({Path:'one',HOME:'two',INFERFIT_REVIEW:'1',INFERFIT_PROFILE:'ignored',
   AGENT_SECRET:'mock',OPENAI_API_KEY:'mock',DSH_WEB_URL:'mock',PYTHONHOME:'ignored'})
 assert.deepEqual(copy,{Path:'one',HOME:'two',INFERFIT_REVIEW:'1'})
})
test('explicit Python paths are absolute and take precedence',()=>{
 const exe=join(tmpdir(),'python','python3')
 assert.deepEqual(candidates({INFERFIT_PYTHON:exe}),[exe])
 assert.deepEqual(candidates({INFERFIT_PYTHON:'python.exe'}),[])
})
test('desktop interpreter precedes system interpreter and search excludes relative folders',()=>{
 const [base,bin]=['resources','bin'].map(k=>join(tmpdir(),k))
 const choices=candidates({PATH:[bin,'relative',process.cwd()].join(delimiter)},[base])
 assert(choices[0].startsWith(base))
 assert(choices.some(v=>v.startsWith(bin)))
 assert(!choices.some(v=>v.includes('relative')))
})
test('non-local HTTP and background lite reads are refused before host work',async()=>{
 const route=studioRoute({invoke(){throw Error('must not start')}})
 const body=JSON.stringify({op:'lite.sample',args:{}})
 const req=origin=>new Request('https://localhost/api/inferfit/studio',{method:'POST',headers:{origin,'x-inferfit-studio':'2','content-type':'application/json'},body})
 assert.equal((await route.fetch(req('http://example.org'))).status,403)
 assert.equal((await route.fetch(req('http://127.0.0.1:8000'))).status,403)
})
