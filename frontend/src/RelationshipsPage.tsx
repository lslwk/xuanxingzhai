import { useEffect, useState } from 'react'
import { Heart } from 'lucide-react'
import { $ } from './api'

type Profile = { id: string; display_name: string }

export function RelationshipsPage({ onProfiles }: { onProfiles: () => void }) {
  const [profiles, setProfiles] = useState<Profile[]>([])
  const [list, setList] = useState<any[]>([])
  const [a, setA] = useState('')
  const [b, setB] = useState('')
  const [title, setTitle] = useState('')
  const [engine, setEngine] = useState('bazi')
  const [relType, setRelType] = useState('love')
  const [detail, setDetail] = useState<any>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const load = () => { $.get<Profile[]>('/profiles').then(setProfiles).catch(() => {}); $.get<any[]>('/relationships').then(setList).catch(() => {}) }
  useEffect(() => { load() }, [])

  const create = async () => {
    if (!a || !b) { setError('请选择双方档案'); return }
    if (a === b) { setError('两方不能是同一档案'); return }
    setBusy(true); setError('')
    try {
      const r: any = await $.post('/relationships', { title: title.trim() || '合盘', relation_type: relType, engine_type: engine, self_profile_id: a, partner_profile_id: b, partner_consent_granted: true })
      setDetail({ id: r.id, engine_type: engine, analysis: r.analysis }); load()
    } catch (e: any) { setError(e?.message || '合盘失败') }
    finally { setBusy(false) }
  }

  const open = async (id: string) => { try { setDetail(await $.get(`/relationships/${id}`)) } catch { /* */ } }

  const renderAnalysis = (d: any) => {
    const an = d.analysis || {}
    const pa = an.party_a, pb = an.party_b
    return <div className="deep-body">
      <h4>双方命盘</h4>
      <p>{an.engine_type === 'bazi'
        ? `A：${pa?.day_master}日主 · ${(pa?.pillars || []).join(' ')}；B：${pb?.day_master}日主 · ${(pb?.pillars || []).join(' ')}`
        : `A：太阳${pa?.sun} 月亮${pa?.moon} 上升${pa?.ascendant}；B：太阳${pb?.sun} 月亮${pb?.moon} 上升${pb?.ascendant}`}</p>
      <div className="deep-topics">{(an.relationship_dimensions || []).map((x: any) => <span key={x.name} className="tag">{x.name}：{typeof x.value === 'object' ? Object.entries(x.value).map(([k, v]) => `${k}${v}`).join(' ') : x.value}</span>)}</div>
      {an.note && <p className="muted">{an.note}</p>}
    </div>
  }

  return <div className="engine-page">
    <h3>关系合盘</h3>
    {profiles.length < 2 && <p className="muted">合盘需要两个档案。先去建档添加对方。<button className="linklike" onClick={onProfiles}>去建档</button></p>}
    <div className="form-row">
      <label>本人<select value={a} onChange={e => setA(e.target.value)}><option value="">请选择</option>{profiles.map(p => <option key={p.id} value={p.id}>{p.display_name}</option>)}</select></label>
      <label>对方<select value={b} onChange={e => setB(e.target.value)}><option value="">请选择</option>{profiles.map(p => <option key={p.id} value={p.id}>{p.display_name}</option>)}</select></label>
      <label>关系<select value={relType} onChange={e => setRelType(e.target.value)}><option value="love">恋爱</option><option value="marriage">婚姻</option><option value="friend">朋友</option><option value="business">合作</option></select></label>
      <label>体系<select value={engine} onChange={e => setEngine(e.target.value)}><option value="bazi">八字</option><option value="astrology">占星</option></select></label>
    </div>
    <div className="form-row">
      <label style={{ flex: 2 }}>标题<input value={title} onChange={e => setTitle(e.target.value)} placeholder="如：和他看看"/></label>
      <button className="btn solid" onClick={create} disabled={busy || profiles.length < 2}><Heart size={16}/>{busy ? '合盘中…' : '开始合盘'}</button>
    </div>
    {error && <p role="alert">{error}</p>}
    {detail && renderAnalysis(detail)}
    {list.length > 0 && <>
      <h4>历史合盘</h4>
      <div className="order-list">
        {list.map(r => <div key={r.id} className="order-item" onClick={() => open(r.id)} style={{ cursor: 'pointer' }}>
          <div className="order-info"><b>{r.title}</b><span>{r.relation_type} · {r.engine_type} · {String(r.created_at).slice(0, 10)}</span></div>
        </div>)}
      </div>
    </>}
  </div>
}