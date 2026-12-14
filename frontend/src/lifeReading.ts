// 生活化解读：全部从已计算命盘的真实结构推导，不编造数据。
// 文风对齐 reading.ts：写人的心理与处境，不写教科书定义。

export type LifeBlock = { title: string; text: string }

const nowYear = () => new Date().getFullYear()

const ELEMENT_SELF: Record<string, string> = {
  木: '你像一棵往上长的树，认定的方向会一直伸下去。好处是有主线，难处是弯不下腰——有时绕一步，比硬顶更快到。',
  火: '你的热度来得快，点亮场面也点亮自己。别人记得你的明快，却少有人知道你熄下来时的空。给自己留一点不发光的时间。',
  土: '你是让人放心的那种人，答应的事多半有着落。但「可靠」久了，别人会忘了你也需要被接住。偶尔示弱，关系反而更近。',
  金: '你心里有一把尺，对错分明，下手也利落。旁人敬你的果断，也怕你的锋利。把尺先量自己、再量别人，阻力会小很多。',
  水: '你善察言观色，思路转得快，能适应各种局面。难处是想得太多、定得太少。挑一件小事先落地，比再想三条路更养你。',
}

const STRENGTH_MOD: Record<string, string> = {
  身强: '这一盘能量偏足，主见强、能扛事，也容易把别人的责任一并揽下。学会分出去，是你的功课。',
  身弱: '这一盘能量偏柔，敏感、善借力，适合靠专业与贵人成事，不宜硬拼消耗。把力气花在刀刃上。',
  中和: '这一盘较为均衡，能进能退。均衡的代价是偶尔缺一点「非如此不可」的狠劲，关键处不妨逼自己一把。',
}

const CAREER_BY_TENGOD: Record<string, string> = {
  正官: '你适合有规则、有阶梯的环境，把事做规范就能被看见。自由散漫的场合反而让你不安。',
  七杀: '你适合有挑战、能拍板的位置，压力越大越清醒。一成不变的收尾工作最磨你。',
  食神: '你靠手艺与表达吃饭，把一件事磨到舒服、好看、好用，财自然来。逼你赶工反而坏了品质。',
  伤官: '你靠创意与突破吃饭，最忍不了「一直如此」。给旧流程动一刀，是你的价值所在。',
  正印: '你适合研究、教学、幕后策划，靠积累与口碑立身。抛头露面的应酬最耗你。',
  偏印: '你适合冷门、专业、洞察类的路，想得深是你的壁垒。别嫌它窄，窄才深。',
  正财: '你适合经营与实务，账目、工期、结果让你安心。空谈愿景的场合你坐不住。',
  偏财: '你适合流动与机会型的财路，人脉与眼光变现快。但要防「赚得快、散得也快」。',
  比肩: '你适合自主或合伙中带主导，靠同辈与协作成事。完全听命于人会憋坏你。',
  劫财: '你适合竞争与开拓，越有人抢越有劲。但要留意合作里的分账与边界。',
}

const MONEY_BY_COMBO: Record<string, string> = {
  'strong-rich': '身强能担财，赚得到也守得住，适合把收入变成资产。忌的是担保与义气破财。',
  'weak-rich': '财多身弱，钱常过手却难留，越追越累。先补专业与靠山，财才停得下来。',
  'strong-poor': '身强财弱，靠职位与手艺生财更稳，不宜投机。把本事磨深，财随名至。',
  'weak-poor': '身弱财弱，宜稳定积累与固定收入，忌大进大出。小步慢走反而攒得下。',
}

