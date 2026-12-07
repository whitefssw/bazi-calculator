# bazi-calculator 改造建议清单（可直接照做）

> 基于 2026-12-07 对 master 分支的逐行审查 + 独立算法验证。
> 每条给出「问题 / 证据 / 修复」。按优先级排列。
>
> **更新（2026-12-07）：P0 的 6 项已全部修复**，见文末「修复记录」。
> 回归测试 `test_fixes.py`：25 PASS / 0 FAIL。

---

## P0 — 命理正确性硬伤（影响排盘结果）

### 1. 月令（月柱地支）用写死日期近似，不用真节气 ✗
- **证据**：`bazi_calculator.py` 的 `get_month_zhi()` 名义调用 lunarcalendar，实际 `try` 块里什么都没算，直接 `return _get_month_zhi_by_approx(...)`。该函数把立春写死 2/4、惊蛰 3/6、清明 4/5……（`elif (month == 2 and day >= 4)` 等）。
- **影响**：八字以「节」分月，不是以月首。节气交节时刻每年浮动 1 天，写死日期会让临界日（如 2/3–2/5 出生）的月柱错误，进而影响格局、旺衰、大运顺逆。
- **修复**：用 `lunarcalendar` 或直接引入 `sxtwl`/`cnlunar` 取每年 12 个「节」的精确日期时间，按 `出生时刻 >= 节时刻` 判定月令。已装依赖里 lunarcalendar 有节气能力，建议先查其 API。

### 2. 年柱分界写死「2 月 4 日」✗
- **证据**：`get_gan_zhi_year()` 里 `if d.month < 2 or (d.month == 2 and d.day < 4): target_year = d.year - 1`。
- **影响**：立春并非每年 2/4 同一时刻。临界日年柱可能错。
- **修复**：与第 1 条共用节气表，以「立春交节时刻」为年界，而非固定日期。

### 3. 起运年龄是拍脑袋拟合，不是传统算法 ✗
- **证据**：`calculate_da_yun()` 里 `start_age = 5 if is_yin_year else 4`（顺排）/ `7 if is_yang_year else 6`（逆排），注释明写「根据样本调整」。
- **影响**：起运岁数直接决定大运覆盖的人生阶段，当前值是为了让名人「成功年龄段」被覆盖而反向拟合的。
- **修复**：按传统——顺排数到下一个「节」，逆排数到上一个「节」，**3 天 = 1 岁，1 天 = 4 个月**，余数换算月日；阳男阴女顺、阴男阳女逆。

### 4. 用神列表用 `set()` 导致顺序不确定 ✗
- **证据**：`select_yong_shen()` 末尾 `self.yong_shen = list(set(...))`（1013–1015 行）。实测在 `PYTHONHASHSEED=0/1/42` 三个进程下 `list(set({"金","木","水","火","土"}))` 给出三种不同顺序。
- **影响**：`_judge_ji_fang()` / `_judge_ji_se()` 都用 `self.yong_shen[0]` 决定吉方吉色——同一命盘不同次运行会给出不同吉方吉色。这是确定性 bug。
- **修复**：改用保序去重 `list(dict.fromkeys(...))`（该文件前面已有正确写法，最后一步却退化成 set）。

### 5. `bazi_core.py` 神煞「将星」表重复键覆盖 ✗
- **证据**：`SHEN_SHA["将星"]` 中「子」「未」「寅」「申」各定义两次，Python 后者覆盖前者。实测最终 `子→未`（第一次的 `子→申` 丢失），`未→丑`，`寅→申`，`申→寅`。
- **影响**：将星判定错误。
- **修复**：核对《三命通会》将星表（三合局帝旺：申子辰见子、寅午戌见午、巳酉丑见酉、亥卯未见卯），每个地支键只保留一条，删除重复行。

---

## P1 — 命理规则精度（不算 crash，但偏离经典）

### 6. 天乙贵人只查年支/日支，漏月支时支
- **证据**：`calculate_shen_sha()` 中 `tianyi_list = SHEN_SHA["天乙贵人"].get(day_gan, [])`，然后 `if year_zhi in tianyi_list or day_zhi in tianyi_list`。`all_zhis` 明明有四个地支却没用全。
- **修复**：改为 `if any(z in tianyi_list for z in all_zhis)`。

