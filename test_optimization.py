#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""验证优化效果"""

import json
from bazi_calculator import BaziCalculator

def test_optimization():
    """测试优化后的格局判定"""
    test_cases = [
        {"name": "马云", "year": 1964, "month": 9, "day": 10, "hour": 10, "gender": "男"},
        {"name": "刘德华", "year": 1961, "month": 9, "day": 27, "hour": 8, "gender": "男"},
        {"name": "成龙", "year": 1954, "month": 4, "day": 7, "hour": 6, "gender": "男"},
        {"name": "姚明", "year": 1980, "month": 9, "day": 12, "hour": 12, "gender": "男"},
        {"name": "周杰伦", "year": 1979, "month": 1, "day": 18, "hour": 14, "gender": "男"},
    ]
    
    print("=" * 70)
    print("优化后格局判定测试")
    print("=" * 70)
    
    results = []
    for case in test_cases:
        calc = BaziCalculator(
            year=case["year"], month=case["month"], day=case["day"],
            hour=case["hour"], minute=0, gender=case["gender"]
        )
        pillars = calc.calculate_pillars()
        pattern = calc.determine_pattern()
        
        results.append({
            "name": case["name"],
            "pattern": pattern["格局"],
            "qing_zhuo": pattern.get("清浊", "未知"),
            "success": pattern["格局成败"]
        })
        
        print(f"\n{case['name']}:")
        print(f"  四柱: {pillars['年柱'][0]}{pillars['年柱'][1]} | {pillars['月柱'][0]}{pillars['月柱'][1]} | {pillars['日柱'][0]}{pillars['日柱'][1]} | {pillars['时柱'][0]}{pillars['时柱'][1]}")
        print(f"  格局: {pattern['格局']} ({pattern.get('清浊', '')})")
        print(f"  成败: {pattern['格局成败']}")
    
    # 统计
    pattern_counts = {}
    qing_zhuo_counts = {}
    for r in results:
        p = r["pattern"]
        q = r["qing_zhuo"]
        pattern_counts[p] = pattern_counts.get(p, 0) + 1
        qing_zhuo_counts[q] = qing_zhuo_counts.get(q, 0) + 1
    
    print("\n" + "=" * 70)
    print("统计结果")
    print("=" * 70)
    print(f"\n格局分布:")
    for p, c in sorted(pattern_counts.items(), key=lambda x: -x[1]):
        print(f"  {p}: {c}人")
    
    print(f"\n清浊分布:")
    for q, c in sorted(qing_zhuo_counts.items(), key=lambda x: -x[1]):
        print(f"  {q}: {c}人")
    
    # 判断优化效果
    no_pattern_count = pattern_counts.get("无格", 0)
    no_pattern_pct = no_pattern_count / len(results) * 100
    
    print(f"\n无格占比: {no_pattern_pct:.1f}%")
    if no_pattern_pct < 20:
        print("✓ 优化成功！无格占比大幅降低")
    else:
        print("⚠️  仍需进一步优化")

if __name__ == "__main__":
    test_optimization()