const LOVE_BY_BRANCH: Record<string, string> = {
  子: '感情里你要的是懂与默契，嘴上不说心里有数。对方若只给热闹不给理解，你会慢慢退。',
  丑: '感情里你慢热而长情，认定就踏实过日子。怕的是对方忽冷忽热，打乱你的安稳。',
  寅: '感情里你主动、有保护欲，喜欢一起往前奔。对方太黏或太躺平，都会让你泄气。',
  卯: '感情里你温和、体贴，注重细节与体面。争吵时你倾向退让，但退多了会积怨。',
  辰: '感情里你包容、有担当，习惯把事扛下来。要学着把脆弱也说出口，别只给坚强。',
  巳: '感情里你外热内细，看似好说话实则有自己的界限。被越界时你会突然冷下来。',
  午: '感情里你热烈、直接，爱就表达。怕的是回应不够，让你一个人烧。',
  未: '感情里你细腻、顾家，默默付出。要留意别把照顾当成唯一的爱语，也要会索取。',
  申: '感情里你灵活、好沟通，喜欢轻松有趣的相处。太沉重的绑定会让你想逃。',
  酉: '感情里你认真、挑剔，注重品质与忠诚。嘴上不说，心里在打分。',
  戌: '感情里你忠诚、护短，认定就掏心。怕的是被辜负，一次就记很久。',
  亥: '感情里你温柔、共情强，容易心软。要分清同情与爱，别因不忍而将就。',
}

const THEME_BY_TENGOD: Record<string, string> = {
  正官: '事业与责任被推到台前，宜立规矩、争位置，也留意上级与考核。',
  七杀: '压力与突破并存，宜啃硬骨头、做决断，忌硬扛与冲动。',
  食神: '表达与技艺被放大，宜输出、学习、享受生活，忌懒散与放纵。',
  伤官: '创意与不满并存，宜革新、表达，忌口舌与顶撞。',
  正印: '学习与贵人运旺，宜充电、考证、靠长辈，忌依赖与空想。',
  偏印: '洞察与冷门机会浮现，宜深耕、研究，忌多疑与钻牛角尖。',
  正财: '实务与收入被强调，宜记账、置业、稳扎稳打，忌贪快。',
  偏财: '机会与外财活跃，宜拓人脉、抓机会，忌投机与挥霍。',
  比肩: '同辈与合作增多，宜协作、自主，忌争强与分账不清。',
  劫财: '竞争与开销增大，宜开拓、防破财，忌担保与义气用事。',
}

export function buildBaziLife(r: any): LifeBlock[] {
  const out: LifeBlock[] = []
  const dayEl = r?.five_elements?.day_element || r?.pillars?.day?.stem
  const el = typeof dayEl === 'string' && '木火土金水'.includes(dayEl) ? dayEl : ({ 甲: '木', 乙: '木', 丙: '火', 丁: '火', 戊: '土', 己: '土', 庚: '金', 辛: '金', 壬: '水', 癸: '水' } as any)[dayEl]
  const strength = r?.strength?.label || '中和'
  out.push({ title: '性格底色', text: `${ELEMENT_SELF[el] || ''}${STRENGTH_MOD[strength] || ''}` })

  const monthGod = r?.ten_gods?.month
  if (monthGod && CAREER_BY_TENGOD[monthGod]) out.push({ title: '事业与做事', text: CAREER_BY_TENGOD[monthGod] })

  const pct = r?.five_elements?.percentages || {}
  const dayE = el
  const wealthEl = ({ 木: '土', 火: '金', 土: '水', 金: '木', 水: '火' } as any)[dayE]
  const rich = (pct[wealthEl] || 0) >= 20
  const strong = strength === '身强'
  const key = `${strong ? 'strong' : 'weak'}-${rich ? 'rich' : 'poor'}`
  out.push({ title: '钱财与资源', text: MONEY_BY_COMBO[key] || MONEY_BY_COMBO['weak-poor'] })

  const dayBranch = r?.pillars?.day?.branch
  if (dayBranch && LOVE_BY_BRANCH[dayBranch]) out.push({ title: '感情与关系', text: LOVE_BY_BRANCH[dayBranch] })

  const y = nowYear()
  const dy = (r?.luck_cycles?.da_yun || []).find((d: any) => d.start_year <= y && y <= d.end_year)
  const ln = (r?.luck_cycles?.liu_nian || [])[0]
  const parts: string[] = []
  if (dy?.ten_god) parts.push(`现行${dy.gan_zhi}大运（${dy.start_year}–${dy.end_year}），${THEME_BY_TENGOD[dy.ten_god] || ''}`)
  if (ln?.ten_god) parts.push(`${ln.year} ${ln.gan_zhi}年，${THEME_BY_TENGOD[ln.ten_god] || ''}`)
  if (parts.length) out.push({ title: '当下节奏', text: parts.join('') })
  return out
}

