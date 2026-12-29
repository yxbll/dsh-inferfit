import React,{useState} from 'react'
import {useStudio,Btn,Heading,Field,NumberBox,Checkbox,Notice,Empty,Modal,fmt,rpc,errorText} from './ui'
export {Servers} from './servers'
export {Models} from './models'

const defaults=[
 ['openai','OpenAI compatible','https://api.openai.com/v1'],
 ['anthropic','Anthropic Messages','https://api.anthropic.com/v1'],
 ['gemini','Gemini','https://generativelanguage.googleapis.com/v1beta'],
 ['ollama','Ollama','http://127.0.0.1:11434'],
]
const blank={id:'',name:'',protocol:'openai',url:defaults[0][2],models:[]}

function ProviderForm({source,onClose}){
 const {t,s,busy,run,refresh,notify}=useStudio()
 const [v,set]=useState({...source,models:source.models.join('\n')})
 const [secret,setSecret]=useState(''),[keep,setKeep]=useState(!!source.id&&source.keyState!=='empty'),[remember,setRemember]=useState(source.keyState==='protected')
 const [error,setError]=useState('')
 function patch(p){
   if('url' in p||'protocol' in p){setSecret('');setKeep(false);setRemember(false)}
   set({...v,...p})
 }
 const operation=read=>run(async()=>{
   try{
    setError('')
    const record={id:v.id.trim(),name:v.name.trim(),protocol:v.protocol,url:v.url.trim(),models:v.models.split('\n').map(m=>m.trim()).filter(Boolean)}
    const result=await rpc(read?'provider.models':'provider.save',{record,id:source.id||null,key:secret,remember,keep})
    if(read){patch({models:result.join('\n')});return}
    await refresh()
    notify(t('提供商已保存','Provider saved'))
    onClose()
   }catch(e){setError(errorText(e.message,t))}
 },read?t('正在请求模型列表…','Fetching model list…'):t('正在保存…','Saving…'))
 return <Modal title={source.id?t('编辑提供商','Edit provider'):t('添加提供商','Add provider')} onClose={onClose}>
  {error&&<Notice tone="warning">{error}</Notice>}
  <div className="grid">
   <Field name="ID"><input value={v.id} disabled={!!source.id} placeholder="my-local" onChange={e=>patch({id:e.target.value})}/></Field>
   <Field name={t('名称','Name')}><input value={v.name} onChange={e=>patch({name:e.target.value})}/></Field>
  </div>
  <Field name={t('协议','Protocol')}><select value={v.protocol} onChange={e=>patch({protocol:e.target.value,url:defaults.find(x=>x[0]===e.target.value)[2]})}>
   {defaults.map(([id,title])=><option key={id} value={id}>{title}</option>)}</select></Field>
  <Field name={t('根地址','Base URL')} hint={t('远程服务使用 HTTPS。更换地址或协议需要重新输入密钥。','Use HTTPS for remote services. Changing the URL or protocol clears the key.')}>
   <input value={v.url} onChange={e=>patch({url:e.target.value})}/></Field>
  <Field name={t('API 密钥','API key')}><input type="password" autoComplete="new-password" placeholder={keep?t('已保存，留空沿用','Leave blank to keep the saved key'):t('本地服务可留空','Optional for local services')} value={secret} onChange={e=>{setSecret(e.target.value);setKeep(false)}}/></Field>
  {keep&&<Checkbox value={keep} onChange={setKeep}>{t('沿用已保存的密钥','Retain the saved key')}</Checkbox>}
  {(s.platform==='Windows'&&(keep||secret))&&<Checkbox value={remember} onChange={setRemember}>{t('使用 Windows DPAPI 加密保存密钥','Remember with Windows DPAPI')}</Checkbox>}
  <Field name={t('模型 ID · 每行一个','Model IDs · one per line')}><textarea value={v.models} onChange={e=>patch({models:e.target.value})}/></Field>
  <div className="bar"><Btn disabled={!!busy||!v.id||!v.name} onClick={()=>operation(true)}>{t('获取可用模型','Fetch models')}</Btn>
   <div className="row"><Btn onClick={onClose}>{t('取消','Cancel')}</Btn><Btn kind="primary" disabled={!!busy||!v.id||!v.name} onClick={()=>operation(false)}>{t('保存','Save')}</Btn></div></div>
 </Modal>
}

