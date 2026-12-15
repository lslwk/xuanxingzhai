import { useEffect, useState } from 'react'
import { Globe, LockKeyhole } from 'lucide-react'
import { $ } from './api'
import { buildAstroLife } from './lifeReading'

type Profile = { id: string; display_name: string; birth_data: any }

const SIGNS = ['白羊','金牛','双子','巨蟹','狮子','处女','天秤','天蝎','射手','摩羯','水瓶','双鱼']

export function AstroPage({ upgrade, openProfiles }: { upgrade?: (engine: string, profileId: string) => void; openProfiles?: () => void } = {}) {
  const [profiles, setProfiles] = useState<Profile[]>([])
  const [pid, setPid] = useState('')
  const [house, setHouse] = useState('porphyry')
  const [result, setResult] = useState<any>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    $.get<Profile[]>('/profiles').then(setProfiles).catch(() => {})
  }, [])

  const calc = async () => {
    if (!pid) return
    setBusy(true); setError(''); setResult(null)
    try { setResult(await $.post('/calc/astrology', { profile_id: pid, house_system: house })) }
    catch (e: any) { setError(e?.message || '排盘失败') }
    finally { setBusy(false) }
  }

  const r = result?.result
  return <div className="engine-page">
    <h3>占星排盘</h3>
    <div className="form-row">
      <label>选择档案
        <select value={pid} onChange={e => setPid(e.target.value)}>
          <option value="">请选择</option>
          {profiles.map(p => <option key={p.id} value={p.id}>{p.display_name}</option>)}
        </select>
      </label>
      <label>宫位制
        <select value={house} onChange={e => setHouse(e.target.value)}>
          <option value="porphyry">波菲里分宫制</option>
          <option value="equal">等宫制</option>
          <option value="whole_sign">整宫制</option>
        </select>
      </label>
      <button className="btn solid" onClick={calc} disabled={!pid || busy}>
        <Globe size={16}/>{busy ? '排盘中…' : '开始排盘'}
      </button>
      {openProfiles && <button className="btn outline" onClick={openProfiles} style={{ width: 'auto', padding: '0 14px' }}>新建档案</button>}
    </div>
    {profiles.length === 0 && <p className="muted">还没有档案。点「新建档案」填写出生资料后即可排盘。</p>}
    {error && <p role="alert">{error}</p>}
    {r && <>
      <div className="three-keys">
        <span>太阳 <b>{r.sun_sign}座</b></span>
        <span>月亮 <b>{r.moon_sign}座</b></span>
        <span>上升 <b>{r.ascendant_sign}座</b></span>
        <span>中天 <b>{r.midheaven_sign}座</b></span>
      </div>
      <AstroWheel result={r}/>
      <div className="planet-grid">
        {r.planets?.map((p: any) => (
          <div key={p.body} className="planet-card">
            <span className="planet-name">{p.name_cn}</span>
            <span className="planet-sign">{p.sign} {p.sign_degree?.toFixed(1)}°</span>
            <span className="planet-house">第{p.house}宫 {p.is_retrograde ? '逆行' : '顺行'}</span>
          </div>
        ))}
      </div>
      {r.distributions && <div className="dist-grid">
        {['elements','modalities'].map(k => {
          const d = r.distributions[k]
          const dom = k === 'elements' ? r.distributions.dominant_element : r.distributions.dominant_modality
          return <div key={k} className="dist-chart">
            <span className="dist-title">{{elements:'元素',modalities:'模式'}[k]}</span>
            {Object.entries(d).map(([key, val]: [string, any]) => (
              <div key={key} className={`ebar ${key===dom?'dominant':''}`}>
                <span>{key}</span>
                <div className="ebar-track"><div className="ebar-fill" style={{width:`${val.percentage}%`}}/></div>
                <span>{val.count} 颗</span>
              </div>
            ))}
          </div>
        })}
      </div>}
      {r.aspects?.length > 0 && <div className="aspect-list">
        <span className="aspect-label">主要相位</span>
        {r.aspects.slice(0, 8).map((a: any, i: number) => (
          <span key={i} className="aspect-item">{a.body_a_name} {a.aspect_name} {a.body_b_name}（{a.orb}°）</span>
        ))}
      </div>}
      <div className="life-section">
        <h4>生活解读</h4>
        {buildAstroLife(r).map(b => (
          <div key={b.title} className="life-block">
            <span className="life-title">{b.title}</span>
            <p>{b.text}</p>
          </div>
        ))}
        <div className="upgrade-hook">
          <LockKeyhole size={15}/>
          <span>以上为星盘结构的生活化解读。行运触发、具体年份与关系合盘，见深度报告。</span>
          {upgrade && <button className="btn outline" onClick={() => upgrade('astrology', pid)}>解锁深度解读</button>}
        </div>
      </div>
    </>}
  </div>
}

const SIGN_LIST = ['白羊','金牛','双子','巨蟹','狮子','处女','天秤','天蝎','射手','摩羯','水瓶','双鱼']

function AstroWheel({ result }: { result: any }) {
  if (!result?.planets?.length) return null
  const asc = Number(result.ascendant_longitude ?? result.houses?.[0]?.cusp_longitude ?? 0)
  const pt = (lon: number, rad: number): [number, number] => {
    const th = (180 - (lon - asc)) * Math.PI / 180
    return [rad * Math.cos(th), rad * Math.sin(th)]
  }
  const R = 150
  const signAt = (n: number) => SIGN_LIST[(Math.floor(((n % 360) + 360) % 360 / 30)) % 12]
  return <svg viewBox="-170 -170 340 340" className="astro-wheel" role="img" aria-label="本命星盘">
    <circle r={R} fill="none" stroke="#c9a56755"/>
    <circle r={R - 18} fill="none" stroke="#c9a56733"/>
    <circle r={70} fill="none" stroke="#c9a56722"/>
    {Array.from({ length: 12 }, (_, i) => {
      const [x, y] = pt(asc + i * 30, R)
      const [x2, y2] = pt(asc + i * 30, 40)
      return <line key={i} x1={x2} y1={y2} x2={x} y2={y} stroke="#c9a56733" strokeWidth=".8"/>
    })}
    {SIGN_LIST.map((s, i) => {
      const [x, y] = pt(asc + i * 30 + 15, R - 9)
      return <text key={s} x={x} y={y} fontSize="9" fill="#9aaabd" textAnchor="middle" dominantBaseline="middle">{s}</text>
    })}
    {(result.houses || []).map((h: any, i: number) => {
      const [x, y] = pt(Number(h.cusp_longitude), R)
      const [x2, y2] = pt(Number(h.cusp_longitude), R - 18)
      return <line key={i} x1={x2} y1={y2} x2={x} y2={y} stroke="#c9a56788" strokeWidth="1.2"/>
    })}
    {(result.planets || []).map((p: any) => {
      const [x, y] = pt(Number(p.longitude), 108)
      return <g key={p.body}>
        <circle cx={x} cy={y} r="2.6" fill="#f1d293"/>
        <text x={x} y={y - 8} fontSize="9" fill="#f3dfae" textAnchor="middle">{p.name_cn}</text>
        <text x={x} y={y + 12} fontSize="8" fill="#9aaabd" textAnchor="middle">{p.sign}</text>
      </g>
    })}
  </svg>
}