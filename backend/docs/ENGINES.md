# 命理引擎说明

## 统一契约

```python
class MetaphysicsEngine:
    def calculate(self, input_data, rule_version=None) -> dict  # 计算
    def validate(self, result) -> list[str]                      # 校验
    def explain(self, result) -> dict                            # 仅供 AI 引用的事实
```

`calculate` 的输出必须包含 `rule_version` / `engine_version`，相同输入 + 相同规则版本结果一致。

## 八字 `bazi-2026.1`

- **内核**：lunar-python 1.3.11（MIT）。负责农历/节气、四柱、藏干、十神、纳音、十二长生、大运、流年。
- **自研部分**：
  - 真太阳时 = clock time + (出生地经度 − 时区标准子午线)×4 分钟 + 均时差（NOAA 简化式，精度约 ±0.5 分钟）。
  - 子初换日 `setSect(1)`（23 点算当日），子正换日 `setSect(2)`（23 点算次日）。
  - 五行评分：天干 1.0、地支本气 1.2 / 中气 0.6 / 余气 0.3、月令 +2.0、季节旺 +0.8。只做结构化描述，不等同传统旺衰结论。
  - 神煞：天乙贵人、文昌贵人、禄神、羊刃（以日干查）与驿马、桃花、华盖（以年支三合局查），每条带 `school` 与 `source`。
  - 流月：五虎遁元。
- **限制**：未知出生时刻时辰柱为占位，校验会给出 issue，AI 不得解读时柱。

## 紫微 `ziwei-iztro-2.5.8`

- **内核**：iztro 2.5.8（MIT），Node sidecar，HTTP `/calculate`。
- **流派配置**：中州派 `algorithm=zhongzhou`、三合派 `algorithm=default`、节气派 `yearDivide=exact/ageDivide=birthday`；子初/子正映射 `dayDivide=forward/current`。
- **输出**：十二宫、命宫/身宫、五行局、主星/辅星/杂曜、亮度、四化、大限，可选流曜（`horoscope_date`）。
- **为什么不自研**：紫微安星规则复杂且门派差异大，自研易出现不可验证的星曜位置；引入 MIT 内核可追溯版本。

## 塔罗 `tarot-2026.1`

- 78 张韦特体系牌，中文正逆位关键词与释义为本项目原创内容。
- 5 种牌阵：单张、三张、爱情（5）、事业（4）、凯尔特十字（10）。
- 随机源 `secrets.SystemRandom`，Fisher-Yates 不放回抽样，正逆位各 50%。
- 抽牌记录与明细落库，刷新不会重新生成。测试可传 `rng_seed` 复现。

## 占星 `astro-2026.1`

- **星历**：Astronomy Engine 2.1.19（MIT），地心黄道视位置。
- **上升/中天**：地方恒星时 + RAMC + 黄赤交角计算；已用春分/夏至等基准校验。
- **宫位**：Porphyry（默认）、Equal、Whole Sign。四个象限按黄经弧等分，宫头对角关系精确（ASC/ASC+180、MC/MC+180）。
- **相位**：合 0°（8°）、冲 180°（8°）、刑 90°（6°）、拱 120°（6°）、六合 60°（4°）及次要相位。
- **逆行**：相邻半日黄经差分。
- **限制**：不提供北交点等虚点。

## AI 输出校验

1. 禁用词：一定/必然/注定/确诊/稳赚/保证收益/一定离婚 等。
2. 事实一致性：输出中若出现事实清单未提供的星曜/四化名称，判定失败。
3. 失败或模型不可用时自动回退到规则化事实复述。
