import { useEffect, useRef, useState, type ReactNode } from 'react'
import { ArrowRight, BookOpen, ChevronLeft, ChevronRight, Crown, Printer, ScrollText, Trash2, X } from 'lucide-react'
import { cast, changes, forecast, hours, interpret, palaceName, starNames, stars, type Birth, type Chart } from './reading'
import { $, isLoggedIn } from './api'

// 紫微生辰同步到后端档案，使八字/占星共用同一档案库
async function syncToBackend(b: Birth) {
  try {
    const list: any[] = await $.get('/profiles')
    const dup = list.some(p => p.display_name === b.name && p.birth_data?.birth_date === b.date)
    if (dup) return
    const m = (hours[b.hour] || '').match(/(\d{2}:\d{2})/)
    await $.post('/profiles', {
      display_name: b.name, gender: b.gender === '女' ? 'female' : 'male',
      birth_data: {
        birth_date: b.date, birth_time: m ? m[1] : null,
        calendar_type: b.calendar === '农历' ? 'lunar' : 'gregorian',
        birth_timezone: 'Asia/Shanghai', time_accuracy: m ? 'estimated' : 'unknown',
      },
    })
  } catch { /* 同步失败不影响本地排盘 */ }
}

export function Modal({title, close, children}: {title: string, close: () => void, children: ReactNode}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const dialog = ref.current!
    dialog.showModal()
    return () => dialog.close()
  }, [])
  return <dialog ref={ref} aria-label={title} onCancel={close}
    onClick={e => { if (e.target === ref.current) close() }}>
    <section>
      <header><h2>{title}</h2><button aria-label="关闭" onClick={close}><X/></button></header>
      <div className="modal-content">{children}</div>
    </section>
  </dialog>
}

export function BirthForm({birth, submit}: {birth: Birth, submit: (b: Birth) => void}) {
  const [draft, setDraft] = useState(birth)
  const [error, setError] = useState('')
  const date = draft.date.split('-')
  const lunar = draft.calendar === '农历'
  const update = (fields: Partial<Birth>) => {
    setDraft({...draft, ...fields})
    setError('')
  }
  return <form onSubmit={e => {
    e.preventDefault()
    try {
      cast(draft)
      const final = {...draft, name: draft.name.trim() || '无名客'}
      void syncToBackend(final)
      submit(final)
    } catch (err) {
      setError(err instanceof Error ? err.message : '生辰有误，请重新填写。')
    }
  }}>
    <div className="form-pair">
      <label>称谓<input maxLength={10} value={draft.name} placeholder="昵称（选填）" onChange={e => update({name:e.target.value})}/></label>
      <fieldset><legend>性别</legend><div className="choice">
        {(['男','女'] as const).map(g => <button type="button" key={g} aria-pressed={g === draft.gender} onClick={() => update({gender:g})}>{g}</button>)}
      </div></fieldset>
    </div>
    <fieldset><legend>出生日期</legend><div className="choice">
      {(['公历','农历'] as const).map(c => <button type="button" key={c} aria-pressed={c === draft.calendar} onClick={() => update({calendar:c, leap:false})}>{c}</button>)}
    </div></fieldset>
    <div className="date-row">{['年','月','日'].map((unit,i) => <select key={i} aria-label={`出生${unit}`} value={Number(date[i])} onChange={e => {
      date[i] = e.target.value.padStart(2,'0')
      update({date:date.join('-')})
    }}>
      {Array.from({length: [new Date().getFullYear()-1900,12,31][i]}, (_,j) => i === 0 ? new Date().getFullYear()-j : j+1)
        .map(v => <option value={v} key={v}>{v}{unit}</option>)}
    </select>)}</div>
    {lunar && <label className="leap"><input type="checkbox" checked={draft.leap} onChange={e => update({leap:e.target.checked})}/>闰月出生</label>}
    <label>出生时辰<select value={draft.hour} onChange={e => update({hour:Number(e.target.value)})}>
      {hours.map((h, i) => <option key={h} value={i}>{h}</option>)}
    </select></label>
    <p className="muted">按出生地钟表时辰排盘，晚子时按次日推算，不做真太阳时校正。生辰在本机计算，保存后仅存于本浏览器。</p>
    {error && <p role="alert">{error}</p>}
    <button className="btn solid" type="submit">起盘观星 <ArrowRight size={18}/></button>
  </form>
}

