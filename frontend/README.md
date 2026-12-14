# 玄星斋 · 前端

React 19 + TypeScript + Vite 单页应用。紫微斗数以手绘 SVG 罗盘呈现：360° 刻度、金色渐变、十二宫扇区可点选、三方四正金线连线、八卦与太极核心。八字、占星、塔罗、老黄历、术语百科由后端 API 提供。

## 运行

需要 Node 18+，且后端 API 在 `127.0.0.1:8000`（见仓库根目录说明）。

```bash
npm install
npm run dev -- --host 127.0.0.1 --port 5176
```

打开 http://127.0.0.1:5176 。`npm test` 运行排盘回归测试；`npm run build` 产出 `dist/`。

## 结构

- `src/Dial.tsx` — SVG 紫微罗盘（扇区、三方四正连线、全屏观盘）
- `src/reading.ts` — 排盘（iztro）、星曜肖像、双星组合、宫位主题、流年
- `src/Panels.tsx` — 生辰表单、档案、流年、星曜图鉴、宫位详解、会员、命书
- `src/api.ts` — 游客会话与 API 客户端
- `src/BaziPage / AstroPage / TarotPage / AlmanacPage / GlossaryPage` — 五个引擎/内容页
- `src/style.css` / `src/engine.css` — 金色主题与页面样式

## 体验路径

1. 首页为可复现示例盘，点「重新排盘」输入公历或农历生辰。
2. 点选宫位查看三方四正、主星、亮度、四化与解读；流年取指定年份。
3. 命主信息旁书签保存本机档案，「命盘档案」可切换或删除。
4. 导航切换八字 / 占星 / 塔罗 / 老黄历 / 术语，数据走后端。
5. 会员中心开启完整命书，可打印或另存为 PDF。

中文字体（马善政楷体、思源宋体）与排盘依赖随包本地分发。`art/paint.py` 用 Python 绘制山水与星云纹理，成品已在 `public/`，启动无需 Python。