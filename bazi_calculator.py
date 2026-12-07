"""
八字计算器 v2 - 接入 lunarcalendar 做精确干支计算
融合《渊海子平》《三命通会》《滴天髓》三书思想
"""

import json
from datetime import datetime, timedelta, timezone, date
from typing import Dict, List, Tuple, Optional

try:
    import lunarcalendar
    from lunarcalendar import Converter, Solar, Lunar  # noqa
except ImportError:  # 可选依赖：节气改用内置 jieqi 模块，不强依赖 lunarcalendar
    lunarcalendar = None
    Converter = Solar = Lunar = None

# 导入核心数据
from bazi_core import (
    TIAN_GAN, DI_ZHI, WU_XING, ZHI_WU_XING, ZHI_CANG_GAN,
    WU_XING_SHENG, WU_XING_KE, SHI_SHEN, NA_YIN,
    ZHI_CHONG, ZHI_LIU_HE, ZHI_SAN_HE, GAN_WU_HE, SHEN_SHA,
    ZHI_CANG_GAN_WEIGHT
)
# 修复1/2：改用基于太阳视黄经的精确节气计算（替代写死日期）
from jieqi import get_yue_zhi, get_year_gan_zhi, solar_term_local

# ========== 节气 → 月令地支映射 ==========
# 寅月: 立春~惊蛰, 卯月: 惊蛰~清明, 辰月: 清明~立夏
# 巳月: 立夏~芒种, 午月: 芒种~小暑, 未月: 小暑~立秋
# 申月: 立秋~白露, 酉月: 白露~寒露, 戌月: 寒露~立冬
# 亥月: 立冬~大雪, 子月: 大雪~小寒, 丑月: 小寒~立春
JIE_QI_TO_YUE_ZHI = {
    "立春": "寅", "惊蛰": "卯", "清明": "辰",
    "立夏": "巳", "芒种": "午", "小暑": "未",
    "立秋": "申", "白露": "酉", "寒露": "戌",
    "立冬": "亥", "大雪": "子", "小寒": "丑",
}

WU_XING_EN = {
    "木": "Wood", "火": "Fire", "土": "Earth", "金": "Metal", "水": "Water"
}

ZHI_WU_XING_EN = {
    "子": "Water", "丑": "Earth", "寅": "Wood", "卯": "Wood",
    "辰": "Earth", "巳": "Fire", "午": "Fire", "未": "Earth",
    "申": "Metal", "酉": "Metal", "戌": "Earth", "亥": "Water"
}

SHI_SHEN_EN = {
    "比肩": "Peer", "劫财": "Rob Wealth", "食神": "Food God",
    "伤官": "Hurting Officer", "偏财": "Partial Wealth",
    "正财": "Direct Wealth", "七杀": "Seven Killings",
    "正官": "Direct Officer", "偏印": "Partial Seal",
    "正印": "Direct Seal"
}

SHEN_SHA_EN = {
    "华盖": "Canopy Star", "太极贵人": "Tai Chi Nobleman",
    "天乙贵人": "Tian Yi Nobleman", "文昌": "Wen Chang",
    "天德": "Heavenly Virtue", "月德": "Moon Virtue",
    "驿马": "Post Horse", "红鸾": "Red Matchmaker",
    "天喜": "Heavenly Joy", "孤辰": "Lonely Star",
    "寡宿": "Widow Star", "空亡": "Void"
}

PILLAR_NAMES_EN = {
    "年柱": "Year Pillar", "月柱": "Month Pillar",
    "日柱": "Day Pillar", "时柱": "Hour Pillar"
}

GENDER_EN = {
    "男": "Male", "女": "Female"
}

STRENGTH_EN = {
    "身强": "Strong", "身弱": "Weak", "中和": "Balanced"
}

PATTERN_EN = {
    "正官格": "Direct Officer Pattern", "七杀格": "Seven Killings Pattern",
    "正财格": "Direct Wealth Pattern", "偏财格": "Partial Wealth Pattern",
    "正印格": "Direct Seal Pattern", "偏印格": "Partial Seal Pattern",
    "食神格": "Food God Pattern", "伤官格": "Hurting Officer Pattern",
    "无格（无格不论）": "No Pattern",
    "从强格": "Follow the Strong", "从弱格": "Follow the Weak"
}

LIU_QIN_EN = {
    "日主": "Day Master", "正妻": "Main Wife", "偏妻/情人": "Concubine/Lover",
    "女儿": "Daughter", "儿子": "Son", "母亲": "Mother", "继母": "Step-Mother",
    "父": "Father", "兄（比肩）": "Brother (Peer)", "弟（劫财）": "Brother (Rob Wealth)",
    "姐": "Sister", "妹": "Younger Sister"
}

TIAN_GAN_EN = {
    "甲": "Jia", "乙": "Yi", "丙": "Bing", "丁": "Ding", "戊": "Wu",
    "己": "Ji", "庚": "Geng", "辛": "Xin", "壬": "Ren", "癸": "Gui"
}

DI_ZHI_EN = {
    "子": "Zi", "丑": "Chou", "寅": "Yin", "卯": "Mao", "辰": "Chen",
    "巳": "Si", "午": "Wu", "未": "Wei", "申": "Shen", "酉": "You",
    "戌": "Xu", "亥": "Hai"
}
# 月令地支顺序（用于大运顺逆排）
YUE_ZHI_ORDER = ["寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥", "子", "丑"]

# ========== 月干五虎遁 ==========
# 甲己年 → 寅月 = 丙寅; 乙庚年 → 寅月 = 戊寅
# 丙辛年 → 寅月 = 庚寅; 丁壬年 → 寅月 = 壬寅
# 戊癸年 → 寅月 = 甲寅
WU_HU_DUN = {
    0: 2,   # 甲年: 寅月天干 = 丙(2)
    5: 2,   # 己年: 寅月天干 = 丙(2)
    1: 4,   # 乙年: 寅月天干 = 戊(4)
    6: 4,   # 庚年: 寅月天干 = 戊(4)
    2: 6,   # 丙年: 寅月天干 = 庚(6)
    7: 6,   # 辛年: 寅月天干 = 庚(6)
    3: 8,   # 丁年: 寅月天干 = 壬(8)
    8: 8,   # 壬年: 寅月天干 = 壬(8)
    4: 0,   # 戊年: 寅月天干 = 甲(0)
    9: 0,   # 癸年: 寅月天干 = 甲(0)
}

# ========== 时干五鼠遁 ==========
# 甲己日 → 子时 = 甲子; 乙庚日 → 子时 = 丙子
# 丙辛日 → 子时 = 戊子; 丁壬日 → 子时 = 庚子
# 戊癸日 → 子时 = 壬子
WU_SHU_DUN = {
    0: 0,   # 甲日: 子时天干 = 甲(0)
    5: 0,   # 己日: 子时天干 = 甲(0)
    1: 2,   # 乙日: 子时天干 = 丙(2)
    6: 2,   # 庚日: 子时天干 = 丙(2)
    2: 4,   # 丙日: 子时天干 = 戊(4)
    7: 4,   # 辛日: 子时天干 = 戊(4)
    3: 6,   # 丁日: 子时天干 = 庚(6)
    8: 6,   # 壬日: 子时天干 = 庚(6)
    4: 8,   # 戊日: 子时天干 = 壬(8)
    9: 8,   # 癸日: 子时天干 = 壬(8)
}

# 时辰地支（23-1点为子时，以此类推）
SHI_CHEN_ZHI = [
    ("子", 23, 1),   # 23:00 - 01:00
    ("丑", 1, 3),    # 01:00 - 03:00
    ("寅", 3, 5),    # 03:00 - 05:00
    ("卯", 5, 7),    # 05:00 - 07:00
    ("辰", 7, 9),    # 07:00 - 09:00
    ("巳", 9, 11),   # 09:00 - 11:00
    ("午", 11, 13),  # 11:00 - 13:00
    ("未", 13, 15),  # 13:00 - 15:00
    ("申", 15, 17),  # 15:00 - 17:00
    ("酉", 17, 19),  # 17:00 - 19:00
    ("戌", 19, 21),  # 19:00 - 21:00
    ("亥", 21, 23),  # 21:00 - 23:00
]


def get_gan_zhi_year(d: date, hour: int = 12, minute: int = 0) -> Tuple[str, str]:
    """年柱：以立春交节时刻为界（修复2：不再写死 2 月 4 日）。

    传入出生时刻用于临界日判定；若只给日期，默认按当日 12:00 估算。
    """
    dt = datetime(d.year, d.month, d.day, hour, minute)
    return get_year_gan_zhi(dt)


def get_month_zhi(d: date, hour: int = 12, minute: int = 0) -> str:
    """月令地支：按 12 个「节」的精确交节时刻判定（修复1）。

    传入出生时刻用于临界日判定；若只给日期，默认按当日 12:00 估算。
    原实现把节气日期写死（立春=2/4 等），临界日会错月柱。
    """
    dt = datetime(d.year, d.month, d.day, hour, minute)
    return get_yue_zhi(dt)


def _get_month_zhi_by_approx(month: int, day: int) -> str:
    """近似判断月令地支（以节气为界）"""
    # 节气日期近似值
    if (month == 1 and day >= 6) or (month == 2 and day < 4):
        return "丑"
    elif (month == 2 and day >= 4) or (month == 3 and day < 6):
        return "寅"
    elif (month == 3 and day >= 6) or (month == 4 and day < 5):
        return "卯"
    elif (month == 4 and day >= 5) or (month == 5 and day < 6):
        return "辰"
    elif (month == 5 and day >= 6) or (month == 6 and day < 6):
        return "巳"
    elif (month == 6 and day >= 6) or (month == 7 and day < 7):
        return "午"
    elif (month == 7 and day >= 7) or (month == 8 and day < 7):
        return "未"
    elif (month == 8 and day >= 7) or (month == 9 and day < 8):
        return "申"
    elif (month == 9 and day >= 8) or (month == 10 and day < 8):
        return "酉"
    elif (month == 10 and day >= 8) or (month == 11 and day < 7):
        return "戌"
    elif (month == 11 and day >= 7) or (month == 12 and day < 7):
        return "亥"
    elif (month == 12 and day >= 7) or (month == 1 and day < 6):
        return "子"
    else:
        return "丑"


def get_month_gan(year_gan: str, month_zhi: str) -> str:
    """月干（五虎遁）
    五虎遁从寅月起算，寅在 DI_ZHI 中索引为 2
    """
    year_gan_idx = TIAN_GAN.index(year_gan)
    base_gan_idx = WU_HU_DUN[year_gan_idx]  # 寅月的天干索引
    # 计算月令地支相对于寅月的偏移量
    month_zhi_offset = (DI_ZHI.index(month_zhi) - 2) % 12
    gan_idx = (base_gan_idx + month_zhi_offset) % 10
    return TIAN_GAN[gan_idx]


