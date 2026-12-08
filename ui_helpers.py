# -*- coding: utf-8 -*-
"""UI 增强辅助：大运排盘 / 真太阳时 / 修复标记 的格式化输出。

独立于 gradio，便于 CLI 验证与单元测试。
"""
from datetime import datetime

WU_XING_EN = {"木": "Wood", "火": "Fire", "土": "Earth", "金": "Metal", "水": "Water"}
ZHI_WU_XING = {
    "子": "水", "丑": "土", "寅": "木", "卯": "木", "辰": "土", "巳": "火",
    "午": "火", "未": "土", "申": "金", "酉": "金", "戌": "土", "亥": "水",
}

# 本次合并的修复清单（用于界面「修复标记」展示）
FIXES_ZH = [
    ("节气分月/分年", "月柱/年柱改用 Meeus 太阳视黄经算法，按 12 节精确交节时刻判定（误差<7分钟），替代写死 2/4 等日期"),
    ("起运岁数", "改传统算法：顺/逆数到相邻节，3天=1岁、余数折月，替代原先拍脑袋的 4/5/6/7 岁"),
    ("均时差", "NOAA 天文公式，真太阳时=平太阳时+EoT（旧版用正弦近似且方向错误）"),
    ("真太阳时基准经度", "北京时间标准子午线 120°（旧版误用北京地理经度 116.4°）"),
    ("用神顺序", "dict.fromkeys 保序去重（旧版 list(set) 导致吉方吉色随 hash seed 漂移）"),
    ("用神天干/五行", "新增归一函数，吉方吉色正确解析天干（旧版落默认『中央』）"),
    ("将星表", "按三合局帝旺重排，12 支各一键（旧版重复键被 Python 覆盖）"),
    ("天乙贵人", "查全四柱地支（旧版只查年支/日支，漏月支时支）"),
    ("日柱校验", "接入可选 CSV 交叉校验（日柱公式本身经独立验证正确）"),
    ("可选依赖", "lunarcalendar 改 try/except 可选导入，未安装也能运行核心算法"),
    ("验证脚本", "批量验证改检验传统起运算法，数据缺失时优雅降级"),
    ("文档与许可", "README 对齐实际仓库；补 MIT LICENSE"),
    ("测试与 CI", "新增 pytest 套件、回归脚本与 GitHub Actions CI"),
]
FIXES_EN = [
    ("Solar terms", "Month/year pillars use Meeus solar-longitude algorithm (12 jie, <7min error) instead of hardcoded dates"),
    ("Qi Yun age", "Traditional rule: 3 days = 1 year, count to adjacent jie (old values were arbitrary fits)"),
    ("Equation of time", "NOAA formula; true solar time = mean solar time + EoT (old sine model was wrong-signed)"),
    ("Longitude base", "Beijing time standard meridian 120E (old code used Beijing's geographic 116.4E)"),
    ("Yong Shen order", "Order-preserving dedup; old list(set) made auspicious direction/color drift by hash seed"),
    ("Yong Shen type", "Stem->element normalization; old code fell back to default direction for stems"),
    ("Jiang Xing table", "Rebuilt by trine prosperity; old duplicate keys were silently overwritten"),
    ("Tian Yi Noble", "Checks all four branches (old code only checked year/day branches)"),
    ("Day pillar check", "Optional CSV cross-check (the day-pillar formula itself verified correct)"),
    ("Optional dependency", "lunarcalendar is now optional (try/except import); core works without it"),
    ("Validation script", "Checks traditional qi-yun algorithm; degrades gracefully without data"),
    ("Docs & license", "README aligned with actual repo; MIT LICENSE added"),
    ("Tests & CI", "pytest suite, regression script and GitHub Actions CI added"),
]


