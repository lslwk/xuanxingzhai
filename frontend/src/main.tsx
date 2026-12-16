import { useEffect, useMemo, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { ArrowRight, Bookmark, BookmarkCheck, ChevronRight, Compass, Expand, Music2, RotateCcw, ScrollText, Sparkles, Volume2, X } from 'lucide-react'
import { cast, example, interpret, palaceName, type Birth } from './reading'
import Dial from './Dial'
import { Archive, Atlas, BirthForm, Details, Modal, Report, Year } from './Panels'
import { PayInline } from './PayInline'
import { FortunePage } from './FortunePage'
import { AgentsPage } from './AgentsPage'
import { AccountPage } from './AccountPage'
import { RelationshipsPage } from './RelationshipsPage'
import { ReportsPage } from './ReportsPage'
import { KaPage } from './KaPage'
import { PolicyPage } from './PolicyPage'
import { GrowthPage } from './GrowthPage'
import { BaziPage } from './BaziPage'
import { AstroPage } from './AstroPage'
import { TarotPage } from './TarotPage'
import { AlmanacPage } from './AlmanacPage'
import { GlossaryPage } from './GlossaryPage'
import { ProfilesPage } from './ProfilesPage'
import { DeepReport } from './DeepReport'
import { AuthPage } from './AuthPage'
import { isLoggedIn, logout } from './api'
import '@fontsource/ma-shan-zheng/400.css'
import '@fontsource/noto-serif-sc/600.css'
import './style.css'
import './engine.css'

const titles = ['紫微排盘', '流年运势', '星曜图鉴', '命盘档案', '填写生辰', '宫位详解', '完整命书', '排盘说明', '八字排盘', '占星排盘', '塔罗测算', '老黄历', '术语释义', '我的档案', '深度报告', '登录注册', '运势', '命理师', '我的账户', '合盘', '报告', '佛卡', '隐私政策', '用户协议', '免责声明', '福利'] as const
type Page = typeof titles[number]
const storageKey = 'xuanxing.charts.v1'
const same = (a: Birth, b: Birth) => a.name === b.name && a.gender === b.gender && a.date === b.date &&
  a.calendar === b.calendar && a.leap === b.leap && a.hour === b.hour
function loadArchive(): Birth[] {
  try {
    const entries: Birth[] = JSON.parse(localStorage.getItem(storageKey) || '[]')
    return entries.filter(b => {
      try { return typeof b.name === 'string' && !!cast(b) } catch { return false }
    })
  } catch { return [] }
}

function Sound() {
  const [music, setMusic] = useState(false)
  useEffect(() => {
    if (!music) return
    const ctx = new AudioContext()
    void ctx.resume()
    let i = 0
    const notes = [293.66,440,587.33,659.25,440,392,329.63,293.66,220,293.66,392,440]
    function pluck() {
      const t = ctx.currentTime
      const n = notes[i++ % notes.length]
      for (const partial of [1, 2, 3.01]) {
        const wave = ctx.createOscillator(), gain = ctx.createGain()
        wave.frequency.value = partial*n
        gain.gain.setValueAtTime(0,t)
        gain.gain.linearRampToValueAtTime(.055/partial**2,t+.08)
        gain.gain.exponentialRampToValueAtTime(.0001,t+4)
        wave.connect(gain).connect(ctx.destination)
        wave.start(t)
        wave.stop(t+4)
      }
    }
    pluck()
    const timer = setInterval(pluck, 1850)
    return () => { clearInterval(timer); void ctx.close() }
  }, [music])
  if (!window.AudioContext) return null
  return <button className="sound" aria-label={music ? '关闭乐音' : '开启乐音'} aria-pressed={music} onClick={() => setMusic(!music)}>
    {music ? <Volume2 size={18}/> : <Music2 size={18}/>}
  </button>
}

function Cloud() {
  return <svg viewBox="0 0 175 36" className="cloud" aria-hidden="true">
    <g stroke="currentColor" fill="none" strokeWidth="1.2">
      <path d="M0 19H75C60 13 80 5 91 13C84 1 109 -3 116 11C123 6 134 11 130 16H169M30 24H108C132 24 126 10 116 17M58 29H104C111 29 108 35 101 33"/>
      <path d="M69 19H102C114 19 113 10 104 9C96 8 93 15 103 15M114 28C136 27 129 21 145 21H160"/>
      <path d="M169 12L173 16L169 20L165 16Z" fill="currentColor"/>
    </g>
  </svg>
}
function Dipper() {
  const points = [[8,49],[36,42],[51,29],[74,30],[86,13],[118,8],[108,34],[74,30]]
  return <svg className="dipper" viewBox="0 0 126 60" aria-hidden="true">
    <polyline points={points.join(' ')} stroke="#d8b774" strokeWidth=".9" fill="none"/>
    {points.slice(0,7).map(([x,y],i) => <g key={i} transform={`translate(${x},${y})`}>
      <circle r={i%2 ? 2 : 3} fill="#ffe7a5"/>
      <path d="M-8 0L0 -1.2 8 0 0 1.2ZM0 -9L1.2 0 0 9 -1.2 0Z" fill="#ffdf97"/>
    </g>)}
  </svg>
}
function App() {
  const [birth, setBirth] = useState(example)
  const chart = useMemo(() => cast(birth), [birth])
  const [selected, setSelected] = useState(0)
  const [page, setPage] = useState<Page>('紫微排盘')
  const [records, setRecords] = useState(loadArchive)
  const [lines, setLines] = useState(true)
  const [zoom, setZoom] = useState(false)
  const [memberActive, setMemberActive] = useState(false)
  const [toast, setToast] = useState('')
  const [deep, setDeep] = useState<{ engine: string; profileId: string } | null>(null)
  const [nonce, setNonce] = useState(0)
  const [authReturn, setAuthReturn] = useState<Page | null>(null)
  const openDeep = (engine: string, profileId: string) => { setDeep({ engine, profileId }); setPage('深度报告') }
  const openAuth = (returnTo: Page) => { setAuthReturn(returnTo); setPage('登录注册') }
  const saved = records.some(b => same(b,birth))
  const p = chart.palaces[selected]
  const info = interpret(chart,selected)
  const [year,month,day] = chart.solarDate.split('-')
  const pillars = chart.chineseDate.split(' ')
  const isDemo = same(example,birth)
  const close = () => setPage('紫微排盘')
  const submit = (next:Birth) => {
    setBirth(next)
    setSelected(cast(next).palaces.findIndex(p => p.name === '命宫'))
    close()
    window.scrollTo(0,0)
  }
  const visit = (index:number) => {
    setSelected(index)
    close()
    if (window.innerWidth < 950 && !zoom) requestAnimationFrame(() =>
      document.querySelector('.reading')?.scrollIntoView({block:'nearest',behavior:'smooth'}))
  }
  const store = (values:Birth[]) => {
    try {
      localStorage.setItem(storageKey,JSON.stringify(values))
      setRecords(values)
      setToast(values.length > records.length ? '命盘已保存至本机档案' : '已移除本机档案')
    } catch { setToast('无法写入本机存储，请检查浏览器设置') }
  }
  useEffect(() => {
    if (!toast) return
    const t = setTimeout(() => setToast(''),2300)
    return () => clearTimeout(t)
  }, [toast])
  useEffect(() => {
    if (!zoom) return
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape') setZoom(false) }
    window.addEventListener('keydown',esc)
    return () => window.removeEventListener('keydown',esc)
  },[zoom])

  return <>
    <header className="masthead">
      <div className="nav-inner">
        <button className="brand" onClick={() => {close(); window.scrollTo(0,0)}}><img src="/symbol.svg" alt=""/>玄星斋</button>
        <nav>{(['紫微排盘','八字排盘','占星排盘','塔罗测算','合盘','运势','命理师','报告'] as const).map(t => <button key={t} className={page===t ? 'current' : ''}
          onClick={() => t === '紫微排盘' ? window.scrollTo(0,0) : setPage(t)}>{t}</button>)}</nav>
        <div className="access"><Sound/><button className="member" onClick={() => setPage('福利')}>福利</button><button className="member" onClick={() => setPage('佛卡')}>佛卡</button><button className="member" onClick={() => setPage('我的档案')}>档案</button><button className="member" onClick={() => setPage('老黄历')}>黄历</button><button className="member" onClick={() => setPage('流年运势')}>流年</button><button className="member" onClick={() => setPage('星曜图鉴')}>星曜</button><button className="member" onClick={() => setPage('术语释义')}>术语</button>{isLoggedIn() ? <button className="member" onClick={() => setPage('我的账户')}>账户</button> : <button className="member" onClick={() => openAuth('紫微排盘')}>登录</button>}{isLoggedIn() && <button className="member" onClick={() => { logout(); window.location.reload() }}>退出</button>}</div>
      </div>
    </header>
    <main>
      <div className="heading"><Cloud/><h1>紫微斗数</h1><span className="seal">命盘</span><Cloud/></div>
      <button className="quick-edit" onClick={() => setPage('填写生辰')}>{birth.name} · {chart.solarDate} {chart.time}　<RotateCcw size={13}/>重新排盘</button>
      <div className="stage">
        <section className="panel profile">
          <div className="panel-title"><ScrollText/>命主信息<i/>
            <button aria-label={saved ? '查看已保存的命盘' : '保存命盘'} title={saved ? '查看已保存的命盘' : '保存命盘'}
              onClick={() => saved ? setPage('命盘档案') : store([birth,...records])}>
              {saved ? <BookmarkCheck/> : <Bookmark/>}</button>
          </div>
          <div className="identity"><strong>{birth.name}</strong><span>{birth.gender === '女' ? '坤造' : '乾造'}</span>{isDemo && <small>示例盘</small>}</div>
          <div className="data"><span>公历</span>{year}年{month}月{day}日</div>
          <div className="data"><span>农历</span>{pillars[0]}年{chart.lunarDate.split('年')[1]}</div>
          <div className="data"><span>时辰</span>{chart.time} <small>（{chart.timeRange.replace('~',' – ')}）</small></div>
          <div className="pillars">
            {pillars.map((pair,i) => <div key={i}>
              <span>{'年月日时'[i]}柱</span>
              {[...pair].map((s,j) => <b key={j} className={`element-${['甲乙寅卯','丙丁巳午','戊己辰戌丑未','庚辛申酉','壬癸亥子'].findIndex(el => el.includes(s))}`}>{s}</b>)}
            </div>)}
          </div>
          <div className="facts">
            <div>命主 <b>{chart.soul}</b></div><div>身主 <b>{chart.body}</b></div>
            <div>五行局 <b>{chart.fiveElementsClass}</b></div><div>生肖 <b>{chart.zodiac}</b></div>
          </div>
          <button className="btn outline" onClick={() => setPage('填写生辰')}><RotateCcw size={16}/>重新排盘</button>
        </section>
        <section className={`instrument ${zoom ? 'zoom' : ''}`}>
          <div className="wheel" key={`${chart.solarDate}-${birth.hour}-${birth.gender}`}>
            <Dial chart={chart} selected={selected} select={visit} lines={lines}/>
          </div>
          {zoom && <div className="zoom-info">{palaceName(p.name)} · {info.verse}</div>}
          <div className="tools">
            <button role="switch" aria-checked={lines} onClick={() => setLines(!lines)}><span className="switch"/>三方四正</button>
            <i/><button onClick={() => setZoom(!zoom)}>{zoom ? <X size={16}/> : <Expand size={16}/>}{zoom ? '退出全屏' : '全屏观盘'}</button>
          </div>
        </section>
        <section className="panel reading">
          <div className="panel-title"><Compass/>宫位解读<i/><Sparkles size={17}/></div>
          <div className="insight" key={selected} aria-live="polite">
            <div className="house"><h2>{palaceName(p.name)}</h2><span>{p.heavenlyStem}{p.earthlyBranch}</span><Dipper/></div>
            <div className="badges">{info.borrowed && <small>借</small>}{info.source.majorStars.map(s =>
              <span key={s.name}>{s.name}{s.brightness && <b>{s.brightness}</b>}{s.mutagen && !info.borrowed && <em>化{s.mutagen}</em>}</span>)}</div>
            <div className="divider"/>
            <blockquote>{info.verse}</blockquote>
            <p>{info.text}</p>
            <button className="detail-link" onClick={() => setPage('宫位详解')}>查看宫位详解 <ChevronRight size={15}/></button>
          </div>
          {memberActive
            ? <button className="btn solid" onClick={() => setPage('完整命书')}><ScrollText size={17}/>阅读完整命书<ArrowRight size={17}/></button>
            : <PayInline engine="ziwei" onAuth={() => openAuth('紫微排盘')} onStatus={setMemberActive} onUnlocked={() => setMemberActive(true)}/>}
        </section>
      </div>
    </main>
    <footer>传统文化体验 · 仅供娱乐 <button onClick={() => setPage('排盘说明')}>排盘说明</button> <button onClick={() => setPage('隐私政策')}>隐私政策</button> <button onClick={() => setPage('用户协议')}>用户协议</button> <button onClick={() => setPage('免责声明')}>免责声明</button></footer>
    {toast && <div role="status">{toast}</div>}
    {page !== '紫微排盘' && <Modal key={page} title={page} close={close}>
      {page === '填写生辰' && <BirthForm birth={isDemo ? {...birth,name:''} : birth} submit={submit}/>}
      {page === '命盘档案' && <Archive records={records} load={submit} remove={i => store(records.filter((_,j) => i!==j))} create={() => setPage('填写生辰')}/>}
      {page === '星曜图鉴' && <Atlas chart={chart} visit={visit}/>}
      {page === '流年运势' && <Year chart={chart} visit={visit}/>}
      {page === '宫位详解' && <Details chart={chart} visit={visit} index={selected}/>}
      {page === '完整命书' && memberActive && <Report chart={chart} name={birth.name}/>}
      {page === '我的档案' && <ProfilesPage/>}
      {page === '运势' && <FortunePage/>}
      {page === '命理师' && <AgentsPage onAuth={() => openAuth('命理师')}/>}
      {page === '我的账户' && <AccountPage onAuth={() => openAuth('我的账户')}/>}
      {page === '合盘' && <RelationshipsPage onProfiles={() => setPage('我的档案')}/>}
      {page === '佛卡' && <KaPage/>}
      {page === '福利' && <GrowthPage onAuth={() => openAuth('福利')}/>}
      {page === '隐私政策' && <PolicyPage kind="privacy"/>}
      {page === '用户协议' && <PolicyPage kind="terms"/>}
      {page === '免责声明' && <PolicyPage kind="disclaimer"/>}
      {page === '报告' && <ReportsPage onAuth={() => openAuth('报告')}/>}
      {page === '登录注册' && <AuthPage onDone={() => { setNonce(n => n + 1); setPage(authReturn || '紫微排盘') }}/>}
      {page === '深度报告' && deep && <DeepReport engine={deep.engine} profileId={deep.profileId} nonce={nonce} onAuth={() => openAuth('深度报告')}/>}
      {page === '八字排盘' && <BaziPage birth={birth} close={close} upgrade={openDeep} openProfiles={() => setPage('我的档案')}/>}
      {page === '占星排盘' && <AstroPage upgrade={openDeep} openProfiles={() => setPage('我的档案')}/>}
      {page === '塔罗测算' && <TarotPage onUnlock={(pid) => openDeep('tarot', pid)} onProfiles={() => setPage('我的档案')}/>}
      {page === '老黄历' && <AlmanacPage/>}
      {page === '术语释义' && <GlossaryPage/>}
      {page === '排盘说明' && <>
        <h3>如何观盘</h3><p>点选十二宫，金线连接本宫、两座三合宫与对宫，合为三方四正。空宫指没有十四主星坐守，解读时借对宫主星。盘面以命宫朝上，依地支顺时针排列。</p>
        <h3>排盘口径</h3><p>使用 iztro 2.6.5 按输入时辰排盘，23 时起换日，闰月按前后半月分算，不做真太阳时与夏令时校正。不同流派的四化、亮度和换日规则可能不同。</p>
        <p>解读为星象主题的文学演绎，仅供娱乐与自我观察，不代表事实预测。紫微命盘在本机运算，书签保存在本浏览器，可在命盘档案删除；八字、占星、塔罗、老黄历由后端引擎计算。</p>
      </>}
    </Modal>}
  </>
}
createRoot(document.getElementById('root')!).render(<App/>)
