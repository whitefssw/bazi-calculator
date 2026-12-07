# -*- coding: utf-8 -*-
"""回归测试：验证 6 项修复。运行：python test_fixes.py"""
import sys
from datetime import datetime

sys.path.insert(0, ".")
from jieqi import (
    solar_term_local, get_yue_zhi, get_year_gan_zhi,
    days_to_jie, day_to_sui,
)
from bazi_core import SHEN_SHA

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"  [PASS] {name}")
    else:
        failed += 1
        print(f"  [FAIL] {name}  {detail}")


print("=== 修复1：月柱按真节气（临界日）===")
lichun_2024 = solar_term_local(2024, "立春")  # 2024-02-04 16:21
before = datetime(2024, 2, 4, 10, 0)   # 立春前 -> 丑月
after = datetime(2024, 2, 4, 20, 0)    # 立春后 -> 寅月
check("立春前=丑月", get_yue_zhi(before) == "丑", f"got {get_yue_zhi(before)}")
check("立春后=寅月", get_yue_zhi(after) == "寅", f"got {get_yue_zhi(after)}")
jingzhe_2024 = solar_term_local(2024, "惊蛰")
check("惊蛰后=卯月", get_yue_zhi(datetime(2024, 3, 5, 23, 0)) == "卯")
check("惊蛰前=寅月", get_yue_zhi(datetime(2024, 3, 5, 8, 0)) == "寅")

print("\n=== 修复2：年柱按立春交节（临界日）===")
# 2024-02-04 16:21 立春，此前仍属癸卯年，此后甲辰年
check("立春前=癸卯", get_year_gan_zhi(datetime(2024, 2, 4, 10, 0)) == ("癸", "卯"),
      f"got {get_year_gan_zhi(datetime(2024, 2, 4, 10, 0))}")
check("立春后=甲辰", get_year_gan_zhi(datetime(2024, 2, 4, 20, 0)) == ("甲", "辰"),
      f"got {get_year_gan_zhi(datetime(2024, 2, 4, 20, 0))}")
check("2024-01-01 仍属癸卯年", get_year_gan_zhi(datetime(2024, 1, 1)) == ("癸", "卯"))

print("\n=== 修复3：起运岁数按 3天=1岁 ===")
# 顺排到下一节，逆排到上一节
dt = datetime(2024, 2, 10, 12, 0)  # 春节
d_next = days_to_jie(dt, 1)
d_prev = days_to_jie(dt, -1)
check("顺排天数>0", d_next > 0, f"got {d_next:.2f}")
check("逆排天数>0", d_prev > 0, f"got {d_prev:.2f}")
check("起运岁数=天数/3", abs(day_to_sui(30) - 10.0) < 1e-9, f"got {day_to_sui(30)}")
check("起运岁数=1天/3=4个月", abs(day_to_sui(1) - 1 / 3) < 1e-9)

print("\n=== 修复4：用神顺序确定性 ===")
# 直接 import 模块，检查是否还有 list(set(...))
src = open("bazi_calculator.py", encoding="utf-8").read()
check("源码中无 list(set(...)) 的 yong_shen", "self.yong_shen = list(set(" not in src)
check("使用 dict.fromkeys 保序", "dict.fromkeys" in src)

print("\n=== 修复5：将星表无重复键 ===")
jiang = SHEN_SHA["将星"]
check("将星键数=12", len(jiang) == 12, f"got {len(jiang)}")
check("子->子", jiang.get("子") == "子", f"got {jiang.get('子')}")
check("申->子", jiang.get("申") == "子", f"got {jiang.get('申')}")
check("午->午", jiang.get("午") == "午")
check("酉->酉", jiang.get("酉") == "酉")
check("卯->卯", jiang.get("卯") == "卯")

print("\n=== 修复6：天乙贵人查全四柱 + 经度基准 ===")
check("天乙贵人用 all_zhis", "any(z in tianyi_list for z in all_zhis)" in src)
check("经度基准=120", "self.birthplace_lon - 120.0" in src)

print("\n=== 端到端：BaziCalculator 实例化与排盘 ===")
from bazi_calculator import BaziCalculator, get_gan_zhi_year, get_month_zhi
calc = BaziCalculator(1990, 5, 15, 12, 30, "男", 116.4, 39.9)
pillars = calc.calculate_pillars()
print("  四柱:", {k: "".join(v) for k, v in pillars.items()})
check("四柱齐全", len(pillars) == 4)
check("年柱=庚午", "".join(pillars["年柱"]) == "庚午", f"got {''.join(pillars['年柱'])}")
dy = calc.calculate_da_yun()
print("  大运前2步:", [(d["大运"], d["年龄"]) for d in dy[:2]])
check("大运8步", len(dy) == 8)
# 用神顺序在同进程内稳定
ys1 = calc.select_yong_shen()["用神"]
ys2 = calc.select_yong_shen()["用神"]
check("用神顺序稳定", ys1 == ys2, f"{ys1} vs {ys2}")

print(f"\n=== 汇总: {passed} PASS / {failed} FAIL ===")
sys.exit(1 if failed else 0)
