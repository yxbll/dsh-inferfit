import React,{useState} from 'react'
import {useStudio,Btn,Heading,NumberBox,Field,Checkbox,Notice,Modal,Icon,fmt} from './ui'

function useModes(){
 const {t}=useStudio()
 return {
   quick:[t('快速推理 · 2K / 4K','Quick inference · 2K / 4K'),t('两档输入，每档 3 轮，输出上限 128 token。','Two sizes, three runs each, up to 128 output tokens.')],
   full:[t('完整推理 · 至 32K','Full inference · up to 32K'),t('短提示 3 轮，2K 至 32K 共 5 档、每档 5 轮。','Three short runs plus five runs at each of five input lengths.')],
   custom:[t('自定义推理','Custom inference'),t('按输入长度生成文本，或逐轮发送同一段原文。结果不保存提示词与回复正文。','Generate by size or repeat the same prompt. Reports omit prompts and replies.')],
   scan:[t('设备清单','Device inventory'),t('读取本机设备信息并生成报告，不发送推理请求。','Read local inventory and generate a report. No model requests.')],
   copy:[t('单线程内存复制','Single-thread RAM copy'),t('在本机复制 64 MiB 缓冲区，约占用 128 MiB 内存。','Copies 64 MiB locally using about 128 MiB of RAM.')],
   cpu:[t('纯 CPU 推理 · GGUF','CPU inference · GGUF'),t('Linux 目标需要 cpu082 目录下的单个 GGUF、llama-bench 和已核对的 CPU 拓扑。','Requires llama-bench, one GGUF in cpu082, and a verified CPU topology on Linux.')],
   memory:[t('多线程内存带宽','Multi-thread memory bandwidth'),t('使用 Linux 主机的 CPU 和内存带宽，运行前请确认空闲。','Consumes CPU and memory bandwidth on a Linux host.')],
   tune:[t('Strata 线程扫描','Strata thread sweep'),t('仅限明确允许重启的 Strata 档案。任务会重启服务。','Requires a Strata profile authorizing restarts. Restarts the service.')],
   experts:[t('Strata 专家调度','Strata expert placement'),t('实验功能，需要匹配的 CPU 拓扑、服务配置和维护窗口。任务会重启服务。','Experimental. Requires matching topology and a maintenance window. Restarts the service.')],
   compare:[t('多机对比','Comparison'),t('先核对目标和模型，再按相同参数并行测试。','Verify models and targets before running the same workload in parallel.')],
   probe:[t('核对模型','Check models'),t('连接选中目标并读取模型 ID 或文件哈希，不发送推理请求。','Read model IDs or hashes from selected targets without inference.')],
 }
}

function JobPanel(){
 const {t,live,go,invoke,busy}=useStudio()
 const modes=useModes(),job=live.job
 if(!job)return null
 const labels={running:t('运行中','Running'),done:t('完成','Completed'),failed:t('失败','Failed'),partial:t('部分完成','Partial'),cancelled:t('已取消','Cancelled')}
 return <section className="panel">
  <div className="bar"><h3>{modes[job.mode][0]} · {job.names.join(' / ')}</h3>
   <div className="row"><span className={'pill '+(job.status==='failed'?'amber':'on')}>{labels[job.status]}</span>
    {job.record&&<Btn onClick={()=>go('history',{record:job.record})}>{t('打开结果','Open result')}</Btn>}
    {job.status==='running'&&['probe','compare'].includes(job.mode)&&<Btn disabled={!!busy} onClick={()=>invoke('cancel')}>{t('当前步骤完成后停止','Stop after step')}</Btn>}
   </div></div>
  <pre className="log">{job.log.join('\n')}</pre>
  {job.probe?.targets?.map(row=><small key={row.label}>{row.label} · {row.hardware.cpu} · {row.hardware.gpu}</small>)}
 </section>
}