def get_day_gan_zhi(d: date) -> Tuple[str, str]:
    """日柱：公式计算 + 可选 CSV 交叉校验（修复12）。

    注释更正：2024-01-01 是甲子日（癸卯是 2024 年干支，非日柱）。
    公式已通过独立 JDN 算法验证，CSV 仅作可选交叉校验。
    """
    gan, zhi = _calc_day_gan_zhi(d.year, d.month, d.day)
    try:
        from day_lookup import cross_check_day
        checked, consistent, table_value = cross_check_day(d.year, d.month, d.day, gan + zhi)
        if checked and not consistent:
            import warnings
            warnings.warn(
                f"日柱查表与公式不一致: {d} 公式={gan + zhi} 查表={table_value}，"
                "请以权威万年历为准。"
            )
    except Exception:
        pass  # 交叉校验失败不影响主流程
    return gan, zhi


def _calc_day_gan_zhi(year: int, month: int, day: int) -> Tuple[str, str]:
    """
    日柱计算（较精确算法）
    参考：蔡勒公式变种 + 干支周期
    """
    # 使用已知基准日：2000-01-01 为 戊午日（查万年历）
    base = date(2000, 1, 1)
    target = date(year, month, day)
    days_diff = (target - base).days

    # 2000-01-01 干支：戊午 -> 干索引4, 支索引6
    base_gan_idx = 4  # 戊
    base_zhi_idx = 6  # 午

    gan_idx = (base_gan_idx + days_diff) % 10
    zhi_idx = (base_zhi_idx + days_diff) % 12

    return TIAN_GAN[gan_idx], DI_ZHI[zhi_idx]


def get_hour_gan_zhi(day_gan: str, hour: int, minute: int = 0) -> Tuple[str, str]:
    """时柱（五鼠遁）"""
    # 确定时辰地支
    total_minutes = hour * 60 + minute
    if total_minutes < 60 or total_minutes >= 1380:  # 23:00-01:00 子时
        zhi_idx = 0
    elif total_minutes < 180:  # 01:00-03:00 丑时
        zhi_idx = 1
    elif total_minutes < 300:  # 03:00-05:00 寅时
        zhi_idx = 2
    elif total_minutes < 420:  # 05:00-07:00 卯时
        zhi_idx = 3
    elif total_minutes < 540:  # 07:00-09:00 辰时
        zhi_idx = 4
    elif total_minutes < 660:  # 09:00-11:00 巳时
        zhi_idx = 5
    elif total_minutes < 780:  # 11:00-13:00 午时
        zhi_idx = 6
    elif total_minutes < 900:  # 13:00-15:00 未时
        zhi_idx = 7
    elif total_minutes < 1020:  # 15:00-17:00 申时
        zhi_idx = 8
    elif total_minutes < 1140:  # 17:00-19:00 酉时
        zhi_idx = 9
    elif total_minutes < 1260:  # 19:00-21:00 戌时
        zhi_idx = 10
    else:  # 21:00-23:00 亥时
        zhi_idx = 11

    # 时干（五鼠遁）
    day_gan_idx = TIAN_GAN.index(day_gan)
    base_gan_idx = WU_SHU_DUN[day_gan_idx]
    gan_idx = (base_gan_idx + zhi_idx) % 10

    return TIAN_GAN[gan_idx], DI_ZHI[zhi_idx]


