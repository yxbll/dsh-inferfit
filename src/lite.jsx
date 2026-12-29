import React,{useState,useEffect} from 'react'
import {useStudio,Btn,Heading,Notice,rpc} from './ui'
import {Dashboard,exportSamples} from './monitor'

export function Lite({reason,onRetry}){
 const {t,busy}=useStudio()
 const [live,toggle]=useState(false),[points,update]=useState([]),[hardware,inventory]=useState({})
 const [error,fail]=useState('')
 useEffect(()=>{
   if(!live)return
   let subscribed=true,timer,prev
   async function tick(){
     try{
       const frame=await rpc('lite.sample',{confirm:true})
       if(!subscribed)return
       const {sample,cpu}=frame
       if(prev&&cpu.total>prev.total){
         sample.cpu_pct=Math.min(100,Math.max(0,100*(1-(cpu.idle-prev.idle)/(cpu.total-prev.total))))
       }
       prev=cpu
       inventory(frame.hardware)
       update(rows=>[...rows.slice(-299),sample])
       timer=setTimeout(tick,2000)
     }catch(e){if(subscribed){toggle(false);fail(e.message)}}
   }
   tick()
   return ()=>{subscribed=false;clearTimeout(timer)}
 },[live])
 return <>
  <Heading title={'InferFit Studio · '+t('基础监控','Basic monitor')}>
   <Btn disabled={!points.length} onClick={()=>exportSamples(points)}>CSV</Btn>
   <Btn kind="primary" icon={live?'stop':'play'} onClick={()=>{fail('');toggle(!live)}}>{live?t('暂停','Pause'):t('允许读取并开始监控','Allow and monitor')}</Btn>
  </Heading>
  <p>{t('仅读取当前主机 CPU、系统内存和可用的 NVIDIA 读数。切离页面即停止。','Only reads CPU, memory and available NVIDIA counters on this host. Leaving the panel stops collection.')}</p>
  <section className="panel"><h3>{t('启用完整工作台','Enable the full workspace')}</h3><p>{reason}</p>
    <p>{t('先尝试重启 DSH。也可安装 Python 3.10+ 并在启动 DSH 前将 INFERFIT_PYTHON 设为解释器绝对路径。无需 Qt。','Restart DSH after installing Python 3.10+, or set INFERFIT_PYTHON to its absolute path before launch. Qt is not required.')}</p>
    <div className="row"><Btn disabled={!!busy} onClick={()=>{toggle(false);onRetry()}}>{t('重新检测 Python','Check Python again')}</Btn></div>
  </section>
  {error&&<Notice tone="warning">{error}</Notice>}
  <Dashboard points={points.slice(-120)} hw={hardware}/>
 </>
}
