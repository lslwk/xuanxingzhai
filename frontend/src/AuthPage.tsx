import { useState } from 'react'
import { api, save, isGuest, TOKEN_KEY } from './api'

export function AuthPage({ onDone }: { onDone: () => void }) {
  const [mode, setMode] = useState<'login' | 'register'>(isGuest() ? 'register' : 'login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [inviteCode, setInviteCode] = useState('')
  const [agree, setAgree] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setBusy(true); setError('')
    try {
      const payload: any = { email, password }
      if (mode === 'register') {
        payload.accept_privacy_policy = agree
        payload.guest_token = localStorage.getItem(TOKEN_KEY)
        if (inviteCode.trim()) payload.invite_code = inviteCode.trim()
      }
      const res = await api.post(`/auth/${mode}`, payload)
      save(res.data)
      onDone()
    } catch (err: any) {
      setError(err?.response?.data?.message || err?.message || '操作失败')
    } finally { setBusy(false) }
  }

  return <div className="engine-page">
    <h3>{mode === 'login' ? '登录' : '注册'}</h3>
    <p className="muted" style={{ marginTop: 0 }}>
      {mode === 'register' ? '注册后游客阶段的档案与命盘会自动保留。深度报告、AI 命理师与会员需注册后使用。' : '登录以继续使用深度报告与会员权益。'}
    </p>
    <form onSubmit={submit} className="profile-form">
      <div className="form-row">
        <label>邮箱<input type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="you@example.com" required/></label>
        <label>密码<input type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="至少 8 位" minLength={8} required/></label>
      </div>
      {mode === 'register' && <div className="form-row"><label>邀请码（选填）<input value={inviteCode} onChange={e => setInviteCode(e.target.value)} placeholder="好友的邀请码，双方得次数" maxLength={16}/></label></div>}
      {mode === 'register' && <label className="agree"><input type="checkbox" checked={agree} onChange={e => setAgree(e.target.checked)}/> 我已阅读并同意隐私政策，知悉出生资料仅用于授权的命理计算。</label>}
      {error && <p role="alert">{error}</p>}
      <button className="btn solid" type="submit" disabled={busy || (mode === 'register' && !agree)} style={{ width: 'auto', padding: '0 22px' }}>
        {busy ? '处理中…' : mode === 'login' ? '登录' : '注册并继续'}
      </button>
    </form>
    <p className="muted">
      {mode === 'login' ? '还没有账号？' : '已有账号？'}
      <button className="linklike" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError('') }}>
        {mode === 'login' ? '立即注册' : '返回登录'}
      </button>
    </p>
  </div>
}