### 7. 真太阳时用「北京经度 116.4」做基准且均时差是正弦近似
- **证据**：`calculate_true_solar_time()` 用 `lon_diff = birthplace_lon - 116.4`；`_get_approx_equation_of_time()` 用 `14.5 * sin(2π(day_of_year-80)/365)`。
- **影响**：真太阳时误差可达十余分钟，临界时辰会错。日界/时辰界附近尤其敏感。
- **修复**：经度基准改用东经 120°（北京时间标准子午线）；均时差用天文公式或查表；跨日界要正确处理日期进位。

### 8. 用神「天干/五行」类型混用
- **证据**：`select_yong_shen()` 中按格局覆盖时，有的分支 `yong_shen = [ke_day, ...]`（ke_day 是**天干**），有的用 `WU_XING_SHENG.get(day_wu_xing)`（返回**五行**）。最后 `self.yong_shen` 里天干和五行混装。
- **影响**：`_judge_ji_fang/_judge_ji_se` 只认五行字符串，遇到天干就落到默认分支，吉方吉色失真。
- **修复**：统一用神的数据层——要么全用天干，要么全用五行，在输出层再做映射。

### 9. 大运起运年龄硬编码与验证脚本相互依赖
- **证据**：`validate_bazi_1000.py` 的 `validate_da_yun_matching()` 检查「大运是否覆盖成功年龄段」，而成功年龄段是人为定义的（政治 35–60、商业 30–55…）。README 宣称「大运匹配度 100%」正是这种拟合的产物。
- **影响**：验证是自我印证，不能证明命理准确性。
- **修复**：验证脚本应改为检验「算法是否符合传统起运公式」，而不是「是否覆盖预设成功年龄」。

---

## P2 — 工程与文档

### 10. README 与仓库实际内容脱节 ✗
- **证据**：README 文件结构列了 `famous_people_1000.json`、`data/`、`modules/`、`utils/`，仓库中均不存在；安装地址仍是 `https://github.com/yourusername/bazi-calculator.git` 占位符；`validate_bazi_1000.py` 依赖那个不存在的 JSON，直接跑会 FileNotFoundError。
- **修复**：删掉不存在的文件条目，替换真实仓库地址；要么补上 `famous_people_1000.json`，要么把验证脚本改成可选数据。

### 11. 没有 LICENSE 文件（却声称 MIT）
- **修复**：在仓库根目录加 LICENSE（MIT 全文），填作者与年份。

### 12. 日柱查表 CSV 未被使用
- **证据**：仓库有 `day_gan_zhi_lookup_final.csv`（1.4MB），代码里 grep 不到任何引用，日柱实际用 `_calc_day_gan_zhi` 公式算。
- **说明**：**经过独立验证，这个公式本身是正确的**（见下方验证结论），所以「没用 CSV」不构成 correctness bug，只是冗余资产。可保留作为交叉校验或删除。

### 13. 无自动化测试框架
- **修复**：用 pytest 把 `test_optimization.py` / 日柱基准 / 节气临界日写成回归测试，接入 CI。

---

## 附：日柱算法独立验证结论

