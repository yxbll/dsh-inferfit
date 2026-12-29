import {existsSync,statSync} from 'node:fs'
import {dirname,join,delimiter,isAbsolute,resolve} from 'node:path'
import {execFile} from 'node:child_process'
import {promisify} from 'node:util'
import {cpus,totalmem,freemem,platform} from 'node:os'

const exec=promisify(execFile)
const win=process.platform==='win32'
const roots=[process.resourcesPath,join(dirname(process.execPath),'resources'),
             resolve(dirname(process.execPath),'../Resources')].filter(Boolean)

export function candidates(env=process.env,resources=roots){
  if(env.INFERFIT_PYTHON) return isAbsolute(env.INFERFIT_PYTHON)?[env.INFERFIT_PYTHON]:[]
  const names=win?['python.exe','python3.exe']:['python3','python']
  const bundled=resources.flatMap(r=>names.map(n=>join(r,'runtime/primary-runtime/dependencies/python',win?'':'bin',n)))
  const paths=(env.PATH||env.Path||'').split(delimiter).map(p=>p.replace(/^"|"$/g,'')).filter(p=>
    isAbsolute(p)&&resolve(p)!==process.cwd()&&!/[/\\]WindowsApps[/\\]?$/i.test(p))
  const list=[...bundled,...paths.flatMap(r=>names.map(n=>join(r,n)))]
  if(win){
    const local=env.LOCALAPPDATA
    if(local)for(let v=15;v>=10;v--){
      list.push(join(local,'Programs','Python','Python3'+v,'python.exe'))
      list.push(join(local,'Python','pythoncore-3.'+v+'-64','python.exe'))
    }
  }
  return [...new Set(list)]
}

// Give the engine only OS, locale, package runtime and tool lookup settings.
// Neither model-provider variables nor the DSH bootstrap URL are inherited.
export function childEnv(env=process.env){
  const keys=new Set(('path home user logname username temp tmp tmpdir tmp_dir shell userprofile homedrive homepath systemroot windir systemdrive '+
    'appdata localappdata programdata programfiles programfiles(x86) programw6432 comspec pathext processor_architecture '+
    'processor_identifier number_of_processors xdg_config_home xdg_data_home lang lc_all lc_ctype tz ssh_auth_sock '+
    'ssl_cert_file ssl_cert_dir ld_library_path dyld_library_path hf_home hf_hub_cache ollama_models '+
    'inferfit_review inferfit_allow_strata').split(' '))
  return Object.fromEntries(Object.entries(env).filter(([k])=>keys.has(k.toLowerCase())))
}

export async function discover(env=process.env,resources=roots){
  let reason='python_missing'
  for(const candidate of candidates(env,resources)){
    try{
      if(!existsSync(candidate)||!statSync(candidate).isFile())continue
      const {stdout}=await exec(candidate,['-I','-B','-X','utf8','-c',
        "import sys;print('version' if sys.version_info<(3,10) else 'ok')"],{
        env:childEnv(env),windowsHide:true,timeout:5500,maxBuffer:1024,cwd:dirname(candidate)})
      if(stdout.trim()==='ok')return candidate
      reason='python_version'
    }catch{reason='python_failed'}
  }
  throw Error(reason)
}

function gpuCli(){
  const locations=win?[process.env.SystemRoot&&join(process.env.SystemRoot,'System32','nvidia-smi.exe'),
    process.env.ProgramFiles&&join(process.env.ProgramFiles,'NVIDIA Corporation','NVSMI','nvidia-smi.exe')]:
    ['/usr/bin/nvidia-smi','/usr/local/bin/nvidia-smi','/usr/lib/wsl/lib/nvidia-smi']
  return locations.find(v=>v&&isAbsolute(v)&&existsSync(v))
}

export async function lightweightSample(){
  const all=cpus()
  const sum=all.reduce((s,core)=>({idle:s.idle+core.times.idle,
    total:s.total+Object.values(core.times).reduce((a,b)=>a+b,0)}),{idle:0,total:0})
  const total=totalmem(),used=total-freemem()
  const hardware={platform:platform(),threads:all.length,cpu:all[0]?.model,ram_gib:total/2**30,gpus:[]}
  const sample={at:new Date().toISOString(),ram_pct:used*100/total,ram_mib:used/2**20}
  const exe=gpuCli()
  if(exe)try{
    const cols='name,memory.total,memory.used,utilization.gpu,temperature.gpu,power.draw,clocks.sm'
    const {stdout}=await exec(exe,['--query-gpu='+cols,'--format=csv,noheader,nounits','--id=0'],{
       env:childEnv(),timeout:4000,windowsHide:true,maxBuffer:8192})
    const [name,...raw]=stdout.trim().split(/,\s*/)
    const [max,mem,gpu,temp,power,clock]=raw.map(v=>v!==''&&Number.isFinite(+v)&&+v>=0?+v:null)
    if(raw.length===6){
      hardware.gpus=[{index:0,name,total_gib:max?max/1024:null}]
      Object.assign(sample,{gpu_index:0,vram_mib:mem,vram_pct:max&&mem!=null?100*mem/max:null,
        gpu_pct:gpu,temp_c:temp,power_w:power,sm_mhz:clock})
    }
  }catch{/* An unavailable counter stays absent. */}
  return {hardware,sample,cpu:sum}
}
