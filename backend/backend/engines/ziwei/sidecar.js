#!/usr/bin/env node
/**
 * 紫微斗数规则内核 sidecar。
 *
 * 使用 iztro v2.5.8（MIT）作为排盘内核，支持流派与换日规则配置。
 * 规则复杂且门派差异大，本项目不自研排盘算法，避免编造星曜位置。
 *
 * 协议：POST /calculate  JSON -> JSON
 * 健康：GET  /health
 */
const http = require('node:http');
const iztro = require('iztro');
const { version: IZTRO_VERSION } = require('iztro/package.json');

const PORT = Number(process.env.ZIWEI_SIDECAR_PORT || 8791);

function applySchool(school, ziDayRule) {
  const profiles = {
    zhongzhou: { algorithm: 'zhongzhou', yearDivide: 'normal', ageDivide: 'normal', horoscopeDivide: 'normal' },
    sanhe: { algorithm: 'default', yearDivide: 'normal', ageDivide: 'normal', horoscopeDivide: 'normal' },
    jieqi: { algorithm: 'default', yearDivide: 'exact', ageDivide: 'birthday', horoscopeDivide: 'exact' },
  };
  const selected = profiles[school] || profiles.zhongzhou;
  iztro.astro.config({
    ...selected,
    dayDivide: ziDayRule === 'zi_zheng' ? 'current' : 'forward',
  });
  return selected;
}

function normalizeStars(stars) {
  return (stars || []).map((s) => ({
    name: s.name,
    type: s.type,
    scope: s.scope,
    brightness: s.brightness || null,
    mutagen: s.mutagen || null,
  }));
}

function calculate(input) {
  const {
    solarDate,
    timeIndex = 12,
    gender = '男',
    isFixLeap = true,
    school = 'zhongzhou',
    ziDayRule = 'zi_chu',
    horoscopeDate = null,
  } = input;

  if (!/^\d{4}-\d{1,2}-\d{1,2}$/.test(solarDate || '')) {
    throw new Error('solarDate 格式应为 YYYY-M-D');
  }
  if (!Number.isInteger(timeIndex) || timeIndex < 0 || timeIndex > 12) {
    throw new Error('timeIndex 必须在 0~12 之间');
  }
  if (!['男', '女'].includes(gender)) {
    throw new Error('gender 只能为 男 或 女');
  }

  const config = applySchool(school, ziDayRule);
  const astrolabe = iztro.astro.bySolar(solarDate, timeIndex, gender, isFixLeap, 'zh-CN');

  const palaces = astrolabe.palaces.map((p) => ({
    index: p.index,
    name: p.name,
    heavenlyStem: p.heavenlyStem,
    earthlyBranch: p.earthlyBranch,
    isBodyPalace: Boolean(p.isBodyPalace),
    isOriginalPalace: Boolean(p.isOriginalPalace),
    majorStars: normalizeStars(p.majorStars),
    minorStars: normalizeStars(p.minorStars),
    adjectiveStars: normalizeStars(p.adjectiveStars),
    changsheng12: p.changsheng12,
    boshi12: p.boshi12,
    jiangqian12: p.jiangqian12,
    suiqian12: p.suiqian12,
    decadal: p.decadal ? {
      range: p.decadal.range,
      heavenlyStem: p.decadal.heavenlyStem,
      earthlyBranch: p.decadal.earthlyBranch,
    } : null,
    ages: p.ages || [],
  }));

  const siHua = {};
  for (const palace of palaces) {
    for (const star of [...palace.majorStars, ...palace.minorStars]) {
      if (star.mutagen) {
        siHua[star.mutagen] = siHua[star.mutagen] || [];
        siHua[star.mutagen].push(star.name);
      }
    }
  }

  let horoscope = null;
  if (horoscopeDate && /^\d{4}-\d{1,2}-\d{1,2}$/.test(horoscopeDate)) {
    const h = astrolabe.horoscope(horoscopeDate);
    horoscope = {
      lunarDate: h.lunarDate,
      solarDate: h.solarDate,
      age: h.age,
      decadal: h.decadal,
      yearly: h.yearly,
      monthly: h.monthly,
      daily: h.daily,
    };
  }

  return {
    engine: 'iztro',
    engineVersion: IZTRO_VERSION,
    school,
    schoolConfig: config,
    ziDayRule,
    solarDate: astrolabe.solarDate,
    lunarDate: astrolabe.lunarDate,
    chineseDate: astrolabe.chineseDate,
    time: astrolabe.time,
    timeRange: astrolabe.timeRange,
    sign: astrolabe.sign,
    zodiac: astrolabe.zodiac,
    soul: astrolabe.soul,
    body: astrolabe.body,
    earthlyBranchOfSoulPalace: astrolabe.earthlyBranchOfSoulPalace,
    earthlyBranchOfBodyPalace: astrolabe.earthlyBranchOfBodyPalace,
    fiveElementsClass: astrolabe.fiveElementsClass,
    palaces,
    siHua,
    horoscope,
  };
}

// 单次调用模式：用于测试与 sidecar 未启动时的兜底（node sidecar.js --oneshot）
if (process.argv.includes('--oneshot')) {
  let input = '';
  process.stdin.setEncoding('utf8');
  process.stdin.on('data', (chunk) => { input += chunk; });
  process.stdin.on('end', () => {
    try {
      process.stdout.write(JSON.stringify(calculate(JSON.parse(input || '{}'))));
    } catch (err) {
      process.stderr.write(err.message || String(err));
      process.exitCode = 1;
    }
  });
} else {
  startServer();
}

function startServer() {
  const server = http.createServer((req, res) => {
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.setHeader('Access-Control-Allow-Origin', '*');

  if (req.method === 'OPTIONS') {
    res.writeHead(204);
    return res.end();
  }

  if (req.method === 'GET' && req.url === '/health') {
    res.writeHead(200);
    return res.end(JSON.stringify({ ok: true, engine: 'iztro', version: IZTRO_VERSION }));
  }

  if (req.method !== 'POST' || req.url !== '/calculate') {
    res.writeHead(404);
    return res.end(JSON.stringify({ error: 'not found' }));
  }

  let body = '';
  req.on('data', (chunk) => {
    body += chunk;
    if (body.length > 1024 * 128) req.destroy();
  });
  req.on('end', () => {
    try {
      const result = calculate(JSON.parse(body || '{}'));
      res.writeHead(200);
      res.end(JSON.stringify(result));
    } catch (err) {
      res.writeHead(400);
      res.end(JSON.stringify({ error: err.message || String(err) }));
    }
  });
});

  server.listen(PORT, '127.0.0.1', () => {
    console.log(`[zhiming-ziwei] iztro ${IZTRO_VERSION} sidecar listening on http://127.0.0.1:${PORT}`);
  });
}