function PlanSummary({summary:p}){
 const {t}=useStudio()
 const modes=useModes()
 return <>
  <div className="bar"><b>{modes[p.mode][0]}</b><span className="pill on">{p.names.join(' / ')}</span></div>
  {p.protocol&&<p>{p.protocol==='gguf'?p.folder+' · '+p.threads+t(' 线程',' threads')+' · PP'+p.input+' / TG'+p.output+' · CPU only':'API · T '+p.temperature+' · seed '+p.seed+' · top_p 1 · '+p.output+' token'}</p>}
  {p.ports&&<p>{p.model||t('由唯一可用模型确定','Use the single available model')}{p.protocol!=='gguf'&&' · '+p.ports.map(v=>'127.0.0.1:'+v).join(' / ')}</p>}
  {p.steps.length>0&&<div className="table"><table><thead><tr><th>{t('输入 token','Input tokens')}</th><th>{t('输出上限','Output cap')}</th><th>{t('正式轮次','Runs')}</th></tr></thead>
   <tbody>{p.steps.map(([input,output,n])=><tr key={input}><td>{input||t(p.literal?'自填原文':'短提示',p.literal?'Verbatim':'Short')}</td><td>{output}</td><td>{n}</td></tr>)}</tbody>
  </table></div>}
  {p.count>0&&<div className="row"><span className="accent">{t('共 ','')}{p.count}{t(' 个正式测量轮次',' measured runs')}</span><small>{p.warmup?t('含额外预热','Plus warm-up'):t('关闭预热','Warm-up off')}{p.steps.length>0&&!p.literal&&t('，校准另计',' and calibration excluded')}</small></div>}
  {p.restart&&<Notice tone="warning">{modes[p.mode][1]}</Notice>}
 </>
}

function Actions({request,group=false}){
 const {t,busy,invoke,jobActive,reviewing,host,go}=useStudio()
 const [dry,setDry]=useState(null),[dialog,setDialog]=useState(null),[name,setName]=useState('')
 const modes=useModes()
 const disabled=!!busy||jobActive
 const fingerprint=JSON.stringify(request)
 function review(actual,probe=false){
   const plan=probe?{...request,mode:'probe'}:request
   setDry(null)
   invoke(actual?'prepare':'preview',plan,result=>{
     if(actual){setName('');setDialog(result)}
     else setDry({fingerprint,summary:result.summary})
   },{sync:false})
 }
 function dismiss(){
    if(dialog?.ticket)invoke('dismiss',{ticket:dialog.ticket},null,{sync:false})
    setDialog(null)
 }
 return <>
  <div className="bar">
   <div className="row">{reviewing&&<small className="gold">{t('预览保护已锁定执行，可离线预检。','Review mode permits offline checks only.')}</small>}</div>
   <div className="row"><Btn disabled={disabled} icon="check" onClick={()=>review(false)}>{t('仅预检','Preview only')}</Btn>
    {group&&<Btn disabled={disabled||reviewing} onClick={()=>review(true,true)}>{t('核对模型','Check models')}</Btn>}
    <Btn kind="primary" icon="play" disabled={disabled||reviewing} onClick={()=>review(true)}>{group?t('开始对比','Start comparison'):t('开始测试','Start test')}</Btn>
   </div>
  </div>
  {dry?.fingerprint===fingerprint&&<section className="panel">
    {dry.summary.linuxOnly?<Notice tone="warning">{t('参数有效，但 Windows 本机不能执行 GGUF 多机对比。请选择两台 Linux 主机。未连接目标。','Parameters are valid. GGUF needs two Linux hosts. No connection was made.')}</Notice>:
    <Notice tone="good">{t('预检通过。未连接目标，未发送模型请求。','Preview passed. No connection or inference request was made.')}</Notice>}
    <PlanSummary summary={dry.summary}/>
  </section>}
  {dialog&&<Modal title={t('确认本次操作','Confirm action')} onClose={dismiss}>
   <PlanSummary summary={dialog.summary}/>
   {dialog.summary.linuxOnly&&<Notice tone="warning">{t('请仅选择 Linux 主机。','Select Linux hosts only.')}</Notice>}
   <Notice tone="warning">{modes[dialog.summary.mode][1]}{dialog.summary.mode!=='probe'&&t(' 确认后将实际执行，请核对目标并避开繁忙时段。',' This runs real work. Check the target and availability.')}</Notice>
   {dialog.summary.restart&&<Field name={t('输入主机名确认重启服务','Type the hostname to authorize service restarts')}><input value={name} onChange={e=>setName(e.target.value)} placeholder={dialog.summary.hostname}/></Field>}
   <div className="row right"><Btn onClick={dismiss}>{t('取消','Cancel')}</Btn>
    <Btn kind="primary" disabled={!!busy||dialog.summary.linuxOnly||(dialog.summary.restart&&name!==dialog.summary.hostname)} onClick={()=>{
     const ticket=dialog.ticket;setDialog(null);setDry(null)
     invoke('execute',{ticket,confirm:true,host:name})
    }}>{t('确认执行','Confirm and run')}</Btn></div>
  </Modal>}
  <JobPanel/>
 </>
}

