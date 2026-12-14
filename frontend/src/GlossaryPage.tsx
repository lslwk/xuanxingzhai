import { useEffect, useMemo, useState } from 'react'
import { BookOpen } from 'lucide-react'
import { $ } from './api'

type Term = { category: string; name: string; summary: string; detail: string; source: string }

const CATS = [
  { code: '', label: '全部' },
  { code: 'ten_god', label: '十神' },
  { code: 'shen_sha', label: '神煞' },
  { code: 'pattern', label: '格局' },
  { code: 'element', label: '五行' },
  { code: 'ziwei_star', label: '紫微主星' },
  { code: 'ziwei_palace', label: '紫微十二宫' },
  { code: 'si_hua', label: '四化' },
  { code: 'planet', label: '占星行星' },
  { code: 'aspect', label: '占星相位' },
  { code: 'sign', label: '黄道星座' },
]

export function GlossaryPage() {
  const [terms, setTerms] = useState<Term[]>([])
  const [cat, setCat] = useState('')
  const [keyword, setKeyword] = useState('')
  const [busy, setBusy] = useState(true)

  useEffect(() => {
    $.get<Term[]>('/content/terms').then(setTerms).catch(() => {}).finally(() => setBusy(false))
  }, [])

  const visible = useMemo(() => {
    const kw = keyword.trim()
    return terms.filter(t =>
      (!cat || t.category === cat) &&
      (!kw || t.name.includes(kw) || t.summary.includes(kw) || t.detail.includes(kw)),
    )
  }, [terms, cat, keyword])

  return <div className="engine-page">
    <h3>术语释义</h3>
    <div className="glossary-controls">
      <input value={keyword} onChange={e => setKeyword(e.target.value)} placeholder="搜索术语…" />
      <div className="cat-tabs">
        {CATS.map(c => <button key={c.code} className={c.code === cat ? 'active' : ''} onClick={() => setCat(c.code)}>{c.label}</button>)}
      </div>
    </div>
    {busy && <p>加载中…</p>}
    {!busy && visible.length === 0 && <p className="empty">没有匹配的术语</p>}
    <div className="glossary-grid">
      {visible.map(t => (
        <div key={`${t.category}-${t.name}`} className="glossary-card">
          <div className="glossary-head">
            <span className="glossary-name"><BookOpen size={13}/> {t.name}</span>
            <span className="glossary-cat">{CATS.find(c => c.code === t.category)?.label}</span>
          </div>
          <div className="glossary-summary">{t.summary}</div>
          <div className="glossary-detail">{t.detail}</div>
          <div className="glossary-source">出处：{t.source}</div>
        </div>
      ))}
    </div>
  </div>
}