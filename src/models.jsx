import React,{useState} from 'react'
import {useStudio,Btn,Heading,Field,NumberBox,Checkbox,Notice,Empty,fmt,bytes,Icon} from './ui'

function Budget({file,onClose}){
 const {t,live,invoke,busy}=useStudio()
 const hw=live.hardware,gpu=hw.gpus?.find(g=>g.index===(hw.gpu_index??0))
 const [cfg,set]=useState({file:file?.path||'',weights:file?.bytes?Math.round(file.bytes/1024**3*1000)/1000:'',
   ram:hw.ram_gib?Math.round(hw.ram_gib):'',vram:gpu?.total_gib?Math.round(gpu.total_gib):'',kv:1,reserve:1,context:4096,auto:file?.kind==='GGUF'&&file?.files===1})
 const [answer,setAnswer]=useState(null)
 const change=(k,v)=>{set({...cfg,[k]:v});setAnswer(null)}
 const n=(k,label)=><NumberBox key={k} min={k==='context'?1:0} step={k==='context'?1:.1} max={k==='context'?1048576:1000000} value={cfg[k]} label={label} onChange={v=>change(k,v)}/>
 const result={
  gpu_candidate:t('显存可容纳权重','GPU candidate'),
  hybrid_candidate:t('需要部分权重驻留系统内存','Hybrid GPU / RAM candidate'),
  over_budget:t('超出内存与显存预算','Over budget'),
  gpu_reserve_exceeds_budget:t('KV 和预留空间已超出显存','KV and reserve exceed VRAM'),
 }
 return <section className="panel">
  <div className="bar"><h3>{t('容量规划','Capacity planner')}{file?' · '+file.name:''}</h3><Btn icon="x" aria-label={t('关闭容量规划','Close planner')} onClick={onClose}/></div>
  <p>{t('各项容量以 GiB 计。填写可用内存和显存预算，权重优先放在显存中，估算不包含运行时临时缓冲区。','Use available RAM and VRAM budgets in GiB. Prioritizes GPU weights and excludes runtime scratch space.')}</p>
  {file?.kind==='GGUF'&&file.files===1&&<Checkbox value={cfg.auto} onChange={v=>change('auto',v)}>{t('从 GGUF 元数据估算 FP16 KV 缓存','Estimate FP16 KV from GGUF metadata')}</Checkbox>}
  <div className="fields">
    {file?<Field name={t('权重大小','Weights')}><input value={cfg.weights} readOnly/></Field>:n('weights',t('权重大小','Weights'))}
    {n('ram',t('系统内存预算','RAM budget'))}{n('vram',t('显存预算','VRAM budget'))}{n('reserve',t('显存预留','VRAM reserve'))}
    {cfg.auto?n('context',t('上下文长度 · token','Context · tokens')):n('kv',t('KV 缓存','KV cache'))}
  </div>
  <div className="row"><Btn disabled={!!busy} kind="primary" onClick={()=>invoke('models.capacity',cfg,setAnswer,{sync:false})}>{t('计算容量','Estimate')}</Btn></div>
  {answer&&<><Notice tone={answer.status.includes('candidate')?'good':'warning'}>{result[answer.status]}</Notice>
    <div className="grid3"><div><small>{t('显存可放权重','VRAM for weights')}</small><h3>{fmt(answer.gpu_weight_budget_gib,2)} GiB</h3></div>
    <div><small>{t('最少主存权重','Minimum RAM weights')}</small><h3>{fmt(answer.min_host_weights_gib,2)} GiB</h3></div>
    <div><small>{t('KV 缓存','KV cache')}</small><h3>{fmt(answer.kv_gib,3)} GiB</h3></div></div>
    {answer.meta&&<p>{answer.meta.architecture} · {answer.meta.blocks} {t('层','layers')} · {bytes(answer.meta.kv_bytes_per_token)}/token　
      {answer.meta.trained_context&&cfg.context>answer.meta.trained_context&&t('已超过训练上下文。','Beyond trained context.')}</p>}</>}
 </section>
}

