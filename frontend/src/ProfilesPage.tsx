import { useEffect, useState } from 'react'
import { Plus, Trash2, UserRound, Pencil, ChevronRight } from 'lucide-react'
import { $ } from './api'

type Profile = { id: string; display_name: string; gender: string; birth_data: any }
const ENG: Record<string, string> = { bazi: '八字', ziwei: '紫微', astrology: '占星', tarot: '塔罗' }
const empty = { display_name: '', gender: 'male', birth_date: '', birth_time: '12:00', calendar_type: 'gregorian', birth_timezone: 'Asia/Shanghai', location_name: '' }

function toForm(p: Profile) {
  const b = p.birth_data || {}
  return { display_name: p.display_name, gender: p.gender || 'male', birth_date: b.birth_date || '', birth_time: b.birth_time ? String(b.birth_time).slice(0, 5) : '12:00', calendar_type: b.calendar_type || 'gregorian', birth_timezone: b.birth_timezone || 'Asia/Shanghai', location_name: b.location_name || '' }
}

export function ProfilesPage() {
  const [list, setList] = useState<Profile[]>([])
  const [form, setForm] = useState<any>({ ...empty })
  const [mode, setMode] = useState<'list' | 'create' | 'edit' | 'view'>('list')
  const [editId, setEditId] = useState('')
  const [detail, setDetail] = useState<any>(null)
  const [charts, setCharts] = useState<any>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const load = () => $.get<Profile[]>('/profiles').then(setList).catch(() => {})
  useEffect(() => { load() }, [])

  const save = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!form.display_name.trim() || !form.birth_date) { setError('请填写称谓与出生日期'); return }
    setBusy(true); setError('')
    const payload = {
      display_name: form.display_name.trim(), gender: form.gender,
      birth_data: { birth_date: form.birth_date, birth_time: form.birth_time || null, calendar_type: form.calendar_type, birth_timezone: form.birth_timezone, location_name: form.location_name || null, time_accuracy: form.birth_time ? 'exact' : 'unknown' },
    }
    try {
      if (mode === 'edit') await $.put(`/profiles/${editId}`, payload)
      else await $.post('/profiles', payload)
      setForm({ ...empty }); setMode('list'); load()
    } catch (err: any) { setError(err?.message || '保存失败') }
    finally { setBusy(false) }
  }

  const del = async (id: string) => {
    await fetch(`/api/v1/profiles/${id}`, { method: 'DELETE', headers: { Authorization: `Bearer ${localStorage.getItem('zhiming_token')}` } })
    if (mode === 'view') setMode('list')
    load()
  }

  const view = async (p: Profile) => {
    setDetail(p); setCharts(null); setMode('view')
    try { setCharts(await $.get(`/profiles/${p.id}/charts`)) } catch { setCharts({}) }
  }

  const startEdit = (p: Profile) => { setForm(toForm(p)); setEditId(p.id); setMode('edit'); setError('') }

  return <div className="engine-page">
    <h3>我的档案</h3>

    {mode === 'view' && detail && <>
      <button className="linklike" onClick={() => setMode('list')} style={{ marginBottom: 10 }}>‹ 返回档案列表</button>
      <div className="deep-body">
        <h4>{detail.display_name} · {detail.gender === 'female' ? '女' : detail.gender === 'male' ? '男' : '未知'}</h4>
        <p>{detail.birth_data?.birth_date} {detail.birth_data?.birth_time ? String(detail.birth_data.birth_time).slice(0, 5) : '时辰未知'} · {detail.birth_data?.calendar_type === 'lunar' ? '农历' : '公历'} · {detail.birth_data?.birth_timezone}{detail.birth_data?.location_name ? ' · ' + detail.birth_data.location_name : ''}</p>
        <div className="account-actions" style={{ marginTop: 8 }}>
          <button className="btn outline" onClick={() => startEdit(detail)}><Pencil size={14}/>编辑</button>
          <button className="btn outline danger" onClick={() => del(detail.id)}><Trash2 size={14}/>删除</button>
        </div>
      </div>
      <h4>命盘历史</h4>
      {!charts ? <p className="muted">加载中…</p> : <div className="order-list">
        {(['bazi', 'ziwei', 'astrology', 'tarot'] as const).map(eng => (charts[eng] || []).map((c: any) => (
          <div key={eng + c.id} className="order-item">
            <div className="order-info"><b>{ENG[eng]} · {c.summary || c.question || '—'}</b><span>{String(c.calculated_at).slice(0, 16).replace('T', ' ')} · 规则 {(c.rule_version || '').replace(/^[a-z]+-(iztro-)?/i, '')}</span></div>
            {c.is_current === false && <span className="tag tag-grey">历史</span>}
            {c.is_current !== false && <span className="tag tag-green">当前</span>}
          </div>
        )))}
        {charts && ['bazi', 'ziwei', 'astrology', 'tarot'].every(e => !(charts[e] || []).length) && <p className="empty">还没有命盘，去排盘吧</p>}
      </div>}
    </>}

    {(mode === 'create' || mode === 'edit') && <form onSubmit={save} className="profile-form">
      <div className="form-row">
        <label>称谓<input value={form.display_name} onChange={e => setForm({ ...form, display_name: e.target.value })} maxLength={20}/></label>
        <label>性别<select value={form.gender} onChange={e => setForm({ ...form, gender: e.target.value })}><option value="male">男</option><option value="female">女</option><option value="unknown">未知</option></select></label>
      </div>
      <div className="form-row">
        <label>出生日期<input type="date" value={form.birth_date} onChange={e => setForm({ ...form, birth_date: e.target.value })}/></label>
        <label>出生时间<input type="time" value={form.birth_time} onChange={e => setForm({ ...form, birth_time: e.target.value })}/></label>
        <label>历法<select value={form.calendar_type} onChange={e => setForm({ ...form, calendar_type: e.target.value })}><option value="gregorian">公历</option><option value="lunar">农历</option></select></label>
      </div>
      <div className="form-row">
        <label>时区<select value={form.birth_timezone} onChange={e => setForm({ ...form, birth_timezone: e.target.value })}><option value="Asia/Shanghai">中国（UTC+8）</option><option value="Asia/Tokyo">日本（UTC+9）</option><option value="America/New_York">美东</option><option value="America/Los_Angeles">美西</option><option value="Europe/London">英国</option></select></label>
        <label>出生地（选填）<input value={form.location_name} onChange={e => setForm({ ...form, location_name: e.target.value })} placeholder="如：杭州"/></label>
      </div>
      {error && <p role="alert">{error}</p>}
      <div className="account-actions">
        <button className="btn solid" type="submit" disabled={busy}>{busy ? '保存中…' : '保存档案'}</button>
        <button className="btn outline" type="button" onClick={() => { setMode('list'); setError('') }}>取消</button>
      </div>
    </form>}

    {mode === 'list' && <>
      <button className="btn solid" style={{ width: 'auto', padding: '0 18px', marginBottom: 14 }} onClick={() => { setForm({ ...empty }); setMode('create'); setError('') }}><Plus size={16}/>新建档案</button>
      {list.length === 0 ? <p className="empty">还没有档案，点「新建档案」开始。</p> : <div className="profile-list">
        {list.map(p => <div key={p.id} className="profile-item">
          <UserRound size={16}/>
          <div className="profile-info" onClick={() => view(p)} style={{ cursor: 'pointer' }}>
            <b>{p.display_name}</b>
            <span>{p.gender === 'female' ? '女' : p.gender === 'male' ? '男' : '未知'} · {p.birth_data?.birth_date} {p.birth_data?.birth_time ? String(p.birth_data.birth_time).slice(0, 5) : '时辰未知'}</span>
          </div>
          <button aria-label="编辑" onClick={() => startEdit(p)}><Pencil size={15}/></button>
          <button aria-label="删除" onClick={() => del(p.id)}><Trash2 size={15}/></button>
          <button aria-label="详情" onClick={() => view(p)}><ChevronRight size={16}/></button>
        </div>)}
      </div>}
    </>}
  </div>
}