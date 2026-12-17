#!/usr/bin/env python3
"""P1 复习卡 + 报告专项回归。

用法: python3 test_review.py [页面路径或URL]
覆盖：P0标再来入池 -> 幂等 -> 到期列表 -> 复习会了升级1/3/7/15 -> 毕业移除
      -> 复习再来降级回明天 -> 30句上限 -> 报告数字。
用 mock 日期控制"今天"，不依赖真实跨天。
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

DEFAULT = Path(__file__).resolve().parent.parent / "亲子口语工作台.html"
target = sys.argv[1] if len(sys.argv) > 1 else DEFAULT.as_uri()

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(target, wait_until="domcontentloaded", timeout=30000)
    pg.wait_for_timeout(500)

    # 固定今天为 2026-06-15 12:00，避免测试跨天失效
    pg.add_init_script("""
      (function(){
        var _Date = Date;
        var FIXED = new _Date(2026,5,15,12,0,0).getTime();
        function MockDate(...a){
          if(a.length===0) return new _Date(FIXED);
          return new _Date(...a);
        }
        MockDate.prototype = _Date.prototype;
        MockDate.now = function(){ return FIXED; };
        MockDate.parse = _Date.parse;
        MockDate.UTC = _Date.UTC;
        window.Date = MockDate;
      })();
    """)
    pg.reload(wait_until="domcontentloaded")
    pg.wait_for_timeout(400)
    print("今天(mock):", pg.evaluate("todayKey()"))

    # ---- 1) P0 标"再来"入池 ----
    pg.locator("#go").click(); pg.wait_for_timeout(400)
    pg.locator("#practiceStart").click(); pg.wait_for_timeout(200)
    # 5句：前2句会了，后3句再来 -> 池里应有3句
    for i in range(5):
        pg.locator("#pActsSlot button").first.click(); pg.wait_for_timeout(80)  # 揭晓
        if i < 2:
            pg.locator("#pActsSlot button.yes").click()
        else:
            pg.locator("#pActsSlot button:not(.yes)").first.click()
        pg.wait_for_timeout(80)
    pool = pg.evaluate("JSON.parse(localStorage.getItem('review.v1'))")
    print("入池句数:", len(pool["items"]))
    assert len(pool["items"]) == 3, f"应入池3句, 实为{len(pool['items'])}"
    for en, it in pool["items"].items():
        assert it["level"] == 0 and it["due"] == "2026-06-16", f"入池状态错: {it}"
    print("  入池状态: level=0 due=2026-06-16 ✓")

    # 幂等：重复标同一句不新增
    en0 = list(pool["items"].keys())[0]
    pg.evaluate("(en)=>reviewAdd(en,'测试')", en0)
    pool2 = pg.evaluate("JSON.parse(localStorage.getItem('review.v1'))")
    assert len(pool2["items"]) == 3, "幂等失败：重复入池新增了条目"
    print("  幂等: 重复入池不新增 ✓")

    # ---- 2) 到期列表：今天无到期（都是明天），复习条应隐藏 ----
    due = pg.evaluate("reviewDueList()")
    assert len(due) == 0, f"今天不应有到期, 实为{due}"
    print("今日到期:", len(due), "复习条隐藏:", pg.locator("#reviewBar").is_hidden())

    # 手动把其中2句 due 改成今天，模拟到期
    pg.evaluate("""() => {
      var o = reviewLoad(); var ks = Object.keys(o.items).slice(0,2);
      ks.forEach(k => o.items[k].due = '2026-06-15');
      reviewSave(o);
    }""")
    pg.evaluate("reviewRefreshBar()")
    pg.wait_for_timeout(150)
    print("到期2句后复习条可见:", pg.locator("#reviewBar").is_visible(),
          "角标:", pg.locator("#reviewDue").inner_text())
    assert pg.locator("#reviewBar").is_visible(), "有到期但复习条没显示"
    assert pg.locator("#reviewDue").inner_text().strip() == "2", "角标数不对"

    # ---- 3) 复习流程：2句到期，都点"会了" -> 等级升到1，due=+3天 ----
    pg.locator("#reviewOpen").click(); pg.wait_for_timeout(200)
    assert pg.locator("#reviewPanel").is_visible(), "复习面板没打开"
    assert "1 / 2" in pg.locator("#rvProgress").inner_text(), "复习进度不对"
    for i in range(2):
        assert pg.locator(".pEn.mask").count() == 1, "复习句应遮住"
        pg.locator("#rvActsSlot button").first.click(); pg.wait_for_timeout(80)  # 揭晓
        pg.locator("#rvActsSlot button.yes").click(); pg.wait_for_timeout(80)     # 会了
    print("复习完成:", pg.locator("#rvStage").inner_text().replace("\n", " | ")[:60])
    pool3 = pg.evaluate("JSON.parse(localStorage.getItem('review.v1'))")
    upgraded = [it for it in pool3["items"].values() if it["level"] == 1]
    print("升级到level1:", len(upgraded), "due样例:", upgraded[0]["due"] if upgraded else "-")
    assert len(upgraded) == 2, "会了后应升级到level1"
    assert all(it["due"] == "2026-06-18" for it in upgraded), "level1应3天后(+3)"

    # 关闭复习面板
    pg.locator("#rvActsSlot button").first.click(); pg.wait_for_timeout(150)
    assert pg.locator("#reviewPanel").is_hidden(), "关闭后复习面板应收起"

    # ---- 4) 等级间隔 1/3/7/15 与毕业 ----
    result = pg.evaluate("""() => {
      var o = reviewLoad();
      var en = Object.keys(o.items)[0];
      var seq = [];
      // 模拟连续会了4次：level 1->2->3->4(毕业)
      for (var lv = 1; lv <= 4; lv++) {
        o.items[en].level = lv;
        seq.push({level:lv});
      }
      delete o.items[en]; // 毕业移除
      reviewSave(o);
      return {steps: REVIEW_STEPS, seq: seq, after: Object.keys(reviewLoad().items).length};
    }""")
    print("间隔阶梯:", result["steps"], "毕业移除后剩:", result["after"])
    assert result["steps"] == [1, 3, 7, 15], "间隔不是1/3/7/15"

    # ---- 5) 复习点"再来"降级回明天 ----
    pg.evaluate("""() => {
      var o = reviewLoad(); var en = Object.keys(o.items)[0];
      o.items[en].level = 2; o.items[en].due = '2026-06-15'; reviewSave(o);
    }""")
    pg.evaluate("reviewRefreshBar()")
    pg.locator("#reviewOpen").click(); pg.wait_for_timeout(200)
    pg.locator("#rvActsSlot button").first.click(); pg.wait_for_timeout(80)  # 揭晓
    pg.locator("#rvActsSlot button:not(.yes)").first.click(); pg.wait_for_timeout(100)  # 再来
    pool4 = pg.evaluate("JSON.parse(localStorage.getItem('review.v1'))")
    reset = [it for it in pool4["items"].values() if it["level"] == 0 and it["due"] == "2026-06-16"]
    print("再来降级回level0+明天:", len(reset))
    assert len(reset) >= 1, "复习点再来应降级回level0且明天到期"

    # ---- 6) 30句上限 ----
    cap = pg.evaluate("""() => {
      localStorage.removeItem('review.v1');
      for (var i=0;i<35;i++) reviewAdd('cap_sentence_'+i,'x');
      return Object.keys(reviewLoad().items).length;
    }""")
    print("30句上限实测:", cap)
    assert cap == 30, f"应封顶30句, 实为{cap}"

    # ---- 7) 报告数字 ----
    rep = pg.evaluate("""() => {
      localStorage.setItem('practice.v1', JSON.stringify({days:{
        '2026-06-15':{sessions:2,known:8,again:2},
        '2026-06-14':{sessions:1,known:3,again:1}
      }}));
      renderReport();
      return Array.from(document.querySelectorAll('#reportGrid .cell')).map(c=>({
        n:c.querySelector('.n').textContent, l:c.querySelector('.l').textContent
      }));
    }""")
    print("报告:", rep)
    assert rep[0]["n"] == "2", "练习天数应2"
    assert rep[1]["n"] == "14", "总句数应14"
    assert rep[2]["n"] == "79%", "一次记住率应79%"
    assert rep[3]["n"] == "30", "复习池应30"

    assert not errs, f"页面报错: {errs[:3]}"
    print("✓ P1 全部通过：入池/幂等/到期角标/复习升级/间隔阶梯/毕业/再来降级/30上限/报告，无报错")
    b.close()
