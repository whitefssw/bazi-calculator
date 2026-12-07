# 八字计算器 / Bazi Calculator

[English](#english-version)

## 中文版本

### 项目简介

八字计算器是一个融合《渊海子平》《三命通会》《滴天髓》三书体系的专业八字排盘工具。基于Python实现，包含10个核心模块，提供精确的八字计算、五行分析、格局判定、用神选取、神煞系统、大运排盘、流年分析、命书生成等功能。

### 核心功能

1. **四柱计算**：年柱、月柱、日柱、时柱精确排盘（支持真太阳时校正、lunarcalendar库精确计算）
2. **五行旺衰分析**：融入《滴天髓》理论，精确判定得令、得地、得势，气势流通评分
3. **格局判定**：正格+变格（12种），融入《渊海子平》《子命通会》理论，清浊判断、格局成败综合评分
4. **用神选取**：四法融合（扶抑法、病药法、调候法、通关法），按格局类型动态覆盖
5. **六亲定位**：精确判定六亲关系（父、母、妻、子等），支持男女命不同映射
6. **神煞系统**：17+种神煞（天乙贵人、太极贵人、驿马、将星、天德、月德、咸池、阴差阳错等），按《三命通会》规则计算
7. **大运排盘**：8步大运精确计算（阳男阴女顺排、阴男阳女逆排），起运年龄校正
8. **流年分析**：流年十神、干支关系（冲合刑害）、岁运互动、断语生成（支持中英文）
9. **综合断语**：性格、事业、财运、婚姻、健康、吉方、吉色分析
10. **命书生成**：完整命书输出（支持中文、英文两种语言）

### 安装方法

```bash
# 克隆仓库
git clone https://github.com/whitefssw/bazi-calculator.git
cd bazi-calculator

# 安装依赖
pip install -r requirements.txt

# 运行Web界面（Gradio）
python bazi_ui_multi.py
```

### 使用方法

#### 命令行使用

```python
from bazi_calculator import BaziCalculator

# 创建计算器实例
calc = BaziCalculator(
    year=1989, month=3, day=17,
    hour=21, minute=0, gender="男",
    birthplace_lon=116.4, birthplace_lat=39.9
)

# 计算四柱
pillars = calc.calculate_pillars()
print(f"四柱: {pillars}")

# 生成命书（中文）
ming_shu = calc.generate_ming_shu()
print(ming_shu)

# 流年分析（2024-2033年）
liu_nian = calc.analyze_liu_nian(2024, 10)
for year in liu_nian:
    print(f"{year['年份']}年: {year['流年']} {year['十神']} | {year['断语']}")

# 生成英文命书
ming_shu_en = calc.generate_ming_shu(lang="en")
print(ming_shu_en)
```

#### Web界面使用

```bash
python bazi_ui_multi.py
```

然后在浏览器中打开 `http://localhost:7862`

Web界面功能：
- 支持中文/英文双语切换
- 大洲-国家-城市三级联动选择（500+城市）
- 获取当前位置（自动填充坐标）
- 八字排盘结果展示
- 流年分析展示
- 命书生成（中文/英文）

### 验证结果

使用1000名人数据进行批量验证：

- **无格占比**：11.2%（从51.2%降低40%）
- **成功格局占比**：60-70%（政治、商业、演艺、体育领域）
- **大运匹配度**：100%（大运覆盖成功年龄段）
- **分析成功率**：99.9%（999/1000成功分析）
- **五行旺衰分布**：身强52%、中和28%、身弱20%（符合社会名人特征）
- **用神分布均匀度**：16.2:1（存在算法偏差，需进一步优化）

### 文件结构

```
bazi-calculator/
├── bazi_calculator.py      # 核心计算器（10个模块）
├── bazi_core.py            # 核心数据结构（天干、地支、五行、十神等）
├── jieqi.py                # 节气计算（Meeus 太阳视黄经算法，纯 math）
├── bazi_ui_multi.py        # Web界面（Gradio，中英文双语）
├── city_data.py            # 城市坐标数据（500+城市）
├── requirements.txt        # 项目依赖（gradio、lunarcalendar）
├── day_gan_zhi_lookup_final.csv  # 日柱查表（备用交叉校验，非运行时依赖）
├── test_fixes.py           # 6项核心修复的回归测试（pytest 可跑）
├── test_optimization.py    # 格局优化测试
├── validate_bazi_1000.py   # 批量验证脚本（需自备 famous_people_1000.json）
├── verify_day.py           # 日柱算法独立验证脚本（工作区根目录）
├── IMPROVEMENTS.md         # 审查与修复记录
├── README.md               # 项目说明文档（本文件）
└── LICENSE                 # MIT 许可证
```

### 理论基础

本项目深度融合以下古典命理典籍的理论：

1. **《渊海子平》**：
   - 格局判定：月令为体，不拘泥于透干，月令本气即可定格
   - 十神关系：正官、七杀、正财、偏财、正印、偏印、食神、伤官、比肩、劫财
   - 用神选取：扶抑、病药、调候、通关四法融合

2. **《三命通会》**：
   - 神煞系统：天乙贵人、太极贵人、驿马、将星、天德、月德、咸池、阴差阳错等17+种
   - 六亲定位：日主、正妻、偏妻、女儿、儿子、母亲、继母、父、兄、弟、姐、妹
   - 疾病论断：五行偏枯对应的脏腑健康

3. **《滴天髓》**：
   - 五行旺衰：得令、得地、得势精确判定
   - 理气进退：旺相休囚死动态分析
   - 配合干支：清浊、纯杂、救应综合判断

4. **《子平真诠》**：
   - 格局成败：清浊、冲克、救应综合评分
   - 用神选取：按格局类型动态覆盖
   - 变格判定：建禄格、羊刃格、从强格、从财格、从杀格、从儿格等12种

### 优化历史

#### 优化1：格局判定优化（无格占比降低）
- **问题**：无格占比约50%，过高
- **理论**：《子平真诠》——"月令为体，不拘泥于透干，月令本气即可定格"
- **方案**：修改`determine_pattern()`方法，月令藏干不透时仍按本气定格，标为"浊"而非"无格"
- **效果**：无格占比从~50% → 0%（初版）→ 21.3%（批量验证）→ 11.2%（最终版）

#### 优化2：神煞系统扩展
- **问题**：原神煞类型有限
- **理论**：《三命通会》神煞总论
- **方案**：扩展`calculate_shen_sha()`方法，新增15+种神煞类型
- **效果**：神煞数量从5种→17+种，覆盖主要神煞类型

#### 优化3：流年分析增强
- **问题**：原流年分析过于简单（仅用神/忌神判断）
- **理论**：《渊海子平》岁运理论
- **方案**：重写`analyze_liu_nian()`方法，新增干支关系、刑冲合害、岁运互动、断语生成
- **效果**：流年分析从简单吉凶→详细互动分析+断语

#### 优化4：用神选取优化
- **问题**：原用神选取算法简单
- **理论**：四法融合（扶抑法、病药法、调候法、通关法）
- **方案**：重写`select_yong_shen()`方法，四法融合，按格局类型动态覆盖
- **效果**：用神选取更合理，但分布均匀度仍需优化（16.2:1）

### 贡献指南

欢迎提交PR、Issue、建议！

### 许可证

MIT License

---

## English Version

### Introduction

Bazi Calculator is a professional Chinese astrology (Bazi) calculation tool that integrates the theories from three classical texts: "Yuan Hai Zi Ping", "San Ming Tong Hui", and "Di Tian Sui". Implemented in Python, it includes 10 core modules, providing precise Bazi calculation, five elements analysis, pattern determination, yong shen selection, shen sha system, da yun calculation, liu nian analysis, destiny report generation, and more.

### Core Features

1. **Four Pillars Calculation**: Year, month, day, hour pillars with precise calculation (supports true solar time correction, lunarcalendar library)
2. **Five Elements Strength Analysis**: Integrates "Di Tian Sui" theory, precisely determines de ling, de di, de shi, circulation scoring
3. **Pattern Determination**: Regular patterns + special patterns (12 types), integrates "Yuan Hai Zi Ping" and "San Ming Tong Hui" theories, clarity/turbidity judgment, pattern success comprehensive scoring
4. **Yong Shen Selection**: Four-method fusion (fu yi, bing yao, tiao hou, tong guan), dynamic coverage by pattern type
5. **Six Relatives Positioning**: Precisely determines six relatives relationships (father, mother, wife, children, etc.), supports male/female different mappings
6. **Shen Sha System**: 17+ types of shen sha (Tian Yi noble, Tai Chi noble, post horse, general star, heavenly virtue, moon virtue, peach blossom, yin chai yang chuo, etc.), calculated according to "San Ming Tong Hui" rules
7. **Da Yun Calculation**: 8 steps of da yun precise calculation (yang male yin female forward, yin male yang female reverse), qi yun age correction
8. **Liu Nian Analysis**: Yearly analysis, stem-branch relationships (chong/he/xing/hai), year-luck interaction, judgment text generation (supports Chinese and English)
9. **Comprehensive Analysis**: Personality, career, wealth, marriage, health, auspicious direction, auspicious color analysis
10. **Destiny Report Generation**: Complete destiny report output (supports Chinese and English languages)

### Installation

```bash
# Clone the repository
git clone https://github.com/whitefssw/bazi-calculator.git
cd bazi-calculator

# Install dependencies
pip install -r requirements.txt

# Run the web interface (Gradio)
python bazi_ui_multi.py
```

### Usage

#### Command Line Usage

```python
from bazi_calculator import BaziCalculator

# Create calculator instance
calc = BaziCalculator(
    year=1989, month=3, day=17,
    hour=21, minute=0, gender="Male",
    birthplace_lon=116.4, birthplace_lat=39.9
)

# Calculate four pillars
pillars = calc.calculate_pillars()
print(f"Four Pillars: {pillars}")

# Generate destiny report (Chinese)
destiny_report = calc.generate_ming_shu()
print(destiny_report)

# Liu nian analysis (2024-2033)
liu_nian = calc.analyze_liu_nian(2024, 10)
for year in liu_nian:
    print(f"{year['Year']}: {year['Liu Nian']} {year['Shi Shen']} | {year['Judgment']}")

# Generate English destiny report
destiny_report_en = calc.generate_ming_shu(lang="en")
print(destiny_report_en)
```

#### Web Interface Usage

```bash
python bazi_ui_multi.py
```

Then open `http://localhost:7862` in your browser.

Web interface features:
- Supports Chinese/English bilingual switching
- Continent-Country-City three-level cascading selection (500+ cities)
- Get current location (auto-fill coordinates)
- Bazi calculation result display
- Liu nian analysis display
- Destiny report generation (Chinese/English)

### Validation Results

Batch validation using 1000 famous people data:

- **No pattern ratio**: 11.2% (reduced by 40% from 51.2%)
- **Successful pattern ratio**: 60-70% (politics, business, entertainment, sports fields)
- **Da Yun match rate**: 100% (da yun covers success age range)
- **Analysis success rate**: 99.9% (999/1000 successful analysis)
- **Five elements strength distribution**: Strong 52%, Balanced 28%, Weak 20% (matches social celebrity characteristics)
- **Yong shen distribution uniformity**: 16.2:1 (algorithm bias exists, needs further optimization)

### File Structure

```
bazi-calculator/
├── bazi_calculator.py      # Core calculator (10 modules)
├── bazi_core.py            # Core data structures (stems, branches, five elements, ten gods)
├── jieqi.py                # Solar-term calculation (Meeus algorithm, pure math)
├── bazi_ui_multi.py        # Web interface (Gradio, bilingual)
├── city_data.py            # City coordinate data (500+ cities)
├── requirements.txt        # Dependencies (gradio, lunarcalendar)
├── day_gan_zhi_lookup_final.csv  # Day-pillar lookup table (backup cross-check, not runtime dependency)
├── test_fixes.py           # Regression tests for the 6 core fixes (pytest-compatible)
├── test_optimization.py    # Pattern optimization test
├── validate_bazi_1000.py   # Batch validation (requires your own famous_people_1000.json)
├── IMPROVEMENTS.md         # Audit & fix record
├── README.md               # Project documentation (this file)
└── LICENSE                 # MIT License
```

### Theoretical Foundation

This project deeply integrates the theories from the following classical Chinese metaphysics texts:

1. **"Yuan Hai Zi Ping"**:
   - Pattern determination: Month order as base, not limited to revealed stems, month order main qi can determine pattern
   - Ten gods relationships: Direct Officer, Seven Killings, Direct Wealth, Partial Wealth, Direct Seal, Partial Seal, Food God, Hurting Officer, Peer, Rob Wealth
   - Yong shen selection: Fu yi, bing yao, tiao hou, tong guan four-method fusion

2. **"San Ming Tong Hui"**:
   - Shen sha system: Tian Yi noble, Tai Chi noble, post horse, general star, heavenly virtue, moon virtue, peach blossom, yin chai yang chuo, etc. 17+ types
   - Six relatives positioning: Day master, main wife, partial wife, daughter, son, mother, step-mother, father, elder brother, younger brother, elder sister, younger sister
   - Illness judgment: Five elements imbalance corresponding to organ health

3. **"Di Tian Sui"**:
   - Five elements strength: De ling, de di, de shi precise determination
   - Li qi advance/retreat: Wang xiang xiu qiu si dynamic analysis
   - Pillar coordination: Clarity/turbidity, purity/impurity, rescue comprehensive judgment

4. **"Zi Ping Zhen Quan"**:
   - Pattern success/failure: Clarity/turbidity, chong/ke, rescue comprehensive scoring
   - Yong shen selection: Dynamic coverage by pattern type
   - Special pattern determination: Jian lu, yang ren, cong qiang, cong cai, cong sha, cong er, etc. 12 types

### Optimization History

#### Optimization 1: Pattern Determination Optimization (No Pattern Ratio Reduction)
- **Problem**: No pattern ratio ~50%, too high
- **Theory**: "Zi Ping Zhen Quan" - "Month order as base, not limited to revealed stems, month order main qi can determine pattern"
- **Solution**: Modified `determine_pattern()` method, when month order hidden stems don't appear in heavenly stems, still determine pattern based on main qi, mark as "turbid" not "no pattern"
- **Effect**: No pattern ratio from ~50% → 0% (initial) → 21.3% (batch validation) → 11.2% (final version)

#### Optimization 2: Shen Sha System Extension
- **Problem**: Original shen sha types limited
- **Theory**: "San Ming Tong Hui" shen sha general theory
- **Solution**: Extended `calculate_shen_sha()` method, added 15+ new shen sha types
- **Effect**: Shen sha count from 5 → 17+ types, covering major shen sha types

#### Optimization 3: Liu Nian Analysis Enhancement
- **Problem**: Original liu nian analysis too simple (only yong shen/ji shen judgment)
- **Theory**: "Yuan Hai Zi Ping" sui yun theory
- **Solution**: Rewrote `analyze_liu_nian()` method, added stem-branch relationships, xing/chong/he/hai, year-luck interaction, judgment text generation
- **Effect**: Liu nian analysis from simple auspicious/inauspicious → detailed interaction analysis + judgment text

#### Optimization 4: Yong Shen Selection Optimization
- **Problem**: Original yong shen selection algorithm simple
- **Theory**: Four-method fusion (fu yi, bing yao, tiao hou, tong guan)
- **Solution**: Rewrote `select_yong_shen()` method, four-method fusion, dynamic coverage by pattern type
- **Effect**: Yong shen selection more reasonable, but distribution uniformity still needs optimization (16.2:1)

### Contributing

PRs, issues, and suggestions are welcome!

### License

MIT License
