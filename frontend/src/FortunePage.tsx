import { useEffect, useState } from 'react'
import { Sun } from 'lucide-react'
import { $ } from './api'

type Profile = { id: string; display_name: string }

export function FortunePage() {
  const [profiles, setProfiles] = useState<Profile[]>([])
  const [pid, setPid] = useState('')
  const [engine, setEngine] = useState('bazi')
  const [period, setPeriod] = useState('daily')
  const [data, setData] = useState<any>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [needChart, setNeedChart] = useState(false)

  useEffect(() => { $.get<Profile[]>('/profiles').then(l => { setProfiles(l); if (l.length) setPid(l[0].id) }).catch(() => {}) }, [])

  const load = async () => {
    if (!pid) return
    setBusy(true); setError(''); setData(null); setNeedChart(false)
    try { setData(await $.get(`/fortune/${period}?profile_id=${pid}&engine=${engine}`)) }
    catch (e: any) { if (e?.status === 404) setNeedChart(true); else setError(e?.message || '获取失败') }
    finally { setBusy(false) }
  }

  return <div className="engine-page">
    <h3>运势</h3>
    <div className="form-row">
      <label>档案<select value={pid} onChange={e => setPid(e.target.value)}><option value="">请选择</option>{profiles.map(p => <option key={p.id} value={p.id}>{p.display_name}</option>)}</select></label>
      <label>体系<select value={engine} onChange={e => setEngine(e.target.value)}><option value="bazi">八字</option><option value="ziwei">紫微</option><option value="astrology">占星</option></select></label>
      <label>周期<select value={period} onChange={e => setPeriod(e.target.value)}><option value="daily">日运</option><option value="monthly">月运</option><option value="yearly">年运</option></select></label>
      <button className="btn solid" onClick={load} disabled={!pid || busy}><Sun size={16}/>{busy ? '推演中…' : '查看运势'}</button>
    </div>
    {needChart && <p className="muted">该档案还没有对应体系的命盘。请先到「排盘」生成后再看运势。</p>}
    {error && <p role="alert">{error}</p>}
    {data && <>
      <div className="fortune-head"><b>{data.label}</b><span>{data.headline}</span></div>
      <div className="deep-topics">{data.facts?.map((f: any) => <span key={f.label} className="tag">{f.label}：{String(f.value)}</span>)}</div>
      <div className="deep-body">
        {data.guidance?.map((g: any) => <div key={g.title} style={{ marginBottom: 12 }}>
          <h4>{g.title}</h4><p>{g.body}</p>
        </div>)}
      </div>
      <p className="muted">规则化运势，仅供自我观察参考。</p>
    </>}
  </div>
}