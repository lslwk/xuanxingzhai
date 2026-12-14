import { useEffect, useState } from 'react'
import { Plus, Trash2, UserRound } from 'lucide-react'
import { $ } from './api'

type Profile = { id: string; display_name: string; gender: string; birth_data: any }

const empty = { display_name: '', gender: 'male', birth_date: '', birth_time: '12:00', calendar_type: 'gregorian', birth_timezone: 'Asia/Shanghai', location_name: '' }

export function ProfilesPage({ onChanged }: { onChanged?: () => void }) {
  const [list, setList] = useState<Profile[]>([])
  const [form, setForm] = useState({ ...empty })
  const [show, setShow] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const load = () => $.get<Profile[]>('/profiles').then(setList).catch(() => {})
  useEffect(() => { load() }, [])

  const create = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!form.display_name.trim() || !form.birth_date) { setError('请填写称谓与出生日期'); return }
    setBusy(true); setError('')
    try {
      await $.post('/profiles', {
        display_name: form.display_name.trim(),
        gender: form.gender,
        birth_data: {
          birth_date: form.birth_date,
          birth_time: form.birth_time || null,
          calendar_type: form.calendar_type,
          birth_timezone: form.birth_timezone,
          location_name: form.location_name || null,
          time_accuracy: form.birth_time ? 'exact' : 'unknown',
        },
      })
      setForm({ ...empty }); setShow(false); load(); onChanged?.()
    } catch (err: any) { setError(err?.message || '创建失败') }
    finally { setBusy(false) }
  }

  return <div className="engine-page">
    <h3>我的档案</h3>
    <p className="muted" style={{ marginTop: 0 }}>档案是四个引擎共用的出生资料。免费可建 5 个，注册后更多。仅用于命理计算。</p>
    <button className="btn solid" style={{ width: 'auto', padding: '0 18px', marginBottom: 14 }} onClick={() => setShow(v => !v)}>
      <Plus size={16}/>{show ? '收起' : '新建档案'}
    </button>

    {show && <form onSubmit={create} className="profile-form">
      <div className="form-row">
        <label>称谓<input value={form.display_name} onChange={e => setForm({ ...form, display_name: e.target.value })} placeholder="如：本人 / 孩子" maxLength={20}/></label>
        <label>性别
          <select value={form.gender} onChange={e => setForm({ ...form, gender: e.target.value })}>
            <option value="male">男</option><option value="female">女</option><option value="unknown">未知</option>
          </select>
        </label>
      </div>
      <div className="form-row">
        <label>出生日期<input type="date" value={form.birth_date} onChange={e => setForm({ ...form, birth_date: e.target.value })}/></label>
        <label>出生时间<input type="time" value={form.birth_time} onChange={e => setForm({ ...form, birth_time: e.target.value })}/></label>
        <label>历法
          <select value={form.calendar_type} onChange={e => setForm({ ...form, calendar_type: e.target.value })}>
            <option value="gregorian">公历</option><option value="lunar">农历</option>
          </select>
        </label>
      </div>
      <div className="form-row">
        <label>时区
          <select value={form.birth_timezone} onChange={e => setForm({ ...form, birth_timezone: e.target.value })}>
            <option value="Asia/Shanghai">中国标准时间（UTC+8）</option>
            <option value="Asia/Tokyo">日本（UTC+9）</option>
            <option value="America/New_York">美东</option>
            <option value="America/Los_Angeles">美西</option>
            <option value="Europe/London">英国</option>
          </select>
        </label>
        <label>出生地（选填）<input value={form.location_name} onChange={e => setForm({ ...form, location_name: e.target.value })} placeholder="如：杭州"/></label>
      </div>
      {error && <p role="alert">{error}</p>}
      <button className="btn solid" type="submit" disabled={busy} style={{ width: 'auto', padding: '0 22px' }}>{busy ? '保存中…' : '保存档案'}</button>
    </form>}

    {list.length === 0 && !show && <p className="empty">还没有档案，点「新建档案」开始。</p>}
    <div className="profile-list">
      {list.map(p => (
        <div key={p.id} className="profile-item">
          <UserRound size={16}/>
          <div className="profile-info">
            <b>{p.display_name}</b>
            <span>{p.gender === 'female' ? '女' : p.gender === 'male' ? '男' : '未知'} · {p.birth_data?.birth_date} {p.birth_data?.birth_time || '时辰未知'}</span>
          </div>
          <button aria-label={`删除${p.display_name}`} onClick={async () => { await fetch(`/api/v1/profiles/${p.id}`, { method: 'DELETE', headers: { Authorization: `Bearer ${localStorage.getItem('zhiming_token')}` } }); load(); onChanged?.() }}><Trash2 size={16}/></button>
        </div>
      ))}
    </div>
  </div>
}