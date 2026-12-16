import { useEffect, useState } from 'react'
import { Share2, Sparkles } from 'lucide-react'
import { $ } from './api'

export function KaPage() {
  const [card, setCard] = useState<any>(null)
  const [flipped, setFlipped] = useState(false)
  const [msg, setMsg] = useState('')

  useEffect(() => {
    $.get<any>('/divination/ka').then(c => { setCard(c); setTimeout(() => setFlipped(true), 900) }).catch((e: any) => setMsg(e?.message || '加载失败'))
  }, [])

  const share = async () => {
    if (!card) return
    try { await navigator.clipboard.writeText(`${card.share_text} ${location.origin}`); setMsg('分享文案已复制，去粘贴给朋友吧') }
    catch { setMsg('复制失败，可手动截图分享') }
  }

  if (!card) return <div className="engine-page"><h3>每日灵签</h3><p className="muted">{msg || '正在抽签…'}</p></div>

  return <div className="engine-page">
    <h3>每日灵签</h3>
    <p className="muted" style={{ marginTop: 0 }}>每天一签，静心一观。签文只作情绪梳理与自我关照，不作预测。{card.next_reset}。</p>
    <div className="ka-stage">
      <div className={`flip-card ka-card ${flipped ? 'flipped' : ''}`}>
        <div className="flip-inner">
          <div className="flip-face flip-back">
            <svg viewBox="0 0 100 160" className="back-art" aria-hidden="true">
              <circle cx="50" cy="80" r="34" fill="none" stroke="currentColor" strokeWidth="1"/>
              <circle cx="50" cy="80" r="26" fill="none" stroke="currentColor" strokeWidth=".6" strokeDasharray="2 3"/>
              <path d="M50 46a34 34 0 0 0 0 68 17 17 0 0 1 0-34 17 17 0 0 0 0-34" fill="currentColor" opacity=".8"/>
              <circle cx="50" cy="63" r="4" fill="#0a1626"/><circle cx="50" cy="97" r="4" fill="currentColor"/>
            </svg>
          </div>
          <div className="flip-face flip-front ka-front">
            <div className="ka-head"><span className="ka-no">第 {card.index} 签</span><span className="tag">{card.level}</span></div>
            <div className="ka-title">{card.title}</div>
            <div className="ka-poem">{card.poem.map((line: string, i: number) => <span key={i}>{line}</span>)}</div>
            <div className="ka-divider"/>
            <p className="ka-reading">{card.reading}</p>
            <div className="ka-meta"><span>宜：{card.suit}</span><span>忌：{card.avoid}</span></div>
          </div>
        </div>
      </div>
    </div>
    <div className="ka-actions">
      <button className="btn solid" onClick={share}><Share2 size={15}/>分享今日签</button>
      <span className="muted"><Sparkles size={13}/> 明日零点可再抽</span>
    </div>
    {msg && <p className="muted">{msg}</p>}
    <p className="muted">灵签为原创文字，仅供娱乐与自我关照，不构成任何决策依据。</p>
  </div>
}