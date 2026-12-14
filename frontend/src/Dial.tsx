import { memo } from 'react'
import { palaceName, type Chart } from './reading'

const seq = (n: number) => Array.from({length: n}, (_, i) => i)
function point(r: number, a: number) {
  const t = Math.PI * a / 180
  return [r * Math.sin(t), -r * Math.cos(t)]
}
function slice(min: number, max: number) {
  return `M${point(max, -15)}A${max},${max} 0 0 1 ${point(max, 15)}L${point(min, 15)}A${min},${min} 0 0 0 ${point(min, -15)}Z`
}
const wedge = slice(204, 310)
const beam = 'M0 -21 Q1 -2 3 -2 L16 0 3 2 Q1 2 0 21 Q-1 2 -3 2 L-16 0 -3 -2 Q-1 -2 0 -21'

function Paint() {
  return <defs>
    <linearGradient id="gold" x2=".36" y2="1">
      {['#ac7333','#fff1bd','#cf9647','#f9db93','#b77b34','#ffedba'].map((color, i) =>
        <stop key={color} offset={i/5} stopColor={color}/>)}
    </linearGradient>
    <linearGradient id="ivory" x2=".72" y2=".9">
      <stop stopColor="#fffce2"/><stop offset=".54" stopColor="#ffdf92"/><stop offset="1" stopColor="#ba7427"/>
    </linearGradient>
    <radialGradient id="shade">
      <stop offset=".45" stopColor="#0b2540" stopOpacity=".02"/>
      <stop offset=".61" stopColor="#071728" stopOpacity=".88"/>
      <stop offset=".78" stopColor="#10243b" stopOpacity=".73"/>
      <stop offset=".9" stopColor="#08182c" stopOpacity=".93"/>
      <stop offset="1" stopColor="#102841" stopOpacity=".82"/>
    </radialGradient>
    <radialGradient id="light">
      <stop stopColor="#ffffe0"/><stop offset=".09" stopColor="#ffdf88"/>
      <stop offset=".25" stopColor="#ffae35" stopOpacity=".64"/>
      <stop offset="1" stopColor="#f99415" stopOpacity="0"/>
    </radialGradient>
    <linearGradient id="active" x2="0" y2="1">
      <stop stopColor="#fbbc5a" stopOpacity=".78"/><stop offset=".4" stopColor="#ae631b" stopOpacity=".55"/>
      <stop offset="1" stopColor="#efad49" stopOpacity=".32"/>
    </linearGradient>
    <clipPath id="sky"><circle r="353"/></clipPath>
    <g id="spark"><circle r="23" fill="url(#light)"/><path d={beam} fill="#fff8d1"/><circle r="3" fill="#fff"/></g>
  </defs>
}

const Face = memo(function Face() {
  return <>
    <Paint/>
    <circle r="359" fill="#071325" opacity=".75"/>
    <g clipPath="url(#sky)">
      <image href="/galaxy.webp" width="706" height="706" x="-353" y="-353" opacity=".68"/>
      <image href="/galaxy.webp" width="426" height="426" x="-213" y="-213" className="swirl"/>
      <circle r="356" fill="url(#shade)"/>
    </g>
    <g fill="none" stroke="url(#gold)">
      {[357,353,347,325,310,306,208,204,198,180,120,112,77,71].map((r, i) =>
        <circle key={r} r={r} strokeWidth={[1,4,6,10,13].includes(i) ? 2 : 1}
          opacity={[0,3,5,8,9,10].includes(i) ? .54 : .95}/>)}
      <circle r="191" strokeDasharray="1.2 5.08" strokeWidth="2"/>
      <circle r="366" strokeDasharray="1 8.58" strokeWidth="2" opacity=".6"/>
      <circle r="125" strokeDasharray="1.5 5.045" opacity=".7"/>
      <circle r="106" strokeDasharray="1 3.62" strokeWidth="4"/>
    </g>
    <g stroke="#eac47b">
      {seq(360).map(i => <path key={i} transform={`rotate(${i})`} opacity={i%5 ? .55 : 1}
        strokeWidth={i%5 ? .9 : 1.6} d={`M0 -346v${i%5 ? 6 : i%15 ? 11 : 17}`}/>)}
      {seq(12).map(i => <g key={i} transform={`rotate(${i*30+15})`}>
        <path d="M0 -358V-204 M-6 -310L0 -302 6 -310 M-6 -204L0 -213 6 -204" opacity=".68"/>
        <path d="M0 -363 5 -353 0 -343 -5 -353Z" fill="#dfb365"/>
        <circle cy="-326" r="2.5" fill="#061731"/>
        <path d="M0 -194V-121" strokeDasharray="3 5" opacity=".36"/>
      </g>)}
    </g>
    <g fill="#ffdfa2">
      {seq(24).map(i => <g key={i} transform={`rotate(${i*15}) translate(0 -148)`}>
        <path d={beam} transform={`scale(${i%3 ? .23 : .45})`}/>
        <circle r="2"/>
      </g>)}
    </g>
  </>
})