export function Bench(){
 const {t,s,host,selection,go}=useStudio(), modes=useModes()
 const [mode,setMode]=useState(selection.model?'custom':'quick')
 const [service,setService]=useState({port:selection.port??host.port??8080,model:selection.model??host.model??''})
 const [opts,setOpts]=useState({inputs:'2K, 4K, 8K',output:512,repeats:3,temperature:0,warmup:true})
 const [prompt,setPrompt]=useState(''),[literal,setLiteral]=useState(false)
 const update=(key,value)=>setOpts({...opts,[key]:value})
 const inference=['quick','full','custom'].includes(mode)
 const settings=!inference?{}:mode!=='custom'?service:{...service,...opts}
 if(mode==='custom'&&literal){delete settings.inputs;settings.prompt=prompt}
 const choices=['quick','custom','full',...(s.target==='local'?['scan','copy']:['cpu','memory',...(s.strata?['tune','experts']:[])])]
 return <>
  <Heading title={t('性能测试','Benchmarks')} sub={t('预检只检查计划。开始测试后，每次仅执行一个任务。','Preview checks the plan offline. One task runs at a time.')}>
   <Btn icon="history" onClick={()=>go('history')}>{t('历史结果','Results')}</Btn>
  </Heading>
  <section className="panel">
   <div className="bar"><h3>{t('选择任务','Task')}</h3><span className="pill">{host.name} · {s.target==='local'?s.platform:'SSH / Linux'}</span></div>
   <div className="seg">{choices.map(k=><Btn key={k} kind={mode===k?'active':''} onClick={()=>setMode(k)}>{modes[k][0]}</Btn>)}</div>
   <p>{modes[mode][1]}</p>
   {inference&&<div className="grid">
     <NumberBox value={service.port} onChange={port=>setService({...service,port})} label={t('目标回环端口','Target loopback port')}/>
     <Field name={t('模型 ID','Model ID')}><input value={service.model} placeholder={t('只有一个模型时可留空','Optional for a single model')} onChange={e=>setService({...service,model:e.target.value})}/></Field>
   </div>}
   {mode==='custom'&&<>
    <hr/><div className="bar"><h3>{t('输入与生成参数','Workload')}</h3><div className="seg">
      <Btn kind={!literal?'active':''} onClick={()=>setLiteral(false)}>{t('按长度生成','By size')}</Btn>
      <Btn kind={literal?'active':''} onClick={()=>setLiteral(true)}>{t('自填提示词','My prompt')}</Btn></div></div>
    {literal?<Field name={t('提示词 · 仅本次任务使用','Prompt · this task only')}><textarea maxLength={65536} value={prompt} onChange={e=>setPrompt(e.target.value)}/></Field>:
     <><Field name={t('输入长度 · 1 至 8 档，1K = 1024 token','Input sizes · 1–8 levels, 1K = 1024 tokens')}><input value={opts.inputs} onChange={e=>update('inputs',e.target.value)}/></Field>
     <div className="seg">{['512, 1K, 2K','2K, 4K, 8K','8K, 16K, 32K'].map(v=><Btn key={v} kind={'small '+(opts.inputs===v?'active':'')} onClick={()=>update('inputs',v)}>{v}</Btn>)}</div></>}
    <div className="fields"><NumberBox value={opts.output} max={32768} onChange={v=>update('output',v)} label={t('输出上限 · token','Output cap · tokens')}/>
    <NumberBox value={opts.repeats} max={20} onChange={v=>update('repeats',v)} label={t('每档次数','Repeats')}/>
    <NumberBox value={opts.temperature} min={0} max={2} step={.1} onChange={v=>update('temperature',v)} label={t('温度','Temperature')}/></div>
    <Checkbox value={opts.warmup} onChange={v=>update('warmup',v)}>{t('先预热，不计入正式轮次','Warm up before measurement')}</Checkbox>
   </>}
   {inference&&<Notice>{t('目标需提供兼容的流式聊天接口和 token 计数。长提示词会增加校准请求。','Streaming chat and token counts are required. Long prompts add calibration requests.')}</Notice>}
  </section>
  <Actions request={{mode,target:s.target,settings}}/>
 </>
}