const SIGN_SELF: Record<string, string> = {
  白羊: '直接、敢为先，想到就做', 金牛: '稳、重感受，慢热但持久', 双子: '好奇、灵活，信息来得快',
  巨蟹: '重归属、护短，情绪细腻', 狮子: '要存在感、肯担当，爱被看见', 处女: '细致、务实，追求完善',
  天秤: '重公平与美感，善权衡', 天蝎: '专注、洞察，爱憎分明', 射手: '乐观、爱自由，追意义',
  摩羯: '自律、重成就，肯熬', 水瓶: '独立、重理念，不按常理', 双鱼: '敏感、共情，想象丰富',
}

const ASPECT_MEAN: Record<string, string> = {
  合相: '两股能量拧成一股，是你最集中、也最不自知的力量',
  六合: '一处顺畅的协作，机会常从这里悄悄进来',
  刑相: '一处内在拉扯，逼你改变，也是成长的发动机',
  拱相: '一份顺流的天赋，用起来不费力，别浪费',
  对相: '一种两极投射，你常在别人身上看见自己不肯认的那面',
  梅花相: '一处需要调整的不协调，磨好了是细腻',
  半刑: '一点轻微摩擦，提醒你慢下来',
  补八分相: '一股累积的压力，找对出口就变成推力',
}

const SATURN_HOUSE: Record<number, string> = {
  1: '自我表达与身份', 2: '金钱与自我价值', 3: '沟通与学习', 4: '家庭与根基', 5: '创造与恋爱', 6: '工作与健康',
  7: '伴侣与合作', 8: '亲密与共享资源', 9: '信念与远行', 10: '事业与社会地位', 11: '社群与愿景', 12: '独处与潜意识',
}

export function buildAstroLife(r: any): LifeBlock[] {
  const out: LifeBlock[] = []
  if (r?.sun_sign) out.push({ title: '外在自我 · 太阳', text: `太阳${r.sun_sign}：${SIGN_SELF[r.sun_sign] || ''}。这是你清醒时想成为的样子。` })
  if (r?.moon_sign) out.push({ title: '内在情绪 · 月亮', text: `月亮${r.moon_sign}：${SIGN_SELF[r.moon_sign] || ''}。这是你卸下防备后真正需要的安全感。` })
  if (r?.ascendant_sign) out.push({ title: '第一印象 · 上升', text: `上升${r.ascendant_sign}：${SIGN_SELF[r.ascendant_sign] || ''}。这是陌生场合里别人先读到的你。` })
  const top = (r?.aspects || [])[0]
  if (top) out.push({ title: '天赋与张力', text: `${top.body_a_name}与${top.body_b_name}成${top.aspect_name}（容差${top.orb}°）：${ASPECT_MEAN[top.aspect_name] || '一处值得留意的能量关系'}。` })
  const sat = (r?.planets || []).find((p: any) => p.body === 'Saturn')
  if (sat) out.push({ title: '功课所在 · 土星', text: `土星落第${sat.house}宫（${sat.sign}）：你在「${SATURN_HOUSE[sat.house] || '该领域'}」上最容易感到限制，也最值得长期投入——慢，但扎实。` })
  const ven = (r?.planets || []).find((p: any) => p.body === 'Venus')
  const mar = (r?.planets || []).find((p: any) => p.body === 'Mars')
  if (ven && mar) out.push({ title: '爱与行动', text: `金星${ven.sign}让你喜欢${SIGN_SELF[ven.sign] || ''}的相处；火星${mar.sign}让你行动时${SIGN_SELF[mar.sign] || ''}。两者合看，便是你追人与做事的节奏。` })
  return out
}
