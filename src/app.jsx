import React,{useEffect,useRef,useState} from 'react'
import {Studio,Icon,Btn,Notice,rpc,errorText} from './ui'
import {Monitor} from './monitor'
import {Bench,Compare} from './tasks'
import {Servers,Models,Providers,Api} from './manage'
import {History} from './history'
import {Access} from './access'
import {Lite} from './lite'
import styles from './style.css'

const nav=[
 ['monitor','实时监控','Monitor',Monitor],
 ['test','性能测试','Benchmarks',Bench],
 ['compare','多机对比','Compare',Compare],
 ['servers','服务器','Servers',Servers],
 ['models','模型库','Models',Models],
 ['providers','提供商','Providers',Providers],
 ['api','本地 API','Local API',Api],
 ['history','历史记录','History',History],
]
const memory={page:'monitor',keepAlive:false,visible:false}
const noop=()=>{}
function Workbench(){
 const [data,setData]=useState(null),[page,setPage]=useState(memory.page),[busy,setBusy]=useState(''),
  [error,setError]=useState(''),[toast,setToast]=useState(''),[selection,setSelection]=useState({}),
  [expanded,setExpanded]=useState(false),[pollError,setPollError]=useState('')
 const lang=data?.settings.lang??'zh-CN',t=(zh,en)=>lang==='en'?en:zh
 const active=useRef(false),request=useRef(0),desk=useRef(null),tab=useRef(null)
 const lease=useRef(false),timer=useRef(null),ready=useRef(false)
 const [historyView,resetHistory]=useState(0)
 const [limited,setLimited]=useState('')
 const notify=text=>{clearTimeout(timer.current);setToast(text);timer.current=setTimeout(()=>setToast(''),3600)}
 async function refresh(){
   const seq=++request.current
   let model
   try{model=await rpc('init')}catch(err){
     if(['python_missing','python_version','python_failed'].includes(err.message)){
       if(seq===request.current&&active.current){ready.current=false;setData(null);setLimited(errorText(err.message,t));setError('')}
       return
     }
     throw err
   }
   if(seq===request.current&&active.current){ready.current=true;setData(model);setLimited('');setPollError('');setError('')}
   return model
 }
 async function run(fn,label=t('处理中…','Working…')){
   if(lease.current)return
   lease.current=true;setBusy(label);setError('');setToast('')
   try{return await fn()}
   catch(err){if(active.current){setError(errorText(err.message,t));desk.current?.scrollTo(0,0)}}
   finally{lease.current=false;if(active.current)setBusy('')}
 }
 async function invoke(op,args={},after,options={}){
   return run(async()=>{
     const result=await rpc(op,args)
     if(options.sync!==false)await refresh()
     if(active.current)after?.(result)
     return result
   },options.label)
 }
 function go(key,opts={}){
  if(key==='history')resetHistory(n=>n+1)
  setError('');setSelection(opts);memory.page=key;setPage(key)
  desk.current?.scrollTo(0,0)
 }
 useEffect(()=>{
  active.current=true
  memory.visible=true
  let alive=true,handle
  async function init(){
    try{await refresh()}catch(err){if(alive)setError(errorText(err.message,t))}
  }
  init()
  async function poll(){
    try{
      if(ready.current&&!lease.current&&alive){
        const seq=request.current
        const next=await rpc('snapshot')
        if(alive&&!lease.current&&seq===request.current){
          setPollError('')
          setData(prev=>{
            if(!prev)return prev
            return {...prev,snapshot:next}
          })
        }
      }
    }catch(err){if(alive){
      if(err.message==='worker_offline'||err.message==='workspace_busy'){
        ready.current=false;memory.keepAlive=false;setData(null);setError(errorText(err.message,t))
      }else setPollError(errorText(err.message,t))
    }}
    finally{if(alive) handle=setTimeout(poll,document.hidden?4000:1000)}
  }
  handle=setTimeout(poll,1200)
  return ()=>{alive=false;active.current=false;memory.visible=false;clearTimeout(handle);clearTimeout(timer.current)}
 },[])
 useEffect(()=>{tab.current?.querySelector('.selected')?.scrollIntoView({block:'nearest',inline:'nearest'})},[page])
 useEffect(()=>{
  if(!expanded)return
  const escape=e=>{if(e.key==='Escape'&&!desk.current?.querySelector('dialog[open]'))setExpanded(false)}
  document.addEventListener('keydown',escape)
  return ()=>document.removeEventListener('keydown',escape)
 },[expanded])
 const lastStatus=useRef('')
 const status=data?.snapshot.job?.status
 const targetChanged=data&&data.snapshot.target!==data.settings.target
 useEffect(()=>{
   if(targetChanged||(lastStatus.current==='running'&&status!=='running'))refresh().catch(noop)
   lastStatus.current=status
 },[status,targetChanged])
 const s=data?.settings,live=data?.snapshot,hosts=s?[{id:'local',name:t('本机','Local'),port:8080},...s.servers]:[]
 if(live)memory.keepAlive=live.monitor||live.api.running
 const host=hosts.find(x=>x.id===s?.target)||hosts[0]
 const Page=nav.find(row=>row[0]===page)[3]
 const ctx={s,live,t,host,hosts,run,invoke,go,busy,refresh,notify,selection,catalog:data?.catalog,
   reviewing:s?.review,jobActive:status==='running'}
 return <Studio.Provider value={ctx}>
  <div className={'ifs'+(expanded?' ifexpanded':'')} lang={lang}>
  <style>{styles}</style>
  {data&&<><header>
   <div className="brand"><span><Icon name="monitor" size={23}/></span>InferFit <b>Studio</b></div>
   <div className="target row">
    <select aria-label={t('当前目标','Target')} disabled={!!busy||status==='running'} value={s.target} onChange={e=>invoke('select',{target:e.target.value},()=>setSelection({}))}>
     {hosts.map(h=><option key={h.id} value={h.id} disabled={h.invalid}>{h.id==='local'?h.name+' · '+s.platform:'SSH  /  '+h.name}</option>)}
    </select>
    <Btn icon="servers" title={t('管理服务器','Manage servers')} onClick={()=>go('servers')}/>
   </div>
   <div className="row right">
    {s.review&&<span className="pill amber" title={t('屏蔽跑分、模型调用和 API 启动','Benchmarks, chat and API startup are disabled')}>{t('预览保护','Review')}</span>}
    {status==='running'&&<Btn kind="soft" onClick={()=>go(live.job.mode==='compare'||live.job.mode==='probe'?'compare':'test')}>{t('任务运行中','Task running')}</Btn>}
    {live.api.running&&<Btn kind="soft" onClick={()=>go('api')}>API · {live.api.port}</Btn>}
    <span className={'pill '+(live.monitor?'on':'')}><i/>{live.monitor?t('监控中','Live'):live.sequence?t('已暂停','Paused'):t('未采样','Idle')}</span>
    <Access/>
    <Btn onClick={()=>invoke('language',{lang:lang==='en'?'zh-CN':'en'})}>{t('EN','中文')}</Btn>
    <Btn icon="expand" title={t('切换全屏','Toggle full screen')} onClick={()=>setExpanded(!expanded)}/>
   </div>
  </header>
  <nav ref={tab}>{nav.map(([key,cn,en])=><button key={key} aria-current={page===key?'page':undefined} className={page===key?'selected':''} onClick={()=>go(key)}><Icon name={key}/>{t(cn,en)}</button>)}</nav></>}
  <div className="stage" ref={desk}>
   <main>
    {(error||pollError)&&<Notice tone="warning"><div className="bar"><span>{error||pollError}</span><div className="row"><Btn disabled={!!busy} onClick={()=>run(refresh)}>{data?t('刷新','Refresh'):t('重新连接','Reconnect')}</Btn>{data&&<Btn icon="x" aria-label="Dismiss" onClick={()=>setError('')}/>}</div></div></Notice>}
    {data?<Page key={page+':'+s.target+':'+historyView}/>:limited?<Lite reason={limited} onRetry={()=>run(refresh)}/>:!error?<p>InferFit Studio · {t('正在加载本地工作区…','Loading workspace…')}</p>:null}
   </main>
  </div>
  {(busy||toast)&&<div className="status" role="status">{busy?<span className="spinner"/>:<Icon name="check"/>}{busy||toast}</div>}
  </div>
 </Studio.Provider>
}

export const inject=['slots','layout']
export function apply(ctx) {
 const id='inferfit-studio'
 function Glyph({size}){return <Icon name="monitor" size={size}/>}
 ctx.slots.inject('main',()=>ctx.slots.register({name:'main',key:id},Workbench))
 ctx.slots.inject('sidebar.panellist',()=>ctx.slots.register({
   name:'sidebar.panellist',id,order:5,label:()=>'InferFit Studio'
 },Glyph))
 // Only the dedicated local launcher opts into this landing page.
 ctx.effect(()=>{
   let alive=true
   const pulse=setInterval(()=>{
     if(memory.keepAlive&&!memory.visible)rpc('heartbeat').then(v=>{memory.keepAlive=v}).catch(noop)
   },30000)
   rpc('landing').then(open=>{
     if(open&&alive&&ctx.layout.panelInfo.getSnapshot().activePanelId==null)ctx.layout.selectPanel(id)
   }).catch(noop)
   return ()=>{alive=false;clearInterval(pulse)}
 },'inferfit: optional local landing panel')
}
