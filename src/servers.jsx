import React,{useState} from 'react'
import {useStudio,Btn,Heading,Notice,Field,Checkbox,NumberBox,Modal,Picker,Empty,Icon,rpc,errorText} from './ui'

const fresh={name:'',host:'',user:'',sshPort:22,hostname:'',work_dir:'InferFit',port:8080,model:'',
 identities:'',cpu:'',gpu:'',physical_cores:'',logical_cpus:'',auth:'key',password:'',fingerprint:'',remember:false}

function ServerForm({initial,onClose}){
 const {s,t,busy,run,refresh,notify}=useStudio()
 const [v,set]=useState(initial),[error,setError]=useState(''),[pin,setPin]=useState('')
 const put=(k,val)=>{set({...v,[k]:val});if(['host','user','sshPort','auth'].includes(k)){setPin('');set(prev=>({...prev,fingerprint:''}))}}
 const text=(k,name,placeholder='',type='text')=><Field name={name}><input value={v[k]??''} placeholder={placeholder} autoComplete={type==='password'?'new-password':'off'} type={type} onChange={e=>put(k,e.target.value)}/></Field>
 const number=(k,name,max=65535)=><NumberBox value={v[k]} label={name} max={max} onChange={val=>put(k,val)}/>
 const pw=v.auth==='password'
 function submit(){run(async()=>{
   setError('')
   try{
     const args=v.profile?{name:v.name,profile:v.profile,allowRestart:v.allowRestart}:{
       ...v,identities:v.identities.split('\n').map(x=>x.trim()).filter(Boolean)
     }
     await rpc(v.profile?'server.import':'server.save',args)
     await refresh()
     notify(t('已保存到插件工作区','Saved in the plugin workspace'))
     onClose()
   }catch(e){
     if(e.fingerprint){setPin(e.fingerprint);return}
     setError(errorText(e.message,t))
   }
 })}
 return <Modal title={v.profile?t('导入服务器档案','Import server'):v.id?t('编辑服务器','Edit server'):t('添加服务器','Add server')} onClose={onClose}>
   {error&&<Notice tone="warning">{error}</Notice>}
   {text('name',t('显示名称','Display name'),t('例如：实验机','e.g. Lab server'))}
   {v.profile?<><Notice>{t('导入配置副本，不修改原档案，不自动连接。请勿导入私钥文件。','Saves a managed copy without connecting. Do not import private keys.')}</Notice>
    {s.strata&&v.restartCapable&&<Checkbox value={v.allowRestart} onChange={val=>put('allowRestart',val)}>{t('保留档案中的 Strata 重启权限','Retain authorized Strata restarts')}</Checkbox>}
   </>:<>
   <div className="seg"><Btn kind={!pw?'active':''} onClick={()=>put('auth','key')}>{t('SSH 公钥','SSH key')}</Btn>
    <Btn kind={pw?'active':''} onClick={()=>put('auth','password')}>{t('账号密码','Password')}</Btn></div>
   <div className="grid">
    {text('host',t('主机地址','Host'),t('IP 或域名','Address or domain'))}
    {number('sshPort',t('SSH 端口','SSH port'))}
    {text('user',t('登录用户','Username'))}
    {pw?text('password',t('登录密码','Password'),'','password'):text('hostname',t('主机名校验','Expected hostname'),'hostname')}
   </div>
   {pw?<>{!s.password&&<Notice tone="warning">{t('当前 Python 未安装 Paramiko，请用公钥登录。','Paramiko is unavailable. Use key authentication.')}</Notice>}
    {pin&&<Notice tone="warning"><div className="stack"><span>{t('首次连接。请通过可信渠道核对主机指纹，核对前不发送密码。','Verify the first host key through a trusted channel before sign-in.')}</span>
     <code>{pin}</code>
     <Checkbox value={v.fingerprint===pin} onChange={ok=>put('fingerprint',ok?pin:'')}>{t('我已核对指纹','I verified this fingerprint')}</Checkbox></div></Notice>}
    {s.platform==='Windows'&&<Checkbox value={v.remember} onChange={val=>put('remember',val)}>{t('使用 Windows DPAPI 加密保存密码','Remember with Windows DPAPI')}</Checkbox>}
   </>:<>
     <Field name={t('身份文件路径 · 可选，每行一个','Identity file paths · one per line, optional')}
       hint={t('只填写路径。使用 OpenSSH 已信任的主机密钥，保存时不连接。','Paths only. OpenSSH must already trust the host. Saving is offline.')}>
       <textarea rows="2" value={v.identities} onChange={e=>put('identities',e.target.value)} placeholder="~/.ssh/id_ed25519"/>
     </Field>
   </>}
   <div className="grid">{number('port',t('模型端口','Model port'))}{text('model','Model ID')}</div>
   <details className="details"><summary>{t('硬件校验与远端工作目录','Hardware checks and remote folder')}</summary>
    <div className="grid">{text('work_dir',t('用户目录下的工作文件夹','Working folder in home'))}
    {text('gpu',t('GPU 型号','GPU model'))}
    {!pw&&<>{text('cpu',t('CPU 型号','CPU model'))}{number('physical_cores',t('物理核心','Physical cores'))}{number('logical_cpus',t('逻辑处理器','Logical CPUs'))}</>}
    </div>
   </details>
   {v.id&&<small>{t('编辑保存后不继承原重启授权。','Editing clears restart authorization.')}</small>}
   </>}
   <div className="row right"><Btn onClick={onClose}>{t('取消','Cancel')}</Btn>
    <Btn kind="primary" disabled={!!busy||!v.name.trim()||(!v.profile&&pw&&(!s.password||!v.password||!!pin&&v.fingerprint!==pin))} onClick={submit}>
     {v.profile?t('导入','Import'):pw?t('登录并保存','Sign in and save'):t('保存','Save')}
    </Btn></div>
 </Modal>
}

