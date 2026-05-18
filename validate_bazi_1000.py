#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
八字命理分析验证系统
对1000名人进行八字分析，并验证以下方面：
1. 格局判定合理性（成功人士应有正格）
2. 用神选取一致性
3. 大运与成功年龄匹配度
4. 五行旺衰分布统计
"""

import json
import sys
from collections import Counter, defaultdict
from datetime import datetime

# 导入八字计算器
sys.path.insert(0, '.')
from bazi_calculator import BaziCalculator

def load_famous_people():
    """加载名人数据"""
    with open("famous_people_1000.json", "r", encoding="utf-8") as f:
        return json.load(f)

def analyze_person(person):
    """分析单个人物"""
    try:
        calc = BaziCalculator(
            year=person["year"],
            month=person["month"],
            day=person["day"],
            hour=person.get("hour", 12),
            minute=person.get("minute", 0),
            gender=person["gender"],
            birthplace_lon=person.get("lon", 116.4),
            birthplace_lat=person.get("lat", 39.9)
        )
        
        # 计算四柱
        pillars = calc.calculate_pillars()
        
        # 计算五行旺衰
        strength = calc.calculate_wu_xing_strength()
        
        # 判定格局
        pattern = calc.determine_pattern()
        
        # 选取用神
        yong_shen = calc.select_yong_shen()
        
        # 计算神煞
        shen_sha = calc.calculate_shen_sha()
        
        # 计算大运
        da_yun = calc.calculate_da_yun()
        
        return {
            "name": person["name"],
            "field": person.get("field", "未知"),
            "achievement": person.get("achievement", ""),
            "gender": person["gender"],
            "birth_year": person["year"],
            "pillars": pillars,
            "strength": strength,
            "pattern": pattern,
            "yong_shen": yong_shen,
            "shen_sha": shen_sha,
            "da_yun": da_yun,
            "success": True
        }
    except Exception as e:
        return {
            "name": person["name"],
            "error": str(e),
            "success": False
        }

def validate_pattern_distribution(results):
    """验证格局分布"""
    pattern_counts = Counter()
    pattern_by_field = defaultdict(Counter)
    
    for r in results:
        if r["success"]:
            pattern = r["pattern"].get("格局", "未知")
            pattern_counts[pattern] += 1
            pattern_by_field[r["field"]][pattern] += 1
    
    print("\n" + "=" * 70)
    print("一、格局分布验证")
    print("=" * 70)
    
    total = sum(pattern_counts.values())
    print(f"\n总体格局分布（共{total}人）：")
    for pattern, count in pattern_counts.most_common(15):
        pct = count / total * 100
        bar = "█" * int(pct / 2)
        print(f"  {pattern:12s}: {count:4d} ({pct:5.1f}%) {bar}")
    
    # 检验：成功人士应有合理格局
    success_fields = ["政治", "商业", "演艺", "体育"]
    success_patterns = ["正官格", "七杀格", "正财格", "偏财格", "正印格", "食神格"]
    
    print(f"\n成功领域格局分析：")
    for field in success_fields:
        field_patterns = pattern_by_field.get(field, Counter())
        if field_patterns:
            success_count = sum(field_patterns.get(p, 0) for p in success_patterns)
            total_field = sum(field_patterns.values())
            success_rate = success_count / total_field * 100 if total_field > 0 else 0
            print(f"  {field}: 成功格局占比 {success_rate:.1f}% ({success_count}/{total_field})")
    
    # 问题：无格占比过高？
    no_pattern_count = pattern_counts.get("无格", 0)
    no_pattern_pct = no_pattern_count / total * 100 if total > 0 else 0
    print(f"\n⚠️  '无格'占比: {no_pattern_pct:.1f}%")
    if no_pattern_pct > 30:
        print("    → 建议：优化格局判定逻辑，降低无格比例")
    else:
        print("    → 格局判定合理")
    
    return pattern_counts

def validate_strength_distribution(results):
    """验证五行旺衰分布"""
    strength_counts = Counter()
    wu_xing_totals = defaultdict(float)
    
    for r in results:
        if r["success"]:
            strength = r["strength"].get("旺衰结论", "未知")
            strength_counts[strength] += 1
            
            # 统计五行平均数量
            wu_xing_count = r["strength"].get("五行数量", {})
            for element, count in wu_xing_count.items():
                wu_xing_totals[element] += count
    
    total = sum(strength_counts.values())
    avg_per_person = total / len(results) if results else 1
    
    print("\n" + "=" * 70)
    print("二、五行旺衰分布验证")
    print("=" * 70)
    
    print(f"\n旺衰分布：")
    for strength, count in strength_counts.most_common():
        pct = count / total * 100 if total > 0 else 0
        bar = "█" * int(pct / 2)
        print(f"  {strength:6s}: {count:4d} ({pct:5.1f}%) {bar}")
    
    # 成功人士旺衰检验
    success_fields = ["政治", "商业"]
    print(f"\n成功领域旺衰分析：")
    
    for field in success_fields:
        field_strengths = [r["strength"].get("旺衰结论", "") 
                          for r in results if r["success"] and r["field"] == field]
        if field_strengths:
            strong_count = sum(1 for s in field_strengths if s in ["身旺", "身强"])
            weak_count = sum(1 for s in field_strengths if s in ["身弱", "身极弱"])
            print(f"  {field}: 身强{strong_count}人, 身弱{weak_count}人")
    
    # 五行平均分布
    print(f"\n五行平均分布：")
    for element in ["金", "木", "水", "火", "土"]:
        avg = wu_xing_totals[element] / total if total > 0 else 0
        bar = "█" * int(avg * 2)
        print(f"  {element}: 平均{avg:.2f} {bar}")
    
    return strength_counts

def validate_yong_shen_distribution(results):
    """验证用神分布"""
    yong_shen_counts = Counter()
    
    for r in results:
        if r["success"]:
            yong_shen_list = r["yong_shen"].get("用神", [])
            for ys in yong_shen_list:
                yong_shen_counts[ys] += 1
    
    total_people = sum(1 for r in results if r["success"])
    
    print("\n" + "=" * 70)
    print("三、用神分布验证")
    print("=" * 70)
    
    print(f"\n用神出现频率（共{total_people}人）：")
    for ys, count in yong_shen_counts.most_common():
        pct = count / total_people * 100
        bar = "█" * int(pct / 2)
        print(f"  {ys}: {count:4d}次 ({pct:5.1f}%) {bar}")
    
    # 检验：用神分布应较为均匀
    max_count = max(yong_shen_counts.values()) if yong_shen_counts else 0
    min_count = min(yong_shen_counts.values()) if yong_shen_counts else 0
    
    if max_count > 0 and min_count > 0:
        ratio = max_count / min_count
        print(f"\n用神分布均匀度: {ratio:.1f}:1")
        if ratio > 3:
            print("  ⚠️  用神分布不均，可能存在算法偏差")
        else:
            print("  ✓ 用神分布合理")
    
    return yong_shen_counts

def validate_da_yun_matching(results):
    """验证大运与成功年龄匹配度"""
    matches = []
    total_checked = 0
    
    for r in results:
        if not r["success"]:
            continue
        
        field = r["field"]
        birth_year = r["birth_year"]
        
        # 定义成功年龄（领域不同，成功年龄不同）
        success_age_ranges = {
            "政治": (35, 60),   # 政治家通常中年成功
            "商业": (30, 55),   # 商业人士较年轻成功
            "演艺": (20, 45),   # 演艺人士年轻时成名
            "体育": (18, 35),   # 运动员年轻成功
            "科技": (25, 50),   # 科技创业者中年成功
        }
        
        if field not in success_age_ranges:
            continue
        
        success_start, success_end = success_age_ranges[field]
        da_yun = r["da_yun"]
        
        # 检查是否有一步大运覆盖成功年龄段
        matched = False
        for yun in da_yun:
            yun_start = yun.get("起运年龄", 0)
            yun_end = yun.get("止运年龄", 100)
            
            # 如果大运时间段与成功年龄有重叠
            if yun_start <= success_end and yun_end >= success_start:
                matched = True
                break
        
        if matched:
            matches.append(r["name"])
        total_checked += 1
    
    match_rate = len(matches) / total_checked * 100 if total_checked > 0 else 0
    
    print("\n" + "=" * 70)
    print("四、大运与成功年龄匹配验证")
    print("=" * 70)
    
    print(f"\n检验对象: {total_checked}人（政治、商业、演艺、体育、科技领域）")
    print(f"匹配成功: {len(matches)}人 ({match_rate:.1f}%)")
    print(f"未匹配: {total_checked - len(matches)}人")
    
    if match_rate >= 70:
        print("  ✓ 大运匹配度良好")
    elif match_rate >= 50:
        print("  ⚠️  大运匹配度一般，可进一步优化")
    else:
        print("  ✗ 大运匹配度较低，需重新检查算法")
    
    return match_rate

def validate_shen_sha_distribution(results):
    """验证神煞分布"""
    shen_sha_counts = Counter()
    
    for r in results:
        if r["success"]:
            shen_sha_list = r["shen_sha"].get("神煞", [])
            for ss in shen_sha_list:
                shen_sha_counts[ss] += 1
    
    total_people = sum(1 for r in results if r["success"])
    
    print("\n" + "=" * 70)
    print("五、神煞分布验证")
    print("=" * 70)
    
    print(f"\n神煞出现频率（共{total_people}人）：")
    for ss, count in shen_sha_counts.most_common(15):
        pct = count / total_people * 100
        print(f"  {ss}: {count:4d}次 ({pct:5.1f}%)")
    
    # 成功人士应有吉神
    good_shen_sha = ["天乙贵人", "太极贵人", "文昌", "天德", "月德"]
    good_count = sum(shen_sha_counts.get(ss, 0) for ss in good_shen_sha)
    total_shen_sha = sum(shen_sha_counts.values())
    
    if total_shen_sha > 0:
        good_pct = good_count / total_shen_sha * 100
        print(f"\n吉神占比: {good_pct:.1f}%")
        if good_pct > 30:
            print("  ✓ 吉神分布合理")
        else:
            print("  ⚠️  吉神占比较低")
    
    return shen_sha_counts

def generate_validation_report(results, pattern_dist, strength_dist, yong_shen_dist, match_rate):
    """生成验证报告"""
    report = []
    report.append("=" * 70)
    report.append("八字命理分析验证报告")
    report.append("=" * 70)
    report.append(f"\n验证时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report.append(f"验证人数: {len(results)}人")
    report.append(f"成功分析: {sum(1 for r in results if r['success'])}人")
    report.append(f"分析失败: {sum(1 for r in results if not r['success'])}人")
    
    report.append("\n" + "-" * 70)
    report.append("一、格局判定验证")
    report.append("-" * 70)
    
    total = sum(pattern_dist.values())
    no_pattern_pct = pattern_dist.get("无格", 0) / total * 100 if total > 0 else 0
    
    report.append(f"\n无格占比: {no_pattern_pct:.1f}%")
    if no_pattern_pct > 30:
        report.append("状态: ⚠️ 需优化")
        report.append("建议: 增加变格判定，降低无格比例")
    else:
        report.append("状态: ✓ 正常")
    
    report.append("\n" + "-" * 70)
    report.append("二、五行旺衰验证")
    report.append("-" * 70)
    
    strong_pct = strength_dist.get("身旺", 0) / total * 100 if total > 0 else 0
    weak_pct = strength_dist.get("身弱", 0) / total * 100 if total > 0 else 0
    
    report.append(f"\n身强占比: {strong_pct:.1f}%")
    report.append(f"身弱占比: {weak_pct:.1f}%")
    report.append(f"中和占比: {strength_dist.get('中和', 0) / total * 100:.1f}%")
    
    if 40 <= strong_pct <= 60:
        report.append("状态: ✓ 正常（成功人士多身强）")
    else:
        report.append("状态: ⚠️ 可能存在偏差")
    
    report.append("\n" + "-" * 70)
    report.append("三、大运匹配验证")
    report.append("-" * 70)
    report.append(f"\n匹配率: {match_rate:.1f}%")
    
    if match_rate >= 70:
        report.append("状态: ✓ 良好")
    elif match_rate >= 50:
        report.append("状态: ⚠️ 一般")
    else:
        report.append("状态: ✗ 需优化")
    
    report.append("\n" + "-" * 70)
    report.append("四、总体评分")
    report.append("-" * 70)
    
    score = 100
    if no_pattern_pct > 30:
        score -= 20
    if match_rate < 50:
        score -= 30
    elif match_rate < 70:
        score -= 15
    
    report.append(f"\n综合评分: {score}/100")
    
    if score >= 80:
        report.append("评级: 优秀 ✓✓✓")
    elif score >= 60:
        report.append("评级: 良好 ✓✓")
    elif score >= 40:
        report.append("评级: 一般 ✓")
    else:
        report.append("评级: 需优化 ⚠️")
    
    report.append("\n" + "=" * 70)
    
    return "\n".join(report)

def main():
    """主函数"""
    print("=" * 70)
    print("八字命理分析验证系统")
    print("=" * 70)
    
    # 加载名人数据
    print("\n[1/5] 加载名人数据...")
    people = load_famous_people()
    print(f"✓ 已加载 {len(people)} 人数据")
    
    # 分析每个人
    print("\n[2/5] 分析八字命理...")
    results = []
    for i, person in enumerate(people):
        if i % 100 == 0:
            print(f"  进度: {i}/{len(people)} ({i/len(people)*100:.0f}%)")
        results.append(analyze_person(person))
    
    success_count = sum(1 for r in results if r["success"])
    print(f"✓ 成功分析 {success_count}/{len(results)} 人")
    
    # 验证格局分布
    print("\n[3/5] 验证格局分布...")
    pattern_dist = validate_pattern_distribution(results)
    
    # 验证五行旺衰
    print("\n[4/5] 验证五行旺衰...")
    strength_dist = validate_strength_distribution(results)
    
    # 验证用神分布
    print("\n[5/5] 验证用神分布...")
    yong_shen_dist = validate_yong_shen_distribution(results)
    
    # 验证大运匹配
    print("\n[额外] 验证大运匹配...")
    match_rate = validate_da_yun_matching(results)
    
    # 验证神煞分布
    print("\n[额外] 验证神煞分布...")
    shen_sha_dist = validate_shen_sha_distribution(results)
    
    # 生成报告
    print("\n" + "=" * 70)
    print("生成验证报告...")
    report = generate_validation_report(results, pattern_dist, strength_dist, 
                                       yong_shen_dist, match_rate)
    print(report)
    
    # 保存报告
    with open("validation_report.txt", "w", encoding="utf-8") as f:
        f.write(report)
    print("\n✓ 报告已保存到 validation_report.txt")
    
    # 保存详细结果
    with open("validation_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print("✓ 详细结果已保存到 validation_results.json")

if __name__ == "__main__":
    main()
