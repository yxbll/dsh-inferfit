import React,{useState,useEffect,useId} from 'react'
import {sampleTrace} from './examples'
import {useStudio,fmt,Btn,Checkbox,Heading,Notice,Icon,csv,saveFile,clock,NumberBox,duration,rpc,timeLabel} from './ui'

const mint='#52e2ba',blue='#76acff',gold='#ffbd67',purple='#bc98ff'
const fields=[
 ['cpu_pct','CPU','%',mint],['gpu_pct','GPU','%',blue],['ram_pct','RAM','%',purple],['vram_pct','VRAM','%',gold],
 ['temp_c','GPU °C','°C',gold],['power_w','GPU W','W',mint],['sm_mhz','SM','MHz',blue],['rx_mb_s','PCIe RX','MB/s',purple],
 ['tx_mb_s','PCIe TX','MB/s',blue],['busy_core_pct','CPU Max','%',mint],['memory_active_pct','GPU Memory I/O','%',gold],
 ['ram_mib','RAM','MiB',purple],['vram_mib','VRAM','MiB',gold],['swap_mib','Swap','MiB',mint],
 ['pcie_gen','PCIe Gen','',blue],['pcie_width','PCIe width','',purple],
]
export function exportSamples(rows){
 const keys=fields.map(f=>f[0])
 csv(['timestamp_utc',...keys],rows.map(r=>[new Date(r.at).toISOString(),...keys.map(k=>r[k])]),'inferfit-sensors.csv')
}

function downsample(rows){
 if(rows.length<=1000)return rows
 // Reduce display density only. Keep a high and low utilization sample per bucket.
 const points=[],step=Math.ceil(rows.length/480)
 for(let i=0;i<rows.length;i+=step){
   const bucket=rows.slice(i,i+step)
   const total=s=>(s.gpu_pct||0)+(s.cpu_pct||0)
   let low=0,high=0
   for(let j=1;j<bucket.length;j++){
    if(total(bucket[j])<total(bucket[low]))low=j
    if(total(bucket[j])>total(bucket[high]))high=j
   }
   for(const j of new Set([Math.min(low,high),Math.max(low,high)]))points.push(bucket[j])
 }
 if(points.at(-1)!==rows.at(-1))points.push(rows.at(-1))
 return points
}

function Chart({rows,series,mini=false}){
 const {t}=useStudio(),id=useId().replace(/[^a-zA-Z0-9]/g,'')
 const [pos,setPos]=useState(null)
 const n=rows.length, left=mini?0:35,top=mini?5:10,height=mini?90:153, width=mini?400:535
 const vals=series.flatMap(([key])=>rows.map(r=>r[key]).filter(Number.isFinite))
 const high=mini?Math.max(1,...vals)*1.06:100
 const low=mini&&vals.length?Math.max(0,Math.min(...vals)*.91):0
 const x=i=>left+width*(n<2?.5:i/(n-1)), y=v=>top+height*(1-Math.min(1,Math.max(0,(v-low)/(high-low))))
 const focusIndex=n&&pos!=null?Math.round(pos*(n-1)):null
 const cursor=rows[focusIndex]
 const move=e=>{
   const box=e.currentTarget.getBoundingClientRect()
   setPos(Math.min(1,Math.max(0,((e.clientX-box.left)/box.width*(mini?400:580)-left)/width)))
 }
 return <div className={'chart'+(mini?' mini':'')} onPointerMove={move} onPointerLeave={()=>setPos(null)}>
  <svg viewBox={mini?'0 0 400 100':'0 0 580 191'} preserveAspectRatio="none" role="img" aria-label={series.map(s=>s[1]).join(' / ')}>
   {!mini&&[0,25,50,75,100].map(v=><g key={v}>
    <path stroke="#2c3a4c" strokeWidth="1" d={'M35 '+y(v)+'h535'} vectorEffect="non-scaling-stroke"/>
    <text fill="#8fa3bc" fontSize="13" textAnchor="end" x="28" y={y(v)+4}>{v}</text></g>)}
   {series.map(([k,label,unit,color],idx)=>{
     const key=id+idx,segments=[]
     let segment=[]
     rows.forEach((r,i)=>{
       if(!Number.isFinite(r[k])){segment=[];return}
       if(!segment.length)segments.push(segment)
       segment.push([x(i),y(r[k])])
     })
     return <g key={k}>
      <defs><linearGradient id={key} x1="0%" y1="0%" x2="0%" y2="100%"><stop offset="0%" stopColor={color} stopOpacity=".23"/><stop offset="100%" stopColor={color} stopOpacity=".015"/></linearGradient></defs>
      {segments.map((seg,j)=>{
        const str=seg.map(([a,b])=>a.toFixed(1)+','+b.toFixed(1)).join(' ')
        const last=seg.at(-1)
        return <g key={j}>
         <polygon points={str+' '+last[0]+','+(height+top)+' '+seg[0][0]+','+(height+top)} fill={'url(#'+key+')'}/>
         <polyline points={str} stroke={color} vectorEffect="non-scaling-stroke" strokeWidth={mini?1.5:2} fill="none" strokeLinejoin="round"/>
         {(!mini||seg.length===1)&&<circle cx={last[0]} cy={last[1]} r="3.5" fill={color}/>}
        </g>
      })}
     </g>
   })}
   {cursor&&<path d={'M'+x(focusIndex)+' '+top+'v'+height} stroke="#d4dceb" strokeDasharray="4,4" vectorEffect="non-scaling-stroke"/>}
   {!mini&&n>1&&[0,.5,1].map((x,i)=><text key={x} textAnchor={['start','middle','end'][i]} x={35+535*x} y="185" fontSize="13" fill="#8fa3bc">{clock(rows[Math.round(x*(n-1))].at)}</text>)}
  </svg>
  {!vals.length&&<div className="none">{mini?'—':t('暂无有效读数','No readings')}</div>}
  {cursor&&<div className="tip" style={pos>.53?{right:(1-pos)*100+'%'}:{left:pos*100+'%'}}>
   {clock(cursor.at)}{series.map(([k,label,unit,c])=><div key={k} style={{color:c,whiteSpace:'nowrap'}}>{label}　{fmt(cursor[k])} {unit}</div>)}
  </div>}
 </div>
}

