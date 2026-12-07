# -*- coding: utf-8 -*-
"""纯 Python 测试 runner：直接调用 test_pytest.py 里的 test_* 函数，
不依赖 pytest（环境无网络时装不上 pytest 也能跑全量回归）。
"""
import sys
import traceback

sys.path.insert(0, ".")
import test_pytest as tp

funcs = [(n, f) for n, f in vars(tp).items() if n.startswith("test_") and callable(f)]
passed = failed = 0
print(f"共发现 {len(funcs)} 个测试函数\n")
for name, fn in funcs:
    try:
        fn()
        passed += 1
        print(f"  [PASS] {name}")
    except Exception as e:
        failed += 1
        print(f"  [FAIL] {name}: {e}")
        traceback.print_exc()

print(f"\n=== {passed} PASS / {failed} FAIL ===")
sys.exit(1 if failed else 0)
