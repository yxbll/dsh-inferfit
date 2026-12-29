import React,{useEffect,useState} from 'react'
import {useStudio,fmt,Btn,Heading,Notice,Field,Checkbox,Picker,Empty,Icon,timeLabel,clock,bytes,csv,saveFile,asBase64,rpc} from './ui'
import {Dashboard,exportSamples} from './monitor'

const metric={
  prefill_tps:['预填充','Prefill','tok/s'],decode_tps:['解码','Decode','tok/s'],
  first_ms:['首段等待','First text','ms',true],duration_s:['总耗时','Duration','s',true],
  end_tps:['端到端','End-to-end','tok/s'],
}
function Comparison({report}){
 const {t}=useStudio(),{stats,plan:p,hardware}=report
 const [baseline,choose]=useState(0)
 const rows=stats.rows
 function download(){
   const table=rows.flatMap((r,i)=>stats.metrics.map(k=>{
    const s=r.stats[k]||{}
    return [String.fromCharCode(65+i),stats.matched,p.mode,k,s.median,s.low,s.high,s.cv]
   }))
   csv(['target','matched','mode','metric','median','min','max','cv_pct'],table,'inferfit-summary.csv')
 }
 return <>
  <section className="panel">
   <div className="bar"><h3>{p.model}</h3>
   <div className="row">
    {stats.matched&&<label className="inline">{t('基线','Baseline')}
     <select value={baseline} onChange={e=>choose(+e.target.value)}>{rows.map((r,i)=><option key={r.label} value={i}>{r.label}</option>)}</select>
    </label>}
    <Btn icon="download" onClick={download}>{t('脱敏指标 CSV','Redacted CSV')}</Btn>
   </div></div>
   <div className="row"><span className="pill on">{p.mode.toUpperCase()}</span>
    <span className="pill">{p.repeats}{t(' 轮中位数',' runs · median')}</span>
    <span className="pill">{p.mode==='gguf'?p.threads+t(' 线程',' threads')+' · PP'+p.input+' / TG'+p.output:'T '+p.temperature+' · top_p '+p.top_p+' · seed '+p.seed+' · '+p.output+' tokens'}</span>
    <small>{timeLabel(report.created)}</small>
   </div>
   {stats.matched?<p>{t('百分比表示相对基线的变化。绿色表示改善。每组列出范围与样本变异系数 CV。','Percentages show change from baseline. Green indicates improvement. Each range includes sample CV.')}
     {p.mode==='api'&&t(' 仅凭模型 ID 无法确认权重相同。',' API IDs cannot verify weight identity.')}</p>:
   <Notice tone="warning">{t('逐轮工作量或后端参数不一致，已关闭排名。','Workloads or backend parameters differ. Ranking is hidden.')} {stats.reasons.join(' / ')}</Notice>}
  </section>
  <div className="grid">{stats.metrics.map(k=>{
    const [cn,en,unit,lower]=metric[k]
    const max=Math.max(Number.EPSILON,...rows.map(r=>r.stats[k]?.median??0))
    const base=rows[baseline].stats[k]?.median
    const comparable=!!base&&stats.matched&&rows.every(r=>r.stats[k])
    return <section key={k} className="panel">
      <div className="bar"><h3>{t(cn,en)}</h3><small>{unit} {lower?t('↓ 越低越好','↓ lower'):t('↑ 越高越好','↑ higher')}</small></div>
      {rows.map((r,i)=>{
        const s=r.stats[k],v=s?.median,delta=comparable?100*(v/base-1):null,yes=lower?delta<0:delta>0
        return <div key={r.label}>
         <div className="score"><b>{r.label}</b><h3>{fmt(v,2)}</h3>
          <span className={yes?'accent':'muted'}>{!comparable?'':i===baseline?t('基线','Base'):(delta>0?'+':'')+fmt(delta,1)+'%'}</span></div>
         <div className="gauge"><div style={{width:(v||0)/max*100+'%',background:i===baseline?'var(--blue)':'var(--mint)'}}/></div>
         <small>{s?fmt(s.low,3)+' – '+fmt(s.high,3)+'　·　CV '+fmt(s.cv,2)+(s.cv===null?'':'%'):t('缺少有效读数','Unavailable')}</small>
        </div>
      })}
    </section>
  })}</div>
  <details className="details"><summary>{t('测试硬件与参数','Hardware and plan')}</summary>
   {hardware.map(h=><p key={h.label}>{h.label} · {h.cpu} · {h.gpu} · {fmt(h.ram_gib)} GiB</p>)}
   <pre>{JSON.stringify(p,null,2)}</pre></details>
 </>
}