export function Models(){
 const {t,s,go,catalog:c,busy,invoke,jobActive}=useStudio()
 const [mode,setMode]=useState('all'),[port,setPort]=useState(8080),[path,setPath]=useState(''),[search,setSearch]=useState('')
 const [budget,setBudget]=useState(null),[limit,more]=useState(40),[paths,setPaths]=useState(false)
 const hits=(c.files||[]).filter(f=>f.name.toLowerCase().includes(search.toLowerCase()))
 const [serviceSearch,filterServices]=useState('')
 const edit=folders=>invoke('models.paths',{folders},()=>setPath(''))
 const test=(service,model)=>{
   const next=()=>go('test',{model,port:Number(new URL(service.url).port)||80})
   if(s.target==='local')next()
   else invoke('select',{target:'local'},next)
 }
 function planner(file){setBudget(file||{});document.querySelector('.ifs .stage')?.scrollTo(0,0)}
 return <>
  <Heading title={t('模型库','Model library')} sub={t('扫描在 DSH 所在电脑执行，独立于已选 SSH 目标。只查文件元数据和服务模型列表，不加载权重。','Scan the DSH host regardless of SSH selection. Reads file metadata and model lists without loading weights.')}>
   <Btn icon="chart" onClick={()=>planner(null)}>{t('容量规划','Capacity')}</Btn>
   <Btn icon="models" disabled={!!busy} kind="primary" onClick={()=>invoke('models.scan',{mode,port},()=>more(40),{label:t('正在读取模型目录…','Reading catalog…')})}>{t('扫描本机','Scan host')}</Btn>
  </Heading>
  {budget&&<Budget key={budget?.path||'manual'} file={budget.path?budget:null} onClose={()=>setBudget(null)}/>}
  <section className="panel">
   <div className="bar">
    <div className="seg">{[['all','服务与文件','Both'],['services','仅服务','Services'],['files','仅文件','Files']].map(([k,cn,en])=>
     <Btn kind={mode===k?'active':''} key={k} onClick={()=>setMode(k)}>{t(cn,en)}</Btn>)}</div>
    {mode!=='files'&&<div className="row"><small>{t('附加端口','Extra port')}</small><input aria-label="Port" style={{width:96}} type="number" value={port} onChange={e=>setPort(Number(e.target.value))}/></div>}
   </div>
   {mode!=='files'&&<small>Ollama · 11434　/　LM Studio · 1234　/　OpenAI compatible · 8080</small>}
   {mode!=='services'&&<details className="details"><summary>{t('扫描目录','Search folders')} · {t('默认模型目录 + ','Defaults + ')}{s.folders.length}</summary>
     <div className="stack"><small>{t('包含 LM Studio、Ollama、Hugging Face 缓存与用户 models 目录。额外路径需在 DSH 主机上可访问。','Includes LM Studio, Ollama, Hugging Face caches and ~/models. Extra paths refer to the DSH host.')}</small>
     {s.folders.map(f=><div className="bar" key={f}><span>{f}</span><Btn kind="small" onClick={()=>edit(s.folders.filter(p=>p!==f))}>{t('移除目录','Forget')}</Btn></div>)}
     <div className="row"><input className="fill" placeholder={t('添加模型目录的完整路径','Absolute path to model folder')} value={path} onChange={e=>setPath(e.target.value)}/><Btn disabled={!path||!!busy} onClick={()=>edit([...s.folders,path])}>{t('添加目录','Add folder')}</Btn></div></div>
   </details>}
  </section>
  {!c.files?<section className="panel"><Empty icon="models" title={t('尚未读取模型库','Catalog is idle')} desc={t('服务模型可直接带入测试。磁盘上的单文件 GGUF 可用来估算上下文容量。','Select a service model for a test, or estimate memory for an on-disk GGUF.')}/></section>:<>
  {c.services?.length>0&&<section className="panel">
   <div className="bar"><h3>{t('本机模型服务','Local endpoints')}</h3><input value={serviceSearch} placeholder={t('筛选模型 ID','Filter model IDs')} onChange={e=>filterServices(e.target.value)}/></div>
   {c.services.map((service,i)=><div key={i} className="stack">
    <div className="bar"><div className="row"><Icon name="api"/><b>{service.name}</b><small>{service.url}</small></div>
     <span className={'pill '+(service.status==='ok'?'on':'')}>{service.status==='ok'?service.models.length+t(' 个模型',' models'):t('未获取列表','Unavailable')}</span></div>
    {service.models.filter(m=>m.toLowerCase().includes(serviceSearch.toLowerCase())).map(m=><div className="bar" key={m}>
     <span className="fill">{m}</span><div className="row">
      <Btn kind="small" onClick={()=>go('providers',{service:{...service,models:[m]}})}>{t('添加到提供商','Add provider')}</Btn>
      <Btn kind="small soft" disabled={jobActive||!!busy} onClick={()=>test(service,m)}>{t('用于本机测试','Test on local host')}</Btn></div>
    </div>)}
   </div>)}
  </section>}
  {(c.visited>0||!c.services?.length)&&<section className="panel">
   <div className="bar"><h3>{t('磁盘权重','Files')} · {hits.length}</h3><div className="row"><Checkbox value={paths} onChange={setPaths}>{t('显示路径','Show paths')}</Checkbox>
    <input value={search} onChange={e=>{more(40);setSearch(e.target.value)}} placeholder={t('按名称筛选','Filter by name')}/></div></div>
   <p>{t('已检查','Checked')} {c.visited}　·　{t('跳过','Skipped')} {c.skipped} {c.truncated&&t('已达到扫描上限。','Scan limit reached.')}</p>
   <div className="table"><table><thead><tr><th>{t('名称','Name')}</th><th>{t('格式','Format')}</th><th>{t('大小','Size')}</th><th>{t('文件数','Files')}</th><th/></tr></thead>
    <tbody>{hits.slice(0,limit).map(f=><tr key={f.path}><td className="wrap">{f.name}{paths&&<p>{f.path}</p>}</td><td>{f.kind}</td><td>{bytes(f.bytes)}</td><td>{f.files}{f.complete===false&&t(' · 不完整',' · incomplete')}</td>
     <td><Btn kind="small" disabled={f.complete===false} onClick={()=>planner(f)}>{t('估算','Estimate')}</Btn></td></tr>)}</tbody></table></div>
   {hits.length>limit&&<Btn onClick={()=>more(limit+40)}>{t('加载更多','Load more')}</Btn>}
  </section>}</>}
 </>
}
