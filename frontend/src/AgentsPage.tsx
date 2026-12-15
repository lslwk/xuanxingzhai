import { useEffect, useRef, useState } from 'react'
import { Send } from 'lucide-react'
import { $, isGuest } from './api'
import { PayInline } from './PayInline'

type Agent = { code: string; name: string; summary: string }
type Profile = { id: string; display_name: string }
type Msg = { role: string; content: string }

export function AgentsPage({ onAuth }: { onAuth: () => void }) {
  const [agents, setAgents] = useState<Agent[]>([])
  const [profiles, setProfiles] = useState<Profile[]>([])
  const [agent, setAgent] = useState<Agent | null>(null)
  const [pid, setPid] = useState('')
  const [sid, setSid] = useState('')
  const [msgs, setMsgs] = useState<Msg[]>([])
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [needPay, setNeedPay] = useState(false)
  const endRef = useRef<HTMLDivElement>(null)

  useEffect(() => { $.get<Agent[]>('/agents').then(setAgents).catch(() => {}); $.get<Profile[]>('/profiles').then(setProfiles).catch(() => {}) }, [])
  useEffect(() => { endRef.current?.scrollIntoView({ block: 'nearest' }) }, [msgs])

  const start = async (a: Agent) => {
    setAgent(a); setError(''); setMsgs([]); setSid(''); setNeedPay(false)
    try {
      const s: any = await $.post('/agents/sessions', { agent_code: a.code, profile_id: pid || null, engine_type: pid ? 'bazi' : null, topic: 'general' })
      setSid(s.id)
      setMsgs([{ role: 'assistant', content: `你好，我是${a.name}。${a.summary}。可以问我关于命盘的问题，或聊聊当下的困惑。` }])
    } catch (e: any) { setError(e?.message || '创建会话失败') }
  }

  const send = async () => {
    if (!input.trim() || !sid) return
    const text = input.trim(); setInput(''); setBusy(true); setError(''); setNeedPay(false)
    setMsgs(m => [...m, { role: 'user', content: text }])
    try { const d: any = await $.post(`/agents/sessions/${sid}/messages`, { content: text }); setMsgs(m => [...m, { role: 'assistant', content: d.content }]) }
    catch (e: any) { if (e?.status === 402) setNeedPay(true); if (e?.status === 401 || e?.status === 403) onAuth(); else setError(e?.message || '发送失败') }
    finally { setBusy(false) }
  }

  return <div className="engine-page">
    <h3>AI 命理师</h3>
    {isGuest() && <p className="muted">对话需注册（游客档案会自动保留）。<button className="linklike" onClick={onAuth}>注册 / 登录</button></p>}
    <div className="form-row">
      <label>关联档案（可选）<select value={pid} onChange={e => setPid(e.target.value)}><option value="">不关联</option>{profiles.map(p => <option key={p.id} value={p.id}>{p.display_name}</option>)}</select></label>
    </div>
    <div className="agent-tabs">
      {agents.map(a => <button key={a.code} className={agent?.code === a.code ? 'active' : ''} onClick={() => start(a)}>{a.name}</button>)}
    </div>
    {agent && <div className="chat-box">
      <div className="chat-log">
        {msgs.map((m, i) => <div key={i} className={`chat-msg ${m.role}`}>{m.content}</div>)}
        {busy && <div className="chat-msg assistant">正在思考…</div>}
        <div ref={endRef}/>
      </div>
      {needPay && <PayInline onAuth={onAuth} onUnlocked={() => setNeedPay(false)}/>}
      {error && <p role="alert">{error}</p>}
      <div className="chat-input">
        <input value={input} onChange={e => setInput(e.target.value)} onKeyDown={e => e.key === 'Enter' && send()} placeholder="输入你的问题…"/>
        <button className="btn solid" onClick={send} disabled={busy || !input.trim()}><Send size={15}/>发送</button>
      </div>
    </div>}
  </div>
}