export function Archive({records, load, remove, create}: {
  records: Birth[], load: (b: Birth) => void, remove: (index: number) => void, create: () => void
}) {
  const [target, setTarget] = useState(-1)
  return <>
    <p className="muted">仅保存在当前浏览器，清除网站数据会同时移除档案。</p>
    {records.length === 0 && <p className="empty">尚未收录命盘，点击命主信息旁的书签即可保存。</p>}
    {records.map((b,i) => <div className="entry" key={i}>
      {target === i ? <>
        <span>移除「{b.name}」的命盘？</span>
        <button onClick={() => setTarget(-1)}>取消</button>
        <button onClick={() => {remove(i); setTarget(-1)}}>确认移除</button>
      </> : <>
        <button onClick={() => load(b)}>{b.name} · {b.gender}<small>{b.calendar}{b.leap ? '闰月' : ''} {b.date}　{hours[b.hour].slice(0,2)}</small></button>
        <button aria-label={`删除${b.name}的命盘`} onClick={() => setTarget(i)}><Trash2 size={18}/></button>
      </>}
    </div>)}
    <button className="btn outline" onClick={create}>新建命盘</button>
  </>
}
type ChartProps = {chart: Chart, visit: (i: number) => void}
export function Year({chart, visit}: ChartProps) {
  const [year, setYear] = useState(new Date().getFullYear())
  const f = forecast(chart,year)
  return <>
    <div className="year">
      <button aria-label="上一年" disabled={year <= Number(chart.solarDate.split('-')[0])} onClick={() => setYear(year-1)}><ChevronLeft/></button>
      {year} · {f.ganzhi}年
      <button aria-label="下一年" disabled={year >= 2099} onClick={() => setYear(year+1)}><ChevronRight/></button>
    </div>
    <h3>流年命宫入本命{palaceName(f.main.name)}</h3>
    <p>{f.timing}</p>
    <p>太岁临{f.main.earthlyBranch}，{f.main.majorStars.length ? `${starNames(f.main)}坐守` : `借对宫${starNames(chart.palaces[(f.main.index+6)%12])}观照`}。{f.advice}</p>
    <h3>流年四化</h3>
    {f.mutations.map(m => <button className="row-link" key={m.type} onClick={() => visit(m.palace.index)}>
      <span>{m.star}化{m.type} · 流年{palaceName(m.annualName)}<small>{changes[m.type]}。落本命{palaceName(m.palace.name)}。</small></span><ChevronRight/>
    </button>)}
    <p className="muted">以该年年中取流年干支，点击四化查看对应的本命宫位。</p>
  </>
}

export function Atlas({chart, visit}: ChartProps) {
  const [star, setStar] = useState('紫微')
  const palace = chart.palaces.find(p => p.majorStars.some(s => s.name === star))!
  const [title, verse, quality, text] = stars[star]
  return <>
    <div className="star-list">{Object.keys(stars).map(s => <button key={s} aria-pressed={s === star} onClick={() => setStar(s)}>{s}</button>)}</div>
    <h3>{star} · {title}</h3>
    <p className="gold">{verse}</p><p>星性主{quality}。{text}</p>
    <button className="btn outline" onClick={() => visit(palace.index)}>查看落宫 · {palaceName(palace.name)} <ArrowRight size={16}/></button>
  </>
}

export function Details({chart, index, visit}: ChartProps & {index: number}) {
  const p = chart.palaces[index]
  const info = interpret(chart, index)
  return <>
    <h3>{palaceName(p.name)} · {p.heavenlyStem}{p.earthlyBranch}　{info.theme}</h3>
    <p>{info.text}</p><p>{info.note}</p>
    <h3>星曜与大限</h3>
    <p>主星：{starNames(p)}{info.borrowed && `（借${starNames(info.source)}）`}<br/>
      辅星：{p.minorStars.map(s => s.name + (s.mutagen ? `化${s.mutagen}` : '')).join('、') || '无'}<br/>
      大限：虚岁 {p.decadal.range.join(' 至 ')} 岁　长生十二神：{p.changsheng12}</p>
    <h3>三方四正</h3><p>{info.deeper}</p>
    <div className="choice">{info.relations.map(r =>
      <button key={r.index} onClick={() => visit(r.index)}>{palaceName(r.name)}</button>)}</div>
  </>
}

