# 亲子口语工作台 · 开发副本

这是线上公开版 `parent-english-phrases-56824.app.workbuddy.host` 的完整快照，
用于继续开发。**线上版继续保持冻结给用户试用，本仓库的改动不会自动影响线上。**

## 当前版本状态

- **根目录 `亲子口语工作台.html` = 开发版**（含 P0 练习 + P1 复习卡/报告，可直接双击打开预览）。
- **本仓库主线 = 练习版**（`parent-english-practice-71144`），SHARE 常量为 `E64BGTRYF7`。
- **线上快照** = 初始提交 `dc6a458e` 里的 HTML，线上用户当前用的就是那版。
- 线上发布链接保持冻结，本仓库改动不会自动影响线上。

## 已实现功能

- **AI 问一问 · 阶段 0（2026-12-19）**：左侧导航「AI 问一问」入口，匿名每日免费 3 次（`aiq.v1`，按日重置）。底稿是飞书「道」10 篇 +「法」9 篇共 19 篇正文提炼的 33 张问答卡片，外加 4 张外部方法参考卡（w01–w04）和 2 张书摘补丁卡（f15/f16，来自《不能错过的英语启蒙》A 组选书工具箱），共 39 张（`qa.json`），回答标注出处。**目前是本地底稿匹配模式，不接云端、不花积分**：命中卡片给要点+出处，句子类引导回亲子口语取句，规划诊断类引导光酱付费咨询，答不上来引导联系光酱，限额用完引导飞书知识库。云端 LLM 接入位在 `template.html` 的 `AI_CLOUD` 开关，开通前保持关闭。
- **左侧导航外壳（2026-12-19）**：4 个一级入口——启蒙实操台（内切亲子口语/绘本带读）、AI 问一问、经验分享（占位）、个人中心（占位）。手机默认收起成抽屉、桌面默认展开，可锁定收起；状态存 `nav.v1`。各模块 DOM 只搬位置、内部逻辑未改。
- **生词长按查词（2026-12-18，仅绘本带读内）**：阅读页默认开「查词：开」，约 750 个生词带浅点线；长按 450ms 从底部弹卡片，显示单词、音标、中文义、本页译文和「听发音」。发音是 705 个预生成 MP3（美式女声、语速 -20%），走与整句音频相同的 sharecode 拼参。查词不写 localStorage、不进任何统计。拟声词/语气词只在词卡给中文，不生成录音。
- **绘本带读（P0，2026-12-17）**：首屏入口条「绘本带读」→ 19 个主题（按主题命名，数据里保留原书标识）→ 选主题看连续全文。正文按页（封面/p1/p2…）分段，英文口播稿大字 + 中文提示/译文小字 + 家长提示块，可一键隐藏中文只看英文。**纯只读**：不写 localStorage、不进复习池、不进报告。数据源是飞书「光酱的英语启蒙宝藏库 → 四、术 → 英语带读&拓展」11 篇 docx。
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
│   ├── corpus.csv         # 语料源（3834 句可用）
│   ├── fetch_books.py     # 抓飞书带读稿 -> books_raw.json（只读，需 lark-cli 登录）
│   ├── parse_books.py     # 带读稿归一化 -> books.json + 质量表
│   ├── books_raw.json     # 带读稿快照（飞书原稿，不在页面里）
│   ├── books.json         # 页面用的带读数据（19 主题 / 152 页 / 48KB）
│   ├── build_words.py     # 带读生词 -> words.json（ECDICT + 人工校对）
│   ├── build_audio.py     # 生词发音 -> audio/words/（edge-tts，一次性）
│   ├── words.json         # 749 生词：音标 / 中文 / 音频 id
│   ├── audio_manifest.json# 需发音的词 -> mp3 文件名
│   ├── missing.txt        # 没查到释义的词（飞书改稿后看这里）
│   ├── test_books.py      # 绘本带读 + 查词回归（需 playwright + chrome）
│   ├── fallback.csv       # 兜底句
│   ├── test_page.js       # 716 组取句逻辑回归（node）
│   ├── test_ui.py         # 手机三档渲染回归（需 playwright + chrome）
│   ├── test_practice.py   # P0 练习模式全流程回归（需 playwright + chrome）
│   ├── test_review.py     # P1 复习卡+报告专项回归（需 playwright + chrome）
│   ├── test_nav.py        # 左侧导航外壳专项回归
│   ├── fetch_qa.py        # 抓飞书「道」「法」19 篇 -> qa_raw.json（只读）
│   ├── qa_raw.json        # 道法原稿快照（19 篇，不在页面里）
│   ├── qa_cards.py        # 问答卡片人工提炼源 + 路由话术
│   ├── build_qa.py        # 卡片编译 -> qa.json（含覆盖校验）
│   ├── qa.json            # 页面用的问答底稿（33 卡片 + 3 路由 + 限额话术）
│   ├── test_ai.py         # AI 阶段0 专项回归
│   └── [其他脚本]          # 语料构建/解析/审计的历史脚本
└── docs/                  # 项目文档
```

## 重新构建页面

```bash
cd work
python3 build_page.py        # 产出 work/亲子口语工作台.html
node test_page.js            # 716 组取句回归
python3 test_ui.py           # 手机三档 UI 回归
python3 test_books.py        # 绘本带读回归
python3 test_nav.py          # 导航外壳回归
python3 test_ai.py           # AI 阶段0 回归
python3 test_ext_cards.py     # 4 张外部卡片回归
python3 test_book_cards.py    # A 组书摘补丁卡片回归
```

带读稿改了（飞书更新后）按顺序重跑：

```bash
cd work
python3 fetch_books.py       # 重新抓 11 篇 -> books_raw.json
python3 parse_books.py       # 归一化 -> books.json，同时打印质量表（看「校验」列是否全 OK）
python3 build_words.py       # 重算生词表（需 ecdict.csv，见下）
python3 build_audio.py       # 只补没生成过的 mp3，已有文件会跳过
python3 build_page.py && cp 亲子口语工作台.html ../亲子口语工作台.html
```

`ecdict.csv`（63MB）不进仓库，要用时下载；`words.json` 才是页面带的那份裁后数据：

```bash
curl -sL -o work/ecdict.csv https://raw.githubusercontent.com/skywind3000/ECDICT/master/ecdict.csv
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
5. **带读数据只由 `books.json` 决定，改飞书不会自动进页面。** 飞书里 3 篇标着「更新中」，改完要重跑上面那条链路。页面上 19 个主题的顺序 = `parse_books.py` 里 `DOCS` 的顺序（按适读年龄从低到高），换顺序改那里，不要改渲染代码。
   带读是只读工具，**不要**顺手给它加 localStorage 收藏/进度、也不要接练习或复习池——那套统计是给「妈妈自己练」的，混进去会把「一次记住率」弄脏。