export function Providers(){
 const {s,t,busy,invoke,reviewing,selection}=useStudio()
 const [editor,setEditor]=useState(selection.service?{...blank,...selection.service}:null)
 const [choice,select]=useState(''),[model,setModel]=useState(''),[prompt,setPrompt]=useState(''),[reply,setReply]=useState(null)
 const [stream,setStream]=useState(true),[limit,setLimit]=useState(128),[dialog,setDialog]=useState(null)
 const p=s.providers.find(x=>x.id===choice)||s.providers[0]
 const which=p?.models.includes(model)?model:p?.models[0]||''
 const clear=()=>{setReply(null);setModel('');setPrompt('')}
 return <>
  <Heading title={t('模型提供商','Providers')} sub={t('仅保存在插件工作区。默认密钥只在内存中使用，关闭工作区后需重新填写。','Dedicated workspace. Session keys expire with the host unless saved using DPAPI.')}>
    <Btn icon="plus" kind="primary" onClick={()=>setEditor(blank)}>{t('添加提供商','Add provider')}</Btn>
  </Heading>
  {!p?<section className="panel"><Empty icon="providers" title={t('连接一个模型提供商','Connect a provider')} desc={t('支持 OpenAI 兼容接口、Anthropic、Gemini 和 Ollama。可从模型库带入本机服务。','Supports OpenAI-compatible endpoints, Anthropic, Gemini and Ollama. Import a local service from Models.')}>
    <Btn kind="soft" onClick={()=>setEditor({...blank,id:'ollama',name:'Ollama',protocol:'ollama',url:defaults[3][2]})}>{t('配置 Ollama','Set up Ollama')}</Btn>
    <Btn onClick={()=>setEditor({...blank,id:'deepseek',name:'DeepSeek',url:'https://api.deepseek.com/v1'})}>{t('配置 DeepSeek','Set up DeepSeek')}</Btn>
  </Empty></section>:<>
   {s.providers.map(rec=><section key={rec.id} className="panel">
    <div className="bar"><div className="row"><h3>{rec.name}</h3><span className="pill">{rec.protocol}</span><span className="pill">{rec.keyState==='empty'?t('无密钥','No key'):rec.keyState==='session'?t('会话密钥','Session key'):'DPAPI'}</span></div>
     <div className="row"><Btn kind="small" icon="edit" onClick={()=>setEditor(rec)}>{t('编辑','Edit')}</Btn>
     <Btn kind="small danger" onClick={()=>setDialog({remove:rec})}>{t('删除','Delete')}</Btn></div></div>
    <p>{rec.url}　·　{rec.models.length} {t('个模型','models')}</p>
   </section>)}
   <section className="panel"><h3>{t('对话测试','Chat test')}</h3>
    <div className="grid">
     <Field name={t('提供商','Provider')}><select value={p.id} onChange={e=>{select(e.target.value);clear()}}>{s.providers.map(x=><option key={x.id} value={x.id}>{x.name}</option>)}</select></Field>
     <Field name={t('模型','Model')}><select value={which} onChange={e=>{setReply(null);setModel(e.target.value)}}>{p.models.map(m=><option key={m} value={m}>{m}</option>)}</select></Field>
    </div>
    {!which&&<Notice>{t('先编辑提供商，获取或填写模型 ID。','Edit this provider and add model IDs first.')}</Notice>}
    <textarea value={prompt} maxLength={8192} placeholder={t('输入测试问题，发送前会要求确认。','Enter a test prompt. Confirmation required.')} onChange={e=>setPrompt(e.target.value)}/>
    <div className="bar"><NumberBox label={t('输出上限','Output cap')} max={1024} value={limit} onChange={setLimit}/>
     <Checkbox value={stream} onChange={setStream}>{t('流式计时','Stream timing')}</Checkbox>
     <Btn kind="primary" disabled={!!busy||reviewing||!prompt.trim()||!which} onClick={()=>setDialog({send:true})}>{t('发送测试','Send test')}</Btn></div>
    {reviewing&&<p className="gold">{t('预览保护已锁定模型调用。','Chat disabled in review mode.')}</p>}
    {reply&&<><p>{t('总耗时','Total')} {fmt(reply.elapsed_s,3)} s · {t('首段','First text')} {fmt(reply.first_s,3)} s · {reply.output_tokens??'—'} token</p><pre>{reply.text}</pre></>}
   </section></>}
  {editor&&<ProviderForm source={editor} onClose={()=>{clear();setEditor(null)}}/>}
  {dialog&&<Modal title={dialog.remove?t('删除提供商','Remove provider'):t('发送实际请求','Send live request')} onClose={()=>setDialog(null)}>
   <Notice tone="warning">{dialog.remove?dialog.remove.name+' · '+t('将删除此工作区的提供商和已保存的密钥。','Remove the provider and its saved key from this workspace.'):p.url+' · '+which+' · '+t('问题将发送至此服务，可能产生费用。','Sends the prompt to this endpoint. Charges may apply.')}</Notice>
   <div className="row right"><Btn onClick={()=>setDialog(null)}>{t('取消','Cancel')}</Btn>
    <Btn kind="primary" disabled={!!busy} onClick={()=>{
     setDialog(null)
     if(dialog.remove){invoke('provider.delete',{id:dialog.remove.id},clear);return}
     setReply(null)
     invoke('provider.chat',{id:p.id,model:which,prompt,limit,stream,confirm:true},setReply,{sync:false})
    }}>{t('确认','Confirm')}</Btn>
   </div>
  </Modal>}
 </>
}

