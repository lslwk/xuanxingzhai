import { useEffect, useState } from 'react'
import { ScrollText } from 'lucide-react'
import { $ } from './api'

const ENG: Record<string, string> = { bazi: '八字', ziwei: '紫微', astrology: '占星', tarot: '塔罗', relationship: '合盘' }
const ST: Record<string, string> = { generating: '生成中', ready: '已完成', failed: '失败' }

export function ReportsPage({ onAuth }: { onAuth: () => void }) {
  const [list, setList] = useState<any[]>([])
  const [detail, setDetail] = useState<any>(null)
  const [error, setError] = useState('')
  const [needAuth, setNeedAuth] = useState(false)

  const load = () => $.get<any[]>('/reports').then(setList).catch((e: any) => {
    if (e?.status === 401 || e?.status === 403) setNeedAuth(true)
    else setError(e?.message || '')
  })
  useEffect(() => { load() }, [])

  const open = async (id: string) => { try { setDetail(await $.get(`/reports/${id}`)) } catch (e: any) { setError(e?.message || '读取失败') } }

  const body = detail?.content_json?.sections?.[0]?.body || ''
  const topics = detail?.content_json?.topics || []

  return <div className="engine-page">
    <h3>报告中心</h3>
    {needAuth && <p className="muted">报告中心需注册后查看，游客档案会自动保留。<button className="linklike" onClick={onAuth}>注册 / 登录</button></p>}
    {error && <p role="alert">{error}</p>}
    {list.length === 0 && !error && <p className="empty">还没有报告。在八字/占星/紫微点「解锁深度解读」生成后可在这里回看。</p>}
    {list.length > 0 && <div className="order-list">
      {list.map(r => <div key={r.id} className="order-item" onClick={() => open(r.id)} style={{ cursor: 'pointer' }}>
        <div className="order-info"><b>{r.title}</b><span>{ENG[r.engine_type] || r.engine_type} · {String(r.created_at).slice(0, 16).replace('T', ' ')}</span></div>
        <span className={`tag ${r.status === 'ready' ? 'tag-green' : 'tag-grey'}`}>{ST[r.status] || r.status}</span>
      </div>)}
    </div>}
    {detail && <div className="deep-report">
      <h4><ScrollText size={15}/> {detail.title}</h4>
      {topics.length > 0 && <div className="deep-topics">{topics.map((t: any) => <span key={t.key} className="tag">{t.title}</span>)}</div>}
      <div className="deep-body">
        {body.split('\n').map((line: string, i: number) => {
          if (line.startsWith('### ')) return <h4 key={i}>{line.slice(4)}</h4>
          if (line.startsWith('## ')) return <h3 key={i}>{line.slice(3)}</h3>
          if (line.startsWith('- ')) return <p key={i} className="deep-li">{line.slice(2)}</p>
          if (!line.trim()) return null
          return <p key={i}>{line}</p>
        })}
      </div>
    </div>}
  </div>
}