export function Compare(){
 const {s,t,hosts,go}=useStudio()
 const [ids,setIds]=useState([s.target]),[native,setNative]=useState(false),[named,setNamed]=useState(false)
 const [values,setValues]=useState({api:'',gguf:'',port:0,temperature:0,seed:42,prompt:'',warmup:true,
   output:128,repeats:3,input:512,threads:6,folder:'cpu082'})
 const put=(key,val)=>setValues({...values,[key]:val})
 const settings=native?{mode:'gguf',model:values.gguf,input:values.input,threads:values.threads,folder:values.folder}:
    {mode:'api',model:values.api,port:values.port,temperature:values.temperature,seed:values.seed,prompt:values.prompt,warmup:values.warmup}
 Object.assign(settings,{output:values.output,repeats:values.repeats})
 function number(k,name,min,max,step=1){return <NumberBox value={values[k]} label={name} min={min} max={max} step={step} onChange={v=>put(k,v)}/>}
 return <>
  <Heading title={t('多机对比','Compare targets')} sub={t('选择 2–8 个不同目标。每轮使用同一模型与参数，按实际工作量决定能否排名。','Select 2–8 targets. Runs use matching parameters. Rankings require matching workloads.')}>
    <Btn icon="history" onClick={()=>go('history',{category:'comparison'})}>{t('打开记录','Open records')}</Btn>
  </Heading>
  <section className="panel">
   <div className="bar"><h3>{t('对比目标','Targets')} · {ids.length} / 8</h3><Btn kind="small" icon="plus" onClick={()=>go('servers')}>{t('添加服务器','Add server')}</Btn></div>
   <div className="grid">
    {hosts.map(h=><label key={h.id} className={'hostoption '+(ids.includes(h.id)?'active':'')}>
     <input type="checkbox" checked={ids.includes(h.id)} disabled={h.invalid||(!ids.includes(h.id)&&ids.length>=8)} onChange={e=>setIds(e.target.checked?[...ids,h.id]:ids.filter(x=>x!==h.id))}/>
     <Icon name={h.id==='local'?'providers':'servers'} size={21}/>
     <div className="fill"><b>{h.name}</b><p>{h.id==='local'?s.platform:'SSH · Linux'} · {t('端口','Port')} {h.port}{h.needsPassword&&t(' · 请先解锁',' · Sign in first')}</p></div>
    </label>)}
   </div>
   {hosts.length<2&&<p>{t('添加 SSH 服务器后即可选择第二个目标。','Add a server to choose a second target.')}</p>}
   <div className="bar">
    <Checkbox value={named} onChange={setNamed}>{t('在导出报告中使用服务器别名','Include target names in exported reports')}</Checkbox>
    {!named&&<small>{ids.map((id,i)=>String.fromCharCode(65+i)+' · '+hosts.find(h=>h.id===id)?.name).join('　')}</small>}
   </div>
  </section>
  <section className="panel">
   <div className="bar"><h3>{t('统一测试参数','Shared settings')}</h3>
    <div className="seg"><Btn kind={!native?'active':''} onClick={()=>setNative(false)}>API</Btn><Btn kind={native?'active':''} onClick={()=>setNative(true)}>GGUF · CPU</Btn></div>
   </div>
   <div className="grid">
    <Field name={native?t('GGUF 文件名','GGUF filename'):t('模型 ID','Model ID')}><input value={native?values.gguf:values.api}
      onChange={e=>put(native?'gguf':'api',e.target.value)} placeholder={t('只有一个匹配项时可留空','Optional with a single match')}/></Field>
    {native?<Field name={t('工作目录下的基准子目录','Benchmark subfolder')}><input value={values.folder} onChange={e=>put('folder',e.target.value)}/></Field>:
     number('port',t('统一端口 · 0 沿用各自档案','Shared port · 0 uses each profile'),0,65535)}
   </div>
   <div className="fields">
    {native?number('input',t('预填充长度','Prefill tokens'),1,8192):number('temperature',t('温度','Temperature'),0,2,.1)}
    {native?number('threads',t('CPU 线程数','CPU threads'),1,1024):number('seed',t('随机种子','Seed'),0,2147483647)}
    {number('output',t('输出长度','Output tokens'),2,8192)}
    {number('repeats',t('正式轮次','Measured runs'),1,20)}
   </div>
   {native?<Notice tone={ids.includes('local')&&s.platform!=='Linux'?'warning':''}>{t('仅限 Linux。每台需准备同一 GGUF 和 llama-bench，核对两项 SHA-256。禁用 GPU 卸载，batch / ubatch 固定 512。','Linux only. Requires matching GGUF and llama-bench hashes. CPU only, batch and ubatch 512.')}</Notice>:<>
    <Checkbox value={values.warmup} onChange={v=>put('warmup',v)}>{t('正式测量前预热','Warm up')}</Checkbox>
    <details className="details"><summary>{t('自填统一提示词（可选）','Shared prompt (optional)')}</summary>
     <textarea style={{width:'100%'}} placeholder={t('空白使用默认输入','Leave empty for generated input')} value={values.prompt} onChange={e=>put('prompt',e.target.value)}/>
    </details>
    <p>{t('API 只核对服务公开的模型 ID。相同 ID 仍可能对应不同权重。','API checks use model IDs. Identical IDs may refer to different weights.')}</p>
   </>}
  </section>
  <Actions request={{mode:'compare',targets:ids,settings,named}} group/>
 </>
}
