import { astro } from 'iztro'

export type Birth = {
  name: string
  gender: '男' | '女'
  date: string
  hour: number
  calendar: '公历' | '农历'
  leap: boolean
}
export const example: Birth = {
  name: '沈知微', gender: '女', date: '1995-08-12', hour: 6, calendar: '公历', leap: false
}
export const hours = ['早子 00:00–00:59', '丑时 01:00–02:59', '寅时 03:00–04:59',
  '卯时 05:00–06:59', '辰时 07:00–08:59', '巳时 09:00–10:59', '午时 11:00–12:59',
  '未时 13:00–14:59', '申时 15:00–16:59', '酉时 17:00–18:59', '戌时 19:00–20:59',
  '亥时 21:00–22:59', '晚子 23:00–23:59']

export function cast(data: Birth) {
  const [y, m, d] = data.date.split('-').map(Number)
  const now = new Date()
  if (!(y >= 1901 && y <= now.getFullYear() && m >= 1 && m <= 12 && d >= 1 && d <= 31)
    || !hours[data.hour] || !['男', '女'].includes(data.gender)) {
    throw Error('请核对生辰，年份从 1901 年起。')
  }
  let solar = data.date
  if (data.calendar === '农历') {
    try {
      // The noon round trip verifies leap months independently of the late Zi rollover.
      const converted = astro.byLunar(data.date, 6, data.gender, data.leap)
      const check = astro.bySolar(converted.solarDate, 6, data.gender).rawDates.lunarDate
      if (check.lunarYear !== y || check.lunarMonth !== m || check.lunarDay !== d ||
          check.isLeap !== data.leap) throw Error()
      solar = converted.solarDate
    } catch {
      throw Error('该农历日期不存在，请检查大小月和闰月。')
    }
  }
  const [year, month, day] = solar.split('-').map(Number)
  const date = new Date(year, month - 1, day)
  if (date.getMonth() !== month - 1) throw Error('该公历日期不存在，请核对月份和日期。')
  if (date > now) throw Error('出生日期不能晚于今天。')
  return astro.bySolar([year, month, day].join('-'), data.hour, data.gender, true, 'zh-CN')
}

export type Chart = ReturnType<typeof cast>
export type Palace = Chart['palaces'][number]
export const palaceName = (name: string) => name === '命宫' ? name : `${name === '仆役' ? '交友' : name}宫`
export const starNames = (p: Palace) => p.majorStars.map(s => s.name).join('、') || '空宫'

type Portrait = [title: string, verse: string, quality: string, detail: string]
export const stars: Record<string, Portrait> = {
  紫微: ['帝座', '众星拱北，静水藏龙。', '统筹大局', '你未必喜欢站在最前面，可一旦众人各执一词，最后拿主意的常常还是你。难处在于，你也容易把别人的责任一并揽下。'],
  天机: ['谋星', '风起青萍，心有千机。', '因势变通', '你常在别人刚提出问题时，已想到了三条退路。真正叫你迟疑的，往往是几条路都走得通。'],
  太阳: ['日曜', '日出扶桑，照人亦暖己。', '照拂他人', '你的长处是把复杂的事讲明白，也习惯替人解围。有人记得你的好，却未必知道你也想有人搭把手。'],
  武曲: ['财星', '金声入夜，百炼成器。', '执行与取舍', '一句口头保证很难让你安心，工期、账目和结果才算数。你把心意藏在行动里，旁人有时只看见了你的严厉。'],
  天同: ['福星', '溪云舒卷，自有清欢。', '调和气氛', '你对场面里的冷暖十分敏感。看似好商量，其实心中有一块很难让步的地方，尤其是不被打扰的时间。'],
  廉贞: ['仪星', '朱弦有度，烈火藏心。', '辨明界限', '你在意规矩，更在意规矩是否公平。平日能忍的细节，一旦触及原则，你会忽然显得很不好说话。'],
  天府: ['库星', '山藏玉润，水聚成渊。', '守成蓄力', '你习惯为临时变故多留一手。别人眼里的从容，背后多半是你悄悄准备了很久。'],
  太阴: ['月曜', '月沉碧海，暗潮有声。', '体察细微', '你记得一个人随口说过的小事，也常在夜深时才理清自己的感受。细腻是天分，却也容易把沉默读得太深。'],
  贪狼: ['桃花', '春山多径，花开有时。', '联结人事', '你在陌生场合很快就能找到共同话题。最难的常是新鲜劲过去之后，还肯为哪一件事留灯。'],
  巨门: ['暗曜', '云遮片月，一语开山。', '求证辨疑', '你听人说话，总能听出中间缺的那一环。把质疑换成一个好问题，往往比直接指出破绽更有效。'],
  天相: ['印星', '玉衡持正，左右逢源。', '协调分寸', '你能看见一件事里各方的难处。调停久了，最容易忘记问自己一句：这回我究竟站在哪一边？'],
  天梁: ['荫星', '古木成荫，风雨有归。', '护持与传承', '旁人遇到难事会想到找你，因为你肯听，也知道从哪里收拾残局。只是有时，一次陪伴已经足够。'],
  七杀: ['将星', '霜锋出匣，独行有光。', '临机决断', '局面越乱，你越容易冷静下来。你能忍受开头的辛苦，反倒对一成不变的收尾缺少耐心。'],
  破军: ['耗星', '旧岸潮落，新舟破浪。', '破旧立新', '当别人还在修补旧办法，你已想把整件事换个做法。留下一小块试验田，会比推倒重来更快看清方向。']
}

