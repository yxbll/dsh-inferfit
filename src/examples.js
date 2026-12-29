// Generated locally, never merged with live data or the billing ledger.
export function sampleTrace(){
 const data=[]
 for(let i=0;i<120;i++){
   const phase=i%40,run=Math.floor(i/40)
   const busy=phase>4&&phase<35
   const loading=phase>=3&&phase<=10
   const jitter=Math.sin(i*1.73)+Math.sin(i*.63)
   const gpu=busy?85+4*run+2*jitter:4+jitter
   const cpu=loading?58+5*run+4*jitter:busy?29+5*Math.sin(i*.46)+2*jitter:7+jitter
   data.push({at:new Date(1735725600000+2000*i).toISOString(),
    cpu_pct:cpu,busy_core_pct:Math.min(100,1.36*cpu),gpu_pct:gpu,
    ram_mib:12800+run*640+53*jitter,ram_pct:(12800+run*640+53*jitter)/327.68,
    vram_mib:(i>2?12288:4096)+run*768,vram_pct:((i>2?12288:4096)+run*768)/163.84,
    memory_active_pct:gpu*.76,temp_c:52+run*4+(busy?10:4)+Math.round(jitter),
    power_w:36+gpu*1.75+2*jitter,sm_mhz:busy?2055+15*Math.round(jitter):720,
    rx_mb_s:loading?1180+80*jitter:busy?114+14*jitter:10+jitter,tx_mb_s:busy?82+6*jitter:11})
 }
 return data
}
