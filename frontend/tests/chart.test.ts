import test from 'node:test'
import assert from 'node:assert/strict'
import { cast, example, forecast, interpret, stars } from '../src/reading.ts'

test('紫府同宫、三方四正与年干四化', () => {
  const chart = cast(example)
  assert.equal(chart.chineseDate, '乙亥 甲申 乙亥 壬午')
  assert.deepEqual(chart.palaces[0].majorStars.map(s => s.name), ['紫微', '天府'])
  assert.deepEqual(interpret(chart, 0).relations.map(p => p.name), ['官禄', '迁移', '财帛'])
  assert.deepEqual(forecast(chart, 2026).mutations.map(m => m.star), ['天同', '天机', '文昌', '廉贞'])
})

test('农历换算、无效日期校验和晚子换日', () => {
  const lunar = { ...example, calendar: '农历' as const, date: '1995-07-17' }
  assert.equal(cast(lunar).solarDate, cast(example).solarDate)
  assert.throws(() => cast({ ...lunar, leap: true }))
  assert.throws(() => cast({ ...example, date: '1999-02-29' }))
  assert.equal(cast({ ...lunar, hour: 12 }).rawDates.lunarDate.lunarDay, 18)
  const leap = cast({ ...lunar, date: '2023-02-01', leap: true })
  assert.equal(leap.solarDate, '2023-3-22')
})

test('岁运合参按虚岁取大限，童限及超出大限范围时只取流年', () => {
  const chart = cast(example)
  assert.equal(forecast(chart, 1996).cycle, undefined)
  assert.equal(forecast(chart, 2026).cycle?.name, '福德')
  assert.equal(forecast(chart, 2026).main.name, '官禄')
  assert.equal(forecast(chart, 2029).cycle?.name, '田宅')
  assert.equal(forecast(cast({...example,date:'1901-01-01'}), 2099).cycle, undefined)
})

test('覆盖不同时辰、年干、性别、空宫与四化落点', () => {
  for (let day = 1; day <= 28; day++) {
    const chart = cast({ ...example, date: `${1980 + day}-02-${day}`, hour: day%13, gender: day%2 ? '男' : '女' })
    assert.equal(chart.palaces.length, 12)
    for (const p of chart.palaces) {
      const r = interpret(chart, p.index)
      assert.ok(r.source.majorStars.length)
      for (const s of r.source.majorStars) assert.ok(stars[s.name])
      assert.doesNotMatch(r.text + r.note + r.deeper, /undefined/)
    }
    const f = forecast(chart, 2020+day)
    assert.doesNotMatch(f.timing, /undefined/)
    for (const m of f.mutations) assert.ok(m.palace)
  }
})
