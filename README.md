# 亲子口语工作台 · 开发副本

这是线上公开版 `parent-english-phrases-56824.app.workbuddy.host` 的完整快照，
用于继续开发。**线上版继续保持冻结给用户试用，本仓库的改动不会自动影响线上。**

## 当前版本状态

- **根目录 `亲子口语工作台.html` = 开发版**（含 P0 练习 + P1 复习卡/报告，可直接双击打开预览）。
- **本仓库主线 = 练习版**（`parent-english-practice-71144`），SHARE 常量为 `E64BGTRYF7`。
- **线上快照** = 初始提交 `dc6a458e` 里的 HTML，线上用户当前用的就是那版。
- 线上发布链接保持冻结，本仓库改动不会自动影响线上。

## 已实现功能

- **P0 练习模式（给妈妈自己练）**：取句后点「开始练习」→ 逐句听音 → 遮住英文自己复述 → 揭晓对照 → 自评「会了/再来」→ 完成统计。支持「只练再来的句子」。统计按天存 `localStorage["practice.v1"]`。
- **P1 复习卡 + 报告**：标「再来」的句子进复习池 `review.v1`，按 1/3/7/15 天间隔重现，到顶毕业移除；池上限 30 句。顶栏「今日复习 N 句」角标入口，复用 P0 卡片交互。近 7 天报告显示练习天数/句数/一次记住率/待复习数。
- 主线用户定位：妈妈自己练口语（不是给孩子玩）。

## 目录结构

```
.
├── 亲子口语工作台.html    # 开发版（含 P0 练习，可直接双击用浏览器打开）
├── audio/                 # 3859 个美式女声 MP3（46MB）
├── work/
│   ├── build_page.py      # 构建脚本：语料 → HTML
│   ├── template.html      # 页面模板（从线上快照反推，含全部最新改动）
│   ├── fonts.css          # 裁好的字体（38KB）
│   ├── corpus.csv         # 语料源（4048 句）
│   ├── fallback.csv       # 兜底句
│   ├── test_page.js       # 716 组取句逻辑回归（node）
│   ├── test_ui.py         # 手机三档渲染回归（需 playwright + chrome）
│   ├── test_practice.py   # P0 练习模式全流程回归（需 playwright + chrome）
│   ├── test_review.py     # P1 复习卡+报告专项回归（需 playwright + chrome）
│   └── [其他脚本]          # 语料构建/解析/审计的历史脚本
└── docs/                  # 项目文档
```

## 重新构建页面

```bash
cd work
python3 build_page.py        # 产出 work/亲子口语工作台.html
node test_page.js            # 716 组取句回归
python3 test_ui.py           # 手机三档 UI 回归
```

构建脚本完全自包含：语料读本目录 `corpus.csv`，不依赖本机 skill 目录。
重建产物与线上快照逐字一致（md5 校验过）。

## 关键约束（改动前必读）

1. **音频凭证绑死 sharecode。** 本仓库是练习版基线，`SHARE = "E64BGTRYF7"`（对应
   `parent-english-practice-71144` 站）写进了音频 URL。将来若换发布链接/新 sharecode，
   **必须同步改这个常量**，否则音频全部 403。位置在 `template.html` 的 `<script>` 里。
   正式站（`parent-english-phrases-56824` / `3GLHTLNNVX`）已冻结在初始提交 `dc6a458`，
   不在本仓库主线维护。
2. **反馈框靠负 margin 裁飞书表单。** `margin-top:-360px`（手机）/ -335 / -330，
   只露出「想说点什么？」一题。飞书表单改版挪动题目位置就得重调。
3. **状态快照走 URL hash。** 年龄+收藏（场景索引）写进 hash，跨容器恢复；
   `recent` 不迁移。这是快照不是双向同步。
4. **线上冻结期间别覆盖线上。** 要发新版本到线上，先确认 sharecode 是否变化，
   再走发布流程；旧链接发出去了，不能贸然改 URL。
5. **音频是相对路径 `audio/xxx.mp3`**，本地双击 HTML 可直接听；部署时要保持
   HTML 与 audio/ 同级。

## 反馈数据

用户反馈写入飞书多维表格「自媒体｜英语启蒙 / 亲子口语工作台｜用户反馈」。
表单：`https://my.feishu.cn/share/base/form/shrcnyMOPFvWTK0NiahvkQTzLDc`
