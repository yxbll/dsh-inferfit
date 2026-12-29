import React,{createContext,useContext,useState,useEffect,useRef} from 'react'

export const Studio = createContext(null)
export const useStudio = () => useContext(Studio)
export const fmt = (n,d=1) => Number.isFinite(n)?n.toFixed(d):'—'
export const clock = v => v && Number.isFinite(Date.parse(v))?new Date(v).toLocaleTimeString('en-GB',{hour12:false}):'—'
export const duration = value=>[Math.floor(value/3600),Math.floor(value%3600/60),Math.floor(value%60)].map(v=>String(v).padStart(2,'0')).join(':')
export const timeLabel = v=> v?new Date(v).toLocaleString('sv-SE'):'—'
export const bytes = n => !n?'0 B':n>1024**3?fmt(n/1024**3,2)+' GiB':n>1024**2?fmt(n/1024**2,1)+' MiB':fmt(n/1024,1)+' KiB'
export const errorText = (msg, t) => ({
 busy:t('上一项操作尚未完成，请稍后再试。','Wait for the previous operation to finish.'),
 workspace_busy:t('另一个实例正在使用工作区。请切回原工作台，或退出原实例后重试。多个 DSH 实例请使用不同的 INFERFIT_STUDIO_DIR。','This workspace is already open. Return to the first host or use a separate INFERFIT_STUDIO_DIR. Keep the lock file.') ,
 python_missing:t('找不到 Python 解释器。请检查启动器路径或 INFERFIT_PYTHON。','Python not found. Check the launcher or INFERFIT_PYTHON path.'),
 python_version:t('当前 Python 版本过低，需使用 Python 3.10 或更高版本。','Use Python 3.10 or newer.'),
 python_failed:t('Python 进程启动失败。请检查解释器路径和执行权限。','Python could not start. Check the interpreter and permissions.'),
 core_missing:t('InferFit 核心文件不完整，请使用正式发行包重新安装。','Reinstall Studio from a complete release package.'),
 consent_expired:t('授权请求已过期。请重新发起操作。','Permission request expired. Please retry.'),
 access_denied:t('未授权，操作已取消。','Permission declined. Action cancelled.'),
 strata_disabled:t('实验性服务重启功能默认关闭。','Experimental service restarts are disabled by default.'),
 workspace_config:t('工作区配置格式错误。请保留原文件，检查 desktop.json。','Invalid workspace settings. Preserve the original desktop.json and check its format.'),
 workspace_denied:t('工作区无法读写。请检查目录权限。','Check workspace read and write permissions.'),
 workspace_io:t('工作区读写失败。请检查存储位置和剩余空间。','Workspace I/O failed. Check the storage location and free space.'),
 worker_offline:t('InferFit 核心已断开。请重新连接工作区。','The InferFit core stopped. Reconnect to the workspace.'),
 timeout:t('等待操作返回超时，请刷新状态后再试。','Operation timed out. Refresh before retrying.'),
 ssh_dependency:t('密码登录需要在插件 Python 环境安装 Paramiko，或使用 SSH 公钥。','Install Paramiko for password sign-in or use SSH keys.'),
 ssh_password:t('请在服务器页解锁本次会话。','Unlock this session on the Servers page.'),
 ssh_changed:t('主机指纹不一致，连接已中止。','Host key changed. Connection stopped.'),
 ssh_rejected:t('SSH 拒绝了密码，请检查账号和密码。','SSH rejected the login.'),
 ssh_connection:t('SSH 连接失败，请检查主机和端口。','Check SSH host and port.'),
 review:t('此工作区处于只读验证模式。','This workspace is in review mode.'),
 forbidden:t('请使用 DSH 机主会话打开工作台。','Open Studio in the DSH owner session.'),
 https_required:t('非回环访问请使用 HTTPS 或通过本机端口转发。','Use HTTPS or a loopback tunnel for remote access.'),
}[msg] || String(msg).slice(0,460))
let permit
let pending
export function listenForPermission(fn) {
 permit=fn
 return ()=>{if(permit===fn){permit=null;pending?.(false);pending=null}}
}
export async function rpc(op,args={},retry=true) {
 const r=await fetch(new URL('api/inferfit/studio',document.baseURI),{
  method:'POST',credentials:'same-origin',cache:'no-store',redirect:'error',
  headers:{'Content-Type':'application/json','X-InferFit-Studio':'2'},body:JSON.stringify({op,args})
 })
 const reply=await r.json().catch(()=>null)
 if(retry&&reply?.error==='permission_required'&&permit&&!pending){
  const allow=await new Promise(resolve=>{
    pending=resolve
    permit({scopes:reply.scopes,resolve})
  })
  pending=null
  await rpc('access.answer',{request:reply.request,allow},false)
  if(!allow)throw Error('access_denied')
  return rpc(op,args,false)
 }
 if(!r.ok||!reply?.ok)throw Object.assign(new Error(reply?.error||('DSH HTTP '+r.status)),{fingerprint:reply?.fingerprint})
 return reply.value
}

