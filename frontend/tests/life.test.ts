import test from 'node:test'
import assert from 'node:assert/strict'
import { buildBaziLife, buildAstroLife } from '../src/lifeReading.ts'

const bazi = {
  pillars: { year: { stem: '壬', branch: '申' }, month: { stem: '丙', branch: '午' }, day: { stem: '乙', branch: '丑' }, hour: { stem: '辛', branch: '巳' } },
  ten_gods: { year: '正印', month: '伤官', hour: '七杀' },
  five_elements: { day_element: '木', percentages: { 木: 7, 火: 36, 土: 21, 金: 21, 水: 15 } },
  strength: { label: '身弱' },
  luck_cycles: {
    da_yun: [{ gan_zhi: '己酉', start_year: 2018, end_year: 2027, ten_god: '偏财' }],
    liu_nian: [{ year: 2026, gan_zhi: '丙午', ten_god: '伤官' }],
  },
}

const astro = {
  sun_sign: '双子', moon_sign: '摩羯', ascendant_sign: '狮子',
  aspects: [{ body_a_name: '冥王星', body_b_name: '中天', aspect_name: '对相', orb: 0.8 }],
  planets: [
    { body: 'Saturn', sign: '水瓶', house: 6 },
    { body: 'Venus', sign: '双子' },
    { body: 'Mars', sign: '金牛' },
  ],
}

test('八字生活解读非空且无 undefined', () => {
  const blocks = buildBaziLife(bazi)
  assert.ok(blocks.length >= 4)
  for (const b of blocks) {
    assert.ok(b.title && b.text)
    assert.doesNotMatch(b.text, /undefined|NaN/)
  }
})

test('占星生活解读非空且无 undefined', () => {
  const blocks = buildAstroLife(astro)
  assert.ok(blocks.length >= 5)
  for (const b of blocks) {
    assert.ok(b.title && b.text)
    assert.doesNotMatch(b.text, /undefined|NaN/)
  }
})

test('空命盘不崩溃', () => {
  assert.ok(Array.isArray(buildBaziLife({})))
  assert.ok(Array.isArray(buildAstroLife({})))
})