6. **查词只在绘本带读阅读页生效。** 词卡 CSS/JS 都限定在 `#bookRead` / `.wordSheet`，没有全局禁用长按；`audio/words/` 必须跟 HTML 一起部署，否则词卡点播放会 403/404。ECDICT 是 MIT 数据，README 这里保留署名：skywind3000/ECDICT（MIT）。
7. **音频是相对路径 `audio/xxx.mp3`**，本地双击 HTML 可直接听；部署时要保持
   HTML 与 audio/ 同级。
8. **AI 底稿改动链路**：飞书「道」「法」改稿后重跑
   `python3 fetch_qa.py && python3 build_qa.py && python3 build_page.py && cp 亲子口语工作台.html ../`。
   `qa_cards.py` 是人工提炼源（33 张卡片 + 路由话术），改答案/边界话术改这里，不要直接改 `qa.json`（生成物）。
   `qa.json` 里 `wiki` 是限额用完后引导的飞书知识库链接，换链接改 `qa_cards.py` 的 `WIKI_URL`。
   当前阶段 `AI_CLOUD=false`（本地匹配、零成本）；**开通云端 LLM 前必须用户确认**，
   接入时把命中卡片的 `a` 作为 context 交给模型，仍由 `routes` 固定话术兜边界，不开放自由发挥。
9. **AI 阶段 0 不建账号、匿名限额每日 3 次**，只存 `aiq.v1`（日期+次数，跨天归零）。
   经验分享/个人中心是占位页，只显示"该模块正在准备中，敬请期待"，不做功能。

## 反馈数据

用户反馈写入飞书多维表格「自媒体｜英语启蒙 / 亲子口语工作台｜用户反馈」。
表单：`https://my.feishu.cn/share/base/form/shrcnyMOPFvWTK0NiahvkQTzLDc`

## AI 阶段 0 · 云服务（2026-12-19）

- 云服务已激活并绑定**练习版应用** `wbapp_roCmyAz7jQLLJk0pP0kZxZ`（`parent-english-practice-71144`），LLM 已启用、访问模式 `anonymous`（匿名访客调用消耗账号积分）。
- `build_tone.py` 生成 `tone_config.json`（publicConfig + 光酱语气指引 + 硬边界），由 `build_page.py` 注入页面。publicConfig 来自激活返回值，换应用要重填。
- 语气来自 `tone_raw.json`（逐字稿原文快照，源 `QfvgdiMRlobIpbxT5HwcUKaYnpf`），`tone_guide.py` 提炼说话方式；逐字稿里导流付费手册/咨询的话术一律不进 system prompt。
- 调用链：命中卡片 → 云端流式生成（system=语气+边界，user=底稿要点+问题）→ 失败回落本地要点；路由/兜底话术永远本地、不调模型。
- **云端调用要求 Origin = 练习版域名**，本地 `file://` 打开自动降级为本地底稿模式（不花积分）。真实验证模型/费用需部署到练习版域名。
- 重建链路：`python3 build_tone.py && python3 build_qa.py && python3 build_page.py && cp 亲子口语工作台.html ../`。