function SensorPlayback({rows}){
 const {t}=useStudio()
 const [count,setCount]=useState(120),[offset,setOffset]=useState(0)
 const n=Math.min(count||rows.length,rows.length)
 const view=rows.slice(offset,offset+n)
 return <>
  <section className="panel">
   <div className="bar"><div className="row"><span className="pill amber">{t('历史回放','Playback')}</span>
    <b>{clock(view[0].at)} – {clock(view.at(-1).at)}</b><small>{offset+1}–{offset+n} / {rows.length}</small></div>
    <div className="seg">{[30,60,120,0].map(v=><Btn key={v} kind={'small '+(count===v?'active':'')} onClick={()=>{setOffset(0);setCount(v)}}>{v||t('全部','All')}</Btn>)}
    <Btn icon="download" kind="small" onClick={()=>exportSamples(rows)}>CSV</Btn></div>
   </div>
   {rows.length>n&&<div className="historybar"><Btn kind="small" icon="back" title="Previous" onClick={()=>setOffset(Math.max(0,offset-n))}/>
    <input aria-label={t('回放窗口','Playback range')} type="range" min="0" max={rows.length-n} value={offset} onChange={e=>setOffset(+e.target.value)}/>
    <Btn kind="small" icon="arrow" title="Next" onClick={()=>setOffset(Math.min(rows.length-n,offset+n))}/></div>}
  </section>
  <Dashboard points={view}/>
 </>
}

function Inference({report}){
 const {t}=useStudio()
 return <section className="panel"><div className="bar"><h3>{report.model||'InferFit'}</h3><span className="pill">{report.status}</span></div>
  <div className="table"><table><thead><tr>{[t('输入','Input'),t('有效 / 计划','Valid / planned'),t('首段 ms','First ms'),t('生成 token','Output'),t('端到端 tok/s','Total tok/s'),t('解码 tok/s','Decode tok/s')].map(v=><th key={v}>{v}</th>)}</tr></thead>
   <tbody>{report.summary.map((r,i)=><tr key={i}><td>{r.target||t('原文或短提示','Verbatim or short')}</td><td>{r.valid} / {r.planned}</td>
    {['first_text_ms','completion_tokens','end_to_end_tps','server_decode_tps'].map(k=><td key={k}>{fmt(r[k]?.median,2)}</td>)}</tr>)}</tbody>
  </table></div>
 </section>
}

