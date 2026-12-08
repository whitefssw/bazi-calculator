# -*- coding: utf-8 -*-
"""无 gradio 的 UI 后端验证 + 静态 HTML 预览生成。

模拟 bazi_ui_multi.calculate_bazi 的核心流程，输出增强后的三块内容，
并生成 ui_preview.html 让用户在浏览器里直观看到增强后的界面布局。
"""
import sys
import html as html_lib
sys.path.insert(0, ".")
from bazi_calculator import BaziCalculator
from ui_helpers import format_all
from city_data import get_coords_by_selection

def run(year, month, day, hour, minute, gender, continent, country, city, lang="zh"):
    lon, lat = get_coords_by_selection(continent, country, city)
    calc = BaziCalculator(year, month, day, hour, minute, gender, float(lon), float(lat))
    ming = calc.generate_ming_shu(lang="en" if lang == "en" else "zh")
    liu = calc.analyze_liu_nian(2024, 10, lang="en" if lang == "en" else "zh")
    if isinstance(liu, list):
        liu = "\n".join(
            f"{ln['年份']}年 {ln['流年']} {ln['十神']} | {ln['断语']}" for ln in liu
        )
    fix = format_all(calc, lang="en" if lang == "en" else "zh")
    return ming, liu, fix

def make_preview(ming, liu, fix, path="ui_preview.html"):
    def esc(s):
        return html_lib.escape(s)
    html = f"""<!DOCTYPE html><html lang="zh"><head><meta charset="utf-8">
<title>八字计算器 UI 增强预览</title>
<style>
body{{font-family:"Microsoft YaHei",sans-serif;margin:0;background:#f7f7fb;color:#222}}
.wrap{{display:flex;gap:20px;padding:20px;max-width:1400px;margin:auto}}
.left{{width:340px;background:#fff;border-radius:12px;padding:20px;box-shadow:0 2px 8px #0001}}
.right{{flex:1;display:flex;flex-direction:column;gap:16px}}
.card{{background:#fff;border-radius:12px;padding:16px;box-shadow:0 2px 8px #0001}}
label{{display:block;font-size:12px;color:#666;margin:12px 0 4px}}
input,select{{width:100%;padding:8px;border:1px solid #dcdce6;border-radius:8px;box-sizing:border-box}}
.btn{{width:100%;margin-top:18px;padding:12px;background:#6c63ff;color:#fff;border:0;border-radius:8px;font-size:16px}}
h3{{margin:0 0 10px;color:#6c63ff}}
pre{{white-space:pre-wrap;word-break:break-all;font-size:13px;line-height:1.6;margin:0}}
.badge{{background:#eef7ee;border-left:4px solid #4caf50;padding:10px;font-size:13px}}
.badge h3{{color:#2e7d32}}
.version{{background:#eef7ee;color:#2e7d32;display:inline-block;padding:5px 10px;border-radius:6px;font-size:13px;margin:6px 0}}
</style></head><body>
<div class="wrap">
<div class="left">
<h3>🧧 八字计算器</h3><div class="version">v2 · 已应用 13 项修复（精确节气 / 起运 / 均时差）</div><small>融合《渊海子平》《三命通会》《滴天髓》三书体系</small>
<label>年</label><input value="1990"><label>月</label><input value="5">
<label>日</label><input value="15"><label>时（24小时制）</label><input value="12">
<label>分</label><input value="30"><label>性别</label><select><option>男</option></select>
<label>大洲</label><select><option>中国</option></select>
<label>国家/地区</label><select><option>华北</option></select>
<label>城市</label><select><option>北京</option></select>
<label>当前城市坐标</label><input value="经度 116.4°, 纬度 39.9°" readonly>
<button class="btn">🧭 排盘</button>
</div>
<div class="right">
<div class="card"><h3>命书</h3><pre>{esc(ming)}</pre></div>
<div class="card"><h3>流年分析</h3><pre>{esc(liu)}</pre></div>
<div class="card badge"><h3>✅ 修正详情（真太阳时 / 大运 / 修复标记）— 新增</h3><pre>{esc(fix)}</pre></div>
</div></div></body></html>"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path

if __name__ == "__main__":
    print("=" * 70)
    print("UI 后端验证：1990-05-15 12:30 男命，北京")
    print("=" * 70)
    ming, liu, fix = run(1990, 5, 15, 12, 30, "男", "中国", "华北", "北京")
    print("\n--- 命书（前 40 行）---")
    print("\n".join(ming.splitlines()[:40]))
    print("\n--- 修正详情（真太阳时/大运/修复标记）---")
    print(fix)
    out = make_preview(ming, liu, fix)
    print(f"\n静态预览已生成: {out}")
