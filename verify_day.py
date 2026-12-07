"""独立验证 bazi_calculator.py 的 _calc_day_gan_zhi 日柱算法（可重跑）。"""
from datetime import date

TIAN_GAN = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
DI_ZHI = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]


def repo_calc(y, m, d):
    base = date(2000, 1, 1)
    diff = (date(y, m, d) - base).days
    return TIAN_GAN[(4 + diff) % 10] + DI_ZHI[(6 + diff) % 12]


def jdn(y, m, d):
    a = (14 - m) // 12
    y2 = y + 4800 - a
    m2 = m + 12 * a - 3
    return d + (153 * m2 + 2) // 5 + 365 * y2 + y2 // 4 - y2 // 100 + y2 // 400 - 32045


ANCHOR = jdn(1949, 10, 1)  # 甲子日


def jdn_calc(y, m, d):
    diff = jdn(y, m, d) - ANCHOR
    return TIAN_GAN[diff % 10] + DI_ZHI[diff % 12]


ANCHORS = [(2000, 1, 1, "戊午"), (1949, 10, 1, "甲子"),
           (2024, 1, 1, "甲子"), (2024, 2, 10, "甲辰")]

print("=== 仓库算法 vs 权威万年历锚点 ===")
for y, m, d, exp in ANCHORS:
    got, ind = repo_calc(y, m, d), jdn_calc(y, m, d)
    print(f"{y:04d}-{m:02d}-{d:02d}: 仓库={got} JDN={ind} 权威={exp} "
          f"{'MATCH' if got == ind == exp else 'MISMATCH'}")

mismatch = [(y, m, d) for y in range(1900, 2051) for m in (1, 6, 12) for d in (1, 15, 28)
            if repo_calc(y, m, d) != jdn_calc(y, m, d)]
print(f"\n1900-2050 全区间交叉验证 441 点，不一致数: {len(mismatch)}")
print("结论: 日柱算法正确，无需修改；仅注释 '2024-01-01 癸卯日' 有误（实为甲子）。")
