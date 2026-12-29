import test from 'node:test'
import assert from 'node:assert/strict'
import {mkdtemp,readFile,rm,writeFile} from 'node:fs/promises'
import {tmpdir} from 'node:os'
import {resolve,join} from 'node:path'
import {pathToFileURL} from 'node:url'
import {runInNewContext} from 'node:vm'
const target=process.env.TEST_PLUGIN_DIR?pathToFileURL(resolve(process.env.TEST_PLUGIN_DIR)+'/'):new URL('../',import.meta.url)
const {StudioProcess,studioRoute,apply}=await import(new URL('index.js',target))
const read=file=>readFile(new URL(file,target),'utf8')
const sample={op:'init',args:{}}
const headers={'X-InferFit-Studio':'2','content-type':'application/json'}
const request=(args=sample,config={})=>new Request('https://localhost/api/inferfit/studio',{method:'POST',headers,body:JSON.stringify(args),...config})

test('DSH plugin manifest and client use same identifier',async()=>{
 const pkg=JSON.parse(await read('package.json'))
 assert(!pkg.private)
 assert.equal(pkg.dsh.client.platform,'web')
 assert((await read(pkg.dsh.bundle.patch)).includes('name: '+pkg.name))
 let client
 runInNewContext(await read('client.js'),{window:{__ModuleLoader__:{load:v=>client=v}}})
 assert.equal(client.id,pkg.name)
 let route
 apply({connection:{fetch:{register:r=>route=r}},effect:()=>{}})
 assert.equal(route.path,'/api/inferfit/studio')
 assert.deepEqual(route.methods,['POST'])
})

test('Host rejects missing studio headers and unrelated content before starting a child',async()=>{
 const route=studioRoute({invoke:()=>{throw Error('must not reach engine')}})
 for (const override of [{headers:{}},{headers:{...headers,'sec-fetch-site':'cross-site'}},
 {headers:{...headers,'content-type':'text/plain'}}]){
   const result=await route.fetch(request(sample,override))
   assert.equal(result.status,403)
 }
 assert.equal((await route.fetch(request(sample,{body:'{'}))).status,400)
 assert.equal((await route.fetch(request({op:'init',args:[]}))).status,400)
 assert.equal((await route.fetch(request(sample,{headers:{...headers,'content-length':String(48*1024*1024)}}))).status,413)
})

test('Landing does not boot an engine',async()=>{
 const r=studioRoute({invoke(){throw Error('unnecessary launch')}})
 const response=await r.fetch(request({op:'landing',args:{}}))
 assert.equal(response.headers.get('cache-control'),'no-store')
 assert.equal((await response.json()).ok,true)
})

test('Child boots in a fresh disposable workspace and runs only offline transactions',async()=>{
 const root=await mkdtemp(join(tmpdir(),'inferfit-studio-tests-'))
 process.env.INFERFIT_STUDIO_DIR=root
 process.env.INFERFIT_REVIEW='1'
 const s=new StudioProcess()
 const r=studioRoute(s)
 try {
  const res=await r.fetch(request())
  const msg=await res.json()
  assert(msg.ok)
  assert.equal(msg.value.settings.version,'0.10.2')
  assert(msg.value.settings.review)
  assert.equal(msg.value.settings.servers.length,0)
  assert.equal(msg.value.snapshot.monitor,false)
  assert.equal(msg.value.snapshot.api.running,false)
  assert.equal(msg.value.snapshot.job,null)
  const second=new StudioProcess()
  try {
   assert.equal((await second.invoke('init')).error,'workspace_busy')
   assert.equal((await second.invoke('snapshot')).error,'worker_offline')
   assert.equal(second.child,null)
  } finally { await second.close() }
  const plan=await s.invoke('preview',{target:'local',mode:'custom',settings:{inputs:'2K,4K,8K',output:128,repeats:3}})
  assert.equal(plan.value.summary.count,9)
  const batch=await Promise.all([s.invoke('snapshot'),s.invoke('snapshot'),s.invoke('snapshot')])
  assert.equal(new Set(batch.map(v=>v.id)).size,3)
  assert(batch.every(v=>v.ok&&!v.value.monitor))
  assert.equal((await s.invoke('no_such_op')).ok,false)
  assert.equal((await s.invoke('init')).ok,true)
 } finally {
  await s.close()
  await rm(root,{recursive:true,force:true})
 }
 assert.equal((await s.invoke('init')).error,'disposed')
})

test('A second worker can retry after the owner exits without resetting settings',async()=>{
 const root=await mkdtemp(join(tmpdir(),'inferfit-studio-lock-'))
 process.env.INFERFIT_STUDIO_DIR=root
 const primary=new StudioProcess(), other=new StudioProcess()
 try {
  assert.equal((await primary.invoke('init')).ok,true)
  assert.equal((await primary.invoke('language',{lang:'en'})).ok,true)
  assert.equal((await other.invoke('init')).error,'workspace_busy')
  assert.equal((await primary.invoke('snapshot')).ok,true)
  await primary.close()
  assert.equal((await other.invoke('init')).value.settings.lang,'en')
 } finally {
  await primary.close(); await other.close()
  if(root.startsWith(join(tmpdir(),'inferfit-studio-lock-')))await rm(root,{recursive:true,force:true})
 }
})

test('Missing Python and malformed configuration have distinct errors',async()=>{
 const root=await mkdtemp(join(tmpdir(),'inferfit-studio-diagnostics-'))
 process.env.INFERFIT_STUDIO_DIR=root
 const previous=process.env.INFERFIT_PYTHON
 const broken=new StudioProcess()
 try {
  process.env.INFERFIT_PYTHON=join(root,'not-installed.exe')
  assert.equal((await broken.invoke('init')).error,'python_missing')
  if(previous===undefined)delete process.env.INFERFIT_PYTHON
  else process.env.INFERFIT_PYTHON=previous
  await writeFile(join(root,'desktop.json'),'{')
  assert.equal((await broken.invoke('init')).error,'workspace_config')
  assert.equal(await readFile(join(root,'desktop.json'),'utf8'),'{')
 }finally{
  await broken.close()
  if(root.startsWith(join(tmpdir(),'inferfit-studio-diagnostics-')))await rm(root,{recursive:true,force:true})
 }
})