def format_true_solar_time(calc, lang="zh"):
    """真太阳时区块。"""
    birth = calc.birth_datetime
    tst = calc.true_solar_time or calc.calculate_true_solar_time()
    eot = calc._get_approx_equation_of_time(birth.month, birth.day, birth.year)
    lon_diff = calc.birthplace_lon - 120.0
    if lang == "en":
        return (
            f"【True Solar Time】\n"
            f"  Birth (clock/UTC+8): {birth:%Y-%m-%d %H:%M}\n"
            f"  Birthplace longitude: {calc.birthplace_lon:.2f}E  (base 120.00E, diff {lon_diff:+.2f}deg)\n"
            f"  Longitude correction: {lon_diff * 4:+.1f} min\n"
            f"  Equation of time (NOAA): {eot:+.2f} min\n"
            f"  => True solar time: {tst:%Y-%m-%d %H:%M}\n"
            f"  (Fix: base meridian 120E instead of 116.4E; EoT via NOAA formula)\n"
        )
    return (
        f"【真太阳时】\n"
        f"  出生钟表时间(UTC+8)：{birth:%Y-%m-%d %H:%M}\n"
        f"  出生地经度：{calc.birthplace_lon:.2f}°E（基准 120.00°E，差 {lon_diff:+.2f}°）\n"
        f"  经度时差：{lon_diff * 4:+.1f} 分钟\n"
        f"  均时差 EoT(NOAA)：{eot:+.2f} 分钟\n"
        f"  ⇒ 真太阳时：{tst:%Y-%m-%d %H:%M}\n"
        f"  （修复：基准子午线由 116.4°E 改为 120°E；均时差改 NOAA 天文公式）\n"
    )


def format_da_yun(calc, lang="zh"):
    """大运排盘表格（8 步）。"""
    dy = calc.calculate_da_yun()
    if lang == "en":
        lines = ["【Da Yun (10-year Luck Flows)】",
                 "  Step | Pillar | Age      | Element",
                 "  -----+--------+----------+------------------"]
        for step in dy:
            elements = "/".join(WU_XING_EN.get(e, e) for e in step["干支五行"])
            lines.append(f"  {step['步数']:>4} | {step['大运']:>5}   | {step['年龄']:<8} | {elements}")
        lines.append("  (Fixed: Qi Yun age by 3 days = 1 year to adjacent jie)")
        return "\n".join(lines) + "\n"
    lines = ["【大运排盘（8步）】",
             "  步数 | 大运 |  ages    | 五行",
             "  -----+------+----------+----------"]
    for step in dy:
        elements = "/".join(step["干支五行"])
        lines.append(f"  {step['步数']:>4} | {step['大运']:>4} | {step['年龄']:<8} | {elements}")
    lines.append("  （修复：起运岁数按 3天=1岁、数到相邻节气计算）")
    return "\n".join(lines) + "\n"


def format_fix_badge(lang="zh"):
    """修复标记：列出本次合并的 13 项修复。"""
    if lang == "en":
        lines = [f"【✅ Accuracy fixes applied (v2) — {len(FIXES_EN)} items】"]
        for title, desc in FIXES_EN:
            lines.append(f"  ✔ {title}: {desc}")
        lines.append("  Note: day-pillar formula was independently verified correct and left unchanged.")
        return "\n".join(lines) + "\n"
    lines = [f"【✅ 已应用算法修复（v2）— 共 {len(FIXES_ZH)} 项】"]
    for title, desc in FIXES_ZH:
        lines.append(f"  ✔ {title}：{desc}")
    lines.append("  注：日柱公式经独立验证正确，未改动。")
    return "\n".join(lines) + "\n"


def format_all(calc, lang="zh"):
    """一次性生成三个增强区块。"""
    tst = format_true_solar_time(calc, lang)
    dayun = format_da_yun(calc, lang)
    badge = format_fix_badge(lang)
    if lang == "en":
        return "=== CORRECTION DETAILS ===\n" + tst + "\n" + dayun + "\n" + badge
    return "=== 修正详情 ===\n" + tst + "\n" + dayun + "\n" + badge