export function Api(){
 const {t,live,invoke,busy,run,reviewing,notify}=useStudio()
 const {api}=live
 const [port,setPort]=useState(api.port),[forward,setForward]=useState(api.inference),[dialog,setDialog]=useState(false)
 const active=api.running
 const routes=[['/health','服务状态','Health'],['/api/v1/metrics','当前采样','Latest metrics'],['/api/v1/history','最近 300 个采样点','Last 300 samples'],
  ['/api/v1/servers','服务器名称','Server labels'],['/api/v1/models','本地模型清单','Local model inventory'],['/v1/models','提供商模型','Provider models']]
 return <>
  <Heading title={t('本地 API','Local API')} sub={t('独立的 InferFit 回环接口，供本机应用读取工作台数据。默认关闭。','Optional InferFit loopback interface for local clients. Starts off.')}>
   <span className={'pill '+(active?'on':'')}><i/>{active?t('运行中','Running'):t('已关闭','Off')}</span>
  </Heading>
  <section className="panel">
   <div className="bar"><h3>http://127.0.0.1:{active?api.port:port}</h3>
    {active&&<Btn icon="copy" disabled={!!busy} onClick={()=>run(async()=>{
      const token=await rpc('api.token',{confirm:true})
      await navigator.clipboard.writeText(token)
      notify(t('令牌已复制，停用接口后失效。','Token copied. It expires when stopped.'))
    })}>{t('复制会话令牌','Copy session token')}</Btn>}
   </div>
   <div className="bar">
    <Field name={t('监听端口','Port')}><input type="number" disabled={active} value={active?api.port:port} min={1} max={65535} onChange={e=>setPort(Number(e.target.value))}/></Field>
    <Checkbox value={active?api.inference:forward} disabled={active||reviewing} onChange={setForward}>{t('允许对话转发（可能计费）','Enable chat forwarding (may incur costs)')}</Checkbox>
    <Btn disabled={!!busy||reviewing&&!active} icon={active?'stop':'play'} kind={active?'danger':'primary'} onClick={()=>active?invoke('api.stop'):setDialog(true)}>{active?t('停止接口','Stop API'):t('启动接口','Start API')}</Btn>
   </div>
   {reviewing&&<p className="gold">{t('预览保护已锁定接口启动。','API startup disabled in review mode.')}</p>}
   <Notice>{t('每次启动生成新令牌，所有请求都需携带令牌。停止后立即失效。请勿将令牌放在 URL 或共享截图中。','A new token is required for every session. It expires on stop. Keep tokens out of URLs and screenshots.')}</Notice>
   <pre>Authorization: Bearer &lt;TOKEN&gt;</pre>
  </section>
  <section className="panel"><h3>{t('接口列表','Endpoints')}</h3>
   <div className="table"><table><tbody>{routes.map(([route,c,e])=><tr key={route}><td className="accent">GET</td><td><code>{route}</code></td><td>{t(c,e)}</td></tr>)}
   <tr><td className="gold">POST</td><td><code>/v1/chat/completions</code></td><td>{api.inference?t('已开启转发','Forwarding enabled'):t('转发已关闭','Forwarding off')}</td></tr></tbody></table></div>
  </section>
  {dialog&&<Modal title={t('确认启动本地接口','Confirm local API')} onClose={()=>setDialog(false)}>
    <p>127.0.0.1:{port}</p>
    <Notice tone={forward?'warning':''}>{forward?t('持有令牌的本机应用能调用已配置的模型，可能产生费用。','Local clients with the token can use configured models. Charges may apply.'):t('仅提供只读接口。','Read-only endpoints only.')}</Notice>
    <div className="row right"><Btn onClick={()=>setDialog(false)}>{t('取消','Cancel')}</Btn><Btn kind="primary" onClick={()=>{setDialog(false);invoke('api.start',{port,inference:forward,confirm:true})}}>{t('确认启动','Start')}</Btn></div>
  </Modal>}
 </>
}
