"""
节气计算模块 —— 基于太阳视黄经的 Meeus 简化算法。

用途：八字以「节」分月、分年（立春），需要精确的节气交节时刻（UTC+8）。
算法：Jean Meeus《Astronomical Algorithms》简化式，精度 ±1~2 分钟
（1900-2100），足以判定「某日某时是否已交节」。纯 math，无第三方依赖。

策略：先求当年春分（黄经 0°）的精确时刻作为锚点，再按各节目标黄经
相对春分的度数，用「黄经随时间近似线性」推进 + 牛顿迭代收敛。
"""
import math
from datetime import datetime, timedelta, timezone

CST = timezone(timedelta(hours=8))

# 12 个「节」（月之始）-> (目标黄经°, 地支)
JIE_TO_ZHI = {
    "立春": ("寅", 315.0), "惊蛰": ("卯", 345.0),
    "清明": ("辰", 15.0), "立夏": ("巳", 45.0),
    "芒种": ("午", 75.0), "小暑": ("未", 105.0),
    "立秋": ("申", 135.0), "白露": ("酉", 165.0),
    "寒露": ("戌", 195.0), "立冬": ("亥", 225.0),
    "大雪": ("子", 255.0), "小寒": ("丑", 285.0),
}
JIE_LONGITUDE = {k: v[1] for k, v in JIE_TO_ZHI.items()}


def _sun_apparent_longitude(jd: float) -> float:
    """儒略日(TT) -> 太阳视黄经(度)。"""
    T = (jd - 2451545.0) / 36525.0
    L0 = (280.46646 + 36000.76983 * T + 0.0003032 * T * T) % 360
    M = (357.52911 + 35999.05029 * T - 0.0001537 * T * T) % 360
    Mr = math.radians(M)
    C = (1.914602 - 0.004817 * T - 0.000014 * T * T) * math.sin(Mr) \
        + (0.019993 - 0.000101 * T) * math.sin(2 * Mr) \
        + 0.000289 * math.sin(3 * Mr)
    omega = math.radians(125.04 - 1934.136 * T)
    return (L0 + C - 0.00569 - 0.00478 * math.sin(omega)) % 360


def _jd_from_ymd(y, m, d):
    a = (14 - m) // 12
    yy = y + 4800 - a
    mm = m + 12 * a - 3
    return d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045 - 0.5


def _jd_to_datetime(jd):
    z = int(jd + 0.5)
    f = jd + 0.5 - z
    if z < 2299161:
        A = z
    else:
        alpha = int((z - 1867216.25) / 36524.25)
        A = z + 1 + alpha - alpha // 4
    B = A + 1524
    C = int((B - 122.1) / 365.25)
    D = int(365.25 * C)
    E = int((B - D) / 30.6001)
    day = B - D - int(30.6001 * E) + f
    month = E - 1 if E < 14 else E - 13
    year = C - 4716 if month > 2 else C - 4715
    di = int(day)
    frac = day - di
    h = int(frac * 24)
    mi = int((frac * 24 - h) * 60)
    sec = int((((frac * 24 - h) * 60) - mi) * 60)
    return datetime(year, month, di, h, mi, sec)


def _solve_longitude(jd_guess: float, target: float) -> float:
    """从 jd_guess 出发，牛顿迭代求太阳视黄经 == target 的儒略日。"""
    jd = jd_guess
    for _ in range(12):
        lon = _sun_apparent_longitude(jd)
        diff = (target - lon + 180) % 360 - 180  # 归一到 [-180,180)
        if abs(diff) < 1e-7:
            break
        # 太阳视运动约 0.9856 °/日（近日点略快），用差商修正更稳
        rate = 0.985647
        jd += diff / rate
    return jd


def solar_term_utc(year: int, name: str) -> datetime:
    """某年某「节」的 UTC 交节时刻。"""
    target = JIE_LONGITUDE[name]
    # 春分(黄经0°, 约3/20)为年锚。
    # 黄经 > 180° 的节（小寒285°/立春315°/惊蛰345°）发生在本年春分之前，
    # 应从上一年春分起算；其余从本年春分起算。
    anchor_year = year - 1 if target > 180 else year
    jd_spring = _solve_longitude(_jd_from_ymd(anchor_year, 3, 20), 0.0)
    delta = (target - 0.0) % 360
    jd_guess = jd_spring + delta / 0.985647
    jd = _solve_longitude(jd_guess, target)
    return _jd_to_datetime(jd)


def solar_term_local(year: int, name: str) -> datetime:
    """某年某「节」的北京时间(UTC+8)交节时刻，naive datetime。"""
    utc = solar_term_utc(year, name)
    return (utc + timedelta(hours=8))


# 年内「节」顺序（按交节时间先后），含上一年大雪作为子月起点
_YEAR_JIE_ORDER = [
    ("小寒", "丑"), ("立春", "寅"), ("惊蛰", "卯"), ("清明", "辰"),
    ("立夏", "巳"), ("芒种", "午"), ("小暑", "未"), ("立秋", "申"),
    ("白露", "酉"), ("寒露", "戌"), ("立冬", "亥"), ("大雪", "子"),
]


def get_yue_zhi(dt: datetime) -> str:
    """按交节时刻精确判定出生时刻的月令地支。"""
    y = dt.year
    bounds = []
    # 上一年大雪 = 子月之始
    bounds.append((solar_term_local(y - 1, "大雪"), "子"))
    for name, zhi in _YEAR_JIE_ORDER:
        bounds.append((solar_term_local(y, name), zhi))
    current = "子"
    for t, zhi in bounds:
        if dt >= t:
            current = zhi
        else:
            break
    return current


def days_to_jie(dt: datetime, direction: int) -> float:
    """从出生时刻到上一个(direction=-1)/下一个(direction=1)「节」的天数。

    传统起运：顺排数到下一节，逆排数到上一节，3天=1岁。
    """
    y = dt.year
    all_terms = []
    for yy in (y - 1, y, y + 1):
        for name in JIE_LONGITUDE:
            all_terms.append(solar_term_local(yy, name))
    all_terms.sort()
    if direction > 0:
        for t in all_terms:
            if t > dt:
                return (t - dt).total_seconds() / 86400.0
    else:
        for t in reversed(all_terms):
            if t < dt:
                return (dt - t).total_seconds() / 86400.0
    return 0.0


def day_to_sui(days: float) -> float:
    """天数 -> 起运岁数（3天=1岁，1天=4个月）。"""
    return days / 3.0


def get_year_gan_zhi(dt: datetime):
    """按立春交节精确判定年柱。"""
    TIAN_GAN = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
    DI_ZHI = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
    if dt >= solar_term_local(dt.year, "立春"):
        y = dt.year
    else:
        y = dt.year - 1
    return TIAN_GAN[(y - 4) % 10], DI_ZHI[(y - 4) % 12]


if __name__ == "__main__":
    # 参考时刻（北京时间，来自公开万年历，误差±1分钟）
    known = {
        "小寒": datetime(2024, 1, 6, 4, 49),
        "立春": datetime(2024, 2, 4, 16, 27),
        "惊蛰": datetime(2024, 3, 5, 10, 23),
        "清明": datetime(2024, 4, 4, 15, 2),
        "立夏": datetime(2024, 5, 5, 8, 10),
    }
    print("=== 节气计算校验（北京时间）===")
    for name, exp in known.items():
        got = solar_term_local(2024, name)
        delta = (got - exp).total_seconds() / 60
        print(f"{name}: 计算={got:%Y-%m-%d %H:%M}  参考≈{exp:%m-%d %H:%M}  偏差={delta:+.1f}分钟")
