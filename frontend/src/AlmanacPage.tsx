import { useEffect, useState } from 'react'
import { CalendarDays, ChevronLeft, ChevronRight } from 'lucide-react'
import { $ } from './api'

const today = () => new Date().toISOString().slice(0, 10)
function shiftDate(base: string, days: number) {
  const d = new Date(`${base}T00:00:00`)
  d.setDate(d.getDate() + days)
  return d.toISOString().slice(0, 10)
}

const PURPOSES = [
  { code: 'marriage', label: '嫁娶' }, { code: 'move', label: '搬家入宅' },
  { code: 'open', label: '开业开市' }, { code: 'build', label: '动土修造' },
  { code: 'sacrifice', label: '祭祀祈福' }, { code: 'travel', label: '出行' },
  { code: 'bed', label: '安床' }, { code: 'wealth', label: '纳财' },
]

export function AlmanacPage() {
  const [date, setDate] = useState(today())
  const [day, setDay] = useState<any>(null)
  const [purpose, setPurpose] = useState('marriage')
  const [auspicious, setAuspicious] = useState<any>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    setBusy(true); setError('')
    $.get<any>(`/calendar/day?date=${date}`).then(setDay).catch((e: any) => setError(e.message)).finally(() => setBusy(false))
  }, [date])

  const search = async () => {
    setBusy(true)
    try { setAuspicious(await $.get(`/calendar/auspicious?purpose=${purpose}&start=${date}&days=90`)) }
    catch (e: any) { setError(e.message) }
    finally { setBusy(false) }
  }

  return <div className="engine-page">
    <h3>老黄历与择日</h3>
    <div className="date-nav">
      <button onClick={() => setDate(shiftDate(date, -1))}><ChevronLeft size={16}/>前一天</button>
      <input type="date" value={date} onChange={e => setDate(e.target.value)} />
      <button onClick={() => setDate(shiftDate(date, 1))}>后一天<ChevronRight size={16}/></button>
      <button className="btn outline" onClick={() => setDate(today())}>回到今天</button>
    </div>
    {day && !busy && <>
      <div className="almanac-header">
        <div>
          <div className="almanac-lunar">{day.lunar.year}年 {day.lunar.month}月{day.lunar.day}</div>
          <div className="almanac-meta">{day.date} 星期{day.weekday} · 生肖{day.lunar.zodiac} · {day.gan_zhi.year}年 {day.gan_zhi.month}月 {day.gan_zhi.day}日 · 纳音{day.na_yin}</div>
        </div>
        <div className="almanac-tags">
          <span className="tag">建除 {day.zhi_xing}</span>
          <span className={`tag ${day.tian_shen.luck === '吉' ? 'tag-green' : 'tag-grey'}`}>{day.tian_shen.name}</span>
          <span className="tag tag-grey">冲{day.chong.desc} · 煞{day.sha}</span>
        </div>
      </div>
      <div className="yi-ji-grid">
        <div>
          <span className="yi-label">宜</span>
          <div className="tag-list">{day.yi.length === 0 ? <span className="muted">诸事不宜</span> : day.yi.map((y: string) => <span key={y} className="tag tag-green">{y}</span>)}</div>
        </div>
        <div>
          <span className="ji-label">忌</span>
          <div className="tag-list">{day.ji.length === 0 ? <span className="muted">无</span> : day.ji.map((j: string) => <span key={j} className="tag tag-grey">{j}</span>)}</div>
        </div>
      </div>
      <div className="almanac-detail">
        <div>彭祖百忌：{day.peng_zu.join('；')}</div>
        <div>吉神：{day.ji_shen.join('、')} · 凶煞：{day.xiong_sha.join('、')}</div>
        <div>物候：{day.wu_hou || '—'} · 福神：{day.positions.fu} · 阴贵：{day.positions.yin_gui}</div>
        <div>节气：{day.jie_qi.current}（{day.jie_qi.current_date}）→ {day.jie_qi.next}（{day.jie_qi.next_date}）</div>
        {day.xiu.song && <div className="xiu-song"><span>二十八宿 · {day.xiu.name}宿</span> {day.xiu.song}</div>}
      </div>
    </>}
    <h4 style={{marginTop: 24}}>择日</h4>
    <div className="form-row">
      <label>用途
        <select value={purpose} onChange={e => setPurpose(e.target.value)}>
          {PURPOSES.map(p => <option key={p.code} value={p.code}>{p.label}</option>)}
        </select>
      </label>
      <button className="btn solid" onClick={search}><CalendarDays size={16}/>筛选未来 90 天</button>
    </div>
    {auspicious && <div className="auspicious-results">
      <p className="muted">{auspicious.count} 个适合的日子</p>
      <div className="auspicious-grid">
        {auspicious.results?.map((r: any) => (
          <div key={r.date} className="auspicious-item">
            <div className="aus-date">{r.date} 周{r.weekday}</div>
            <div className="aus-meta">{r.lunar} · {r.gan_zhi} · 冲{r.chong_sheng_xiao}</div>
            <div className="aus-tags">
              <span className={`tag ${r.xiu_luck === '吉' ? 'tag-green' : 'tag-grey'}`}>{r.xiu}宿</span>
              <span className="tag tag-grey">{r.zhi_xing}</span>
            </div>
          </div>
        ))}
      </div>
    </div>}
    {error && <p role="alert">{error}</p>}
  </div>
}