function category(item){
 if(item.files.includes('comparison.json'))return 'comparison'
 if(item.files.includes('telemetry.jsonl'))return 'sensors'
 return 'test'
}
export function History(){
 const {s,t,busy,refresh,invoke,run,selection,go}=useStudio()
 const [report,show]=useState(null),[source,setSource]=useState(null)
 const [filter,setFilter]=useState(selection.category||''),[search,setSearch]=useState('')
 const [file,setFile]=useState('')
 const records=s.records.filter(r=>(!filter||category(r)===filter)&&r.name.toLowerCase().includes(search.toLowerCase()))
 function open(item){
   invoke('history.open',{id:item.id},data=>{show(data);setSource(item);setFile(item.files[0]);document.querySelector('.ifs .stage')?.scrollTo(0,0)},{sync:false})
 }
 useEffect(()=>{
   if(!selection.record)return
   const item=s.records.find(r=>r.id===selection.record)
   if(item)open(item)
 },[selection.record])
 const upload=f=>run(async()=>{
   if(f.size>32*1024**2)throw Error('32 MiB')
   const answer=await rpc('history.upload',{name:f.name,content:await asBase64(f)})
   show(answer);setSource({name:f.name,files:[]})
 })
 if(report)return <>
  <div className="bar"><div className="row"><Btn icon="back" onClick={()=>show(null)}>{t('历史记录','History')}</Btn><h3>{source.name}</h3></div>
   {source.files.length>0&&<div className="row">
    <select aria-label={t('结果文件','Result file')} value={file} onChange={e=>setFile(e.target.value)}>{source.files.map(f=><option key={f}>{f}</option>)}</select>
    <Btn icon="download" disabled={!!busy} onClick={()=>invoke('history.download',{id:source.id,file},saveFile,{sync:false})}>{t('下载','Download')}</Btn>
   </div>}
  </div>
  {source.files.length>0&&<small>{t('原始下载可能含硬件、模型名与别名。分享时请优先使用脱敏指标 CSV，仍需核对数值。','Raw downloads can include device and model details. Review metric values before sharing a redacted CSV.')}</small>}
  {source.aliases?.length>0&&<small>{source.aliases.map((a,i)=>String.fromCharCode(65+i)+' · '+a).join('　')}</small>}
  {report.kind==='comparison'&&<Comparison report={report}/>}
  {report.kind==='inference'&&<Inference report={report}/>}
  {report.kind==='details'&&<section className="panel"><h3>{t('结果详情','Result details')}</h3><pre style={{maxHeight:'66vh'}}>{JSON.stringify(report.details,null,2)}</pre></section>}
  {report.points?.length>0&&<SensorPlayback rows={report.points}/>}
 </>
 return <>
  <Heading title={t('历史记录','History')} sub={t('打开记录不会连接目标、替换实时数据或启动任务。支持 JSON、JSONL、CSV 和 ZIP，单个文件最大 32 MiB。','Opening results leaves live data unchanged. JSON, JSONL, CSV and ZIP files up to 32 MiB.')}>
   <Btn disabled={!!busy} onClick={()=>run(refresh)}>{t('刷新','Refresh')}</Btn>
   <Picker accept=".json,.jsonl,.csv,.zip" onPick={upload} kind="primary">{t('打开本地文件','Open file')}</Picker>
  </Heading>
  <section className="panel">
   <div className="bar"><div className="seg">{[['','全部','All'],['comparison','多机对比','Comparison'],['sensors','监控','Monitor'],['test','性能测试','Tests']].map(([key,c,e])=>
    <Btn key={key} kind={filter===key?'active':''} onClick={()=>setFilter(key)}>{t(c,e)}</Btn>)}</div>
    <input placeholder={t('搜索记录','Search results')} value={search} onChange={e=>setSearch(e.target.value)}/></div>
   {records.length?<div className="table"><table><thead><tr><th>{t('记录','Record')}</th><th>{t('保存时间','Saved')}</th><th>{t('大小','Size')}</th><th/></tr></thead>
    <tbody>{records.map(r=><tr key={r.id}><td className="wrap"><div className="row"><span className="accent"><Icon name={category(r)==='sensors'?'monitor':category(r)==='comparison'?'compare':'test'}/></span><b>{r.name}</b></div></td>
     <td className="muted">{timeLabel(r.time)}</td><td>{bytes(r.size)}</td><td className="ends"><Btn disabled={!!busy} kind="small soft" onClick={()=>open(r)}>{t('打开','Open')}</Btn></td></tr>)}</tbody></table></div>:
    <Empty title={t('暂无匹配记录','No matching records')} desc={t('实时监控勾选“记录到历史”后启动采样，也可以打开已有的 InferFit 报告。','Enable recording in Monitor or open a saved report.')}>
    <Btn icon="monitor" onClick={()=>go('monitor')}>{t('前往监控','Go to monitor')}</Btn></Empty>}
  </section>
 </>
}
