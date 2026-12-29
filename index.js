// The authenticated DSH Connection owns the route.
// Startup does not load a model, scan devices, contact a target or bind a socket.
import {spawn} from 'node:child_process'
import {createInterface} from 'node:readline'
import {fileURLToPath} from 'node:url'
import {homedir} from 'node:os'
import {existsSync} from 'node:fs'
import {join, resolve, dirname} from 'node:path'
import {childEnv,discover,lightweightSample} from './runtime.js'

export const inject = ['connection']
const entry = fileURLToPath(new URL('./engine/worker.py', import.meta.url))
const maxBody = 46 * 1024 * 1024
const route = '/api/inferfit/studio'
const exitReason=new Map([[69,'core_missing'],[74,'workspace_io'],[75,'workspace_busy'],
  [76,'python_version'],[77,'workspace_denied'],[78,'workspace_config']])
const noStore = {'cache-control':'no-store', 'x-content-type-options':'nosniff'}
const response = (body,status=200) => Response.json(body,{status,headers:noStore})
const problem = (error,status) => response({ok:false,error},status)

export class StudioProcess {
  child=null
  starting=null
  serial=0
  pending=new Map()
  disposed=false

  async start() {
    if (this.disposed) throw Error('disposed')
    if(!existsSync(entry)||!existsSync(join(dirname(entry),'vendor/inferfit/__init__.py')))throw Error('core_missing')
    const root = resolve(process.env.INFERFIT_STUDIO_DIR || join(process.env.DSH_HOME||join(homedir(),'.dsh'),'inferfit-studio'))
    const env = childEnv()
    const python=await discover()
    if(this.disposed)throw Error('disposed')
    // No shell, no paths or flags from a request, no prompts or credentials in argv.
    const child = spawn(python,['-I','-B','-X','utf8','-u',entry,root],{
      windowsHide:true, cwd:dirname(entry), env, stdio:['pipe','pipe','pipe']
    })
    this.child=child
    const closed = (reason='worker_offline') => {
      if (this.child!==child) return
      this.child=null
      for (const task of this.pending.values()) task.finish({ok:false,error:reason})
      this.pending.clear()
    }
    child.on('error',error=>closed(error.code==='ENOENT'?'python_missing':'python_failed'))
    child.on('close',code=>closed(exitReason.get(code)))
    child.stdin.on('error',()=>{if(child.exitCode===null&&!child.killed)child.kill()})
    // Never send a traceback or raw stderr to a browser or the DSH log.
    child.stderr.resume()
    const lines=createInterface({input:child.stdout,crlfDelay:Infinity})
    lines.on('line',line=>{
      if (this.child!==child) return
      try {
        const msg=JSON.parse(line)
        const task=this.pending.get(msg.id)
        if (!task) return
        this.pending.delete(msg.id)
        task.finish(msg)
      } catch {child.kill();closed()}
    })
  }

  async invoke(op,args={}) {
    if(this.disposed) return {ok:false,error:'disposed'}
    if(this.pending.size>=16) return {ok:false,error:'busy'}
    if(!this.child){
      if(op==='snapshot'||op==='heartbeat') return {ok:false,error:'worker_offline'}
      try{
        this.starting??=this.start().finally(()=>{this.starting=null})
        await this.starting
      }catch(err){
        const reason=['python_missing','python_version','python_failed','core_missing','disposed'].includes(err.message)?err.message:'python_failed'
        return {ok:false,error:reason}
      }
    }
    if(!this.child||this.disposed)return {ok:false,error:'worker_offline'}
    if(this.pending.size>=16)return {ok:false,error:'busy'}
    const id=++this.serial
    return new Promise(resolve=>{
      const timeout=setTimeout(()=>{
        this.pending.delete(id)
        resolve({ok:false,error:'timeout'})
      },90000)
      this.pending.set(id,{finish:data=>{clearTimeout(timeout);resolve(data)}})
      this.child.stdin.write(JSON.stringify({id,op,args})+'\n')
    })
  }

  async close() {
    this.disposed=true
    const child=this.child
    if(!child) return
    await new Promise(done=>{
      const timer=setTimeout(()=>{child.kill();done()},5500)
      child.once('close',()=>{clearTimeout(timer);done()})
      child.stdin.end()
    })
  }
}

export function studioRoute(worker) {
  let currentReading=null
  return {path:route,methods:['POST'],requestBody:'buffered',async fetch(request) {
    if(request.method!=='POST' || request.headers.get('x-inferfit-studio')!=='2' ||
        !/^application\/json(?:;|$)/i.test(request.headers.get('content-type')||'') ||
        ['cross-site','same-site'].includes(request.headers.get('sec-fetch-site'))) return problem('forbidden',403)
    const origin=request.headers.get('origin')
    if(origin&&origin.startsWith('http:')){
      let hostname
      try{hostname=new URL(origin).hostname}catch{return problem('forbidden',403)}
      if(!['127.0.0.1','[::1]','localhost'].includes(hostname))return problem('https_required',403)
    }
    if(Number(request.headers.get('content-length'))>maxBody) return problem('too_large',413)
    let payload
    try {
      const bytes=await request.arrayBuffer()
      if(bytes.byteLength>maxBody) return problem('too_large',413)
      payload=JSON.parse(new TextDecoder().decode(bytes))
    } catch {return problem('invalid',400)}
    if(typeof payload?.op!=='string'||!payload.args||typeof payload.args!=='object'||Array.isArray(payload.args))
      return problem('invalid',400)
    if(payload.op==='landing')return response({ok:true,value:process.env.INFERFIT_STUDIO_OPEN==='1'})
    if(payload.op==='lite.sample'){
      if(payload.args.confirm!==true)return problem('forbidden',403)
      currentReading??=lightweightSample().finally(()=>{currentReading=null})
      return response({ok:true,value:await currentReading})
    }
    try {
      return response(await worker.invoke(payload.op,payload.args))
    } catch {return problem('worker_offline',503)}
  }}
}

export function apply(ctx) {
  const worker = new StudioProcess()
  ctx.effect(()=>()=>worker.close(),'inferfit: close workspace')
  ctx.connection.fetch.register(studioRoute(worker))
}