const Core = memo(function Core() {
  return <g>
    <circle r="115" fill="#061427" opacity=".8" stroke="#b08952"/>
    <circle r="108" fill="none" stroke="#e8c588" strokeDasharray="1 3.71" strokeWidth="3"/>
    <circle r="77" fill="#091428" stroke="url(#gold)" strokeWidth="2"/>
    <circle r="71" fill="none" stroke="#edbd6e"/>
    {['111','011','010','001','000','100','101','110'].map((gua, i) =>
      <g key={gua} transform={`rotate(${i*45})`} stroke="url(#ivory)" strokeWidth="3.6">
        {[...gua].map((n, index) =>
          <path key={index} transform={`translate(0 ${index*6-98})`} stroke="#f8d287"
            d={n === '1' ? 'M-14 0H14' : 'M-14 0H-2.7 M2.7 0H14'}/>)}
        <path d="M0 -84V-101" transform="rotate(22.5)" strokeWidth="1" stroke="#b38b54"/>
      </g>)}
    <g className="taiji">
      <circle r="63" stroke="#f8d184" strokeWidth="2" fill="#051429"/>
      <path d="M0 -63A63 63 0 0 0 0 63A31.5 31.5 0 0 1 0 0A31.5 31.5 0 0 0 0 -63" fill="url(#ivory)"/>
      <circle cy="-31.5" r="9.5" fill="#061629"/><circle cy="31.5" r="9.5" fill="#ffde93"/>
    </g>
  </g>
})

type Props = {chart: Chart, selected: number, select: (index: number) => void, lines: boolean}
export default function Dial({ chart, selected, select, lines }: Props) {
  const start = chart.palaces.findIndex(p => p.name === '命宫')
  const angle = (selected - start) * 30
  return <svg viewBox="-380 -380 760 760" className="dial" aria-label="紫微斗数十二宫命盘">
    <Face/>
    {lines && <g transform={`rotate(${angle})`} className="aspects" key={`lines-${angle}`}>
      <path d={`M0 -195L${point(195,120)}L${point(195,240)}Z`} fill="#e9a347" fillOpacity=".09" stroke="#fdcf76" strokeWidth="1.8"/>
      <path d="M0 -195V195" stroke="#ffe6a0" strokeDasharray="5 4" strokeWidth="2"/>
      {[0,120,180,240].map(d => <g key={d} transform={`rotate(${d}) translate(0 -195)`}>
        <circle r="9" fill="#c58021" stroke="#ffde93"/><use href="#spark" transform="scale(1.7)"/>
      </g>)}
    </g>}
    <Core/>
    {chart.palaces.map(p => {
      const a = (p.index - start)*30
      const active = p.index === selected
      const relation = lines && [4,6,8].includes((p.index - selected + 12)%12)
      const major = p.majorStars.map(s => s.name)
      const [x,y] = point(257, a)
      const [bx,by] = point(322, a)
      return <g key={p.index} className={`sector ${active ? 'on' : ''}`} role="button" tabIndex={0}
        aria-pressed={active} aria-label={palaceName(p.name)} onClick={() => select(p.index)}
        onKeyDown={e => { if (['Enter',' '].includes(e.key)) { e.preventDefault(); select(p.index) } }}>
        <g transform={`rotate(${a})`}>
          <path d={slice(200,355)} fill="transparent"/>
          <path d={wedge} className="sector-bg" fill={active ? 'url(#active)' : relation ? '#d2aa5420' : 'transparent'}
            stroke={active ? '#ffdb87' : 'transparent'} strokeWidth="2"/>
          {active && <>
            <path d="M-80 -299Q0 -320 80 -299" className="ray" stroke="#fff3bd" strokeWidth="3" fill="none"/>
            <use href="#spark" y="-310" transform="scale(1 1)"/>
          </>}
          <path d="M-17 -331L-12 -342H12L17 -331 12 -317H-12Z" fill="#091b31" stroke="#ba9052" transform="translate(0 6)"/>
        </g>
        <g textAnchor="middle" pointerEvents="none">
          <text x={bx} y={by+6} className="branch">{p.earthlyBranch}</text>
          <text x={x} y={y-4} className="palace-title">{palaceName(p.name)}</text>
          <text x={x} y={y+24} className="star-name" fontSize={major.length > 1 ? 18 : 19}>{major.join(' ') || '空宫'}</text>
        </g>
      </g>
    })}
    <g pointerEvents="none">
      {[0,90,180,270].map(a => <g key={a} transform={`rotate(${a}) translate(0 -355)`}>
        <path d="M-27 0L-7 -5 0 -20 7 -5 27 0 7 5 0 16 -7 5Z" fill="#e6b358" stroke="#f9dd9b"/>
        <use href="#spark" transform="scale(1.45)"/>
      </g>)}
    </g>
  </svg>
}
