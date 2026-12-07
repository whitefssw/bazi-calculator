#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
八字命理分析验证系统
对1000名人进行八字分析，并验证以下方面：
1. 格局判定合理性（成功人士应有正格）
2. 用神选取一致性
3. 大运与成功年龄匹配度（修复9：改为检验传统起运公式是否符合节气算法）
4. 五行旺衰分布统计
"""
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta

sys.path.insert(0, '.')
from bazi_calculator import BaziCalculator
from jieqi import days_to_jie, day_to_sui

DATA_FILE = "famous_people_1000.json"


def load_famous_people():
    """加载名人数据（修复10：数据缺失时优雅报错，不再直接崩溃）。"""
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"[提示] 未找到 {DATA_FILE}，跳过名人批量验证。")
        print("       请自行准备名人数据，或运行 test_fixes.py 做算法回归测试。")
        return None


def analyze_person(person):
    """分析单个人物"""
    try:
        calc = BaziCalculator(
            year=person["year"], month=person["month"], day=person["day"],
            hour=person.get("hour", 12), minute=person.get("minute", 0),
            gender=person["gender"],
            birthplace_lon=person.get("lon", 116.4),
            birthplace_lat=person.get("lat", 39.9)
        )
        return {
            "name": person["name"],
            "field": person.get("field", "未知"),
            "birth_year": person["year"],
            "pillars": calc.calculate_pillars(),
            "strength": calc.calculate_wu_xing_strength(),
            "pattern": calc.determine_pattern(),
            "yong_shen": calc.select_yong_shen(),
            "shen_sha": calc.calculate_shen_sha(),
            "da_yun": calc.calculate_da_yun(),
            "true_solar_time": calc.true_solar_time,
            "gender": person["gender"],
            "success": True
        }
    except Exception as e:
        return {"name": person.get("name", "?"), "error": str(e), "success": False}


def validate_pattern_distribution(results):
    pattern_counts = Counter()
    for r in results:
        if r["success"]:
            pattern_counts[r["pattern"].get("格局", "未知")] += 1
    print("\n" + "=" * 70)
    print("一、格局分布验证")
    print("=" * 70)
    total = sum(pattern_counts.values())
    for pattern, count in pattern_counts.most_common(15):
        print(f"  {pattern:12s}: {count:4d} ({count / total * 100:5.1f}%)")
    no_pattern_pct = pattern_counts.get("无格", 0) / total * 100 if total else 0
    print(f"\n'无格'占比: {no_pattern_pct:.1f}%")
    return pattern_counts


def validate_strength_distribution(results):
    strength_counts = Counter()
    for r in results:
        if r["success"]:
            strength_counts[r["strength"].get("旺衰结论", "未知")] += 1
    print("\n" + "=" * 70)
    print("二、五行旺衰分布验证")
    print("=" * 70)
    total = sum(strength_counts.values())
    for strength, count in strength_counts.most_common():
        print(f"  {strength:6s}: {count:4d} ({count / total * 100:5.1f}%)")
    return strength_counts


def validate_yong_shen_distribution(results):
    yong_shen_counts = Counter()
    for r in results:
        if r["success"]:
            for ys in r["yong_shen"].get("用神", []):
                yong_shen_counts[ys] += 1
    print("\n" + "=" * 70)
    print("三、用神分布验证")
    print("=" * 70)
    for ys, count in yong_shen_counts.most_common():
        print(f"  {ys}: {count:4d}次")
    if yong_shen_counts:
        ratio = max(yong_shen_counts.values()) / max(1, min(yong_shen_counts.values()))
        print(f"\n用神分布均匀度: {ratio:.1f}:1")
    return yong_shen_counts


def validate_da_yun_algorithm(results):
    """修复9：检验大运起运岁数是否符合传统节气算法，而非'覆盖成功年龄'。

    传统检验点：
    1. 大运干支按月柱顺/逆排（步长 ±1，60甲子循环）
    2. 起运岁数 = 出生时刻到相邻「节」的天数 / 3
    3. 每步大运间隔 10 年
    """
    print("\n" + "=" * 70)
    print("四、大运传统算法验证（修复9：替代'成功年龄覆盖'自我印证）")
    print("=" * 70)

    checked = passed = 0
    TIAN_GAN = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
    DI_ZHI = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]

    for r in results:
        if not r["success"]:
            continue
        checked += 1
        dy = r["da_yun"]
        month_gz = "".join(r["pillars"]["月柱"])
        year_gan = r["pillars"]["年柱"][0]
        yang = year_gan in {"甲", "丙", "戊", "庚", "壬"}
        forward = (yang and r["gender"] == "男") or ((not yang) and r["gender"] == "女")
        direction = 1 if forward else -1

        # 检验1：大运干支 = 月柱 ± i 步
        ok_steps = True
        mgi, mzi = TIAN_GAN.index(month_gz[0]), DI_ZHI.index(month_gz[1])
        for i, step in enumerate(dy):
            expect = TIAN_GAN[(mgi + (i + 1) * direction) % 10] + DI_ZHI[(mzi + (i + 1) * direction) % 12]
            if step["大运"] != expect:
                ok_steps = False
                break

        # 检验2：起运岁数 = days_to_jie / 3（允许 0.5 岁误差，因年龄只取整数）
        birth = r["true_solar_time"]
        days = days_to_jie(birth, direction)
        expect_sui = day_to_sui(days)
        m = __import__("re").search(r"(\d+)", dy[0]["年龄"])
        actual_sui = int(m.group(1)) if m else -1
        ok_start = abs(actual_sui - expect_sui) < 0.5

        if ok_steps and ok_start:
            passed += 1

    rate = passed / checked * 100 if checked else 0
    print(f"  检验对象: {checked} 人")
    print(f"  大运顺逆+干支步长正确: {passed}/{checked} ({rate:.1f}%)")
    print("  注：起运岁数按传统 3天=1岁、顺数到下一节/逆数到上一节 计算。")
    return rate


def main():
    print("=" * 70)
    print("八字命理分析验证系统")
    print("=" * 70)
    people = load_famous_people()
    if not people:
        return
    results = [analyze_person(p) for p in people]
    print(f"成功分析: {sum(1 for r in results if r['success'])}/{len(results)}")
    validate_pattern_distribution(results)
    validate_strength_distribution(results)
    validate_yong_shen_distribution(results)
    validate_da_yun_algorithm(results)


if __name__ == "__main__":
    main()