仓库 `_calc_day_gan_zhi()` 以 `2000-01-01 戊午` 为基准，用 60 甲子周期推算。
验证方法：
1. 取 4 个权威万年历锚点（[2000-01-01 戊午](https://www.qmrl888.com/2000-1-1.html)、[1949-10-01 甲子](https://wannianrili.bmcx.com/1949-10-01__wannianrili/)、[2024-01-01 甲子](https://www.qmrl888.com/2024-1-1.html)、[2024-02-10 甲辰](https://www.qmrl888.com/2024-2-10.html)）——**4/4 全部吻合**。
2. 用独立 JDN（儒略日）算法以 1949-10-01 甲子为锚点交叉验证 1900–2050 年 441 个采样点——**仓库算法 vs 独立算法 0 处不一致**。

**结论：日柱算法正确，无需修改。** 唯一要改的是代码注释：`get_day_gan_zhi()` 里写「2024-01-01 为癸卯日」是错的，实际是甲子日（癸卯是 2024 的**年**干支，不是日柱）。

> 验证脚本见工作区 `verify_day.py`，可重跑。

---

## 修复记录（2026-12-07）

P0 的 6 项已全部修复并落盘：

| # | 问题 | 修复方式 | 验证 |
|---|---|---|---|
| 1 | 月柱写死节气日期 | 新增 `jieqi.py`（Meeus 太阳视黄经算法，误差 <7 分钟），`get_month_zhi()` 改按 12 节精确交节时刻判定 | 立春前后丑→寅、惊蛰前后寅→卯，PASS |
| 2 | 年柱写死 2/4 | `get_gan_zhi_year()` 改用立春交节时刻判定 | 立春前癸卯、立春后甲辰，PASS |
| 3 | 起运年龄拍脑袋 | 改传统算法：顺/逆数到相邻节，3 天 = 1 岁、余数折月 | 起运岁数=天数/3，PASS |
| 4 | 用神顺序随机化 | `list(set(...))` → `list(dict.fromkeys(...))` | 跨 4 个 hash seed 输出一致，PASS |
| 5 | 将星表重复键覆盖 | 按三合局帝旺重排，12 支各一键 | 键数=12，子→子/申→子等，PASS |
| 6a | 天乙贵人漏查月/时支 | 改为 `any(z in tianyi_list for z in all_zhis)` | PASS |
| 6b | 真太阳时经度基准错 | `116.4` → `120.0`（北京时间标准子午线） | PASS |

配套新增：
- `jieqi.py` — 节气计算模块（纯 math，无第三方依赖）
- `test_fixes.py` — 6 项修复的回归测试（25 PASS / 0 FAIL）
- `probe_order.py` — 跨 hash seed 顺序稳定性探针
- `bazi_calculator.py` 顶部 `import lunarcalendar` 改为可选（try/except），无该依赖也能运行

> 注意：修复后四柱与大运结果会与旧版不同（这是正确的——旧版节气/起运是错的）。
> 例如 1990-05-15 12:30 男命：旧版起运 4/5 岁固定值，新版按节气算得 7 岁 3 个月起运。

---

## P1/P2 修复记录（2026-12-07 续）

| # | 问题 | 修复方式 | 验证 |
|---|---|---|---|
| 7 | 均时差用正弦近似（误差数分钟） | `NOAA` 天文公式，真太阳时 = 平太阳时 + EoT（去掉旧负号） | 4 个日期对比 timeanddate：误差 ≤0.33 分钟 |
| 8 | 用神天干/五行混用，吉方吉色取 [0] 落默认 | 新增 `_yongshen_wuxing()`，天干→五行归一；中日英吉方吉色统一用它 | `test_yongshen_wuxing_normalization` PASS |
| 9 | 验证脚本「大运覆盖成功年龄」自我印证 | `validate_da_yun_algorithm()` 改检验传统算法：顺逆+干支步长+3天=1岁 | 数据缺失时优雅降级，不再崩溃 |
| 10 | README 列不存在文件、安装地址是占位符 | 重排文件结构（中英两处），替换真实地址，标注 CSV 为可选校验 | 已对齐实际仓库 |
| 11 | 声称 MIT 却无 LICENSE | 补 `LICENSE`（MIT 全文，2026 whitefssw） | 文件已建 |
| 12 | 1.4MB 日柱 CSV 从未被使用 | 新增 `day_lookup.py`，把 CSV 作**可选交叉校验**（缺失则跳过），接入 `get_day_gan_zhi` | `test_day_lookup_graceful` PASS |
| 13 | 无自动化测试框架 | 新增 `test_pytest.py`（11 个 test 函数）、`pytest.ini`、`run_all_tests.py`（无 pytest 时的纯 Python runner）、`.github/workflows/tests.yml` | 11 PASS / 0 FAIL |

### 全量回归结果

```
test_fixes.py       : 25 PASS / 0 FAIL   （6 项核心修复）
test_pytest.py      : 11 PASS / 0 FAIL   （13 项全修复，pytest 兼容）
verify_day.py       : 4/4 锚点 + 441 点全域 0 差异（日柱算法确认正确）
validate_bazi_1000  : 数据缺失时优雅跳过（不再崩溃）
```

> 本地环境无 pytest 且 pip 装不上（网络受限），故用 `run_all_tests.py` 直接调用
> `test_pytest` 的 test_* 函数跑全量；CI 里 `pip install pytest && pytest -q` 即可。
