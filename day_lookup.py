# -*- coding: utf-8 -*-
"""日柱查表交叉校验（修复12）。

仓库自带 day_gan_zhi_lookup_final.csv（1.4MB）此前从未被代码使用。
本模块把它作为**可选的交叉校验**：运行时若 CSV 存在，就用它核对
_calc_day_gan_zhi 的公式结果；不一致时发出告警。CSV 缺失则静默跳过，
不影响主流程（公式本身已通过独立 JDN 验证，是正确的）。

支持两种 CSV 格式：
  1) 日期,干支        例：2000-01-01,戊午
  2) 年,月,日,干支    例：2000,1,1,戊午
"""
import csv
import os
from functools import lru_cache

CSV_PATH = os.path.join(os.path.dirname(__file__), "day_gan_zhi_lookup_final.csv")


@lru_cache(maxsize=1)
def _load_lookup():
    """加载 CSV -> {(y,m,d): 干支}。文件不存在返回空 dict。"""
    table = {}
    if not os.path.exists(CSV_PATH):
        return table
    with open(CSV_PATH, encoding="utf-8-sig", errors="ignore") as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) < 2:
                continue
            try:
                if "-" in row[0]:                      # 格式1: 2000-01-01,戊午
                    parts = row[0].strip().split("-")
                    y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
                    ganzhi = row[1].strip()
                else:                                  # 格式2: 2000,1,1,戊午
                    y, m, d = int(row[0]), int(row[1]), int(row[2])
                    ganzhi = row[3].strip()
                if len(ganzhi) == 2:
                    table[(y, m, d)] = ganzhi
            except (ValueError, IndexError):
                continue
    return table


def cross_check_day(y: int, m: int, d: int, formula_result: str):
    """核对公式结果。返回 (是否核对, 是否一致, 查表值)。

    - 有 CSV 且该日期在表中：(True, 一致?, 查表值)
    - 无 CSV 或日期不在表中：(False, None, None) —— 静默跳过
    """
    table = _load_lookup()
    if not table or (y, m, d) not in table:
        return False, None, None
    expected = table[(y, m, d)]
    return True, expected == formula_result, expected
