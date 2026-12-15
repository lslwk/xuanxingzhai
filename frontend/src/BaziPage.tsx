import { useEffect, useState } from 'react'
import { Sun, LockKeyhole } from 'lucide-react'
import { $ } from './api'
import { buildBaziLife } from './lifeReading'
import type { Birth } from './reading'

type Profile = { id: string; display_name: string; birth_data: any }

export function BaziPage({ birth, close, upgrade, openProfiles }: { birth: Birth | null; close: () => void; upgrade?: (engine: string, profileId: string) => void; openProfiles?: () => void }) {
  const [profiles, setProfiles] = useState<Profile[]>([])
  const [pid, setPid] = useState('')
  const [result, setResult] = useState<any>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    $.get<Profile[]>('/profiles').then(setProfiles).catch(() => {})
  }, [])

  const calc = async () => {
    if (!pid) return
    setBusy(true); setError(''); setResult(null)
    try { setResult(await $.post('/calc/bazi', { profile_id: pid })) }
    catch (e: any) { setError(e?.message || '排盘失败') }
    finally { setBusy(false) }
  }

  const r = result?.result
  const strength = r?.strength
  const pattern = r?.pattern
  const yong = r?.yong_shen

  return <div className="engine-page">
    <h3>八字排盘</h3>
    <div className="form-row">
      <label>选择档案
        <select value={pid} onChange={e => setPid(e.target.value)}>
          <option value="">请选择</option>
          {profiles.map(p => <option key={p.id} value={p.id}>{p.display_name}</option>)}
        </select>
      </label>
      <button className="btn solid" onClick={calc} disabled={!pid || busy}>
        <Sun size={16}/>{busy ? '排盘中…' : '开始排盘'}
      </button>
      {openProfiles && <button className="btn outline" onClick={openProfiles} style={{ width: 'auto', padding: '0 14px' }}>新建档案</button>}
    </div>
    {profiles.length === 0 && <p className="muted">还没有档案。点「新建档案」填写出生资料后即可排盘。</p>}
    {error && <p role="alert">{error}</p>}
    {r && <>
      <div className="pillars-grid">
        {(['year','month','day','hour'] as const).map(k => {
          const p = r.pillars[k]
          if (!p) return null
          return <div key={k} className="pillar-card">
            <span className="pillar-label">{{year:'年柱',month:'月柱',day:'日柱',hour:'时柱'}[k]}</span>
            <span className="pillar-gz">{p.gan_zhi}</span>
            <span className="pillar-meta">藏干 {p.hidden_stems?.join('·')} · {p.na_yin}</span>
            {p.xun_kong && <span className="pillar-meta">旬空 {p.xun_kong}</span>}
          </div>
        })}
      </div>
      {strength && pattern && yong && <div className="conclusion-grid">
        <div className="conclusion-item">
          <span className="conclusion-label">格局</span>
          <span className="conclusion-value gold">{pattern.name}</span>
          <span className="conclusion-basis">{pattern.basis}</span>
        </div>
        <div className="conclusion-item">
          <span className="conclusion-label">身强弱</span>
          <span className="conclusion-value">{strength.label}{strength.extreme_candidate && ` · ${strength.extreme_candidate}候选`}</span>
          <span className="conclusion-basis">同党 {strength.self_side_percentage}%</span>
        </div>
        <div className="conclusion-item">
          <span className="conclusion-label">喜用神</span>
          <span className="conclusion-value">{yong.favorable?.map((f: any) => `${f.role}${f.element}`).join('、')}</span>
          <span className="conclusion-basis">{yong.note}</span>
        </div>
        <div className="conclusion-item">
          <span className="conclusion-label">忌神</span>
          <span className="conclusion-value">{yong.unfavorable?.map((f: any) => `${f.role}${f.element}`).join('、')}</span>
        </div>
      </div>}
      {r.five_elements?.percentages && <div className="element-bars">
        {Object.entries(r.five_elements.percentages).map(([el, pct]: [string, any]) => (
          <div key={el} className="ebar">
            <span>{el}</span>
            <div className="ebar-track"><div className="ebar-fill" style={{width:`${pct}%`}}/></div>
            <span>{pct}%</span>
          </div>
        ))}
      </div>}
      {r.shen_sha?.length > 0 && <div className="shensha-list">
        {r.shen_sha.map((s: any, i: number) => (
          <span key={i} className={`tag tag-${s.nature === '吉' ? 'green' : s.nature === '凶' ? 'grey' : 'gold'}`}>
            {s.nature} {s.name}
          </span>
        ))}
      </div>}
      {r.san_yuan && <div className="sanyuan">
        命宫 {r.san_yuan.ming_gong?.gan_zhi} · 胎元 {r.san_yuan.tai_yuan?.gan_zhi} · 身宫 {r.san_yuan.shen_gong?.gan_zhi}
      </div>}
      {r.luck_cycles?.da_yun?.length > 0 && <div className="luck-row">
        <span className="luck-label">大运</span>
        {r.luck_cycles.da_yun.slice(0, 8).map((d: any) => (
          <span key={d.sequence} className="luck-badge">{d.gan_zhi} {d.start_year}</span>
        ))}
      </div>}
      {r.luck_cycles?.liu_nian?.length > 0 && <div className="luck-row">
        <span className="luck-label">流年</span>
        {r.luck_cycles.liu_nian.slice(0, 6).map((d: any) => (
          <span key={d.year} className="luck-badge">{d.year} {d.gan_zhi}</span>
        ))}
      </div>}
      {r.luck_cycles?.liu_yue?.length > 0 && <div className="luck-row">
        <span className="luck-label">流月</span>
        {r.luck_cycles.liu_yue.map((m: any) => (
          <span key={m.sequence} className="luck-badge">{m.gan_zhi}</span>
        ))}
      </div>}
      <div className="life-section">
        <h4>生活解读</h4>
        {buildBaziLife(r).map(b => (
          <div key={b.title} className="life-block">
            <span className="life-title">{b.title}</span>
            <p>{b.text}</p>
          </div>
        ))}
        <div className="upgrade-hook">
          <LockKeyhole size={15}/>
          <span>以上为命盘结构的生活化解读。具体到年份、月份的节点与化解建议，见深度报告。</span>
          {upgrade && <button className="btn outline" onClick={() => upgrade('bazi', pid)}>解锁深度解读</button>}
        </div>
      </div>
      <p className="muted">{r.rule_version && `规则版本 ${r.rule_version.replace(/^bazi-/i, '')}`} · 排盘由规则引擎执行，AI 不参与计算</p>
    </>}
  </div>
}