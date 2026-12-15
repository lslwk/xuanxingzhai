import { useEffect, useState } from 'react'
import { Download, Trash2, LogOut, Receipt } from 'lucide-react'
import { $, isGuest, logout, TOKEN_KEY } from './api'

const STATUS: Record<string, string> = { created: '待支付', pending_payment: '待支付', paid: '已支付', cancelled: '已取消', refunded: '已退款' }

export function AccountPage({ onAuth }: { onAuth: () => void }) {
  const [orders, setOrders] = useState<any[]>([])
  const [settings, setSettings] = useState<any>(null)
  const [tier, setTier] = useState('free')
  const [busy, setBusy] = useState('')
  const [msg, setMsg] = useState('')
  const [confirmDel, setConfirmDel] = useState(false)
  const guest = isGuest()

  const load = async () => {
    try {
      const os: any[] = await $.get('/commerce/orders'); setOrders(os)
      const m: any = await $.get('/account/settings'); setSettings(m)
      const mem: any = await $.get('/commerce/membership'); setTier(mem.tier || 'free')
    } catch { /* guest */ }
  }
  useEffect(() => { if (!guest) load() }, [])

  const saveSetting = async (patch: any) => {
    setSettings((s: any) => ({ ...s, ...patch }))
    await $.put('/account/settings', patch).catch(() => {})
  }

  const refund = async (o: any) => {
    setBusy(o.id); setMsg('')
    try { await $.post(`/commerce/refunds?order_id=${o.id}&reason=用户申请`); setMsg('退款申请已提交'); load() }
    catch (e: any) { setMsg(e?.message || '退款失败') }
    finally { setBusy('') }
  }

  const exportData = async () => {
    try {
      const data: any = await $.get('/account/export')
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
      const url = URL.createObjectURL(blob); const a = document.createElement('a')
      a.href = url; a.download = `xuanxingzhai-export-${Date.now()}.json`; a.click(); URL.revokeObjectURL(url)
    } catch (e: any) { setMsg(e?.message || '导出失败') }
  }

  const del = async () => {
    setBusy('del')
    try { await $.post('/account/delete'); localStorage.removeItem(TOKEN_KEY); window.location.reload() }
    catch (e: any) { setMsg(e?.message || '注销失败'); setBusy('') }
  }

  if (guest) return <div className="engine-page"><h3>我的账户</h3>
    <p className="muted">登录后可查看订单、设置、导出与注销数据。</p>
    <button className="btn solid" onClick={onAuth} style={{ width: 'auto', padding: '0 20px' }}>注册 / 登录</button></div>

  return <div className="engine-page">
    <h3>我的账户</h3>
    <div className="ent-balances" style={{ justifyContent: 'flex-start' }}>
      <span>当前：<b>{tier === 'free' ? '免费用户' : tier === 'exclusive' ? '尊享会员' : '高级会员'}</b></span>
    </div>
    {msg && <p className="muted">{msg}</p>}

    <h4><Receipt size={15}/> 订单与消费记录</h4>
    {orders.length === 0 ? <p className="empty">还没有订单</p> : <div className="order-list">
      {orders.map(o => <div key={o.id} className="order-item">
        <div className="order-info"><b>{o.subject}</b><span>{o.order_no} · {String(o.created_at).slice(0, 10)}</span></div>
        <div className="order-right"><strong>¥{o.amount_cny}</strong><span className="tag tag-grey">{STATUS[o.status] || o.status}</span>
          {o.status === 'paid' && <button className="btn outline" disabled={busy === o.id} onClick={() => refund(o)}>申请退款</button>}
        </div>
      </div>)}
    </div>}

    {settings && <>
      <h4>偏好设置</h4>
      <div className="profile-form">
        <div className="form-row">
          <label>历法<select value={settings.default_calendar_type} onChange={e => saveSetting({ default_calendar_type: e.target.value })}><option value="gregorian">公历</option><option value="lunar">农历</option></select></label>
          <label>子时规则<select value={settings.default_zi_day_rule} onChange={e => saveSetting({ default_zi_day_rule: e.target.value })}><option value="zi_chu">子初换日</option><option value="zi_zheng">子正换日</option></select></label>
          <label>紫微流派<select value={settings.default_ziwei_school} onChange={e => saveSetting({ default_ziwei_school: e.target.value })}><option value="zhongzhou">中州派</option><option value="sanhe">三合派</option><option value="jieqi">节气派</option></select></label>
        </div>
      </div>
    </>}

    <h4>数据与账号</h4>
    <div className="account-actions">
      <button className="btn outline" onClick={exportData}><Download size={15}/>导出我的数据</button>
      <button className="btn outline" onClick={() => { logout(); window.location.reload() }}><LogOut size={15}/>退出登录</button>
      {!confirmDel
        ? <button className="btn outline danger" onClick={() => setConfirmDel(true)}><Trash2 size={15}/>注销账号</button>
        : <span className="danger-confirm">确认注销？数据不可恢复，档案将被删除。
            <button className="btn outline danger" disabled={busy === 'del'} onClick={del}>确认注销</button>
            <button className="btn outline" onClick={() => setConfirmDel(false)}>取消</button></span>}
    </div>
    <p className="muted">出生信息属敏感个人信息，平台加密存储，仅用于你授权的命理计算。</p>
  </div>
}