import React,{useState,useEffect} from 'react'
import {Modal,Btn,useStudio,Notice,listenForPermission,rpc} from './ui'

const scopes={
 sensors:['读取传感器','Read sensors','按所选间隔读取 CPU、GPU、内存和功耗。勾选记录后保存至本机。','Read CPU, GPU, memory and power at the selected interval. Only record when selected.'],
 ssh:['连接 SSH 目标','Connect over SSH','仅对你选择的档案进行校验、采样或执行确认过的任务。部分任务会向目标传输临时 Python 程序。','Use the selected profile for verification, monitoring or confirmed jobs. Some actions send a temporary Python helper.'],
 files:['读取模型目录','Read model folders','列出 DSH 主机默认目录或指定目录中的模型文件，并可读取 GGUF 元数据。','List weight files under default or selected model directories and read GGUF metadata on the DSH host.'],
 loopback:['读取本机模型列表','Query local models','只查询回环地址上的模型列表，不发送推理请求。','Query model lists on loopback endpoints without running inference.'],
 inspect:['核对目标与模型','Inspect targets','读取所选目标的硬件和模型列表，或计算 GGUF 与引擎哈希。','Read hardware and model IDs or compute file checksums on selected targets.'],
 compute:['执行性能测试','Run benchmarks','使用所选机器的计算资源。每次任务仍需单独确认，预检不启动任务。','Use the selected target’s compute resources. Each task still requires confirmation.'],
 provider:['访问模型提供商','Access provider','向所填服务地址发送请求及该地址的密钥。请核对协议和地址。','Send requests and the associated key to the configured endpoint. Check the address first.'],
 chat:['调用模型','Call a model','将输入发给所选模型。服务商可能计费并按其政策记录数据。','Send input to the selected model. Provider charges and logging may apply.'],
 bridge:['开放回环接口','Open loopback API','在 127.0.0.1 提供需要令牌的本地接口。持有令牌的应用可读取监控与清单。','Local callers holding the token can read telemetry and inventories on 127.0.0.1.'],
 forward:['允许对话转发','Allow forwarding','持有令牌的本机应用可使用配置的模型和密钥发起计费请求。','Local callers holding the token can make billable requests using saved providers.'],
 restart:['允许服务重启','Allow service restarts','仅在维护窗口执行已授权的 Strata 调度操作，可能中断服务。','Strata tuning can interrupt service. Requires a maintenance window and host confirmation.']
}

export function Access(){
 const {s,t,run,refresh,notify,busy,jobActive}=useStudio()
 const [view,display]=useState(null),[request,prompt]=useState(null)
 useEffect(()=>listenForPermission(prompt),[])
 const show=()=>run(async()=>display(await rpc('access.list')))
 function respond(answer){
   prompt(null);request?.resolve(answer)
 }
 const rows=request?.scopes||view
 return <>
  <Btn icon="check" kind="small" disabled={!!busy} onClick={show}>{t('权限','Access')}</Btn>
  {rows&&<Modal title={request?t('本次需要的权限','Access requested'):t('权限与运行环境','Permissions & runtime')}
   onClose={()=>request?respond(false):display(null)}>
   {!request&&<div className="row"><span className="pill">Python {s.python}</span><span className="pill">{s.platform}</span>
   <span className="pill">OpenSSH {s.openssh?'✓':'—'}</span><span className="pill">Paramiko {s.password?'✓':'—'}</span>
   <span className="pill">Core {s.version}</span></div>}
   <p>{t('授权仅对当前 DSH 进程中的此工作台有效。重启后失效。撤销将停止监控和本地 API，不删除档案或结果。','Grants last for the current Studio host only. Revoking stops monitoring and the local API without deleting profiles or results.')}</p>
   {!rows.length&&<Notice>{t('尚未授权任何设备或网络操作。','No device or network operations granted.')}</Notice>}
   {rows.map(k=>{
     const [cn,en,zhHelp,enHelp]=scopes[k]||[k,k,'','']
     return <div key={k}><b className="accent">{t(cn,en)}</b><p>{t(zhHelp,enHelp)}</p></div>
   })}
   {request?<div className="row right">
     <Btn onClick={()=>respond(false)}>{t('拒绝','Deny')}</Btn>
     <Btn kind="primary" onClick={()=>respond(true)}>{t('允许本次会话','Allow for session')}</Btn>
    </div>:<>
    {jobActive&&<p className="gold">{t('正在运行的任务不会被撤销权限中断。','A running job is not interrupted by revocation.')}</p>}
    <div className="row right">
     <Btn kind="danger" disabled={!rows.length||!!busy} onClick={()=>run(async()=>{
       await rpc('access.reset');await refresh();display([]);notify(t('权限已撤销','Access revoked'))
     })}>{t('撤销全部权限','Revoke all')}</Btn>
     <Btn onClick={()=>display(null)}>{t('关闭','Close')}</Btn>
    </div></>}
  </Modal>}
 </>
}
