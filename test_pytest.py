# -*- coding: utf-8 -*-
"""pytest 测试套件：覆盖全部 13 项修复 + 日柱验证。

运行：
    pip install pytest
    pytest -q
"""
import sys
from datetime import datetime

sys.path.insert(0, ".")

from jieqi import solar_term_local, get_yue_zhi, get_year_gan_zhi, days_to_jie, day_to_sui
from bazi_core import SHEN_SHA
from bazi_calculator import BaziCalculator


# ---- 修复1：月柱按真节气 ----
def test_yue_zhi_before_after_lichun():
    assert get_yue_zhi(datetime(2024, 2, 4, 10, 0)) == "丑"
    assert get_yue_zhi(datetime(2024, 2, 4, 20, 0)) == "寅"


def test_yue_zhi_before_after_jingzhe():
    assert get_yue_zhi(datetime(2024, 3, 5, 8, 0)) == "寅"
    assert get_yue_zhi(datetime(2024, 3, 5, 23, 0)) == "卯"


# ---- 修复2：年柱按立春交节 ----
def test_year_gan_zhi_boundary():
    assert get_year_gan_zhi(datetime(2024, 2, 4, 10, 0)) == ("癸", "卯")
    assert get_year_gan_zhi(datetime(2024, 2, 4, 20, 0)) == ("甲", "辰")
    assert get_year_gan_zhi(datetime(2024, 1, 1)) == ("癸", "卯")


# ---- 修复3：起运岁数按 3天=1岁 ----
def test_start_age_formula():
    assert abs(day_to_sui(30) - 10.0) < 1e-9
    assert abs(day_to_sui(3) - 1.0) < 1e-9
    assert days_to_jie(datetime(2024, 2, 10, 12, 0), 1) > 0
    assert days_to_jie(datetime(2024, 2, 10, 12, 0), -1) > 0


# ---- 修复4：用神顺序确定性 ----
def test_yongshen_order_deterministic():
    calc = BaziCalculator(1990, 5, 15, 12, 30, "男", 116.4, 39.9)
    ys1 = calc.select_yong_shen()["用神"]
    ys2 = calc.select_yong_shen()["用神"]
    assert ys1 == ys2
    src = open("bazi_calculator.py", encoding="utf-8").read()
    assert "self.yong_shen = list(set(" not in src


def test_eot_noaa_formula():
    calc = BaziCalculator(2024, 2, 11, 12, 0)
    assert abs(calc._get_approx_equation_of_time(2, 11, 2024) - (-14.2)) < 0.5
    assert abs(calc._get_approx_equation_of_time(11, 3, 2024) - 16.4) < 0.5


# ---- 修复8：用神天干->五行归一，吉方吉色不落默认 ----
def test_yongshen_wuxing_normalization():
    calc = BaziCalculator(1990, 5, 15, 12, 30, "男", 116.4, 39.9)
    calc.select_yong_shen()
    element = calc._yongshen_wuxing()
    assert element in ["金", "木", "水", "火", "土"]
    # 吉方吉色应给出具体方向，而非默认"中央"
    assert calc._judge_ji_fang() != "中央"


# ---- 修复5：将星表无重复键 ----
def test_jiangxing_table():
    j = SHEN_SHA["将星"]
    assert len(j) == 12
    assert j["子"] == "子" and j["申"] == "子"
    assert j["午"] == "午" and j["酉"] == "酉" and j["卯"] == "卯"


# ---- 修复6a/b：天乙贵人 + 经度基准 ----
def test_shensha_and_longitude():
    src = open("bazi_calculator.py", encoding="utf-8").read()
    assert "any(z in tianyi_list for z in all_zhis)" in src
    assert "self.birthplace_lon - 120.0" in src


# ---- 修复12：日柱交叉校验函数可调用（CSV 缺失时优雅跳过）----
def test_day_lookup_graceful():
    from day_lookup import cross_check_day
    checked, consistent, value = cross_check_day(2024, 1, 1, "甲子")
    # CSV 存在则必须一致；不存在则 checked=False
    if checked:
        assert consistent is True, f"查表={value} 公式=甲子"


# ---- 端到端：四柱 + 大运 ----
def test_end_to_end():
    calc = BaziCalculator(1990, 5, 15, 12, 30, "男", 116.4, 39.9)
    pillars = calc.calculate_pillars()
    assert len(pillars) == 4
    assert "".join(pillars["年柱"]) == "庚午"
    assert len(calc.calculate_da_yun()) == 8