const themes: Record<string, [string, string]> = {
  命宫: ['性情与底色', '回想最近一次众人犹豫时，你最先做了什么？那往往是命宫最清楚的落笔。'],
  兄弟: ['手足与同辈', '熟人之间最难开口的，常是分工与人情。一开始就讲清谁来收尾，反而更能长久。'],
  夫妻: ['亲密关系', '看两人是否合拍，不妨留意意见不同之后，谁先试着把对方的话再说一遍。'],
  子女: ['晚辈与传授', '你急着示范的那个瞬间，恰好也是对方最需要亲手试一试的时候。'],
  财帛: ['钱财与资源', '翻一翻近三个月的账本，最能照出你在哪些小事上慷慨，又在哪些大事上迟疑。'],
  疾厄: ['身心与调息', '若脑子总比身体晚一步歇下，不妨为忙碌的一天留一段没有消息提醒的尾声。'],
  迁移: ['远行与外缘', '换到无人熟识的地方，你最先被人记住的那一面，往往与家人眼中的你颇为不同。'],
  仆役: ['朋友与合作', '谁在事情没成的时候仍然认真回话，谁就更值得你下一次先想到。'],
  官禄: ['事业与志向', '能让你忘记时间的工作片段，比一个体面的头衔更能说清你想往哪里走。'],
  田宅: ['居所与归属', '看看家里最舍不得动的那个角落，那里藏着你对安稳二字的理解。'],
  福德: ['心境与福分', '无人催促、也无需证明自己时，你仍愿意反复去做的事，便是养心之处。'],
  父母: ['长辈与师承', '你从长辈那里接过的，除了经验，还有一句可能已不合时宜的“应该如此”。']
}
export const changes: Record<string, string> = {
  禄: '缘起之处，留意那些不费力就能接续的机会',
  权: '担事之处，主动争取也要容人参与',
  科: '声名之处，把默默做成的事讲给人听',
  忌: '牵挂之处，越想求全，越要留些余地'
}

const palaceImages: Record<string, string> = {
  命宫: '镜中人', 兄弟: '同根树', 夫妻: '并蒂灯', 子女: '新发枝',
  财帛: '聚水潭', 疾厄: '一炉火', 迁移: '渡口舟', 仆役: '席间客',
  官禄: '登云梯', 田宅: '檐下月', 福德: '静室香', 父母: '来时路'
}

