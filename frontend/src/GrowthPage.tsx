import { useEffect, useState } from 'react'
import { CalendarCheck, Gift, Copy } from 'lucide-react'
import { $, isGuest } from './api'

export function GrowthPage({ onAuth }: { onAuth: () => void }) {
  const [st, setSt] = useState<any>(null)
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState('')

  const load = () => $.get<any>('/growth/status').then(setSt).catch((e: any) => setMsg(e?.message || ''))
  useEffect(() => { load() }, [])

  const checkin = async () => {
    setBusy(true); setMsg('')
    try { const r: any = await $.post('/growth/checkin'); setMsg(r.already ? '今天已经签过啦' : `签到成功，连续 ${r.streak} 天，+${r.reward} 次`); await load() }
    catch (e: any) { if (e?.status === 401 || e?.status === 403) onAuth(); else setMsg(e?.message || '签到失败') }
    finally { setBusy(false) }
  }

  const copy = async () => {
    if (!st?.invite_code) return
    const text = `来玄星斋看看你的命盘，注册填邀请码 ${st.invite_code} 双方各得 AI 对话次数。${location.origin}`
    try { await navigator.clipboard.writeText(text); setMsg('邀请文案已复制') } catch { setMsg('复制失败，可手动记下邀请码') }
  }

  return <div className="engine-page">
    <h3>福利中心</h3>
    {isGuest() ? <p className="muted">签到与邀请需注册（游客档案会自动保留）。<button className="linklike" onClick={onAuth}>注册 / 登录</button></p> : <>
      <div className="growth-card">
        <div className="growth-row">
          <span className="growth-label"><CalendarCheck size={15}/> 每日签到</span>
          <span>连续 <b>{st?.streak ?? 0}</b> 天</span>
        </div>
        <button className="btn solid" disabled={busy || !st || st.checked_today} onClick={checkin} style={{ width: 'auto', padding: '0 20px' }}>
          {st?.checked_today ? '今日已签到' : busy ? '签到中…' : '签到 +1 次'}
        </button>
        <p className="muted">连续签到达 7 天额外奖励。AI 次数可用于命理师对话。</p>
      </div>

      <div className="growth-card">
        <div className="growth-row"><span className="growth-label"><Gift size={15}/> 邀请好友</span><span>已邀请 <b>{st?.invite_code ? (st?.invited_count ?? 0) : 0}</b> 人</span></div>
        <p className="muted">好友注册时填写你的邀请码，双方各得 AI 对话次数（你 +5、好友 +3）。</p>
        {st?.invite_code && <>
          <div className="invite-code">{st.invite_code}</div>
          <button className="btn outline" onClick={copy} style={{ width: 'auto', padding: '0 16px' }}><Copy size={14}/>复制邀请文案</button>
        </>}
      </div>
      <p className="muted">当前 AI 次数余额：<b>{st?.ai_credits ?? 0}</b> · 报告权益：<b>{st?.report_unlock ?? 0}</b></p>
    </>}
    {msg && <p className="muted">{msg}</p>}
  </div>
}