export function Dashboard({points,cores={},hw={}}){
 const {t}=useStudio()
 const last=points.at(-1)||{},rows=downsample(points)
 const gpu=hw.gpus?.find(g=>g.index===(hw.gpu_index??0))
 const memory=(v,total)=>Number.isFinite(v)?fmt(v/1024,2)+(total?' / '+fmt(total,1):'')+' GiB':'—'
 const cards=[
   ['CPU','providers',t('最忙核心','Busiest core')+' '+fmt(last.busy_core_pct)+'%'],
   ['GPU','gpu',t('显存活动','VRAM activity')+' '+fmt(last.memory_active_pct)+'%'],
   [t('系统内存','System RAM'),'ram',memory(last.ram_mib,hw.ram_gib)],
   [t('显存','VRAM'),'gpu',memory(last.vram_mib,gpu?.total_gib)],
 ]
 return <>
  <div className="grid4">{cards.map(([name,icon,note],i)=>{
   const [key,,,color]=fields[i],v=last[key]
   return <article key={key} className="card kpi">
    <div className="inline"><span style={{color}}><Icon name={icon}/></span>{name}</div>
    <div className="large">{fmt(v)}{Number.isFinite(v)?' %':''}</div>
    <div className="gauge"><div style={{width:Math.min(100,Math.max(0,v||0))+'%',background:color}}/></div>
    <small title={note}>{note}</small>
   </article>
  })}</div>
  <div className="grid">
   {[[t('处理器负载','Processor load'),fields.slice(0,2)],[t('内存占用','Memory usage'),fields.slice(2,4)]].map(([name,series])=>
    <article className="panel" key={name}>
     <div className="bar"><h3>{name}</h3><div className="row legend">{series.map(([k,label,unit,c])=>
     <span key={k} style={{color:c}}><i className="dot"/>{label}</span>)}</div></div>
     <Chart rows={rows} series={series}/>
    </article>)}
  </div>
  <div className="grid4">{[t('GPU 温度','GPU temperature'),t('板卡功耗','Board power'),t('核心频率','SM clock'),'PCIe RX'].map((name,i)=>{
   const f=fields[i+4]
   return <article className="card sensor" key={name}><small>{name}</small><b>{fmt(last[f[0]],i===2?0:1)} {f[2]}</b><Chart mini rows={rows} series={[f]}/></article>
  })}</div>
  <details className="details"><summary>{t('传感器明细与核心负载','Sensor details and CPU cores')} · {points.length} {t('个采样点','samples')}</summary>
   <div className="table"><table><thead><tr><th>{t('传感器','Sensor')}</th><th>{t('当前','Latest')}</th><th>{t('最小值','Min')}</th><th>{t('平均值','Mean')}</th><th>{t('峰值','Peak')}</th></tr></thead>
    <tbody>{fields.map(([key,label,unit])=>{
     const values=points.map(r=>r[key]).filter(Number.isFinite)
     return <tr key={key}><td>{label} · {unit}</td><td>{fmt(last[key])}</td>
     <td>{values.length?fmt(Math.min(...values)):'—'}</td><td>{fmt(values.reduce((a,b)=>a+b,0)/values.length)}</td><td>{values.length?fmt(Math.max(...values)):'—'}</td></tr>
    })}</tbody></table></div>
   <div className="chips">{Object.entries(cores).map(([key,value])=><span className="pill" key={key}>{key} · {fmt(value)}%</span>)}</div>
  </details>
 </>
}