export function Servers(){
 const {s,t,live,run,busy,jobActive,invoke,notify,go}=useStudio()
 const [editor,setEditor]=useState(null),[dialog,setDialog]=useState(null),[password,setPassword]=useState(''),[addresses,setAddresses]=useState(null)
 const locked=jobActive||live.monitor||!!busy
 const upload=f=>run(async()=>{
   if(f.size>65536)throw Error(t('档案不能超过 64 KiB','Profile must be under 64 KiB'))
   const profile=await f.text()
   const obj=JSON.parse(profile)
   if(!obj.target||!obj.ssh)throw Error(t('请选择 InferFit 的服务器档案','Select an InferFit profile'))
   setEditor({name:obj.target.hostname||'',profile,restartCapable:obj.target.allow_restart===true})
 })
 function edit(h){invoke('server.edit',{id:h.id},({ssh,target})=>{
    setEditor({...fresh,...target,id:h.id,name:h.name,host:ssh.host,user:ssh.user,sshPort:ssh.port??22,
       identities:(ssh.identities||[]).join('\n'),auth:ssh.auth||'key',fingerprint:ssh.fingerprint||''})
 },{sync:false})}
 function finish(){setDialog(null);setPassword('')}
 return <>
  <Heading title={t('服务器','Servers')} sub={t('只管理当前插件工作区的档案。切换目标会停止采样，不自动发起 SSH 连接。','Profiles belong to this workspace. Switching stops monitoring without connecting.')}>
   <Picker accept=".json" onPick={upload}>{t('导入档案','Import')}</Picker>
   <Btn icon="plus" disabled={locked} kind="primary" onClick={()=>setEditor(fresh)}>{t('添加服务器','Add server')}</Btn>
  </Heading>
  <div className="bar"><small>Python {s.python}　·　OpenSSH {s.openssh?'✓':'—'}　·　Paramiko {s.password?'✓':'—'}</small>
   <Checkbox value={!!addresses} onChange={v=>v?invoke('server.addresses',{},setAddresses,{sync:false}):setAddresses(null)}>{t('显示连接地址','Show destinations')}</Checkbox></div>
  {locked&&!busy&&<Notice>{t('运行中，暂停监控或等待任务结束后再编辑档案。','Pause monitoring or wait for the task to finish before editing.')}</Notice>}
  {!s.servers.length&&<section className="panel"><Empty icon="servers" title={t('尚未添加 SSH 服务器','No SSH servers yet')} desc={t('可导入 InferFit 档案或添加 Linux 主机。本机已在顶部目标选择器中。','Import an InferFit profile or add a Linux host. Local is available above.')}/></section>}
  {s.servers.map(h=><section className="panel" key={h.id}>
   <div className="bar"><div className="row"><Icon name="servers" size={22}/><h3>{h.name}</h3>
    {h.id===s.target&&<span className="pill on">{t('当前目标','Selected')}</span>}
    <span className="pill">{h.auth==='password'?t('密码','Password'):t('SSH 公钥','SSH key')}</span></div>
    <div className="row"><Btn kind="small" icon="edit" disabled={locked||h.invalid} onClick={()=>edit(h)}>{t('编辑','Edit')}</Btn>
     <Btn kind="small danger" disabled={locked} onClick={()=>setDialog({h,remove:true})}>{t('移除','Remove')}</Btn></div>
   </div>
   {h.invalid?<Notice tone="warning">{t('档案已失效，请重新导入。','Profile invalid. Re-import it.')}</Notice>:<>
   <div className="grid3">
    <div><small>{t('连接','Connection')}</small><div>{addresses?.[h.id]?addresses[h.id]+':'+h.sshPort:'SSH · Linux'}</div></div>
    <div><small>{t('目标服务','Model endpoint')}</small><div>127.0.0.1:{h.port}</div></div>
    <div><small>{t('校验状态','Identity')}</small><div>{h.verified?t('已验证','Verified'):h.needsPassword?t('会话待解锁','Locked'):t('本次尚未验证','Not checked yet')}</div></div>
   </div>
   <div className="row">
    <Btn disabled={!!busy} onClick={()=>invoke('server.check',{id:h.id},()=>notify(t('档案预检通过，未连接','Profile valid. No connection made.')),{sync:false})}>{t('预检','Check profile')}</Btn>
    <Btn disabled={!!busy} onClick={()=>h.needsPassword?setDialog({h}):invoke('server.verify',{id:h.id},()=>notify(t('身份验证成功','Verified')),{label:t('正在验证 SSH 身份…','Verifying SSH identity…')})}>
      {h.needsPassword?t('解锁会话','Unlock'):t('测试连接','Verify SSH')}</Btn>
    <Btn disabled={jobActive||!!busy} kind="soft" icon="monitor" onClick={()=>invoke('select',{target:h.id},()=>go('monitor'))}>{t('进入监控','Open monitor')}</Btn>
   </div></>}
  </section>)}
  {editor&&<ServerForm initial={editor} onClose={()=>{setEditor(null);setAddresses(null)}}/>}
  {dialog&&<Modal title={dialog.h.name} onClose={finish}>
    {dialog.remove?<p>{t('仅从此工作区解除关联，保留档案和结果文件。','Unlink from this workspace. Existing files are kept.')}</p>:
     <Field name={t('SSH 密码 · 仅本次会话','SSH password · this session only')}><input type="password" autoComplete="new-password" value={password} onChange={e=>setPassword(e.target.value)}/></Field>}
    <div className="row right"><Btn onClick={finish}>{t('取消','Cancel')}</Btn>
    <Btn disabled={!!busy} kind={dialog.remove?'danger':'primary'} onClick={()=>{invoke(dialog.remove?'server.remove':'server.unlock',{id:dialog.h.id,password});finish()}}>
     {dialog.remove?t('确认移除','Unlink'):t('登录','Sign in')}</Btn></div>
  </Modal>}
 </>
}
