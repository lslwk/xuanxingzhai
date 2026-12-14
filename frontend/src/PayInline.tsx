import { useEffect, useState } from 'react'
import { Crown } from 'lucide-react'
import { $, isLoggedIn, isGuest } from './api'

// 内联开通：在解读/命书下方直接购买，不跳转独立会员页
export function PayInline({ engine, onAuth, onUnlocked, onStatus }: {
  engine?: string
  onAuth: () => void
  onUnlocked?: () => void
  onStatus?: (active: boolean) => void
}) {
  const [info, setInfo] = useState<any>(null)
  const [products, setProducts] = useState<any[]>([])
  const [busy, setBusy] = useState('')
  const [msg, setMsg] = useState('')

  const load = async () => {
    try {
      const prods: any[] = await $.get('/commerce/products')
      setProducts(prods)
      if (isLoggedIn()) {
        const m: any = await $.get('/commerce/membership')
        setInfo(m)
        onStatus?.(Boolean(m && m.tier && m.tier !== 'free'))
      } else { setInfo(null); onStatus?.(false) }
    } catch { /* ignore */ }
  }
  useEffect(() => { load() }, [])

  const buy = async (p: any) => {
    if (!isLoggedIn()) { onAuth(); return }
    setBusy(p.code); setMsg('')
    try {
      const order: any = await $.post('/commerce/orders', { product_code: p.code, idempotency_key: `inline-${p.code}-${Date.now()}` })
      const pay: any = await $.post('/commerce/payments', { order_id: order.id })
      await $.post('/commerce/payments/mock/callback', { payment_no: pay.payment_no, status: 'succeeded' })
      setMsg(`「${p.name}」开通成功`)
      await load()
      onUnlocked?.()
    } catch (e: any) {
      if (e?.status === 401 || e?.status === 403) { onAuth(); return }
      setMsg(e?.message || '购买失败')
    }
    finally { setBusy('') }
  }

  const active = Boolean(info && info.tier && info.tier !== 'free')
  const ent = info?.entitlements || []
  const bal = (t: string) => ent.reduce((s: number, e: any) => s + (e.type === t ? (e.change_type === 'consume' ? -e.amount : e.amount) : 0), 0)
  const relevant = products.filter(p =>
    engine ? (p.category === 'report' && p.engine_type === engine) || p.category === 'membership' || p.category === 'credit'
      : true)

  if (active) return null  // 已是会员，无需再展示购买

  return <div className="pay-inline">
    <div className="pay-head"><Crown size={15}/>解锁深度内容</div>
    {isLoggedIn() && !isGuest()
      ? <div className="pay-bal">报告权益 <b>{bal('report_unlock')}</b> · AI 次数 <b>{bal('ai_credits')}</b></div>
      : <div className="pay-bal">注册后即可购买，游客档案自动保留。<button className="linklike" onClick={onAuth}>注册 / 登录</button></div>}
    <div className="pay-items">
      {relevant.map(p => (
        <div key={p.code} className="pay-item">
          <span className="pay-name">{p.name}</span>
          <strong>¥{p.prices?.[0]?.amount_cny ?? ''}</strong>
          <button className="btn outline" disabled={busy === p.code} onClick={() => buy(p)}>{busy === p.code ? '开通中…' : '购买'}</button>
        </div>
      ))}
    </div>
    {msg && <p className="pay-msg">{msg}</p>}
    <p className="pay-note">测试支付通道（mock），不产生真实扣款；权益以服务端回调为准。</p>
  </div>
}