export function Membership({onStatus, report, onAuth}: {onStatus: (active: boolean) => void, report: () => void, onAuth: () => void}) {
  const [info, setInfo] = useState<any>(null)
  const [products, setProducts] = useState<any[]>([])
  const [busy, setBusy] = useState('')
  const [msg, setMsg] = useState('')

  const load = async () => {
    try {
      const prods: any[] = await $.get('/commerce/products')
      setProducts(prods)
      if (isLoggedIn()) {
        const m: any = await $.get('/commerce/membership')
        setInfo(m)
        onStatus(Boolean(m && m.tier && m.tier !== 'free'))
      } else { setInfo(null); onStatus(false) }
    } catch { /* 忽略 */ }
  }
  useEffect(() => { load() }, [])

  const buy = async (p: any) => {
    if (!isLoggedIn()) { onAuth(); return }
    setBusy(p.code); setMsg('')
    try {
      const order: any = await $.post('/commerce/orders', { product_code: p.code, idempotency_key: `buy-${p.code}-${Date.now()}` })
      const pay: any = await $.post('/commerce/payments', { order_id: order.id })
      await $.post('/commerce/payments/mock/callback', { payment_no: pay.payment_no, status: 'succeeded' })
      setMsg(`「${p.name}」开通成功`)
      await load()
    } catch (e: any) { setMsg(e?.message || '购买失败') }
    finally { setBusy('') }
  }

  const mem = info
  const active = Boolean(info && info.tier && info.tier !== 'free')
  const ent = info?.entitlements || []
  const bal = (t: string) => ent.filter((e: any) => e.type === t).reduce((s: number, e: any) => s + (e.change_type === 'grant' || e.change_type === 'refund' ? e.amount : e.change_type === 'consume' ? -e.amount : 0), 0)

  return <div className="membership">
    <Crown size={38} strokeWidth={1.2}/>
    <h3>玄星斋 · 会员与权益</h3>
    {isLoggedIn() ? (
      active
        ? <p>当前会员：<strong>{mem.tier === 'exclusive' ? '尊享' : '高级'}</strong>{mem.expires_at ? ` · 至 ${String(mem.expires_at).slice(0, 10)}` : ' · 长期'}</p>
        : <p>当前为免费用户。开通会员后报告与 AI 对话不限次。</p>
    ) : <p>登录后可查看权益与开通会员。</p>}
    {isLoggedIn() && <div className="ent-balances">
      <span>报告权益 <b>{active ? '不限' : bal('report_unlock')}</b></span>
      <span>AI 次数 <b>{active ? '不限' : bal('ai_credits')}</b></span>
    </div>}
    <div className="shop-list">
      {products.map(p => (
        <div key={p.code} className="shop-item">
          <div className="shop-info"><b>{p.name}</b><span>{p.description}</span></div>
          <div className="shop-buy">
            <strong>¥{p.prices?.[0]?.amount_cny ?? ''}</strong>
            <button className="btn outline" disabled={busy === p.code} onClick={() => buy(p)}>{busy === p.code ? '开通中…' : '购买'}</button>
          </div>
        </div>
      ))}
    </div>
    {msg && <p className="muted">{msg}</p>}
    <p className="muted">当前为测试支付通道（mock），不产生真实扣款。权益以服务端支付回调为准。</p>
    <button className="btn solid" onClick={() => { if (!isLoggedIn()) { onAuth(); return } if (!active) { setMsg('开通会员后可阅读完整命书'); return } report() }}>
      <BookOpen size={18}/>阅读完整命书
    </button>
  </div>
}

export function Report({chart, name}: {chart: Chart, name: string}) {
  const start = chart.palaces.findIndex(p => p.name === '命宫')
  const year = new Date().getFullYear()
  const body = chart.palaces.find(p => p.isBodyPalace)!
  return <article>
    <h2>{name} · 紫微命书</h2>
    <p>{chart.gender}　{chart.solarDate}　{chart.time}　{chart.fiveElementsClass}<br/>{chart.chineseDate}　命主{chart.soul} · 身主{chart.body}</p>
    <button className="btn outline" onClick={() => window.print()}><Printer size={17}/>打印 / 另存为 PDF</button>
    <section>
      <h3>命身合参 · {start === body.index ? '命身同宫' : `身落${palaceName(body.name)}`}</h3>
      <p>命宫问「心向何处」，身宫看「脚往何方」。{start === body.index ?
        '两宫同落一处，心里认准的事，纵然嘴上不提，手上也多半已在筹备。反过来，你若一直拖着不动，往往是心里还有一关没过。' :
        `你这一盘，身在${body.earthlyBranch}，常把心力落在${interpret(chart,body.index).theme}上。想知道眼下真正放不下的事，翻看最近一个月的日程，比问自己更准。`}</p>
    </section>
    <section>
      <h3>岁运合参 · 近三载</h3>
      {[year-1,year,year+1].filter(y => y >= Number(chart.solarDate.split('-')[0])).map(y => {
        const f = forecast(chart,y)
        const [lu,,,ji] = f.mutations
        return <p key={y}><b>{y} · {f.ganzhi}年</b><br/>{f.timing}
          {lu.star}化禄入本命{palaceName(lu.palace.name)}，{ji.star}化忌落本命{palaceName(ji.palace.name)}。{f.advice}</p>
      })}
    </section>
    {chart.palaces.map((_, i) => {
      const p = chart.palaces[(12+start-i)%12]
      const info = interpret(chart, p.index)
      return <section key={p.index}>
        <h3>{palaceName(p.name)} · {p.heavenlyStem}{p.earthlyBranch}　{starNames(p)}</h3>
        <p className="gold">{info.verse}</p><p>{info.text}</p><p>{info.deeper}{info.note}</p>
      </section>
    })}
    <p className="muted">玄星斋 · 本文为传统星象文化的文学化演绎，仅供娱乐与自我观察，不作为现实决策依据。</p>
    <button className="btn outline" onClick={() => window.print()}><ScrollText size={18}/>留存命书</button>
  </article>
}
