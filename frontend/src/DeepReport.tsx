import { useEffect, useState } from 'react'
import { ScrollText, LockKeyhole } from 'lucide-react'
import { $ } from './api'

const ENGINE_NAME: Record<string, string> = { bazi: '八字', ziwei: '紫微斗数', astrology: '西方占星', tarot: '塔罗' }

export function DeepReport({ engine, profileId, onAuth, nonce = 0 }: { engine: string; profileId: string; onAuth?: () => void; nonce?: number }) {
  const [state, setState] = useState<'loading' | 'ready' | 'error' | 'paywall' | 'auth'>('loading')
  const [report, setReport] = useState<any>(null)
  const [msg, setMsg] = useState('')

  useEffect(() => {
    let alive = true
    ;(async () => {
      setState('loading'); setMsg('')
      try {
        const created: any = await $.post('/reports', { profile_id: profileId, engine_type: engine })
        for (let i = 0; i < 40; i++) {
          const t: any = await $.get(`/reports/tasks/${created.task_id}`)
          if (t.status === 'succeeded') break
          if (t.status === 'failed') throw new Error(t.error || '生成失败')
          await new Promise(r => setTimeout(r, 600))
        }
        const rep: any = await $.get(`/reports/${created.report_id}`)
        if (!alive) return
        setReport(rep); setState('ready')
      } catch (e: any) {
        if (!alive) return
        if (e?.status === 402) { setState('paywall'); setMsg(e.message) }
        else if (e?.status === 401 || e?.status === 403) { setState('auth'); setMsg(e.message) }
        else { setState('error'); setMsg(e?.message || '生成失败') }
      }
    })()
    return () => { alive = false }
  }, [engine, profileId, nonce])

  if (state === 'loading') return <div className="engine-page"><h3>{ENGINE_NAME[engine]} · 深度解读</h3><p className="muted">正在基于命盘事实生成逐条解读…</p></div>
  if (state === 'auth') return <div className="engine-page"><h3>{ENGINE_NAME[engine]} · 深度解读</h3>
    <div className="upgrade-hook"><LockKeyhole size={15}/><span>深度解读需注册后使用，游客档案会自动保留。</span>
      {onAuth && <button className="btn outline" onClick={onAuth}>注册 / 登录</button>}</div></div>
  if (state === 'paywall') return <div className="engine-page"><h3>{ENGINE_NAME[engine]} · 深度解读</h3>
    <div className="upgrade-hook"><LockKeyhole size={15}/><span>{msg || '深度解读需要报告权益或会员。'}</span></div></div>
  if (state === 'error') return <div className="engine-page"><h3>{ENGINE_NAME[engine]} · 深度解读</h3><p role="alert">{msg}</p></div>

  const cj = report?.content_json || {}
  const topics = cj.topics || []
  const body = cj.sections?.[0]?.body || ''
  return <div className="engine-page deep-report">
    <h3><ScrollText size={18}/> {ENGINE_NAME[engine]} · 深度解读</h3>
    {topics.length > 0 && <div className="deep-topics">
      {topics.map((t: any) => <span key={t.key} className="tag">{t.title}</span>)}
    </div>}
    <div className="deep-body">
      {body.split('\n').map((line: string, i: number) => {
        if (line.startsWith('### ')) return <h4 key={i}>{line.slice(4)}</h4>
        if (line.startsWith('## ')) return <h3 key={i}>{line.slice(3)}</h3>
        if (line.startsWith('- ')) return <p key={i} className="deep-li">{line.slice(2)}</p>
        if (!line.trim()) return null
        return <p key={i}>{line}</p>
      })}
    </div>
    <p className="muted">生成方式：{cj.model_meta?.provider === 'rules' ? '规则化逐条解读' : 'AI 生成'} · 只复述计算事实，不构成确定性预测。</p>
  </div>
}