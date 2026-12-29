// Standalone preview and DSH use exactly the same renderer. No file paths or host APIs.
(() => {
  'use strict'
  const fields = {
    end_tps: ['端到端速度', 'End-to-end', 'tok/s'],
    first_ms: ['首段等待', 'First text', 'ms', true],
    duration_s: ['总耗时', 'Duration', 's', true],
    decode_tps: ['解码速度', 'Decode', 'tok/s'],
    prefill_tps: ['预填充速度', 'Prefill', 'tok/s'],
  }
  const check = ok => { if (!ok) throw Error('Invalid comparison') }
  const positive = v => Number.isFinite(v) && v > 0 && v < 1e12
  const integer = v => Number.isInteger(v) && positive(v)
  const label = v => typeof v === 'string' && v.trim() && v.length <= 512 && !/[\x00-\x1f\u202a-\u202e\u2066-\u2069]/.test(v)
  function summarize(values) {
    if (values.includes(null)) return null
    const sorted = values.slice().sort((a,b) => a-b)
    const n = sorted.length
    const median = (sorted[Math.floor(n/2)] + sorted[Math.floor((n-1)/2)]) / 2
    const mean = sorted.reduce((a,b) => a+b,0) / n
    const variance = sorted.reduce((a,b) => a+(b-mean)**2,0) / (n-1)
    return {median, min: sorted[0], max: sorted[n-1], cv: n > 1 && mean ? Math.sqrt(variance)*100/mean : null}
  }
  function analyze(doc) {
    const {plan:p, targets, identity} = doc
    check(doc.schema === 'inferfit-compare-v1' && label(p.model) && ['api','gguf'].includes(p.mode))
    check(integer(p.repeats) && p.repeats <= 20 && integer(p.output))
    check(Array.isArray(targets) && targets.length >= 2 && targets.length <= 8)
    const native = p.mode === 'gguf'
    if (native) {
      check(integer(p.threads) && integer(p.input) && integer(identity.size))
      for (const key of ['model_sha256','engine_sha256']) check(typeof identity[key] === 'string' && /^[a-f0-9]{64}$/.test(identity[key]))
    }
    const metrics = native ? ['decode_tps','prefill_tps'] : ['end_tps','first_ms','duration_s','decode_tps']
    const signatures = new Set(), labels = new Set()
    const rows = targets.map(t => {
      check(label(t.label) && t.label.length <= 64 && !labels.has(t.label.trim()))
      labels.add(t.label.trim())
      check(Array.isArray(t.trials) && t.trials.length === p.repeats)
      const shape = []
      if (native) {
        for (const key of ['build_commit','type_k','type_v','flash_attn']) {
          const v = t.backend[key]
          check(v === null || typeof v === 'boolean' || typeof v === 'string')
          shape.push(v)
        }
      }
      t.trials.forEach((r,i) => {
        check(r.run === i+1)
        if (native) return check(positive(r.prefill_tps) && positive(r.decode_tps))
        check(integer(r.prompt_tokens) && integer(r.output_tokens) && r.output_tokens <= p.output)
        check(['stop','length'].includes(r.finish) && positive(r.duration_s) && positive(r.end_tps))
        check((r.first_ms === 0 || positive(r.first_ms)) && r.first_ms <= r.duration_s*1000+0.02)
        check(Math.abs(r.end_tps*r.duration_s-r.output_tokens) <= 0.001*r.output_tokens)
        check(r.decode_tps === null || positive(r.decode_tps))
        for (const v of [r.cached_tokens,r.prompt_evaluated]) check(v === null || v === 0 || integer(v))
        shape.push([r.prompt_tokens,r.output_tokens,r.cached_tokens,r.prompt_evaluated,r.finish])
      })
      signatures.add(JSON.stringify(shape))
      return {label:t.label, stats:Object.fromEntries(metrics.map(k => [k,summarize(t.trials.map(r => r[k]))]))}
    })
    return {metrics,rows,matched:signatures.size === 1,mode:p.mode,model:p.model,repeats:p.repeats,threads:native?p.threads:null}
  }

  function demo() {
    const targets = ['Atlas','Birch','Cedar'].map((label,i) => ({
      label, trials: [0,1,-1].map((d,j) => {
        const seconds = [6.4,5,8][i] + d*0.1
        const ms = [460,320,250][i]+d*10
        return {run:j+1,prompt_tokens:64,prompt_evaluated:64,cached_tokens:0,output_tokens:128,
          end_tps:128/seconds,first_ms:ms,duration_s:seconds,decode_tps:127/(seconds-ms/1000),finish:'length'}
      })
    }))
    return analyze({schema:'inferfit-compare-v1',plan:{model:'Demo-7B',mode:'api',output:128,repeats:3},targets})
  }

  const css = `
    :host{display:block;min-width:0;container-type:inline-size;color-scheme:light}
    *{box-sizing:border-box}
    article{font:14px/1.55 system-ui,"Microsoft YaHei",sans-serif;color:#182945;background:#f4f7fb;padding:20px;border-radius:18px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
    header,.row,.line{display:flex;align-items:center;gap:10px;flex-wrap:wrap;justify-content:space-between}
    header strong{font-size:22px;letter-spacing:-.6px}
    small,p{color:#566782;font-size:13px;margin:5px 0}
    button,input,select{font:inherit;color:inherit;border:1px solid #ced9e7;background:white;border-radius:9px;padding:7px 11px;max-width:100%}
    button,select{cursor:pointer}
    button:hover{border-color:#3567c3}
    button.primary{background:#224ac6;border-color:#224ac6;color:white;font-weight:600}
    .row{justify-content:flex-start}
    .tag{font-size:12px;background:#e2eafa;color:#244695;padding:3px 8px;border-radius:6px}
    section{background:white;border:1px solid #dde5ef;border-radius:14px;padding:18px;margin-top:14px;min-width:0}
    h2{margin:0;font-size:18px}
    .grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 14px}
    .track{height:8px;background:#eaf0f8;border-radius:10px;overflow:hidden;margin-top:5px}
    .fill{height:100%;border-radius:10px;background:#2c64db}
    .base{background:#7e91af}
    .item{margin-top:12px}
    .item strong{margin-left:auto}
    .delta{font-size:12px;min-width:58px;text-align:right;color:#51647c}
    .good{color:#00785c}
    .warn{color:#a34712}
    output{font-size:18px;font-weight:650;color:#00785c}
    label{display:flex;align-items:center;gap:6px;max-width:100%;flex-wrap:wrap}
    input[type=number]{width:110px}
    [hidden]{display:none}
    @container(max-width:640px){.grid{grid-template-columns:1fr}article,section{padding:12px}.line{gap:6px}}
    @container(max-width:370px){article{font-size:13px}button{padding:6px 8px}}
  `
  function mount(host) {
    const root = host.shadowRoot || host.attachShadow({mode:'open'})
    let zh = (document.documentElement.lang || navigator.language).startsWith('zh')
    let data = demo(), sample = true, base = 0, error = false, ticket = 0
    let wattHours = '', price = '0.6'
    const tr = (a,b) => zh?a:b
    function el(tag,text,cls) {
      const node = document.createElement(tag)
      if (text != null) node.textContent = text
      if (cls) node.className = cls
      return node
    }
    function action(title,handler,cls) {
      const b = el('button',title,cls)
      b.type = 'button'
      b.onclick = handler
      return b
    }
    function field(title,control) {
      const l = el('label',title)
      l.append(control)
      return l
    }
    function reset() {
      ticket++
      data = demo(); sample = true; base = 0; error = false; wattHours = ''; price = '0.6'
      draw()
    }
    async function load(file) {
      if (!file) return
      const request = ++ticket
      try {
        check(file.size <= 2097152)
        const doc = JSON.parse((await file.text()).replace(/^\uFEFF/,''))
        if (request !== ticket) return
        data = analyze(doc)
        sample = false; error = false; base = 0; wattHours = ''
      } catch {
        if (request !== ticket) return
        error = true
      }
      draw()
    }
    function chart(key) {
      const [cn,en,unit,lower] = fields[key]
      const box = el('section')
      const top = el('div',null,'line')
      top.append(el('b',tr(cn,en)),el('small',unit + (lower?tr(' ↓ 越低越好',' ↓ lower'):tr(' ↑ 越高越好',' ↑ higher'))))
      box.append(top)
      const values = data.rows.map(r => r.stats[key]?.median)
      const max = Math.max(...values.map(v => v ?? 0),Number.EPSILON)
      const ref = values[base]
      data.rows.forEach((r,i) => {
        const s = r.stats[key]
        const line = el('div',null,'line item')
        line.append(el('span',r.label),el('strong',s?s.median.toFixed(2):'—'))
        if (data.matched && s && values.every(v => v != null)) {
          const diff = ref ? (s.median-ref)/ref*100 : null
          const good = lower ? diff < 0 : diff > 0
          const text = i===base ? tr('基线','Base') : diff===null?'—':(diff>0?'+':'')+diff.toFixed(1)+'%'
          line.append(el('span',text,'delta'+(good?' good':'')))
        }
        const track = el('div',null,'track')
        const bar = el('div',null,'fill'+(data.matched && i===base?' base':''))
        bar.style.width = (s?s.median/max*100:0)+'%'
        track.append(bar)
        box.append(line,track)
        if (s) {
          const range = s.min.toFixed(2)+' – '+s.max.toFixed(2)+'   ·   CV '+(s.cv==null?'—':s.cv.toFixed(2)+'%')
          box.append(el('small',range))
        }
      })
      return box
    }
    function energy() {
      const box = el('section')
      const wh = el('input'), rate = el('input'), result = el('output')
      for (const input of [wh,rate]) {
        input.type = 'number'; input.step = 'any'; input.min = '0'
      }
      wh.value = wattHours; rate.value = price
      wh.placeholder = 'Wh'
      const update = () => {
        wattHours = wh.value; price = rate.value
        const amount = wh.valueAsNumber*rate.valueAsNumber/1000
        result.textContent = wh.validity.valid && rate.validity.valid && Number.isFinite(amount) ? '¥ '+amount.toFixed(6) : '—'
      }
      wh.oninput = rate.oninput = update
      update()
      const row = el('div',null,'row')
      row.append(field(tr('电量 Wh','Energy Wh'),wh),field(tr('元 / kWh','CNY / kWh'),rate),result)
      box.append(el('b',tr('电费试算','Cost calculator')),el('p',tr('手动输入同一采样窗口内的耗电量。板卡电量只反映板卡开销。','Enter measured energy for one window. Board energy covers only the board.')),row)
      return box
    }
    function draw() {
      const article = el('article')
      const header = el('header'), tools = el('div',null,'row')
      const picker = el('input')
      picker.type = 'file'; picker.accept = '.json'; picker.hidden = true
      picker.onchange = () => load(picker.files[0])
      tools.append(picker,action(tr('打开报告','Open report'),()=>picker.click(),'primary'),
        action(tr('重置示例','Reset demo'),reset),action(tr('EN','中文'),()=>{zh=!zh;draw()}))
      header.append(el('strong','InferFit'),tools)
      article.append(header,el('p',tr('选择 comparison.json，仅在当前页面分析。','Select comparison.json for analysis in this tab only.')))
      if (error) {
        const warning = el('p',tr('未导入。请检查报告格式、逐轮数据和文件大小（最多 2 MiB）。下方仍为原数据。','Import failed. Check the report format, trials and 2 MiB limit. Previous data is still shown.'),'warn')
        warning.setAttribute('role','alert')
        article.append(warning)
      }
      const intro = el('section'), line = el('div',null,'line'), left = el('div',null,'row')
      left.append(el('h2',data.model),el('span',sample?tr('模拟数据','Demo'):tr('本地文件','Local file'),'tag'))
      line.append(left)
      if (data.matched) {
        const select = el('select')
        data.rows.forEach((r,i) => select.add(new Option(r.label,i,false,i===base)))
        select.onchange = () => {base=select.selectedIndex;draw();root.querySelector('select').focus()}
        line.append(field(tr('基线','Baseline'),select))
      }
      intro.append(line,el('p',data.mode.toUpperCase()+(data.threads?' · '+data.threads+tr(' 线程',' threads'):'')+' · '+data.repeats+tr(' 轮中位数 · 范围与变异系数',' runs · median, range and CV')))
      if (!data.matched) intro.append(el('p',tr('工作量或后端参数不一致，已隐藏相对差异。','Workloads or backend settings differ. Relative changes are hidden.'),'warn'))
      else intro.append(el('small',tr('百分比为相对基线的数值变化，绿色表示改善。','Percentages show change from baseline. Green indicates improvement.')))
      if (data.mode === 'api') intro.append(el('p',tr('API 模型名称相同仍可能使用不同权重。','Matching API model IDs do not verify identical weights.')))
      const grid = el('div',null,'grid')
      grid.append(...data.metrics.map(chart))
      article.append(intro,grid,energy())
      root.replaceChildren(el('style',css),article)
    }
    draw()
    return () => {ticket++;root.replaceChildren()}
  }

  if (typeof module === 'object' && module.exports) {
    module.exports = {analyze, demo}
  } else if (window.__ModuleLoader__) {
    window.__ModuleLoader__.load({
      id:'dsh-inferfit',
      factory(require) {
        const React = require('react')
        function ReportTab() {
          const host = React.useRef(null)
          React.useEffect(() => mount(host.current),[])
          return React.createElement('div',{ref:host,style:{width:'100%',minWidth:0}})
        }
        return {
          inject:['slots'],
          apply(ctx) {
            ctx.slots.inject('plugins.tab', () => ctx.slots.register({
              name:'plugins.tab', id:'inferfit', label:()=>'InferFit'
            },ReportTab))
          }
        }
      },
      meta:()=>({})
    })
  } else {
    mount(document.getElementById('inferfit-preview'))
  }
})()