const glyphs={
 monitor:'M2 12h5l3-8 4 16 3-8h5',
 test:'M9 5H6a2 2 0 0 0-2 2v13a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1V7a2 2 0 0 0-2-2h-3 M9 3h6v4H9z M8 14l3 3 5-6',
 compare:'M3 6h12v4H3z M3 14h18v4H3z',
 servers:'M3 3h18v7H3z M3 14h18v7H3z M7 6.5h.2M7 17.5h.2M14 6.5h3M14 17.5h3',
 models:'M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5',
 providers:'M5 5h14v14H5z M9 2v3 M15 2v3 M9 19v3 M15 19v3 M2 9h3 M2 15h3 M19 9h3 M19 15h3 M9 9h6v6H9z',
 api:'M7 7l-5 5 5 5 M17 7l5 5-5 5 M14 3l-4 18',
 history:'M3 12a9 9 0 1 0 2-6 M2 3v5h5 M12 7v5l4 2',
 play:'M6 3v18l14-9z',stop:'M5 4h4v16H5zM15 4h4v16h-4z',plus:'M12 4v16M4 12h16',
 download:'M3 16v4h18v-4 M12 2v13 M7 10l5 5 5-5',upload:'M3 16v4h18v-4 M12 15V2 M7 7l5-5 5 5',
 bolt:'M13 2L4 14h7l-1 8 10-13h-8z',chart:'M3 20V4M3 20h18M8 16v-4M13 16V6M18 16v-7',
 gpu:'M2 5h20v12H2zM6 20h9M14 10h4M14 13h4M11 11a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
 ram:'M2 6h20v12H2zM6 10v4M10 10v4M14 10v4M18 10v4',
 x:'M6 6l12 12M6 18L18 6',arrow:'M4 12h16M14 6l6 6-6 6',back:'M20 12H4M10 6l-6 6 6 6',
 edit:'M4 15L16 3l5 5L9 20l-6 1z M13 6l5 5',
 copy:'M9 9h12v12H9z M15 6V3H3v12h3',check:'M4 12l5 5L20 6',
 folder:'M2 6h8l2 2h10v12H2zM2 9V4h7l2 2',
 expand:'M3 9V3h6M15 3h6v6M21 15v6h-6M9 21H3v-6',
}
export function Icon({name,size=17}){
 return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={glyphs[name]||glyphs.monitor}/></svg>
}
export function Btn({icon,children,kind='',...rest}){return <button type="button" className={'btn '+kind} {...rest}>{icon&&<Icon name={icon}/>}{children}</button>}
export function Heading({title,sub,children}){return <><div className="bar heading"><h2>{title}</h2><div className="row">{children}</div></div>{sub&&<p className="sub">{sub}</p>}</>}
export function Field({name,hint,children,wide}){return <label className={'field'+(wide?' wide':'')}><span>{name}</span>{children}{hint&&<small>{hint}</small>}</label>}
export function NumberBox({label,value,onChange,min=1,max=65535,step=1,hint}) {
 return <Field name={label} hint={hint}><input type="number" value={value??''} min={min} max={max} step={step}
   onChange={e=>onChange(e.target.value===''?'':Number(e.target.value))}/></Field>
}
export function Checkbox({value,onChange,children,disabled}){return <label className="check"><input type="checkbox" disabled={disabled} checked={!!value} onChange={e=>onChange(e.target.checked)}/>{children}</label>}
export function Empty({icon='folder',title,desc,children}){return <div className="empty"><div className="emptyIcon"><Icon name={icon} size={27}/></div><h3>{title}</h3><p>{desc}</p><div className="row">{children}</div></div>}
export function Notice({children,tone=''}){return <div role="status" className={'notice '+tone}>{children}</div>}
export function Modal({title,onClose,children}){
 const ref=useRef(null)
 const {t}=useStudio()
 useEffect(()=>{const d=ref.current;d.showModal();return ()=>d.close()},[])
 return <dialog className="ifdialog" ref={ref} onCancel={e=>{e.preventDefault();onClose()}}>
  <div className="bar"><h3>{title}</h3><Btn icon="x" title={t('关闭','Close')} onClick={onClose}/></div>{children}
 </dialog>
}
export function Picker({accept,onPick,children,kind}){
 const ref=useRef(null)
 return <><input type="file" hidden ref={ref} accept={accept} onChange={e=>{const f=e.target.files?.[0];e.target.value='';if(f)onPick(f)}}/><Btn icon="upload" kind={kind} onClick={()=>ref.current.click()}>{children}</Btn></>
}
export function save(data,name,mime='text/plain;charset=utf-8'){
 const a=document.createElement('a'),url=URL.createObjectURL(new Blob([data],{type:mime}))
 a.download=name;a.href=url;a.click();setTimeout(()=>URL.revokeObjectURL(url),5000)
}
export function saveFile(item){
 const data=Uint8Array.from(atob(item.content),c=>c.charCodeAt(0))
 save(data,item.file,'application/octet-stream')
}
export async function asBase64(file){
 return new Promise((resolve,reject)=>{
   const reader=new FileReader()
   reader.onload=()=>resolve(reader.result.split(',')[1])
   reader.onerror=()=>reject(reader.error)
   reader.readAsDataURL(file)
 })
}
export function csv(header,rows,name){
 const cell=v=>{
  let text=String(v??'')
  if(typeof v==='string'&&/^\s*[=+\-@]/.test(text))text="'"+text
  return '"'+text.replaceAll('"','""')+'"'
 }
 save('\ufeff'+[header,...rows].map(row=>row.map(cell).join(',')).join('\r\n')+'\r\n',name,'text/csv;charset=utf-8')
}