function Billing(){
 const {s,t,live,invoke,busy,notify}=useStudio()
 const [period,setPeriod]=useState('session'),[rate,setRate]=useState(s.rate),[fixed,setFixed]=useState(s.fixed)
 const [channel,setChannel]=useState(s.fixed?'fixed':'gpu')
 const bill=live.ledger[channel][period]
 const active=s.fixed?'fixed':'gpu',summary=live.ledger[active].session
 const yuan=b=>b.seconds?'¥ '+fmt(b.cost,6):'—'
 return <details className="details">
  <summary><span className="accent">{t('电费统计','Electricity')}　{yuan(summary)}</span>　<small>{active==='fixed'?t('整机估算','System estimate'):t('GPU 板卡实测','GPU board')}　·　{duration(summary.seconds)}　·　¥ {s.rate}/kWh</small></summary>
  <div className="stack">
   <div className="bar"><div className="row">
    <select value={channel} aria-label={t('电费来源','Power source')} onChange={e=>setChannel(e.target.value)}><option value="gpu">{t('GPU 板卡实测','GPU board')}</option><option value="fixed">{t('整机固定功率估算','Fixed system estimate')}</option></select>
    <select value={period} aria-label={t('统计范围','Billing period')} onChange={e=>setPeriod(e.target.value)}>{[['session','本次会话','Session'],['day','今天','Today'],['month','本月','Month'],['all','累计','All time']].map(([k,c,e])=><option key={k} value={k}>{t(c,e)}</option>)}</select>
   </div><Btn icon="download" disabled={!!busy} onClick={()=>invoke('energy.export',{},saveFile,{sync:false})}>{t('导出账单','Export bill')}</Btn></div>
   <div className="grid4">{[[t('累计电费','Cost'),yuan(bill)],[t('覆盖时间','Time'),duration(bill.seconds)],[t('电量','Energy'),fmt(bill.kwh*1000,4)+' Wh'],[t('平均功率','Mean power'),fmt(bill.average,2)+' W']].map(([k,v])=><div key={k}><small>{k}</small><h3>{v}</h3></div>)}</div>
   <p>{t('峰值功率','Peak')} {fmt(bill.peak||null)} W　·　{t('按当前电价和平均功率推算一天','Projected per day at the current rate')} {bill.daily==null?'—':'¥ '+fmt(bill.daily,3)}</p>
   <div className="fields">
    <NumberBox min={0} max={9999} step={.01} value={rate} onChange={setRate} label={t('电价 · 元/kWh','Rate · CNY/kWh')}/>
    <NumberBox min={0} max={100000} value={fixed} onChange={setFixed} label={t('本目标整机固定功率 · W','Fixed system power · W')}/>
   </div>
   <div className="bar"><p className="fill">{t('填 0 按板卡实测积分，正数改为整机估算。断线不补算，调价仅影响后续区间。','Zero uses GPU samples. Positive watts switch to system estimates. Only future intervals use new rates.')}</p>
    <Btn kind="soft" disabled={!!busy} onClick={()=>invoke('energy.update',{target:s.target,rate,fixed},()=>{setChannel(fixed?'fixed':'gpu');notify(t('计费设置已保存','Billing settings saved'))})}>{t('应用设置','Apply')}</Btn></div>
   {live.ledger_error&&<Notice tone="warning">{t('电费数据库写入失败，请先导出。','Could not save the ledger. Export the bill first.')}</Notice>}
  </div>
 </details>
}
export function Monitor(){
 const {live,s,t,busy,invoke,go,host}=useStudio()
 const [example,showExample]=useState(null)
 const [interval,setInterval]=useState(s.interval),[record,setRecord]=useState(false)
 const hw=live.hardware,rows=live.samples
 const gpu=hw.gpus?.find(g=>g.index===(hw.gpu_index??0))
 const active=live.monitor
 const latest=s.records.find(r=>r.target===s.target&&r.files.includes('telemetry.jsonl'))
 const [recent,setRecent]=useState(null)
 const idle=!active&&!rows.length
 useEffect(()=>{
   let valid=true
   if(idle&&latest&&latest.size<2*1024*1024)rpc('history.open',{id:latest.id}).then(r=>{
    if(valid&&r.points?.length)setRecent({id:latest.id,points:r.points.slice(-120)})
   }).catch(()=>{})
   return ()=>{valid=false}
 },[latest?.id,idle])
 const past=idle&&latest&&recent?.id===latest.id?recent.points:null
 const subtitle=[hw.cpu,gpu?.name,hw.ram_gib?fmt(hw.ram_gib)+' GiB RAM':'',hw.source].filter(Boolean).join('　·　')
 if(example&&idle)return <>
   <Heading title={t('监控示例','Monitor demo')} sub={t('120 个模拟点，未读取本机设备，未连接服务器，不计入账单。','120 synthetic samples. No hardware access, connections or charges.')}>
     <span className="pill amber">{t('模拟数据','Synthetic')}</span>
     <Btn icon="back" kind="soft" onClick={()=>showExample(null)}>{t('返回实时监控','Back to monitor')}</Btn>
   </Heading>
   <Dashboard points={example} hw={{ram_gib:32,gpu_index:0,gpus:[{index:0,total_gib:16}]}}/>
 </>
 return <>
  <Heading title={t('实时监控','Live monitor')} sub={subtitle||t('启动后读取当前目标的硬件传感器。监控不会向模型发送请求。','Start to read sensors on this target. Monitoring never sends model requests.')}>
   <select aria-label={t('采样间隔','Interval')} value={interval} disabled={active} onChange={e=>setInterval(+e.target.value)}>{[1,2,5].map(v=><option value={v} key={v}>{v}{t(' 秒',' s')}</option>)}</select>
   <Checkbox value={record||!!live.recording} disabled={active} onChange={setRecord}>{t('记录到历史','Record')}</Checkbox>
   {idle&&<Btn icon="chart" onClick={()=>showExample(sampleTrace())}>{t('查看示例','View demo')}</Btn>}
   <Btn icon="history" onClick={()=>go('history')}>{t('历史','History')}</Btn>
   <Btn icon="download" disabled={!rows.length} onClick={()=>exportSamples(rows)}>CSV</Btn>
   <Btn icon={active?'stop':'play'} kind={active?'danger':'primary'} disabled={!!busy} onClick={()=>{
     if(host.needsPassword)return go('servers')
     invoke(active?'monitor.stop':'monitor.start',{target:s.target,interval,record})
   }}>{active?t('暂停监控','Pause'):host.needsPassword?t('先解锁','Unlock'):t('开始监控','Start monitoring')}</Btn>
  </Heading>
  {live.error&&<Notice tone="warning">{live.error}</Notice>}
  <Billing/>
  {past&&<div className="bar">
    <div className="row"><span className="pill amber">{t('历史预览','Saved data')}</span>
    <small>{latest.name}　·　{timeLabel(past[0].at)} – {clock(past.at(-1).at)}　·　{t('未连接目标','Not connected')}</small></div>
    <Btn kind="small" icon="history" onClick={()=>go('history',{record:latest.id})}>{t('完整回放','Open playback')}</Btn>
  </div>}
  <Dashboard points={past||rows.slice(-120)} hw={past?{}:hw} cores={past?{}:live.cores}/>
  <div className="bar"><small>{past?t('历史数据仅供回看，不加入本次电费。','Saved readings are not billed again.'):
    t('显示最近 120 个点，CSV 保留最近 300 个点。缺失读数显示为横线。','Up to 120 points on charts and 300 in CSV. Missing readings show a dash.')}　{clock(rows.at(-1)?.at)}</small>
   {rows.length>0&&!active&&<Btn kind="plain small" onClick={()=>invoke('monitor.clear')}>{t('清空曲线','Clear charts')}</Btn>}</div>
 </>
}