const pairReadings: Record<string, string> = {
  紫微天府: '帝星临库，善聚人，也善藏锋',
  紫微破军: '一手持印，一手破局，旧规矩常要经你重写',
  紫微七杀: '将星得令，你越是临事，越不肯把决定权交出去',
  紫微天相: '一星执印，一星持衡，既想掌舵，又顾全旁人的体面',
  紫微贪狼: '一边要体面，一边爱新鲜，最怕盛筵散后心里还惦记下一场',
  天机太阴: '月色照机心，白日里没有头绪的事，入夜反而渐渐分明',
  天机巨门: '心中已推演数回，话到嘴边却偏要再问一句缘由',
  天机天梁: '心思转得快，脚下却求稳，最善替旁人寻一条退路',
  太阳太阴: '日月同照，待人时明快，独处时却极细腻',
  太阳巨门: '日出云开，有些事越藏越乱，一经说破便有转机',
  太阳天梁: '日照高梁，遇到不平之事，常是你先站出来说话',
  武曲天府: '金入府库，你不怕积得慢，只怕来路和去向说不清',
  武曲贪狼: '一手拨算盘，一手结人缘，能把兴趣磨成真本事',
  武曲天相: '一分讲实效，一分顾情面，难处常在替人收尾',
  武曲七杀: '锋上见锋，越是旁人推让的难题，越能激起你的胜负心',
  武曲破军: '旧账未清，新局已动，最要紧的是分清舍得与赌气',
  天同太阴: '月映清溪，表面上不争，心里却记得每一次被温柔相待',
  天同巨门: '嘴上说都好，心里还有一句没问出口的话',
  天同天梁: '有福荫也有牵挂，常在照顾旁人时找回自己的安稳',
  廉贞天府: '火藏深库，越在意一件事，越不肯轻易露出声色',
  廉贞贪狼: '既想循规，又想越界，最容易被自己没走过的路吸引',
  廉贞天相: '一星辨是非，一星量轻重，动了真心反而最讲分寸',
  廉贞七杀: '锋芒藏在规矩里，界限一旦划下，便少有回头',
  廉贞破军: '旧约遇新潮，常要先改掉一条习惯，才看得清自己的心意'
}

export function interpret(chart: Chart, index: number) {
  const p = chart.palaces[index]
  const [left, opposite, right] = [4, 6, 8].map(step => chart.palaces[(index+step)%12])
  const borrowed = !p.majorStars.length
  const source = borrowed ? opposite : p
  const [first, second] = source.majorStars.map(s => s.name)
  const [, verse, quality, detail] = stars[first]
  const [theme, advice] = themes[p.name]
  const pair = pairReadings[first + second] ?? pairReadings[second + first]
  const combination = second ? `${first}、${second}同坐${source.earthlyBranch}宫。${pair ?? `一重${quality}，一重${stars[second][2]}`}。` :
    `${first}守${source.earthlyBranch}，${palaceName(p.name)}所照，是你${quality}的一面。`
  const royal = first === '紫微' && second === '天府'
  const opening = borrowed ? `本宫无正曜，借对宫${starNames(source)}来看。` : ''
  const text = royal && p.name === '命宫' && !borrowed ?
    '紫微坐命，天府同宫，是为「紫府同宫」之象。你看似随和，心里却有一杆极准的秤。平日不争先，偏在众人拿不定主意时，三言两语便能定下大局。' :
    opening + combination + (p.name === '命宫' && !pair ? detail : advice)
  const mutations = [...p.majorStars, ...p.minorStars].filter(s => s.mutagen)
    .map(s => `${s.name}化${s.mutagen}，${changes[s.mutagen!]}。`)
  return {
    theme, verse: royal ? '紫府同宫，贵气自藏。' : verse, text, source, borrowed,
    relations: [left, opposite, right],
    deeper: `三方会照${palaceName(left.name)}（${starNames(left)}）、${palaceName(right.name)}（${starNames(right)}），对宫为${palaceName(opposite.name)}（${starNames(opposite)}）。${mutations.join('')}`,
    note: p.name === '命宫' && (!pair || royal) ? advice : `以${first}为引：${detail}`
  }
}

export function forecast(chart: Chart, year: number) {
  const { yearly, age } = chart.horoscope(`${year}-7-1`, 6)
  const main = chart.palaces[yearly.index]
  const cycle = chart.palaces.find(({decadal:{range:[from,to]}}) => age.nominalAge >= from && age.nominalAge <= to)
  const image = palaceImages[main.name]
  const timing = cycle ? `虚岁${cycle.decadal.range.join('至')}，大限行至${palaceName(cycle.name)}，以${themes[cycle.name][0]}为题。` +
    (cycle.index === main.index
      ? `限、年同临一宫，恰似两重月影落在同一处。往年悬而未决的旧题，今年不妨换个答案。`
      : `今岁又逢「${image}」，落笔之处却是${themes[main.name][0]}。`) :
    `今岁取象「${image}」，以${themes[main.name][0]}为题。`
  return {
    ganzhi: yearly.heavenlyStem + yearly.earthlyBranch,
    main, cycle, timing,
    advice: themes[main.name][1],
    mutations: yearly.mutagen.map((star, i) => {
      const p = chart.palaces.find(p => [...p.majorStars, ...p.minorStars].some(s => s.name === star))!
      return { star, palace: p, annualName: yearly.palaceNames[p.index], type: Object.keys(changes)[i] }
    })
  }
}
