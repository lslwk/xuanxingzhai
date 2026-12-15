import { useEffect, useRef, useState } from 'react'
import { Sparkles, RotateCcw } from 'lucide-react'
import { $ } from './api'

const spreads = [
  { code: 'single', name: '单张指引', count: 1 },
  { code: 'three', name: '三张牌阵', count: 3 },
  { code: 'love', name: '爱情关系', count: 5 },
  { code: 'career', name: '事业发展', count: 4 },
  { code: 'celtic_cross', name: '凯尔特十字', count: 10 },
]

type Phase = 'idle' | 'shuffle' | 'reveal' | 'done'

const SPARKS = Array.from({ length: 14 }, (_, i) => ({
  left: (i * 61) % 100, top: (i * 37) % 100, delay: (i * 0.35) % 3, size: 2 + (i % 3),
}))

export function TarotPage({ onUnlock, onProfiles }: { onUnlock?: (profileId: string) => void; onProfiles?: () => void } = {}) {
  const [spread, setSpread] = useState('three')
  const [question, setQuestion] = useState('')
  const [profiles, setProfiles] = useState<{ id: string; display_name: string }[]>([])
  const [pid, setPid] = useState('')
  const [draws, setDraws] = useState<any[]>([])
  const [spreadName, setSpreadName] = useState('')
  const [phase, setPhase] = useState<Phase>('idle')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const timers = useRef<number[]>([])

  useEffect(() => { $.get<any[]>('/profiles').then(l => { setProfiles(l); if (l.length) setPid(l[0].id) }).catch(() => {}) }, [])
  useEffect(() => () => timers.current.forEach(clearTimeout), [])

  const draw = async () => {
    timers.current.forEach(clearTimeout); timers.current = []
    setBusy(true); setError(''); setPhase('idle'); setDraws([])
    try {
      const res: any = await $.post('/calc/tarot', { spread_code: spread, question, topic: 'general', profile_id: pid || null })
      const d = res.result.draws || []
      setDraws(d); setSpreadName(res.result.spread?.name_cn || '')
      setPhase('shuffle')
      const revealAt = 1500
      const doneAt = revealAt + d.length * 260 + 900
      timers.current.push(window.setTimeout(() => setPhase('reveal'), revealAt))
      timers.current.push(window.setTimeout(() => setPhase('done'), doneAt))
    } catch (e: any) { setError(e?.message || '抽牌失败') }
    finally { setBusy(false) }
  }

  const animating = phase === 'shuffle' || phase === 'reveal'

  return <div className="engine-page">
    <h3>塔罗测算</h3>
    <div className="form-row">
      <label>关联档案
        <select value={pid} onChange={e => setPid(e.target.value)} disabled={animating}>
          <option value="">不关联</option>
          {profiles.map(p => <option key={p.id} value={p.id}>{p.display_name}</option>)}
        </select>
      </label>
      <label>牌阵
        <select value={spread} onChange={e => setSpread(e.target.value)} disabled={animating}>
          {spreads.map(s => <option key={s.code} value={s.code}>{s.name}（{s.count} 张）</option>)}
        </select>
      </label>
      <label>想问的问题
        <input value={question} onChange={e => setQuestion(e.target.value)} placeholder="例如：近期工作该如何安排？" disabled={animating} />
      </label>
      <button className="btn solid" onClick={draw} disabled={busy || animating}>
        <Sparkles size={16}/>{busy ? '问卜中…' : animating ? '揭牌中…' : '开始抽牌'}
      </button>
      {phase === 'done' && <button className="btn outline" onClick={draw}><RotateCcw size={15}/>再抽一次</button>}
    </div>
    {error && <p role="alert">{error}</p>}

    {draws.length > 0 && <div className={`tarot-stage phase-${phase}`}>
      <div className="tarot-aura" aria-hidden="true"/>
      {SPARKS.map((s, i) => <span key={i} className="tarot-spark" aria-hidden="true"
        style={{ left: `${s.left}%`, top: `${s.top}%`, width: s.size, height: s.size, animationDelay: `${s.delay}s` }}/>)}
      {phase === 'shuffle' && <div className="shuffle-hint">洗牌 · 凝神静气</div>}

      <div className="tarot-row">
        {draws.map((d, i) => (
          <div key={d.position_index}
            className={`flip-card ${phase !== 'shuffle' ? 'flipped' : ''} ${d.is_reversed ? 'reversed' : ''}`}
            style={{ transitionDelay: phase === 'shuffle' ? '0ms' : `${i * 260}ms`, ['--i' as any]: i }}>
            <div className="flip-inner">
              <div className="flip-face flip-back">
                <svg viewBox="0 0 100 160" className="back-art" aria-hidden="true">
                  <circle cx="50" cy="80" r="34" fill="none" stroke="currentColor" strokeWidth="1"/>
                  <circle cx="50" cy="80" r="26" fill="none" stroke="currentColor" strokeWidth=".6" strokeDasharray="2 3"/>
                  <path d="M50 46a34 34 0 0 0 0 68 17 17 0 0 1 0-34 17 17 0 0 0 0-34" fill="currentColor" opacity=".8"/>
                  <circle cx="50" cy="63" r="4" fill="#0a1626"/>
                  <circle cx="50" cy="97" r="4" fill="currentColor"/>
                  {[...Array(8)].map((_, k) => <path key={k} transform={`rotate(${k * 45} 50 80)`} d="M50 38l3 6-3 6-3-6z" fill="currentColor" opacity=".7"/>)}
                </svg>
              </div>
              <div className="flip-face flip-front">
                <div className="tarot-pos">
                  <span className="tarot-pos-name">{d.position_name || d.position}</span>
                  <span className={`tag ${d.is_reversed ? 'tag-grey' : 'tag-gold'}`}>{d.orientation}</span>
                </div>
                <div className="tarot-name">{d.card_name}</div>
                <div className="tarot-en">{d.card_name_en}</div>
                <div className="tarot-keywords">{d.keywords?.map((k: string) => <span key={k} className="tag tag-grey">{k}</span>)}</div>
                <p className="tarot-meaning">{d.meaning}</p>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>}

    {phase === 'done' && <>
      <div className="tarot-badges">
        <span className="tag">{spreadName}</span>
        <span className="tag tag-grey">服务端安全随机</span>
      </div>
      {onUnlock && <div className="upgrade-hook">
        <span>想看这次抽牌的完整解读？</span>
        {pid
          ? <button className="btn outline" onClick={() => onUnlock(pid)}>解锁深度解读</button>
          : <button className="btn outline" onClick={() => onProfiles?.()}>先关联档案</button>}
      </div>}
      {draws.some(d => d.position_meaning) && <div className="tarot-pos-meanings">
        {draws.filter(d => d.position_meaning).map(d => <p key={d.position_index}><b>{d.position_name || d.position}</b>：{d.position_meaning}</p>)}
      </div>}
      <p className="muted">塔罗用于娱乐与自我反思，不作决策依据。服务端安全随机数抽牌，落库后刷新不重抽。</p>
    </>}
  </div>
}