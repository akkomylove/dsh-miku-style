<div align="center">

# 初音未来 · MIKU 39

**给 DeepSeek Harness 的非官方初音未来主题**

MIKU / 39 · 电子歌姬的桌面舞台

</div>

<p align="center">
  <a href="README.en.md">English</a> · <a href="docs/MIKU.md">主题细节与完整预览</a>
</p>

<p align="center">
  <img src="docs/miku/preview-light.png" alt="初音未来主题 · 浅色首页" width="100%">
</p>

本包从 [dsh-claude-style](https://github.com/Nwflower/dsh-claude-style) 0.23.4 的 MIT 源码 fork 而来，保留了它的布局、动效与设置框架，并新增初音未来的品牌风格、配色与 Q 版吉祥物。它是个人向的爱好者主题，与 Crypton Future Media 或 DeepSeek 没有隶属或官方关联。

## 预览

[浅色首页](docs/miku/preview-light.png) · [深色首页](docs/miku/preview-dark.png) · [坐姿待机动图](docs/miku/preview-sit.webp) · [伏案书写](docs/miku/preview-working.webp) · [托腮思考](docs/miku/preview-thinking.webp) · [惊叹](docs/miku/preview-exclaim.webp) · [舞台演唱](docs/miku/preview-music.webp) · [成功收尾](docs/miku/preview-happy.webp) · [运行图标](docs/miku/preview-running-icon.png) · [状态图标](docs/miku/preview-status-icons.png) · [数据色盘](docs/miku/preview-data-palette.png) · [对话导航轨 · 浅色](docs/miku/preview-nav-light.png) · [对话导航轨 · 深色](docs/miku/preview-nav-dark.png) · [宿主设置 · 浅色](docs/miku/preview-host-settings.png) · [插件页](docs/miku/preview-pages-plugins.png) · [插件市场](docs/miku/preview-pages-marketplace.png) · [自动化任务](docs/miku/preview-pages-automation.png) · [上下文洞察](docs/miku/preview-pages-context.png) · [运行选项](docs/miku/preview-running-options.png) · [主题设置](docs/miku/preview-settings.png) · [深色设置](docs/miku/preview-settings-dark.png) · [主题风格卡片](docs/miku/preview-brand-cards.png) · [上下文图示 · 浅色](docs/miku/preview-context-light.png) · [上下文图示 · 深色](docs/miku/preview-context-dark.png) · [动效预览 · 浅色](docs/miku/preview-motion-light.png) · [动效预览 · 深色](docs/miku/preview-motion-dark.png) · [分页导航 · 浅色](docs/miku/preview-settings-tabs.png) · [分页导航 · 深色](docs/miku/preview-settings-tabs-dark.png) · [窄窗口](docs/miku/preview-narrow.png) · [窄屏 390 · 浅色](docs/miku/preview-narrow-light-390.png) · [窄屏 390 · 深色](docs/miku/preview-narrow-dark-390.png) · [窄屏 560](docs/miku/preview-narrow-light-560.png)

## 主题内容

- **品牌风格**：设置 → 初音未来 → 主题风格里，除了 DeepSeek 与 Claude，还多了一张「初音未来」卡片。它使用原创的 `39` + 双马尾 mark 和「初音未来 / HATSUNE MIKU」字标。
- **MIKU 配色**：浅色为淡青底，深色为墨青底；主色由 `#39C5BB` 出发，链接和文字使用通过对比度检查的深青，洋红只做小面积强调。上下文占用的默认色阶改为水青、鸢尾紫到洋红，饼图、圆环、百分比读数和提示面板共用这套颜色，不再出现红褐警示色；数据分类使用十个与水青、冰蓝、鸢尾紫、洋红、薄荷、樱粉等相连的初音分类色，浅深色下均通过对比度与色差校验，首页模型统计、热力图和会话详情面板的图例、卡片、chip 与指标读数统一采用这套颜色，警告与错误继续读取宿主语义色；明暗跟随系统，也可以继续使用主题自带的配色管理。
- **初音未来字体**：外观 → 字体新增「初音未来」预设并设为默认，使用随包内置的 Inter（标题、正文与界面）和 JetBrains Mono（代码与读数），不再依赖可选的 Anthropic 字体，也不会再出现缺少字体的提示；旧的 Claude、系统无衬线、默认字体和自定义字体栈仍然可选。
- **完整舞台外观**：浅色画布叠淡青与洋红光晕和细网格，深色画布是带细点阵的墨青夜场；首页标题改为加粗的水青渐变，仪表盘、指标卡和热力图换成玻璃与水青阶梯，侧栏「新会话」是水青主按钮，选中的会话带青色光条与渐变底，菜单和弹窗采用青色细边、双马尾渐变顶线与玻璃底，设置卡片、开关和分段控件统一采用同一套水青胶囊与青色聚焦。
- **初音未来分页导航**：设置页顶部的六个分页铺在淡青磨砂的调音台上，左侧是 `39` 徽章与 `MIKU` 小字标，当前分页乘坐水青渐变滑块与磨砂图标座，洋红小点作点缀。窄栏自动排成 3×2，切回 Claude 或 DeepSeek 风格时恢复原来的中性分段样式。
- **窄屏与移动端**：480 像素以下主题风格预览卡改为单列，设置分页保持 3×2，设置行的分段控件在窄栏自动换行；搜索分类行可横向滑动、底部快捷键自动换行、输入字号保持 16 像素以上，结果列表高度跟随动态视口。对话头部的视图标签沿用宿主的溢出菜单；输入区底部控件按宿主阶梯排布，吉祥物在 480 像素以下缩到 84% 并抬到输入框上沿，运行与状态图标缩为 18 像素。
- **宿主设置弹窗**：账号与余额、通用设置等宿主页面的左侧导航也铺上水青调音台，当前项是水青渐变胶囊，悬停带一层薄雾；顶部「打开配置文件」改成水青玻璃键，关闭键有柔和悬停，账号卡与设置卡统一为细水青边和淡玻璃底，分页、输入框与开关仍保持宿主原有的操作方式。
- **插件、市场与统计页面**：插件页的「已安装 / 插件市场 / 连接器 / 发现」分页、实验性列表、图标座与按钮换成水青玻璃与渐变选择态；插件市场的头部、搜索框、分类胶囊、收纳卡片、安装按钮与分页统一成同一套舞台玻璃；自动化任务的筛选标签、搜索框和任务行、上下文洞察的指标卡、时间范围、会话卡与图表也全部换成初音配色，图表系列直接读取首屏那十色数据盘，代码评审的左右分栏、空态提示与错误提示则保留语义色并融入淡玻璃背景。
- **对话、输入与状态动效**：首页与会话输入框使用青到洋红的细光带、青色聚焦光晕与水青发送键，停止键为洋红；用户气泡是水青玻璃的歌词气泡，引用、行内代码、代码块、表格、工具/过程行与提问卡跟随同一配色；生成时的三点加载器、扫光与渐变文字、侧栏运行灯与环形指示、会话标题流光、等待超时徽标、新消息进入动画、荧光棒式光标和上下文占用环都改为初音未来的水青、冰青与洋红。任务运行时会话左侧的呼吸点换成一只会左右轻跳的双马尾初音小图标，音符和耳麦在 20 像素下也能辨认；未读完成时是带星星的眨笑图标，等待回答时是歪头疑问图标，超时徽标前也加上一枚洋红音符。顶部「对话 / 轨迹 / 上下文 / 编队 / 统计」视图标签使用青到洋红的短下划线，已完成的回合摘要变成轻透的舞台条，搜索浮层、自动审查胶囊、「Max」推理标记和回到底部按钮也统一为水青玻璃与洋红点缀。动效页的运行选项同步显示为「初音图标」，转圈与扫光选项保持原样。流式回答的逐字淡入会在进字时先亮起水青，再落回正文颜色；全部动效继续遵循动效减弱设置。
- **Q 版初音动画吉祥物**：输入框上沿是依据用户提供的多张姿势参考图绑定的逐帧动画角色。角色包共 14 个动作、340 帧：待机、安静小憩与醒来使用坐姿参考图，角色坐在输入框上沿，小腿垂下轻轻晃动并带呼吸、眨眼与双马尾摆动；工作相关状态全部围绕书桌展开——伏案书写（`working`）握笔来回书写、头部轻点，托腮出神（`thinking`）用手托着脸轻轻歪头并冒思考星点，惊叹（`error`）双手举起、睁大双眼、汗滴与感叹号（`notification` 与报错都走这个动作），打字状态也改走伏案书写，不再出现全息键盘；舞台演唱使用拿麦参考图，左右摇摆轻跳并飘出音符；成功收尾使用举剪刀手参考图，笑眼弯弯地弹跳并飘出爱心星星。此外还有轻哼、歪头、被戳、咯咯笑与悬空晃动。30 个场景映射到这 14 个动作；空闲时会在轻哼、歪头和走路之间轮换，等待回答时歪头好奇，工作中、思考中、报错、睡眠和拖拽保持各自的动作；页面隐藏或动效减弱时不触发空闲小动作。
- **保留的个性化设置**：用户名 `AKKO`、Sodium 渲染、用户名显示在首页欢迎语和侧栏账号行，这些与原有 Claude Style 设置一样可用。也可以随时切回 Claude 或 DeepSeek 风格。
- **回合导航与辅助面板**：对话左侧的回合导航轨改成一条水青歌单，普通刻度是水青到冰青的细渐变，当前回合是水青到洋红的渐变刻度并带柔光，悬停展开的导航卡片沿用同一套标记。消息操作行的撤回、编辑、重跑与历史按钮变成水青玻璃键，删除仍保留错误红；回退与版本历史弹窗、吉祥物余额气泡、角色工坊和工作室统一为水青玻璃、双马尾渐变顶线与等宽数字。消息内联编辑框带水青聚焦光晕与水青光标，取消键是薄玻璃胶囊、保存键使用青到水青渐变；版本历史行的分隔线、悬停薄雾与当前版本标记也换成同一套配色。

## 安装

推荐直接从 GitHub 的预构建 `dist` 分支安装，无需克隆仓库或本地构建。示例中的 `web` 可换成自己的 profile 名（桌面客户端通常是 `desktop`）：

```bash
dsh plugin --profile web add akkomylove/dsh-miku-style#dist
```

安装后重启 DeepSeek Harness，再按下面的步骤选择主题风格。

仓库尚未发布到 npm。也可以从源码构建后安装，需要 Node.js 与 npm：

```bash
git clone https://github.com/akkomylove/dsh-miku-style.git
cd dsh-miku-style
npm install
npm run build
```

构建完成后，用 DSH 自带的插件命令把本仓库装进你使用的 profile。把 `file:` 后面替换为本机仓库的绝对路径，路径分隔符使用 `/`；Windows 例如 `file:C:/Users/you/dsh-miku-style`：

```bash
dsh plugin --profile web add file:<仓库的绝对路径>
```

然后重启 DeepSeek Harness，按下面的步骤打开初音未来设置并选择主题风格。

## 使用

需要 dsh ≥ 0.2.2-rc.3（已在 0.3.0-rc.4 上验证）；同一时间只启用一个主题，安装或切换后重启 DeepSeek Harness。

1. 启用本插件后如果界面仍是旧主题或宿主默认界面，请完全退出 DeepSeek Harness 再打开一次。首次安装需要一次完整的重启。
2. 打开 **设置 → 初音未来 → 主题风格**，选择 **初音未来**。配色默认跟随品牌；若之前把配色固定到了其他卡片，点击主题卡片后按提示选择「跟随品牌」。
3. 如果之前存过旧字体选择，可到 **设置 → 初音未来 → 外观 → 字体** 确认已选中「初音未来」；旧版 Claude 字体仍保留在 Claude 选项里。
4. 本机安装时已经导入了 `miku-pack` 角色包并固定为角色。在新环境里，可以到 **设置 → 初音未来 → 外观 → 吉祥物 → 打开角色工坊**，导入本包的 `miku-pack/` 目录，然后点角色卡片固定它。品牌下拉的「跟随品牌」会在初音未来模式下自动使用这个角色包。

## 回退

两个主题都会接管整个页面，同一时间只启用一个主题。要切回 Claude Style：

1. 在 设置 → 插件 中停用 `dsh-miku-style`。
2. 启用 `dsh-claude-style`（本机保留了它的旧配置，不需要重装）。

`miku-pack/` 和主题配置会留在磁盘上，之后可以再次启用。

## 素材与许可

- 代码基于 `dsh-claude-style` 0.23.4，MIT 许可；原版权限与第三方声明仍在其 NOTICE 与许可证文件中。
- `miku-pack/` 的初音未来人物造型由用户提供参考图；动画序列帧由 `scripts/art/draw-miku.py` 从该图分层绑定后绘制，`docs/miku/reference-sheet.png` 只作造型对照，不进入角色包。`miku-mark.svg`、`miku-word.svg` 与 MIKU 配色为本主题新增素材。本主题不包含官方 logo。初音未来是 Crypton Future Media 的角色；本主题仅作个人、非商业使用。若要公开发布，请先按 Crypton 最新的二次创作条款复核。
- 随包字体沿用上游的 SIL OFL 许可；原主题的 Anthropic 字体、Clawd 与 Deepy 素材的特别说明见 `docs/NOTICE.md` 与 `docs/THIRD_PARTY_NOTICES.md`。