class BaziCalculator:
    """八字计算器主类（v2 - 修正版）"""

    def __init__(self, year: int, month: int, day: int, hour: int,
                 minute: int = 0, gender: str = "男",
                 birthplace_lon: float = 116.4, birthplace_lat: float = 39.9):
        self.year = year
        self.month = month
        self.day = day
        self.hour = hour
        self.minute = minute
        self.gender = gender
        self.birthplace_lon = birthplace_lon
        self.birthplace_lat = birthplace_lat

        self.birth_datetime = datetime(year, month, day, hour, minute)
        self.true_solar_time = None
        self.pillars = {}
        self.wu_xing_count = {}
        self.strength = ""
        self.strength_reason = ""
        self.pattern = ""
        self.pattern_type = ""
        self.pattern_success = ""
        self.yong_shen = []
        self.xi_shen = []
        self.ji_shen = []
        self.liu_qin = {}
        self.shen_sha = []
        self.da_yun = []
        self.result = {}

    # ========== 模块1：真太阳时校正 ==========
    def calculate_true_solar_time(self) -> datetime:
        """
        模块1：真太阳时校正
        《三命通会》："时辰不准，祸福差之千里。"
        """
        # 经度差时差（每度4分钟）
        # 修复6b：北京时间标准子午线是东经 120°，不是 116.4（后者只是北京地理经度）。
        lon_diff = self.birthplace_lon - 120.0
        time_diff_seconds = int(lon_diff * 240)  # 每度 4 分钟 = 240 秒

        true_time = self.birth_datetime + timedelta(seconds=time_diff_seconds)

        # 均时差修正（修复7：NOAA 天文公式，真太阳时 = 平太阳时 + EoT）
        # EoT 定义为「真太阳时 - 平太阳时」，直接相加，不再加负号。
        equation_of_time = self._get_approx_equation_of_time(self.month, self.day)
        true_time += timedelta(minutes=equation_of_time)

        self.true_solar_time = true_time
        return true_time

    def _get_approx_equation_of_time(self, month: int, day: int, year: int = None) -> float:
        """均时差 EoT（分钟）：NOAA 天文公式（修复7）。

        真太阳时 = 平太阳时 + 均时差。EoT 年内变化不是纯正弦
        （一年有两个峰两个谷，2月约-14分、11月约+16分），
        用 NOAA 的简化算法可把误差从 ±数分钟降到 ±1 分钟内。
        """
        import math
        year = year or self.year
        # 当年天数（闰年 366）
        is_leap = (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)
        days_in_year = 366 if is_leap else 365
        n = (datetime(year, month, day) - datetime(year, 1, 1)).days + 1
        gamma = 2 * math.pi / days_in_year * (n - 1 + (self.hour - 12) / 24)
        eot = (229.18 * (0.000075 + 0.001868 * math.cos(gamma)
                         - 0.032077 * math.sin(gamma)
                         - 0.014615 * math.cos(2 * gamma)
                         - 0.040849 * math.sin(2 * gamma)))
        return round(eot, 2)

    # ========== 模块2：四柱排盘 ==========
    def calculate_pillars(self) -> Dict:
        """
        模块2：四柱排盘
        《渊海子平》："年为祖、月为父母兄弟、日为夫妻、时为子息。"
        """
        # 使用真太阳时
        if not self.true_solar_time:
            self.calculate_true_solar_time()

        true_dt = self.true_solar_time
        true_date = true_dt.date()
        true_hour = true_dt.hour
        true_minute = true_dt.minute

        # 年柱（以立春交节时刻为界，传入真太阳时时刻）
        year_gz = get_gan_zhi_year(true_date, true_hour, true_minute)
        # 月柱（按 12 节精确交节时刻判定，传入真太阳时时刻）
        month_zhi = get_month_zhi(true_date, true_hour, true_minute)
        month_gan = get_month_gan(year_gz[0], month_zhi)
        month_gz = (month_gan, month_zhi)
        # 日柱
        day_gz = get_day_gan_zhi(true_date)
        # 时柱
        hour_gz = get_hour_gan_zhi(day_gz[0], true_hour, true_minute)

        self.pillars = {
            "年柱": year_gz,
            "月柱": month_gz,
            "日柱": day_gz,
            "时柱": hour_gz
        }
        return self.pillars

    # ========== 模块3：五行统计 + 旺衰判定 ==========
    def calculate_wu_xing_strength(self) -> Dict:
        """
        模块3：五行旺衰精确判定（融入滴天髓理论）
        《滴天髓》："旺衰非在多寡，而在得令、得地、得势。"
        """
        if not self.pillars:
            self.calculate_pillars()

        day_gan = self.pillars["日柱"][0]
        day_zhi = self.pillars["日柱"][1]
        month_zhi = self.pillars["月柱"][1]
        day_wu_xing = WU_XING[day_gan]

        # 计算五行数量（考虑藏干权重）
        wu_xing_count = {"金": 0, "木": 0, "水": 0, "火": 0, "土": 0}

        for pillar_name in ["年柱", "月柱", "日柱", "时柱"]:
            gan, zhi = self.pillars[pillar_name]
            wu_xing_count[WU_XING[gan]] += 1.0

            zhi_weights = ZHI_CANG_GAN_WEIGHT.get(zhi, [1.0])
            cang_gans = ZHI_CANG_GAN[zhi]
            for i, cang_gan in enumerate(cang_gans):
                weight = zhi_weights[i] if i < len(zhi_weights) else 0.1
                wu_xing_count[WU_XING[cang_gan]] += weight

        self.wu_xing_count = wu_xing_count

        # 滴天髓：得令、得地、得势 精确判定
        month_wang_map = {
            "寅": "木", "卯": "木",
            "巳": "火", "午": "火",
            "申": "金", "酉": "金",
            "亥": "水", "子": "水",
            "辰": "土", "戌": "土", "丑": "土", "未": "土"
        }
        month_wang = month_wang_map.get(month_zhi, "土")
        de_ling = day_wu_xing == month_wang

        # 得地（地支有根）
        roots = 0
        for pillar_name in ["年柱", "月柱", "日柱", "时柱"]:
            gan, zhi = self.pillars[pillar_name]
            cang_gans = ZHI_CANG_GAN[zhi]
            if day_gan in cang_gans:
                idx = cang_gans.index(day_gan)
                weight = ZHI_CANG_GAN_WEIGHT[zhi][idx] if idx < len(ZHI_CANG_GAN_WEIGHT[zhi]) else 0.1
                roots += weight

        de_di = roots >= 0.5

        # 得势（天干有助）
        same_gan_count = sum(1 for p in ["年柱", "月柱", "日柱", "时柱"]
                          if self.pillars[p][0] == day_gan)
        de_shi = same_gan_count >= 2

        # 综合旺衰判定
        day_count = wu_xing_count[day_wu_xing]
        total = sum(wu_xing_count.values())
        ratio = day_count / total if total > 0 else 0

        if de_ling and ratio > 0.35:
            strength = "身旺"
            strength_reason = "得令得势，日主强旺"
        elif de_ling and ratio > 0.25:
            strength = "身强"
            strength_reason = "得令或有根，日主偏强"
        elif de_di and ratio > 0.2:
            strength = "身强"
            strength_reason = "得地有根，日主不弱"
        elif not de_ling and ratio < 0.15 and not de_di:
            strength = "身弱"
            strength_reason = "失令失地，日主衰弱"
        elif not de_ling and ratio < 0.2:
            strength = "身弱"
            strength_reason = "失令或失地，日主偏弱"
        else:
            strength = "中和"
            strength_reason = "中和平衡，不偏不倚"

        self.strength = strength
        self.strength_reason = strength_reason

        # 气势流通评分
        circulation = self._calc_circulation(wu_xing_count)

        return {
            "五行数量": {k: round(v, 2) for k, v in wu_xing_count.items()},
            "日主五行": day_wu_xing,
            "得令": de_ling,
            "得地": de_di,
            "得势": de_shi,
            "气势流通分": round(circulation, 2),
            "旺衰结论": strength,
            "判定依据": strength_reason
        }

    def _calc_circulation(self, wu_xing_count: Dict) -> float:
        """计算五行流通性"""
        elements_present = [e for e in ["金", "木", "水", "火", "土"] if wu_xing_count[e] > 0.3]
        if len(elements_present) < 3:
            return 0.2

        # 检查相生链
        chain_len = 0
        for e in elements_present:
            nxt = WU_XING_SHENG[e]
            if nxt in elements_present:
                chain_len += 1

        return chain_len / len(elements_present)

    # ========== 模块4：格局判定 ==========
    def determine_pattern(self) -> Dict:
        """
        模块4：格局判定（融入渊海子平理论）
        《渊海子平》："先看月令，次看天干透出，以定格局。"
        """
        if not self.strength:
            self.calculate_wu_xing_strength()

        month_zhi = self.pillars["月柱"][1]
        day_gan = self.pillars["日柱"][0]
        day_zhi = self.pillars["日柱"][1]
        year_gan = self.pillars["年柱"][0]
        hour_gan = self.pillars["时柱"][0]
        all_gans = [self.pillars[p][0] for p in ["年柱", "月柱", "日柱", "时柱"]]

        month_cang_gans = ZHI_CANG_GAN[month_zhi]

        # 渊海子平：先看月令，次看天干透出
        pattern = "无格"
        pattern_gan = ""
        pattern_type = ""

        # 检查月令藏干是否透出天干
        found_patterns = []
        for i, cang_gan in enumerate(month_cang_gans):
            if cang_gan in all_gans:
                shi_shen = SHI_SHEN.get((day_gan, cang_gan), "未知")
                is_main = (i == 0)
                found_patterns.append({
                    "gan": cang_gan,
                    "shi_shen": shi_shen,
                    "is_main": is_main,
                    "weight": ZHI_CANG_GAN_WEIGHT[month_zhi][i] if i < len(ZHI_CANG_GAN_WEIGHT[month_zhi]) else 0.1
                })

        # 选择最佳格局
        qing_zhuo = "浊"  # 默认为浊（不透干）
        
        if found_patterns:
            priority = {
                "七杀": 1, "正官": 1,
                "偏财": 2, "正财": 2,
                "偏印": 3, "正印": 3,
                "伤官": 4, "食神": 4
            }

            found_patterns.sort(key=lambda x: (priority.get(x["shi_shen"], 99), 0 if x["is_main"] else 1))

            best = found_patterns[0]
            pattern_gan = best["gan"]
            best_shi_shen = best["shi_shen"]
            qing_zhuo = "清"  # 透干为清
            
            # 处理比肩/劫财透出的情况
            if best_shi_shen in ["比肩", "劫财"]:
                # 比肩/劫财透出，可归入建禄格或羊刃格的变体
                best_shi_shen = "比肩"  # 统一为比肩格

        else:
            # 《子平真诠》：月令本气定格，不拘泥于透干
            # 即使不透干，月令本气也可以定格局
            main_gan = month_cang_gans[0]  # 本气
            best_shi_shen = SHI_SHEN.get((day_gan, main_gan), "未知")
            pattern_gan = main_gan
            qing_zhuo = "浊"  # 不透为浊
            
            # 如果本气无法取格，尝试余气
            if best_shi_shen == "未知" and len(month_cang_gans) > 1:
                for cang_gan in month_cang_gans[1:]:
                    best_shi_shen = SHI_SHEN.get((day_gan, cang_gan), "未知")
                    if best_shi_shen != "未知":
                        pattern_gan = cang_gan
                        break

        # 确定格局名
        pattern_map = {
            "正官": "正官格", "七杀": "七杀格",
            "正财": "正财格", "偏财": "偏财格",
            "正印": "正印格", "偏印": "偏印格",
            "食神": "食神格", "伤官": "伤官格",
            "比肩": "比肩格", "劫财": "劫财格"
        }
        
        pattern = pattern_map.get(best_shi_shen, "无格")

        # 特殊格局处理：伤官格
        if pattern == "伤官格":
            guan_xing = ["正官", "七杀"]
            guan_gan = [g for g in TIAN_GAN if SHI_SHEN.get((day_gan, g)) in guan_xing]
            has_guan = any(g in all_gans for g in guan_gan)
            pattern = "伤官格(伤尽)" if not has_guan else "伤官格(有制)"

        pattern_type = "正格"
        bian_ge_result = self._check_bian_ge()
        
        # 变格优先：如果符合变格条件，优先取变格
        # 《子平真诠》："从格之法，以日主弱极无依为最"
        if bian_ge_result != "无格":
            # 检查是否真的符合变格条件（极旺或极弱）
            if self.strength in ["身旺", "身强"]:
                # 从强格、专旺格等需要极旺
                if bian_ge_result in ["从强格", "专旺格", "建禄格", "羊刃格"]:
                    pattern = bian_ge_result
                    pattern_type = "变格"
                    qing_zhuo = "变"
            elif self.strength in ["身弱"]:
                # 从财、从杀、从儿等需要极弱
                if bian_ge_result in ["从财格", "从杀格", "从儿格", "化气格", "从势格"]:
                    pattern = bian_ge_result
                    pattern_type = "变格"
                    qing_zhuo = "变"
            elif self.strength == "中和":
                # 中和状态也可能是两神成象等
                if bian_ge_result in ["两神成象格", "化气格", "建禄格", "羊刃格"]:
                    pattern = bian_ge_result
                    pattern_type = "变格"
                    qing_zhuo = "变"
        
        # 如果没有取到变格，使用正格
        if pattern_type == "正格" and pattern == "无格":
            # 最后兜底：如果都无法取格，再检查一次变格
            if bian_ge_result != "无格":
                pattern = bian_ge_result
                pattern_type = "变格"
                qing_zhuo = "变"

        # 格局成败判断
        pattern_success = self._eval_pattern_success(pattern, pattern_gan)

        self.pattern = pattern
        self.pattern_type = pattern_type
        self.pattern_success = pattern_success
        self.pattern_qing_zhuo = qing_zhuo

        return {
            "格局": pattern,
            "格局类型": pattern_type,
            "透干": pattern_gan,
            "格局成败": pattern_success,
            "清浊": qing_zhuo
        }


    def _check_bian_ge(self) -> str:
        """检查变格（扩展版 - 《子平真诠》完整体系）"""
        day_gan = self.pillars["日柱"][0]
        day_zhi = self.pillars["日柱"][1]
        day_wu_xing = WU_XING[day_gan]
        
        all_gans = [self.pillars[p][0] for p in ["年柱", "月柱", "日柱", "时柱"]]
        all_zhis = [self.pillars[p][1] for p in ["年柱", "月柱", "日柱", "时柱"]]
        
        # 先检查建禄格和羊刃格（这两种格与正格可以共存）
        # ========== 1. 建禄格 ==========
        lu_zhi_map = {
            "甲": "寅", "乙": "卯", "丙": "巳", "丁": "午",
            "戊": "巳", "己": "午", "庚": "申", "辛": "酉",
            "壬": "亥", "癸": "子"
        }
        if day_zhi == lu_zhi_map.get(day_gan):
            month_zhi = self.pillars["月柱"][1]
            month_wu_xing = ZHI_WU_XING[month_zhi]
            sheng_day = [k for k, v in WU_XING_SHENG.items() if v == day_wu_xing]
            if month_wu_xing in sheng_day + [day_wu_xing]:
                guan_sha = [g for g in TIAN_GAN if SHI_SHEN.get((day_gan, g)) in ["正官", "七杀"]]
                guan_sha_count = sum(self.wu_xing_count.get(WU_XING[g], 0) for g in guan_sha if g in all_gans)
                if guan_sha_count < 1.5:
                    return "建禄格"
        
        # ========== 2. 羊刃格 ==========
        ren_zhi_map = {
            "甲": "卯", "乙": "寅", "丙": "午", "丁": "巳",
            "戊": "午", "己": "巳", "庚": "酉", "辛": "申",
            "壬": "子", "癸": "亥"
        }
        if day_zhi == ren_zhi_map.get(day_gan):
            month_zhi = self.pillars["月柱"][1]
            month_wu_xing = ZHI_WU_XING[month_zhi]
            sheng_day = [k for k, v in WU_XING_SHENG.items() if v == day_wu_xing]
            if month_wu_xing in sheng_day + [day_wu_xing]:
                guan_sha = [g for g in TIAN_GAN if SHI_SHEN.get((day_gan, g)) in ["正官", "七杀"]]
                guan_sha_count = sum(self.wu_xing_count.get(WU_XING[g], 0) for g in guan_sha if g in all_gans)
                if guan_sha_count < 1.2:
                    return "羊刃格"
        
        # ========== 3. 两神成象格（优先检查） ==========
        wu_xing_sorted = sorted(self.wu_xing_count.items(), key=lambda x: x[1], reverse=True)
        if len(wu_xing_sorted) >= 2:
            top1_count = wu_xing_sorted[0][1]
            top2_count = wu_xing_sorted[1][1]
            rest_count = sum(v for k, v in wu_xing_sorted[2:])
            
            # 两行合计占绝对优势
            if top1_count + top2_count > 4.5 and rest_count < 1.0:
                wuxing1, wuxing2 = wu_xing_sorted[0][0], wu_xing_sorted[1][0]
                if WU_XING_SHENG.get(wuxing1) == wuxing2 or WU_XING_SHENG.get(wuxing2) == wuxing1:
                    return "两神成象格"
        
        # ========== 4. 从强格（身极旺） ==========
        if self.strength in ["身旺", "身强"]:
            ke_day = WU_XING_KE.get(day_wu_xing, "")
            xie_day = WU_XING_SHENG.get(day_wu_xing, "")
            
            ke_count = self.wu_xing_count.get(ke_day, 0)
            xie_count = self.wu_xing_count.get(xie_day, 0)
            
            # 克我、泄我都很弱
            if ke_count < 1.2 and xie_count < 1.2:
                sheng_day = [k for k, v in WU_XING_SHENG.items() if v == day_wu_xing]
                sheng_count = sum(self.wu_xing_count.get(e, 0) for e in sheng_day)
                tong_count = self.wu_xing_count.get(day_wu_xing, 0)
                
                # 生我、同我都很强
                if sheng_count + tong_count > 3.5:
                    return "从强格"
        
        # ========== 5. 从财格（财极旺） ==========
        cai_wu_xing = WU_XING_SHENG.get(day_wu_xing, "")
        cai_count = self.wu_xing_count.get(cai_wu_xing, 0)
        
        if cai_count > 3.0:
            sheng_day = [k for k, v in WU_XING_SHENG.items() if v == day_wu_xing]
            sheng_count = sum(self.wu_xing_count.get(e, 0) for e in sheng_day)
            tong_count = self.wu_xing_count.get(day_wu_xing, 0)
            
            if sheng_count + tong_count < 2.0:
                return "从财格"
        
        # ========== 5. 从杀格 ==========
        # 杀星极旺，日主弱，杀星为主导
        sha_wu_xing = WU_XING_KE.get(day_wu_xing, "")  # 克我者为杀
        sha_count = self.wu_xing_count.get(sha_wu_xing, 0)
        
        if self.strength in ["身弱", "中和"] and sha_count > 1.8:
            sheng_day = [k for k, v in WU_XING_SHENG.items() if v == day_wu_xing]
            sheng_count = sum(self.wu_xing_count.get(e, 0) for e in sheng_day)
            tong_count = self.wu_xing_count.get(day_wu_xing, 0)
            
            if sheng_count + tong_count < 2.0:
                return "从杀格"
        
        # ========== 6. 从儿格（从食伤格） ==========
        # 食伤极旺，日主弱，食伤为主导
        shishang_wu_xing = WU_XING_SHENG.get(day_wu_xing, "")  # 我生者为食伤
        shishang_count = self.wu_xing_count.get(shishang_wu_xing, 0)
        
        if self.strength in ["身弱", "中和"] and shishang_count > 2.0:
            sheng_day = [k for k, v in WU_XING_SHENG.items() if v == day_wu_xing]
            sheng_count = sum(self.wu_xing_count.get(e, 0) for e in sheng_day)
            tong_count = self.wu_xing_count.get(day_wu_xing, 0)
            
            if sheng_count + tong_count < 2.5:
                return "从儿格"
        
        # ========== 7. 专禄格 ==========
        # 日支为禄，无官杀，比劫重重
        if day_zhi == lu_zhi_map.get(day_gan):
            bijie_xing = [g for g in TIAN_GAN if SHI_SHEN.get((day_gan, g)) in ["比肩", "劫财"]]
            bijie_count = sum(1 for g in all_gans if g in bijie_xing)
            
            guan_sha = [g for g in TIAN_GAN if SHI_SHEN.get((day_gan, g)) in ["正官", "七杀"]]
            if not any(g in all_gans for g in guan_sha) and bijie_count >= 2:
                return "专禄格"
        
        # ========== 8. 专旺格 ==========
        # 满局比劫或印星，日主极旺
        bijie_wu_xing = day_wu_xing
        sheng_wu_xing = [k for k, v in WU_XING_SHENG.items() if v == day_wu_xing][0] if any(k for k, v in WU_XING_SHENG.items() if v == day_wu_xing) else ""
        
        bijie_count = self.wu_xing_count.get(bijie_wu_xing, 0)
        sheng_count = self.wu_xing_count.get(sheng_wu_xing, 0) if sheng_wu_xing else 0
        
        if bijie_count + sheng_count > 4.0 and self.strength == "身旺":
            ke_count = self.wu_xing_count.get(WU_XING_KE.get(day_wu_xing, ""), 0)
            xie_count = self.wu_xing_count.get(WU_XING_SHENG.get(day_wu_xing, ""), 0)
            if ke_count + xie_count < 1.5:
                return "专旺格"
        
        # ========== 9. 化气格（简化版） ==========
        # 天干五合，地支有气
        he_gan_pairs = [
            (("甲", "己"), "土"), (("乙", "庚"), "金"),
            (("丙", "辛"), "水"), (("丁", "壬"), "木"),
            (("戊", "癸"), "火")
        ]
        for (g1, g2), hua_wu_xing in he_gan_pairs:
            if g1 in all_gans and g2 in all_gans:
                # 两干相合，化气五行在地支有根
                hua_zhi_list = [z for z, w in ZHI_WU_XING.items() if w == hua_wu_xing]
                if any(z in all_zhis for z in hua_zhi_list):
                    # 月令为化气五行或生扶化气五行
                    month_zhi = self.pillars["月柱"][1]
                    if ZHI_WU_XING[month_zhi] == hua_wu_xing or                        WU_XING_SHENG.get(ZHI_WU_XING[month_zhi]) == hua_wu_xing:
                        return "化气格"
        
        # ========== 10. 两神成象格 ==========
        # 《子平真诠》：两行成象，气势纯粹
        wu_xing_sorted = sorted(self.wu_xing_count.items(), key=lambda x: x[1], reverse=True)
        top_two = wu_xing_sorted[:2]
        if len(top_two) >= 2:
            top1_count = top_two[0][1]
            top2_count = top_two[1][1]
            rest_count = sum(v for k, v in wu_xing_sorted[2:])
            
            # 两行合计占绝对优势（>60%）
            if top1_count + top2_count > 4.0 and rest_count < 1.5:
                # 检查是否为生克关系
                wuxing1, wuxing2 = top_two[0][0], top_two[1][0]
                if WU_XING_SHENG.get(wuxing1) == wuxing2 or WU_XING_SHENG.get(wuxing2) == wuxing1:
                    return "两神成象格"
        
        # ========== 11. 从势格（杂格） ==========
        # 《子平真诠》：日主弱，满局异党，无明显主导五行，归入杂格
        # 这是最宽松的变格，覆盖无法明确定格的命局
        if self.strength in ["身弱", "中和"]:
            sheng_day = [k for k, v in WU_XING_SHENG.items() if v == day_wu_xing]
            sheng_count = sum(self.wu_xing_count.get(e, 0) for e in sheng_day)
            tong_count = self.wu_xing_count.get(day_wu_xing, 0)
            
            # 生扶之力较弱（<2.5），且有明显的克泄耗
            if sheng_count + tong_count < 2.5:
                ke_count = self.wu_xing_count.get(WU_XING_KE.get(day_wu_xing, ""), 0)
                xie_count = self.wu_xing_count.get(WU_XING_SHENG.get(day_wu_xing, ""), 0)
                cai_count = self.wu_xing_count.get(WU_XING_SHENG.get(day_wu_xing, ""), 0)
                
                if ke_count + xie_count + cai_count > 2.0:
                    return "从势格"
        
        # ========== 12. 身旺无制格（兜底） ==========
        # 日主极旺但无法归入从强格的情况
        if self.strength in ["身旺", "身强"]:
            sheng_day = [k for k, v in WU_XING_SHENG.items() if v == day_wu_xing]
            sheng_count = sum(self.wu_xing_count.get(e, 0) for e in sheng_day)
            tong_count = self.wu_xing_count.get(day_wu_xing, 0)
            
            if sheng_count + tong_count > 4.0:
                return "身旺无制格"
        
        return "无格"

    def _eval_pattern_success(self, pattern: str, pattern_gan: str) -> str:
        """格局成败判断（融入古典理论）"""
        if pattern == "无格" or "无格" in pattern:
            return "无格不论"

        day_zhi = self.pillars["日柱"][1]
        month_zhi = self.pillars["月柱"][1]
        hour_zhi = self.pillars["时柱"][1]
        year_zhi = self.pillars["年柱"][1]

        # 1. 检查日支冲月令
        if ZHI_CHONG.get(day_zhi) == month_zhi:
            return "败格（日支冲月令）"

        # 2. 检查时支冲月令
        if ZHI_CHONG.get(hour_zhi) == month_zhi:
            return "败格（时支冲月令）"

        # 3. 渊海子平：官星被伤
        if "正官格" in pattern or "七杀格" in pattern:
            day_gan = self.pillars["日柱"][0]
            all_gans = [self.pillars[p][0] for p in ["年柱", "月柱", "日柱", "时柱"]]

            shang_guan = [g for g in TIAN_GAN if SHI_SHEN.get((day_gan, g)) == "伤官"]
            if any(g in all_gans for g in shang_guan):
                yin_xing = [g for g in TIAN_GAN if SHI_SHEN.get((day_gan, g)) in ["正印", "偏印"]]
                if any(g in all_gans for g in yin_xing):
                    return "成格（伤官有印化）"
                return "败格（伤官见官）"

        # 4. 渊海子平：财格怕劫财
        if "正财格" in pattern or "偏财格" in pattern:
            day_gan = self.pillars["日柱"][0]
            all_gans = [self.pillars[p][0] for p in ["年柱", "月柱", "日柱", "时柱"]]

            jie_cai = [g for g in TIAN_GAN if SHI_SHEN.get((day_gan, g)) == "劫财"]
            if any(g in all_gans for g in jie_cai):
                return "败格（劫财夺财）"

        # 5. 渊海子平：印格怕财破
        if "正印格" in pattern or "偏印格" in pattern:
            day_gan = self.pillars["日柱"][0]
            all_gans = [self.pillars[p][0] for p in ["年柱", "月柱", "日柱", "时柱"]]

            cai_xing = [g for g in TIAN_GAN if SHI_SHEN.get((day_gan, g)) in ["正财", "偏财"]]
            if any(g in all_gans for g in cai_xing):
                return "败格（财星破印）"

        return "成格"

    def _pattern_match(self, pattern: str, *keywords) -> bool:
        """检查格局名是否包含指定关键词"""
        for keyword in keywords:
            if keyword in pattern:
                return True
        return False

    # ========== 模块5：喜用神选取 ==========
    def select_yong_shen(self) -> Dict:
        """
        模块5：用神选取（四法融合优化版 - 滴天髓体系）
        《滴天髓》："用之为财不可劫，用之为官不可伤，用之印绶不可坏，用之食神不可夺"

        四法融合：
        1. 扶抑法：精确计算日主衰旺，身旺宜泄宜克，身弱宜生宜扶
        2. 病药法：找出命局之病，对症下药
        3. 调候法：寒暖燥湿调和，夏月喜水，冬月喜火
        4. 通关法：两神相战取通关之神

        优先级：病药 > 调候 > 通关 > 扶抑
        """
        if not self.strength:
            self.calculate_wu_xing_strength()

        if not self.pattern:
            self.determine_pattern()

        day_gan = self.pillars["日柱"][0]
        day_zhi = self.pillars["日柱"][1]
        day_wu_xing = WU_XING[day_gan]
        pattern = self.pattern
        pattern_type = getattr(self, 'pattern_type', '正格')

        yong_shen_fuyi = self._select_by_fuyi(day_wu_xing)
        yong_shen_bingyao = self._select_by_bingyao(day_gan, day_wu_xing)
        yong_shen_tiaohou = self._select_by_tiaohou(day_wu_xing)
        yong_shen_tongguan = self._select_by_tongguan(day_wu_xing)

        yong_shen = []
        if yong_shen_bingyao:
            yong_shen.extend(yong_shen_bingyao[:2])
        if yong_shen_tiaohou:
            for t in yong_shen_tiaohou[:1]:
                if t not in yong_shen:
                    yong_shen.append(t)
        if yong_shen_tongguan:
            for t in yong_shen_tongguan[:1]:
                if t not in yong_shen:
                    yong_shen.append(t)
        if not yong_shen:
            yong_shen = yong_shen_fuyi[:2]

        yong_shen = list(dict.fromkeys([e for e in yong_shen if e]))

        xi_shen = []
        for ys in yong_shen:
            sheng_ys = [k for k, v in WU_XING_SHENG.items() if v == ys]
            xi_shen.extend(sheng_ys)
            xi_shen.append(ys)
        xi_shen = list(dict.fromkeys([e for e in xi_shen if e]))

        ji_shen = []
        ke_day = WU_XING_KE.get(day_wu_xing, "")
        for ys in yong_shen:
            ke_ys = WU_XING_KE.get(ys, "")
            if ke_ys and ke_ys not in ji_shen:
                ji_shen.append(ke_ys)

        if self._pattern_match(pattern, "正官格"):
            yong_shen = [ke_day, WU_XING_SHENG.get(day_wu_xing, "")]
            ji_shen = [WU_XING_SHENG.get(day_wu_xing, ""), day_wu_xing]
        elif self._pattern_match(pattern, "七杀格"):
            yong_shen = [WU_XING_SHENG.get(day_wu_xing, ""), ke_day]
            ji_shen = [day_wu_xing]
        elif self._pattern_match(pattern, "正财格", "偏财格"):
            yong_shen = [ke_day, WU_XING_SHENG.get(day_wu_xing, "")]
            ji_shen = [day_wu_xing, WU_XING_SHENG.get(day_wu_xing, "")]
        elif self._pattern_match(pattern, "正印格"):
            yong_shen = [WU_XING_SHENG.get(day_wu_xing, ""), ke_day]
            ji_shen = [ke_day]
        elif self._pattern_match(pattern, "偏印格"):
            yong_shen = [WU_XING_SHENG.get(day_wu_xing, ""), ke_day]
            ji_shen = [day_wu_xing, WU_XING_SHENG.get(day_wu_xing, "")]
        elif self._pattern_match(pattern, "食神格"):
            yong_shen = [ke_day, day_wu_xing]
            ji_shen = [ke_day]
        elif self._pattern_match(pattern, "伤官格"):
            yin_gan = [k for k in TIAN_GAN if SHI_SHEN.get((day_gan, k)) in ["正印", "偏印"]]
            if yin_gan:
                yong_shen = [k for k in yin_gan if k in [g for p in self.pillars for g in self.pillars[p]]]
                yong_shen = [WU_XING.get(yong_shen[0])] if yong_shen else [ke_day]
            else:
                yong_shen = [ke_day, WU_XING_SHENG.get(day_wu_xing, "")]
            ji_shen = [WU_XING_SHENG.get(day_wu_xing, "")]
        elif self._pattern_match(pattern, "比肩格", "劫财格"):
            yong_shen = [ke_day, WU_XING_SHENG.get(day_wu_xing, "")]
            ji_shen = [day_wu_xing]
        elif self._pattern_match(pattern, "从强格", "专旺格"):
            yong_shen = [day_wu_xing, WU_XING_SHENG.get(day_wu_xing, "")]
            ji_shen = [ke_day, WU_XING_SHENG.get(day_wu_xing, "")]
        elif self._pattern_match(pattern, "从财格"):
            yong_shen = [WU_XING_SHENG.get(day_wu_xing, ""), ke_day]
            ji_shen = [day_wu_xing, ke_day]
        elif self._pattern_match(pattern, "从杀格"):
            yong_shen = [WU_XING_SHENG.get(day_wu_xing, "")]
            ji_shen = [day_wu_xing, ke_day]
        elif self._pattern_match(pattern, "从儿格"):
            yong_shen = [ke_day, WU_XING_SHENG.get(day_wu_xing, "")]
            ji_shen = [day_wu_xing]
        elif self._pattern_match(pattern, "建禄格"):
            yong_shen = [WU_XING_SHENG.get(day_wu_xing, ""), ke_day]
            ji_shen = [day_wu_xing]
        elif self._pattern_match(pattern, "羊刃格"):
            yong_shen = [ke_day, WU_XING_SHENG.get(day_wu_xing, "")]
            ji_shen = [day_wu_xing]
        elif self._pattern_match(pattern, "两神成象格"):
            yong_shen = [ke_day, WU_XING_SHENG.get(day_wu_xing, "")]
            ji_shen = [day_wu_xing]
        elif self._pattern_match(pattern, "化气格"):
            yong_shen = [ke_day, WU_XING_SHENG.get(day_wu_xing, "")]
            ji_shen = []
        elif self._pattern_match(pattern, "从势格"):
            yong_shen = [ke_day, WU_XING_SHENG.get(day_wu_xing, ""), day_wu_xing]
            ji_shen = []

        # 修复4：保序去重（原 list(set(...)) 导致顺序随 hash seed 变化，
        # 吉方/吉色取 [0] 会漂移）。dict.fromkeys 保留首次出现顺序。
        self.yong_shen = list(dict.fromkeys([e for e in yong_shen if e and e != ""]))
        self.ji_shen = list(dict.fromkeys([e for e in ji_shen if e and e != ""]))
        self.xi_shen = list(dict.fromkeys([e for e in yong_shen + xi_shen if e]))

        return {
            "用神": self.yong_shen,
            "喜神": self.xi_shen,
            "忌神": self.ji_shen,
            "四法融合": {
                "扶抑法": yong_shen_fuyi,
                "病药法": yong_shen_bingyao,
                "调候法": yong_shen_tiaohou,
                "通关法": yong_shen_tongguan
            }
        }

    def _select_by_fuyi(self, day_wu_xing: str) -> List[str]:
        """扶抑法：身旺宜泄宜克，身弱宜生宜扶"""
        if self.strength in ["身旺", "身强"]:
            return [
                WU_XING_KE.get(day_wu_xing, ""),
                WU_XING_SHENG.get(day_wu_xing, ""),
                [k for k, v in WU_XING.items() if v == WU_XING_KE.get(day_wu_xing)][0] if WU_XING_KE.get(day_wu_xing) else ""
            ]
        else:
            sheng_wo = [k for k, v in WU_XING_SHENG.items() if v == day_wu_xing]
            return sheng_wo[:1] + [day_wu_xing]

    def _select_by_bingyao(self, day_gan: str, day_wu_xing: str) -> List[str]:
        """病药法：找出命局之病，用神为药"""
        all_gans = [self.pillars[p][0] for p in self.pillars]

        bing = []
        guan = [g for g in all_gans if SHI_SHEN.get((day_gan, g)) in ["正官", "七杀"]]
        if len(guan) >= 2:
            bing.append("官杀混杂")

        bijie = [g for g in all_gans if SHI_SHEN.get((day_gan, g)) in ["比肩", "劫财"]]
        if len(bijie) >= 2:
            bing.append("比劫重重")

        shishang = [g for g in all_gans if SHI_SHEN.get((day_gan, g)) in ["食神", "伤官"]]
        if len(shishang) >= 2:
            bing.append("食伤太过")

        yong = []
        if "官杀混杂" in bing:
            yong.extend([WU_XING_SHENG.get(day_wu_xing, "")])
        if "比劫重重" in bing:
            yong.extend([WU_XING_KE.get(day_wu_xing, "")])
        if "食伤太过" in bing:
            sheng_wo = [k for k, v in WU_XING_SHENG.items() if v == day_wu_xing]
            yong.extend(sheng_wo[:1])

        return list(dict.fromkeys([e for e in yong if e]))

    def _select_by_tiaohou(self, day_wu_xing: str) -> List[str]:
        """调候法：寒暖燥湿调和"""
        month_zhi = self.pillars["月柱"][1]

        if day_wu_xing == "木" and month_zhi in ["子", "丑", "寅"]:
            return ["火"]
        if day_wu_xing == "土" and month_zhi in ["未", "戌"]:
            return ["水"]
        if month_zhi in ["巳", "午", "未"]:
            return ["水"]
        if month_zhi in ["亥", "子", "丑"]:
            return ["火"]

        return []

    def _select_by_tongguan(self, day_wu_xing: str) -> List[str]:
        """通关法：两神相战取通关"""
        wu_xing_count = self.wu_xing_count

        conflicts = []
        for e1, e2 in [("木", "土"), ("火", "金"), ("土", "水"), ("金", "木"), ("水", "火")]:
            if wu_xing_count.get(e1, 0) > 1.5 and wu_xing_count.get(e2, 0) > 1.5:
                conflicts.append((e1, e2))

        tongguan = []
        for e1, e2 in conflicts:
            if (e1 == "木" and e2 == "土") or (e1 == "土" and e2 == "木"):
                tongguan.append("火")
            elif (e1 == "火" and e2 == "金") or (e1 == "金" and e2 == "火"):
                tongguan.append("土")
            elif (e1 == "土" and e2 == "水") or (e1 == "水" and e2 == "土"):
                tongguan.append("金")
            elif (e1 == "金" and e2 == "木") or (e1 == "木" and e2 == "金"):
                tongguan.append("水")
            elif (e1 == "水" and e2 == "火") or (e1 == "火" and e2 == "水"):
                tongguan.append("木")

        return list(dict.fromkeys(tongguan))

    def _find_circulation_god(self) -> List[str]:
        """寻找流通之神"""
        missing = [e for e in ["金", "木", "水", "火", "土"] if self.wu_xing_count.get(e, 0) < 0.5]
        return missing

    # ========== 模块6：六亲定位 ==========
    def determine_liu_qin(self) -> Dict:
        """
        模块6：六亲定位
        《渊海子平》："生我者母，我生者子，克我者官（夫），我克者财（妻），同我者兄弟。"
        """
        if not self.pillars:
            self.calculate_pillars()

        day_gan = self.pillars["日柱"][0]

        def find_element_by_shi_shen(target_shi_shen: str) -> str:
            """根据十神名找对应五行"""
            for gan in TIAN_GAN:
                if SHI_SHEN.get((day_gan, gan)) == target_shi_shen:
                    return WU_XING[gan]
            return "无"

        if self.gender == "男":
            liu_qin = {
                "正妻": find_element_by_shi_shen("正财"),
                "偏妻/情人": find_element_by_shi_shen("偏财"),
                "女儿": find_element_by_shi_shen("正官"),
                "儿子": find_element_by_shi_shen("七杀"),
                "母亲": find_element_by_shi_shen("正印"),
                "继母": find_element_by_shi_shen("偏印"),
                "兄（比肩）": find_element_by_shi_shen("比肩"),
                "弟（劫财）": find_element_by_shi_shen("劫财"),
            }
        else:
            liu_qin = {
                "丈夫": find_element_by_shi_shen("正官"),
                "情夫": find_element_by_shi_shen("七杀"),
                "女儿": find_element_by_shi_shen("食神"),
                "儿子": find_element_by_shi_shen("伤官"),
                "母亲": find_element_by_shi_shen("正印"),
                "继母": find_element_by_shi_shen("偏印"),
                "姐（比肩）": find_element_by_shi_shen("比肩"),
                "妹（劫财）": find_element_by_shi_shen("劫财"),
            }

        self.liu_qin = liu_qin
        return liu_qin

    # ========== 模块7：神煞系统 ==========
    def calculate_shen_sha(self) -> List[str]:
        """
        模块7：神煞系统（扩展版）
        《三命通会》："神煞为辅助，不可专论，亦不可废。"
        """
        if not self.pillars:
            self.calculate_pillars()

        year_gan = self.pillars["年柱"][0]
        year_zhi = self.pillars["年柱"][1]
        month_zhi = self.pillars["月柱"][1]
        day_gan = self.pillars["日柱"][0]
        day_zhi = self.pillars["日柱"][1]
        all_zhis = [self.pillars[p][1] for p in self.pillars]

        shen_sha_set = set()

        # === 年干神煞 ===
        # 天乙贵人（修复6a：查全四柱地支，原先只查年支/日支漏掉月支时支）
        tianyi_list = SHEN_SHA["天乙贵人"].get(day_gan, [])
        if any(z in tianyi_list for z in all_zhis):
            shen_sha_set.add("天乙贵人")
        # 太极贵人
        taiji_list = SHEN_SHA.get("太极贵人", {}).get(year_gan, [])
        if any(z in taiji_list for z in [year_zhi, month_zhi, day_zhi]):
            shen_sha_set.add("太极贵人")
        # 学堂
        xuetang_zhi = SHEN_SHA.get("学堂", {}).get(year_gan)
        if xuetang_zhi and xuetang_zhi in all_zhis:
            shen_sha_set.add("学堂")
        # 金舆
        jinyu_zhi = SHEN_SHA.get("金舆", {}).get(year_gan)
        if jinyu_zhi and jinyu_zhi in all_zhis:
            shen_sha_set.add("金舆")
        # 福星贵人
        fuxing_zhi = SHEN_SHA.get("福星贵人", {}).get(year_gan)
        if fuxing_zhi and fuxing_zhi in all_zhis:
            shen_sha_set.add("福星贵人")

        # === 年支神煞 ===
        # 驿马
        yima_zhi = SHEN_SHA.get("驿马", {}).get(year_zhi)
        if yima_zhi and yima_zhi in all_zhis:
            shen_sha_set.add("驿马")
        # 绞煞
        jiaosha_zhi = SHEN_SHA.get("绞煞", {}).get(year_zhi)
        if jiaosha_zhi and jiaosha_zhi in all_zhis:
            shen_sha_set.add("绞煞")
        # 亡神
        wangshen_zhi = SHEN_SHA.get("亡神", {}).get(year_zhi)
        if wangshen_zhi and wangshen_zhi in all_zhis:
            shen_sha_set.add("亡神")
        # 元辰
        yuanchen_zhi = SHEN_SHA.get("元辰", {}).get(year_zhi)
        if yuanchen_zhi and yuanchen_zhi in all_zhis:
            shen_sha_set.add("元辰")

        # === 月支神煞 ===
        # 天德贵人
        tiande_zhi = SHEN_SHA.get("天德贵人", {}).get(month_zhi)
        if tiande_zhi and (tiande_zhi in all_zhis or (
"未" in tiande_zhi and month_zhi in all_zhis)):
            # 特殊处理：天德贵人看月支是否值令（月令=本气）
            if month_zhi in ["寅","卯","辰","巳","午","未","申","酉","戌","亥","子","丑"]:
                shen_sha_set.add("天德贵人")

        # === 日干神煞 ===
        # 国印贵人
        guoyin_zhi = SHEN_SHA.get("国印贵人", {}).get(day_gan)
        if guoyin_zhi and guoyin_zhi in all_zhis:
            shen_sha_set.add("国印贵人")
        # 禄神
        lushen_zhi = SHEN_SHA.get("禄神", {}).get(day_gan)
        if lushen_zhi and lushen_zhi in all_zhis:
            shen_sha_set.add("禄神")

        # === 日支神煞 ===
        # 文昌贵人
        wen_chang_zhi = SHEN_SHA.get("文昌贵人", {}).get(day_gan)
        if wen_chang_zhi and wen_chang_zhi in all_zhis:
            shen_sha_set.add("文昌贵人")
        # 华盖
        huagai_zhi = SHEN_SHA.get("华盖", {}).get(day_zhi)
        if huagai_zhi and huagai_zhi in all_zhis:
            shen_sha_set.add("华盖")
        # 桃花
        taohua_zhi = SHEN_SHA.get("桃花", {}).get(day_zhi)
        if taohua_zhi and taohua_zhi in all_zhis:
            shen_sha_set.add("桃花")
        # 将星
        jiangxing_zhi = SHEN_SHA.get("将星", {}).get(day_zhi)
        if jiangxing_zhi and jiangxing_zhi in all_zhis:
            shen_sha_set.add("将星")
        # 羊刃
        yangren_zhi = SHEN_SHA.get("羊刃", {}).get(day_zhi)
        if yangren_zhi and yangren_zhi in all_zhis:
            shen_sha_set.add("羊刃")

        self.shen_sha = sorted(list(shen_sha_set))
        return self.shen_sha

    # ========== 模块8：大运排盘 ==========
    def calculate_da_yun(self) -> List[Dict]:
        """
        模块8：大运排盘
        《渊海子平》："阳年生男、阴年生女顺排；阴年生男、阳年生女逆排。"
        """
        if not self.pillars:
            self.calculate_pillars()

        year_gan = self.pillars["年柱"][0]
        year_zhi = self.pillars["年柱"][1]
        month_gan = self.pillars["月柱"][0]
        month_zhi = self.pillars["月柱"][1]

        yang_gans = {"甲", "丙", "戊", "庚", "壬"}
        is_yang_year = year_gan in yang_gans

        # 顺逆判定
        if (is_yang_year and self.gender == "男") or (not is_yang_year and self.gender == "女"):
            direction = 1   # 顺排
        else:
            direction = -1  # 逆排

        # 起运年龄：传统算法——顺排数到下一「节」，逆排数到上一「节」，
        # 3 天 = 1 岁，1 天 = 4 个月（修复3，替代原先的拍脑袋拟合值）。
        from jieqi import days_to_jie, day_to_sui
        birth_dt = self.true_solar_time or self.birth_datetime
        days = days_to_jie(birth_dt, direction)
        sui = day_to_sui(days)                  # 例：9.6 天 -> 3.2 岁
        start_age = int(sui)                    # 整岁起运
        start_months = int(round((sui - start_age) * 12))  # 余数换算月

        month_gan_idx = TIAN_GAN.index(month_gan)
        month_zhi_idx = DI_ZHI.index(month_zhi)

        da_yun = []
        for i in range(8):
            offset = (i + 1) * direction
            new_gan_idx = (month_gan_idx + offset) % 10
            new_zhi_idx = (month_zhi_idx + offset) % 12
            age_start = start_age + i * 10
            age_end = age_start + 9
            age_label = (f"{age_start}岁{start_months}个月" if start_months else f"{age_start}岁")

            da_yun.append({
                "步数": i + 1,
                "大运": f"{TIAN_GAN[new_gan_idx]}{DI_ZHI[new_zhi_idx]}",
                "年龄": f"{age_label}-{age_end}岁",
                "天干": TIAN_GAN[new_gan_idx],
                "地支": DI_ZHI[new_zhi_idx],
                "干支五行": [WU_XING[TIAN_GAN[new_gan_idx]], ZHI_WU_XING[DI_ZHI[new_zhi_idx]]]
            })

        self.da_yun = da_yun
        return da_yun

    # ========== 模块9：流年断语 ==========
    def analyze_liu_nian(self, start_year: int = 2024, years: int = 10, lang: str = "zh") -> List[Dict]:
        """
        模块9：流年逐岁分析
        《渊海子平》："流年为君，大运为臣，原局为民。"
        lang: 'zh' for Chinese, 'en' for English
        """
        if not self.yong_shen:
            self.select_yong_shen()
        if not self.da_yun:
            self.calculate_da_yun()

        day_gan = self.pillars["日柱"][0]
        analyses = []

        for y in range(start_year, start_year + years):
            gan_idx = (y - 4) % 10
            zhi_idx = (y - 4) % 12
            year_gan = TIAN_GAN[gan_idx]
            year_zhi = DI_ZHI[zhi_idx]
            year_wu_xing = WU_XING[year_gan]

            year_shi_shen = SHI_SHEN.get((day_gan, year_gan), "未知")

            chong_list = []
            he_list = []
            for p_name, (g, z) in self.pillars.items():
                if ZHI_CHONG.get(z) == year_zhi:
                    chong_list.append(p_name)
                if (z, year_zhi) in ZHI_LIU_HE or (year_zhi, z) in ZHI_LIU_HE:
                    he_list.append(p_name)

            if year_wu_xing in self.yong_shen:
                yong_status = "用神得助（吉）"
            elif year_wu_xing in self.ji_shen:
                yong_status = "忌神助虐（凶）"
            else:
                yong_status = "闲神（平）"

            judgment = self._make_liu_nian_judgment(
                year_shi_shen, chong_list, he_list, yong_status, year_gan, year_zhi, lang
            )

            if lang == "en":
                shi_shen_en = SHI_SHEN_EN.get(year_shi_shen, year_shi_shen)
                analyses.append({
                    "年份": y,
                    "流年": f"{year_gan}{year_zhi}",
                    "十神": shi_shen_en,
                    "冲": ",".join(chong_list) if chong_list else "None",
                    "合": ",".join(he_list) if he_list else "None",
                    "用神状态": yong_status,
                    "断语": judgment
                })
            else:
                analyses.append({
                    "年份": y,
                    "流年": f"{year_gan}{year_zhi}",
                    "十神": year_shi_shen,
                    "冲": ",".join(chong_list) if chong_list else "无",
                    "合": ",".join(he_list) if he_list else "无",
                    "用神状态": yong_status,
                    "断语": judgment
                })

        return analyses

    def _make_liu_nian_judgment(self, shi_shen, chong, he, yong_status, year_gan, year_zhi, lang="zh") -> str:
        """生成流年断语（增强版，支持中英文）"""
        parts = []

        if lang == "en":
            if "吉" in yong_status:
                parts.append("Favorable trends, nobleman assistance")
            elif "凶" in yong_status:
                parts.append("Obstacles, act with caution")
            else:
                parts.append("Steady transition")

            if "财" in shi_shen:
                parts.append("Financial changes")
            elif "官" in shi_shen or "杀" in shi_shen:
                parts.append("Career advancement")
            elif "印" in shi_shen:
                parts.append("Academic/professional progress")
            elif "食" in shi_shen:
                parts.append("Talent showcase")
            elif "伤" in shi_shen:
                parts.append("Emotional fluctuations")
            elif "比" in shi_shen:
                parts.append("Harmonious relationships")
            elif "劫" in shi_shen:
                parts.append("Beware of financial loss")

            if chong:
                chong_en = [PILLAR_NAMES_EN.get(c, c) for c in chong]
                parts.append(f"Beware of {' and '.join(chong_en)} changes")
            if he:
                he_en = [PILLAR_NAMES_EN.get(h, h) for h in he]
                parts.append(f"{' and '.join(he_en)} harmony")

            return "; ".join(parts[:3]) if parts else "Smooth"
        else:
            if "吉" in yong_status:
                parts.append("运势顺遂，贵人相助")
            elif "凶" in yong_status:
                parts.append("运势受阻，谨慎行事")
            else:
                parts.append("平稳过渡")

            if "财" in shi_shen:
                parts.append("财运有变")
            elif "官" in shi_shen or "杀" in shi_shen:
                parts.append("事业上升")
            elif "印" in shi_shen:
                parts.append("学业/事业有进步")
            elif "食" in shi_shen:
                parts.append("才华展现")
            elif "伤" in shi_shen:
                parts.append("情绪波动，防口舌")
            elif "比" in shi_shen:
                parts.append("人际关系和谐")
            elif "劫" in shi_shen:
                parts.append("防破财")

            if chong:
                parts.append(f"防{''.join(chong)}变动")
            if he:
                parts.append(f"{''.join(he)}合和")

            return "，".join(parts[:3]) if parts else "平顺"

    # ========== 模块10 + 命书输出 ==========
    def generate_comprehensive_report(self) -> Dict:
        """模块10：综合断语 + 生成完整命书数据（v7优化版）"""
        for method in [
            self.calculate_pillars,
            self.calculate_wu_xing_strength,
            self.determine_pattern,
            self.select_yong_shen,
            self.determine_liu_qin,
            self.calculate_shen_sha,
            self.calculate_da_yun,
        ]:
            cache_map = {
                self.calculate_pillars: 'pillars',
                self.calculate_wu_xing_strength: 'strength',
                self.determine_pattern: 'pattern',
                self.select_yong_shen: 'yong_shen',
                self.determine_liu_qin: 'liu_qin',
                self.calculate_shen_sha: 'shen_sha',
                self.calculate_da_yun: 'da_yun'
            }
            if not getattr(self, cache_map.get(method, '')):
                method()

        day_gan = self.pillars["日柱"][0]
        day_zhi = self.pillars["日柱"][1]
        day_wu_xing = WU_XING[day_gan]

        report = {
            "四柱": self.pillars,
            "五行统计": {k: round(v, 2) for k, v in self.wu_xing_count.items()},
            "旺衰详情": {
                "结论": self.strength,
                "判定依据": self.strength_reason if hasattr(self, 'strength_reason') else "",
            },
            "格局详情": {
                "格局": self.pattern,
                "格局类型": self.pattern_type if hasattr(self, 'pattern_type') else "",
                "成败": self.pattern_success,
            },
            "用神": self.yong_shen,
            "喜神": self.xi_shen,
            "忌神": self.ji_shen,
            "六亲": self.liu_qin,
            "神煞": self.shen_sha,
            "大运": self.da_yun[:3],
            "性格": self._judge_xing_ge(day_gan, day_wu_xing),
            "事业": self._judge_shi_ye(),
            "财运": self._judge_cai_yun(),
            "婚姻": self._judge_hun_yin(day_gan),
            "健康": self._judge_jian_kang(),
            "吉方": self._judge_ji_fang(),
            "吉色": self._judge_ji_se(),
        }

        self.result = report
        return report

    def _judge_xing_ge(self, day_gan, day_wu_xing) -> str:
        traits = {
            "甲": "正直刚毅，有领导力，有时过于固执。",
            "乙": "温和柔顺，善于协调，适应力强。",
            "丙": "热情开朗，积极向上，有时急躁。",
            "丁": "细心体贴，内秀观察力强。",
            "戊": "诚实稳重，有责任感，有时固执。",
            "己": "温和包容，善于思考，有时多疑。",
            "庚": "果断坚毅，讲义气，有时刚硬。",
            "辛": "精致细腻，追求完美，有时挑剔。",
            "壬": "聪明机智，适应力强，有时善变。",
            "癸": "温柔内敛，富有智慧，有时情绪化。",
        }
        return traits.get(day_gan, "性格温和。")

    def _judge_shi_ye(self) -> str:
        if "官" in self.pattern or "杀" in self.pattern:
            return "适合公职管理，有贵人提携。"
        elif "财" in self.pattern:
            return "适合经商金融，财运不错。"
        elif "印" in self.pattern:
            return "适合学术教育研究，名利双收。"
        elif "食伤" in self.pattern:
            return "适合艺术创作技术，才华横溢。"
        return "事业需结合大运流年具体分析。"

    def _judge_cai_yun(self) -> str:
        cai = [e for e in ["木", "火", "土", "金", "水"]
               if any(SHI_SHEN.get((self.pillars["日柱"][0], g)) in ["正财", "偏财"] for g in TIAN_GAN if WU_XING[g] == e)]
        if any(e in self.yong_shen for e in cai):
            return "财运亨通，正偏财皆旺。"
        return "财运平稳，需踏实积累。"

    def _judge_hun_yin(self, day_gan) -> str:
        if self.gender == "男":
            qi = [g for g in TIAN_GAN if SHI_SHEN.get((day_gan, g)) == "正财"]
            qi_wx = WU_XING[qi[0]] if qi else ""
            return "婚姻美满。" if qi_wx in self.yong_shen else "婚姻需经营。"
        else:
            fu = [g for g in TIAN_GAN if SHI_SHEN.get((day_gan, g)) == "正官"]
            fu_wx = WU_XING[fu[0]] if fu else ""
            return "夫缘佳，婚姻幸福。" if fu_wx in self.yong_shen else "感情路有波折。"

    def _judge_jian_kang(self) -> str:
        weak = [e for e, c in self.wu_xing_count.items() if c < 1.0]
        organ = {"金": "肺呼吸道", "木": "肝胆四肢", "水": "肾脏泌尿", "火": "心脏血脉", "土": "脾胃消化"}
        if weak:
            return f"注意{', '.join(organ[e] for e in weak)}健康。"
        return "身体健康，无大碍。"

    def _yongshen_wuxing(self):
        """修复8：把用神首项统一成五行。

        用神在不同格局分支里可能是天干（如『甲』）或五行（如『木』）。
        吉方/吉色只认五行，故在此归一：天干→其五行，五行→自身。
        """
        if not self.yong_shen:
            return None
        first = self.yong_shen[0]
        if first in WU_XING:            # 天干 -> 五行
            return WU_XING[first]
        if first in ["金", "木", "水", "火", "土"]:  # 已是五行
            return first
        return None

    def _judge_ji_fang(self) -> str:
        element = self._yongshen_wuxing()
        if element is None:
            return "中央"
        if element in ["金", "水"]:
            return "西方、北方"
        elif element in ["木", "火"]:
            return "东方、南方"
        return "中央、西南方"

    def _judge_ji_se(self) -> str:
        element = self._yongshen_wuxing()
        if element is None:
            return "黄"
        if element in ["金", "水"]:
            return "白色、金色、银色、黑色、蓝色"
        elif element in ["木", "火"]:
            return "绿色、青色、红色、紫色"
        return "黄色、棕色"

    def _judge_xing_ge_en(self, day_gan, day_wu_xing) -> str:
        traits = {
            "甲": "Upright and resolute, natural leadership, sometimes stubborn.",
            "乙": "Gentle and flexible, good at coordination, strong adaptability.",
            "丙": "Enthusiastic and optimistic, proactive, sometimes impatient.",
            "丁": "Considerate and attentive, insightful observation skills.",
            "戊": "Honest and steady, responsible, sometimes obstinate.",
            "己": "Gentle and tolerant, good at thinking, sometimes suspicious.",
            "庚": "Decisive and righteous, loyal, sometimes rigid.",
            "辛": "Delicate and refined, pursuit of perfection, sometimes picky.",
            "壬": "Smart and adaptable, sometimes changeable.",
            "癸": "Gentle and introspective, wise, sometimes emotional.",
        }
        return traits.get(day_gan, "Gentle personality.")

    def _judge_shi_ye_en(self) -> str:
        if "官" in self.pattern or "杀" in self.pattern:
            return "Suitable for government/administrative positions, with noble patronage."
        elif "财" in self.pattern:
            return "Suitable for business/finance, good financial luck."
        elif "印" in self.pattern:
            return "Suitable for academia/education/research, fame and profit."
        elif "食伤" in self.pattern:
            return "Suitable for artistic creation/technology, talented."
        return "Career needs combined with Da Yun and Liu Nian analysis."

    def _judge_cai_yun_en(self) -> str:
        cai = [e for e in ["木", "火", "土", "金", "水"]
               if any(SHI_SHEN.get((self.pillars["日柱"][0], g)) in ["正财", "偏财"] for g in TIAN_GAN if WU_XING[g] == e)]
        if any(e in self.yong_shen for e in cai):
            return "Financial prosperity, both official and sideways wealth."
        return "Steady finances, accumulate through hard work."

    def _judge_hun_yin_en(self, day_gan) -> str:
        if self.gender == "男":
            qi = [g for g in TIAN_GAN if SHI_SHEN.get((day_gan, g)) == "正财"]
            qi_wx = WU_XING[qi[0]] if qi else ""
            return "Happy marriage." if qi_wx in self.yong_shen else "Marriage needs effort."
        else:
            fu = [g for g in TIAN_GAN if SHI_SHEN.get((day_gan, g)) == "正官"]
            fu_wx = WU_XING[fu[0]] if fu else ""
            return "Good husband luck, happy marriage." if fu_wx in self.yong_shen else "Emotional ups and downs."

    def _judge_jian_kang_en(self) -> str:
        weak = [e for e, c in self.wu_xing_count.items() if c < 1.0]
        organ = {"金": "Lung/Respiratory", "木": "Liver/Gallbladder/Limbs", "水": "Kidney/Urinary", "火": "Heart/Blood", "土": "Spleen/Digestion"}
        if weak:
            return f"Pay attention to {', '.join(organ[e] for e in weak)} health."
        return "Good health, no major issues."

    def _judge_ji_fang_en(self) -> str:
        element = self._yongshen_wuxing()
        if element is None:
            return "Center"
        if element in ["金", "水"]:
            return "West, North"
        elif element in ["木", "火"]:
            return "East, South"
        return "Center, Southwest"

    def _judge_ji_se_en(self) -> str:
        element = self._yongshen_wuxing()
        if element is None:
            return "Yellow"
        if element in ["金", "水"]:
            return "White, Gold, Silver, Black, Blue"
        elif element in ["木", "火"]:
            return "Green, Cyan, Red, Purple"
        return "Yellow, Brown"

    def generate_ming_shu(self, lang: str = "zh") -> str:
        """生成完整命书文本（支持中英文）"""
        if not self.result:
            self.generate_comprehensive_report()

        r = self.result
        p = r["四柱"]

        def fmt_pillar(gz):
            return gz[0] + gz[1]

        lines = []
        if lang == "en":
            lines.append("=" * 50)
            lines.append("                    DESTINY REPORT")
            lines.append("=" * 50)
            lines.append("")
            lines.append("【Basic Information】")
            lines.append(f"Gregorian: {self.year}-{self.month:02d}-{self.day:02d} {self.hour}:{self.minute:02d}")
            lines.append(f"Gender: {GENDER_EN.get(self.gender, self.gender)}")
            true_time_str = self.true_solar_time.strftime('%Y-%m-%d %H:%M') if self.true_solar_time else 'Not calculated'
            lines.append(f"True Solar Time: {true_time_str}")
            lines.append("")
            lines.append("【Four Pillars】")
            lines.append(f"    Year Pillar: {fmt_pillar(p['年柱'])}  {p['年柱'][0]}={WU_XING_EN.get(WU_XING[p['年柱'][0]], WU_XING[p['年柱'][0]])}  {p['年柱'][1]}={WU_XING_EN.get(ZHI_WU_XING[p['年柱'][1]], ZHI_WU_XING[p['年柱'][1]])}")
            lines.append(f"    Month Pillar: {fmt_pillar(p['月柱'])}  {p['月柱'][0]}={WU_XING_EN.get(WU_XING[p['月柱'][0]], WU_XING[p['月柱'][0]])}  {p['月柱'][1]}={WU_XING_EN.get(ZHI_WU_XING[p['月柱'][1]], ZHI_WU_XING[p['月柱'][1]])}")
            lines.append(f"    Day Pillar: {fmt_pillar(p['日柱'])} (Day Master)  {p['日柱'][0]}={WU_XING_EN.get(WU_XING[p['日柱'][0]], WU_XING[p['日柱'][0]])}  {p['日柱'][1]}={WU_XING_EN.get(ZHI_WU_XING[p['日柱'][1]], ZHI_WU_XING[p['日柱'][1]])}")
            lines.append(f"    Hour Pillar: {fmt_pillar(p['时柱'])}  {p['时柱'][0]}={WU_XING_EN.get(WU_XING[p['时柱'][0]], WU_XING[p['时柱'][0]])}  {p['时柱'][1]}={WU_XING_EN.get(ZHI_WU_XING[p['时柱'][1]], ZHI_WU_XING[p['时柱'][1]])}")
            lines.append("")
            lines.append("【Five Elements Stats】")
            for e in ["金", "木", "水", "火", "土"]:
                lines.append(f"    {WU_XING_EN.get(e, e)}: {r['五行统计'].get(e, 0):.1f}")
            lines.append("")
            lines.append(f"【Strength Analysis】")
            lines.append(f"    Day Master: {STRENGTH_EN.get(r['旺衰详情']['结论'], r['旺衰详情']['结论'])}")
            lines.append(f"    Reason: {r['旺衰详情'].get('判定依据', '')}")
            lines.append("")
            lines.append(f"【Pattern Analysis】")
            pattern_info = r['格局详情']
            lines.append(f"    Pattern: {PATTERN_EN.get(pattern_info['格局'], pattern_info['格局'])}")
            lines.append(f"    Type: {pattern_info.get('格局类型', '')}")
            lines.append(f"    Result: {pattern_info.get('成败', '')}")
            lines.append("")
            lines.append(f"【Useful God Selection】")
            yong_shen_en = []
            for e in r['用神']:
                if e in TIAN_GAN_EN:
                    yong_shen_en.append(TIAN_GAN_EN[e])
                elif e in DI_ZHI_EN:
                    yong_shen_en.append(DI_ZHI_EN[e])
                else:
                    yong_shen_en.append(WU_XING_EN.get(e, e))
            xi_shen_en = []
            for e in r['喜神']:
                if e in TIAN_GAN_EN:
                    xi_shen_en.append(TIAN_GAN_EN[e])
                elif e in DI_ZHI_EN:
                    xi_shen_en.append(DI_ZHI_EN[e])
                else:
                    xi_shen_en.append(WU_XING_EN.get(e, e))
            ji_shen_en = []
            for e in r['忌神']:
                if e in TIAN_GAN_EN:
                    ji_shen_en.append(TIAN_GAN_EN[e])
                elif e in DI_ZHI_EN:
                    ji_shen_en.append(DI_ZHI_EN[e])
                else:
                    ji_shen_en.append(WU_XING_EN.get(e, e))
            lines.append(f"    Useful God: {', '.join(yong_shen_en) if yong_shen_en else 'None'}")
            lines.append(f"    Happy God: {', '.join(xi_shen_en) if xi_shen_en else 'None'}")
            lines.append(f"    Avoid God: {', '.join(ji_shen_en) if ji_shen_en else 'None'}")
            lines.append("")
            lines.append("【Six Relatives】")
            for k, v in r['六亲'].items():
                k_en = LIU_QIN_EN.get(k, k)
                v_en = WU_XING_EN.get(v, v)
                lines.append(f"    {k_en}: {v_en}")
            lines.append("")
            lines.append(f"【Shen Sha (Spirits)】")
            shen_sha_en = [SHEN_SHA_EN.get(s, s) for s in r['神煞']]
            lines.append(f"    {', '.join(shen_sha_en) if shen_sha_en else 'None'}")
            lines.append("")
            lines.append("【Da Yun】(First 3 Steps)")
            for dy in r['大运']:
                age_str = dy['年龄'].replace('岁', ' years old')
                lines.append(f"    {dy['步数']}. {dy['大运']} ({age_str})")
            lines.append("")
            lines.append("【Comprehensive Analysis】")
            lines.append(f"    Personality: {self._judge_xing_ge_en(r['六亲'].get('日主', self.pillars['日柱'][0]), WU_XING[r['六亲'].get('日主', self.pillars['日柱'][0])])}")
            lines.append(f"    Career: {self._judge_shi_ye_en()}")
            lines.append(f"    Wealth: {self._judge_cai_yun_en()}")
            lines.append(f"    Marriage: {self._judge_hun_yin_en(r['六亲'].get('日主', self.pillars['日柱'][0]))}")
            lines.append(f"    Health: {self._judge_jian_kang_en()}")
            lines.append("")
            lines.append("【Auspicious Advice】")
            lines.append(f"    Lucky Direction: {self._judge_ji_fang_en()}")
            lines.append(f"    Lucky Color: {self._judge_ji_se_en()}")
            lines.append("")
            lines.append("=" * 50)
            lines.append("                    End of Report")
            lines.append("=" * 50)
        else:
            lines.append("=" * 50)
            lines.append("                         命  书")
            lines.append("=" * 50)
            lines.append("")
            lines.append(f"【基本信息】")
            lines.append(f"公历：{self.year}年{self.month}月{self.day}日 {self.hour}:{self.minute:02d}")
            lines.append(f"性别：{self.gender}")
            true_time_str = self.true_solar_time.strftime('%Y-%m-%d %H:%M') if self.true_solar_time else '未计算'
            lines.append(f"真太阳时：{true_time_str}")
            lines.append("")
            lines.append("【四柱八字】")
            lines.append(f"    年柱：{fmt_pillar(p['年柱'])}  {p['年柱'][0]}={WU_XING[p['年柱'][0]]}  {p['年柱'][1]}={ZHI_WU_XING[p['年柱'][1]]}")
            lines.append(f"    月柱：{fmt_pillar(p['月柱'])}  {p['月柱'][0]}={WU_XING[p['月柱'][0]]}  {p['月柱'][1]}={ZHI_WU_XING[p['月柱'][1]]}")
            lines.append(f"    日柱：{fmt_pillar(p['日柱'])}（日主） {p['日柱'][0]}={WU_XING[p['日柱'][0]]}  {p['日柱'][1]}={ZHI_WU_XING[p['日柱'][1]]}")
            lines.append(f"    时柱：{fmt_pillar(p['时柱'])}  {p['时柱'][0]}={WU_XING[p['时柱'][0]]}  {p['时柱'][1]}={ZHI_WU_XING[p['时柱'][1]]}")
            lines.append("")
            lines.append("【五行统计】")
            for e in ["金", "木", "水", "火", "土"]:
                lines.append(f"    {e}：{r['五行统计'].get(e, 0):.1f}")
            lines.append("")
            lines.append(f"【旺衰判定】")
            lines.append(f"    日主：{r['旺衰详情']['结论']}")
            lines.append(f"    依据：{r['旺衰详情'].get('判定依据', '')}")
            lines.append("")
            lines.append(f"【格局分析】")
            pattern_info = r['格局详情']
            lines.append(f"    格局：{pattern_info['格局']}")
            lines.append(f"    类型：{pattern_info.get('格局类型', '')}")
            lines.append(f"    成败：{pattern_info.get('成败', '')}")
            lines.append("")
            lines.append(f"【用神选取】")
            lines.append(f"    用神：{', '.join(r['用神']) if r['用神'] else '无'}")
            lines.append(f"    喜神：{', '.join(r['喜神']) if r['喜神'] else '无'}")
            lines.append(f"    忌神：{', '.join(r['忌神']) if r['忌神'] else '无'}")
            lines.append("")
            lines.append("【六亲定位】")
            for k, v in r['六亲'].items():
                lines.append(f"    {k}：{v}")
            lines.append("")
            lines.append(f"【神煞】")
            lines.append(f"    {', '.join(r['神煞']) if r['神煞'] else '无'}")
            lines.append("")
            lines.append("【大运】（前三步）")
            for dy in r['大运']:
                lines.append(f"    {dy['步数']}. {dy['大运']}（{dy['年龄']}）")
            lines.append("")
            lines.append("【综合断语】")
            lines.append(f"    性格：{r['性格']}")
            lines.append(f"    事业：{r['事业']}")
            lines.append(f"    财运：{r['财运']}")
            lines.append(f"    婚姻：{r['婚姻']}")
            lines.append(f"    健康：{r['健康']}")
            lines.append("")
            lines.append("【吉祥建议】")
            lines.append(f"    吉方：{r['吉方']}")
            lines.append(f"    吉色：{r['吉色']}")
            lines.append("")
            lines.append("=" * 50)
            lines.append("                         命书完毕")
            lines.append("=" * 50)

        return "\n".join(lines)


# ========== 测试 ==========
if __name__ == "__main__":
    print("=== 测试1：1990年5月15日 12:30 男命 北京 ===")
    calc = BaziCalculator(1990, 5, 15, 12, 30, "男", 116.4, 39.9)
    print(calc.generate_ming_shu())
    print("\n【流年分析 2024-2033】")
    for ln in calc.analyze_liu_nian(2024, 10):
        print(f"  {ln['年份']}年 {ln['流年']} {ln['十神']:4s} | {ln['断语']}")

    print("\n=== 测试2：1988年2月2日 8:00 女命 上海 ===")
    calc2 = BaziCalculator(1988, 2, 2, 8, 0, "女", 121.5, 31.2)
    print(calc2.generate_ming_shu())
