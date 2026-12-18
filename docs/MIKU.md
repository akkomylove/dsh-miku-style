# MIKU / 39 主题记录

本包从 `dsh-claude-style` 的 `020576a2938b3ded47dc90d2054bb7c076f4a3d8`（0.23.4）fork 而来。改动的范围如下：

- `packages/contracts/src/prefs.ts` —— 增加 `brand: miku`、`palette: miku`；`brand` 的默认值改为 `miku`，跟随品牌时吉祥物解析到角色包。
- `packages/client/src/theme/tokens.json` —— 增加 `miku` 配色卡（浅色淡青底 / 深色墨青底，青绿主色与洋红点缀）。
- `packages/assets/src/brand/miku-mark.svg`、`miku-word.svg` —— 原创的 39 + 双马尾 mark 与「初音未来 / HATSUNE MIKU」字标。
- `packages/client/src/features/brand`、`theme/sidebar.css`、`theme/hero.css`、`features/settings`、`features/account/account-footer.css`、`shared/masked.css` —— 品牌风格、主页 hero 与设置卡片、账号头像的接入；Claude 与 Miku 共用同一组品牌 CSS 变量，避免两套复制规则。
- `packages/client/src/features/settings/settings-tabs-miku.css`、`settings.ts`、`settings.manifest.ts` —— Miku 品牌专用的设置分页导航：淡青磨砂底、细点阵、`39` 徽章与 `MIKU` 小字标、水青渐变滑块和带边框的图标座；分页在窄栏沿用 3×2 自动换行，图标座、悬停与键盘焦点沿用原分页的交互语义。
- `packages/client/src/theme/miku-stage.css`、`miku-shell.css`、`miku-settings.css`、`miku-chat.css`、`miku-motion.css`、`miku-polish.css`、`miku-responsive.css` —— 全界面主题层：`miku-stage.css` 负责主题变量、画布光晕与点阵、字体层级与选区；`miku-shell.css` 负责侧栏新会话与水青选中行、玻璃首页仪表盘/热力图/指标卡、菜单弹窗与账户面板、会话详情面板分段色和会话统计卡片；`miku-settings.css` 负责设置卡片、开关、字体/色卡/上下文预览；`miku-chat.css` 负责输入框光带与聚焦光晕、发送/停止/主按钮、权限/模型/推理强度控件、用户气泡、Markdown 引用/代码/表格、过程行与提问卡；`miku-motion.css` 负责等待加载器、扫光、运行与完成/等待图标、消息进入预览、水青光标、上下文环、会话面板分段色与淡入预览；`miku-polish.css` 负责对话视图标签、已完成回合摘要、搜索浮层、权限/推理胶囊、回到底部按钮和顶栏小按钮；`miku-responsive.css` 读取页面宽度标记，负责 600/480 像素下的主题卡单列、搜索横向筛选与底部提示换行、设置控件换行、18 像素状态图标和吉祥物缩放抬升。七张表在 `scripts/build/build.mjs` 以 381/382/383/384/386/388/389 顺序注册。
- `packages/contracts/src/prefs.ts`、`typeface.ts`、`packages/client/src/shared/typeface.ts`、`features/settings/settings-tab-appearance.ts`、`typeface-cards.ts`、`settings.copy.json`、`theme/tokens.json`、`tokens.schema.json`、`scripts/build/build.mjs`、`theme-tokens.mjs`、`css.mjs` —— 新增 `typeface: miku` 预设并设为默认：标题、正文与界面使用随包 Inter，代码与读数使用 JetBrains Mono；旧的 Claude 预设继续保留 Anthropic 可选字体与缺失提示，系统无衬线与默认字体不变。
- `packages/client/src/theme/chrome.css`、`miku-stage.css` —— 文本选区颜色改用皮肤变量，Miku 品牌下为半透明水青与深青/浅青文字；`scripts/build/feature-sheets.mjs` 生成的流式 `::highlight()` 规则为 Miku 增加浅色深青、深色亮青的到来颜色。
- `docs/STYLE.md` —— 同步字体预设的角色说明；选区变量在 Miku 表中定义，不改变 Claude 预设的默认外观。
- `packages/contracts/src/context-ramp.ts`、`theme/miku-stage.css`、`theme/miku-settings.css`、`features/settings/settings-cards.css` —— 默认上下文占用色阶改为深色 `#39C5BB → #8B8CF5 → #FF6FA9`、浅色 `#0F948C → #6D62D6 → #C51F74`，饼图、圆环、百分比读数与会话面板共用；设置预览的舞台、轨道与饼图余量改用半透明水青，读数改用 JetBrains Mono。品牌主题卡的字标 SVG 增加 `max-width: 100%` 约束，DeepSeek 长字标在窄卡片内等比缩小，不再越出卡片。
- `packages/assets/src/brand/miku-run.svg`、`scripts/build/build.mjs`、`theme/miku-motion.css`、`features/settings/settings-tab-motion.ts`、`settings.copy.json` —— 运行状态默认的「呼吸」模式在 Miku 品牌下改为 20×20 的原创双马尾初音小图标（耳麦、洋红音符、腮红与水青发色），以 1.2 秒节奏左右轻跳和轻微压扁；会话行左侧槽、折叠工作区分组与动效页预览共用同一张图，转圈与扫光保持原样，动效减弱时停在静止图标，强制颜色模式回退到系统色圆点。设置标签在 Miku 下显示为「初音图标」，其他品牌继续显示「灰色呼吸」。
- `packages/assets/src/brand/miku-wait.svg`、`miku-done.svg`、`miku-note.svg`、`theme/miku-motion.css`、`theme/miku-polish.css` —— 未读完成显示带星光的笑眼图标并在出现时轻弹一次，等待回答显示歪头问号图标并轻轻左右探头，超时徽标前加上音符；三枚图标与会话行、侧栏分组和预览共用，动效减弱时保留静止图标，强制颜色模式回退到系统色圆点。对话视图标签使用青到洋红短下划线，已完成回合摘要变浅为水青舞台条，绘制层贴合内容盒并在左右各缩进 12px，文字与箭头在胶囊内竖直居中，搜索浮层换用带洋红顶线的磨砂玻璃，自动审查胶囊、推理强度标记、顶栏按钮和回到底部按钮采用同一套水青/洋红胶囊。`packages/contracts/src/dom.ts` 与 `table.ts` 增加 `process.turn-control`（`[data-turn-process]`），由 `chat-fold.manifest.ts` 声明。
- `packages/client/src/core/prefs.ts` —— `brand: miku` 且吉祥物为「跟随品牌」时返回 `MASCOT_PACK`。
- `packages/client/src/features/settings/settings.copy.json` —— `初音未来` 主题名与品牌标签，并把自带的字体安装目录改到 `$DSH_HOME/dsh-miku-style/fonts/`。
- `miku-pack/` —— Q 版初音未来的逐帧动画角色包，由四个绘制脚本从用户提供的参考图生成：`draw-miku.py` 使用 `docs/miku/reference-sheet.png` 绘制站姿基础动作；`draw-miku-sit.py` 使用 `reference-poses/sit.png` 生成坐姿待机、打盹与醒来（480×640）；`draw-miku-poses.py` 使用 `walk.png`、`write.png`、`sing.png`、`cheer.png` 生成走路、伏案书写、舞台演唱和收尾欢呼，并使用 `thinking.png`、`exclaim.png` 生成托腮思考与惊叹。角色包共 14 个动作、340 帧：`idle`（坐姿待机）、`idle-hum`、`idle-look`、`thinking`（托腮思考）、`working`（伏案书写）、`music`（拿麦舞台演唱）、`happy`（举剪刀手收尾欢呼）、`error`（惊叹：举起双手、睁大双眼、汗滴与感叹号）、`sleeping`（坐姿打盹）、`waking`（坐姿醒来）、`walk`（走路循环）、`poke`（被戳）、`tickle`（咯咯笑）、`drag`（悬空晃动）。原有的全息键盘打字动作已停用。30 个场景通过 `mappings.json` 映射：待机/小憩/醒来走坐姿；写字、写作、编辑、终端、工具、构建、阅读以及打字状态走伏案书写 `working`；思考走 `thinking`；报错与待处理提醒走 `error` 惊叹；音乐与指挥走舞台演唱；开心走收尾欢呼；空闲额外动作池轮换轻哼 `idle-hum`、歪头 `idle-look` 与走路 `walk`，等待回答走 `idle-look`；工作中、思考中、报错、睡眠与拖拽保持各自动作，页面隐藏或动效减弱时不触发空闲小动作。`miku-pack/avatar.webp` 是由头肩部渲染的透明头像。
- `packages/testing/specs/fixtures/miku-pack.ts`、`packages/testing/specs/logic/mascot/miku-mappings.spec.ts`、`packages/testing/scenarios/miku-theme.mjs` —— 新增随包映射校验，确认 14 个动作都有场景使用且空闲/等待池符合预期；真实宿主场景 `mikuTheme` 覆盖主题风格卡无溢出、默认上下文色阶的洋红高占用读数、运行/未读完成/等待回答图标、动效减弱、强制颜色回退、回合摘要/视图标签/输入区控件和搜索设置入口。场景已登记在 `packages/testing/scenarios.mjs` 与 `packages/contracts/src/timing.ts`。
- `packages/testing/scenarios/miku-narrow.mjs`、`theme/miku-responsive.css`、`theme/miku-shell.css` —— 新增 `mikuNarrow` 真实宿主场景，在 560 与 390 像素下检查主题卡不越界、设置面板不溢出、390 像素上下文预览并排完整、已安装吉祥物缩小并离开输入框上沿、对话页无横向溢出、360 像素搜索筛选可横向滚动；浅深色场景截图输出为文档预览。`miku-shell.css` 将十个 `--dsh-claude-data-*` 与八个 `--dsh-claude-context-*` 色值统一为一套初音分类色（浅色最低对比 3.55、最小 OKLab 距离 0.069；深色最低对比 6.70、最小距离 0.071），并给会话详情面板加上玻璃分区、等宽指标与水青 chip；`mikuTheme` 场景新增浅深色色盘变量、对比度与区分度的断言。
- `packages/client/src/theme/miku-polish.css`、`packages/testing/scenarios/miku-theme.mjs` —— 回合导航轨改为水青到冰青的静止刻度、水青到洋红的当前刻度、悬停提亮与柔和光晕，保留原有缩放、轨道变换、镜像与跳转；消息操作行改为水青玻璃键，删除保留错误语义；回退与版本历史弹窗、吉祥物余额气泡、角色工坊与工作室统一为水青玻璃、渐变顶线和 JetBrains Mono 读数。`mikuTheme` 场景新增轨道（含悬停、强制颜色）、消息操作行与预览截图检查。
- `packages/client/src/theme/miku-settings.css` —— 宿主设置弹窗（账号与余额、通用设置等）的左侧导航选中项改为水青渐变胶囊，未选项与关闭键有薄雾悬停，顶部描边按钮改为水青玻璃键，账号卡与设置卡加细水青边和淡玻璃底；选择器按宿主类名后缀匹配并以 Miku 品牌限定，不影响其他主题、布局或控件行为。`mikuTheme` 场景新增宿主设置弹窗导航、按钮与卡片断言，并生成脱敏的 `docs/miku/preview-host-settings.png`。
- `docs/changes/miku-host-settings-glass.json` —— 宿主设置弹窗收尾的变更记录。
- `packages/client/src/theme/miku-polish.css`、`packages/testing/scenarios/miku-theme.mjs` —— 消息内联编辑框加上水青聚焦光晕、水青光标与玻璃底，取消键改为薄玻璃胶囊，保存键与回退确认主按钮共用青到水青渐变；版本历史行的分隔线、悬停薄雾、当前版本标记与回退文件行统一为水青配色，原有 28px 按钮高度、999px 胶囊圆角、禁用透明度与回退流程保持不变。`mikuTheme` 场景实际点击编辑按钮并断言编辑框、聚焦态、取消键与保存键，再点击取消恢复消息。
- `docs/changes/miku-editor-history-glass.json` —— 消息编辑与版本历史收尾的变更记录。
- `packages/client/src/theme/miku-pages.css`、`scripts/build/build.mjs`、`packages/testing/scenarios/miku-pages.mjs`、`packages/testing/scenarios.mjs`、`packages/contracts/src/timing.ts` —— 新增全应用页面样式层，在 `scripts/build/build.mjs` 以 rank 391 注册。该表覆盖插件管理页的分页、卡片、图标座和按钮，插件市场的头部、搜索、分类胶囊、卡片、安装按钮与分页，自动化任务的筛选标签、搜索框与任务行，上下文洞察的卡片、指标、会话列表、筛选控件与搜索框，并把该插件使用的 13 个颜色变量映射到 `--dsh-claude-data-*`，因此图表、热力图、图例与列表读数统一使用初音数据盘；代码评审的左右分栏、空态提示与错误提示保留语义色并融入玻璃背景。新增 `mikuPages` 真实宿主场景，在干净宿主中验证插件页与自动化任务页的水青玻璃；当前实时宿主还巡检了包含插件市场、上下文洞察、代码评审在内的全部页面与浅深色显示。外部插件页面的类名随当前宿主构建固定，升级宿主时由场景与人工巡检重新核对。
- `docs/changes/miku-pages-stage.json`、`docs/miku/preview-pages-plugins.png`、`docs/miku/preview-pages-marketplace.png`、`docs/miku/preview-pages-automation.png`、`docs/miku/preview-pages-context.png` —— 全应用页面扩展的变更记录与脱敏预览。
- `docs/changes/miku-nav-aux-polish.json`、`docs/miku/preview-nav-light.png`、`docs/miku/preview-nav-dark.png` —— 本轮新增变更记录与干净测试宿主生成的对话导航预览。
- `docs/changes/miku-narrow-palette.json`、`docs/miku/preview-data-palette.png`、`docs/miku/preview-narrow-light-390.png`、`docs/miku/preview-narrow-dark-390.png`、`docs/miku/preview-narrow-light-560.png` —— 本轮新增变更记录与干净测试宿主生成的预览。
- `locale/`、`package.json`、`cordis.patch.yml` —— 包名 `dsh-miku-style`、入口 id `ui-skin-miku-style` 与中文名。

本机读取过的状态：`dsh-claude-style` 已停用但仍在 profile 中；`dsh-miku-style` 启用，配置为 `brand: miku`、`username: AKKO`、`sodium: on`，字体偏好已经通过外观设置切到新的 `miku` 预设；角色包偏好为 `{"id":"miku","size":100,"sound":false,"routes":{},"pools":{},"clips":{}}`。切换回 Claude Style 时，只要停用本包并重新启用旧主题即可。

## 重新生成角色包

在仓库根目录依次执行 `python scripts/art/draw-miku.py`、`python scripts/art/draw-miku-sit.py`、`python scripts/art/draw-miku-poses.py`（需要 Pillow 与 numpy）。三个脚本从各自的参考图扣出角色、拆分双马尾并渲染对应 spritesheet，同时更新 `actions.json`、`mappings.json` 与 `avatar.webp`；`--only` 可只重绘指定动作，`--debug-only` 会在 `.debug/miku/` 输出抠图与绑定校验图。

站姿绑定以 2048 px 参考图为坐标空间：身体层负责呼吸、点头、歪头、前倾与整体弹跳，双马尾层以发根为零点、沿发长加权做带相位延迟的摆动；眼睛和嘴用周围肤色重建后重新绘制，换表情不会改变角色轮廓。坐姿绑定以 1536 px 参考图为空间，身体层带髋部为轴的呼吸与头部轻歪，双马尾自然垂落摆动，裙摆以下以平滑权重做小腿钟摆；眼皮同样重绘，睡意时闭眼。坐姿三张表为 480×640，比站姿多出的纵向空间正好让靴子垂出 120 px 吉祥物窗口；`pack-player.ts` 对这三个动作改用髋部落在输入框上沿的 `SEATED_MIKU_FIT`，`pack.css` 仅对它们放开裁切与遮罩并抬高层级。新姿势组以 1536 px 参考图为空间：书桌场景保留平板、笔记本、笔、书桌与椅子——伏案书写由握笔手做小幅书写位移，托腮思考由头手区域轻微歪头抬起并叠加思考星点，惊叹由头与举起的双手一起快速起伏并叠加感叹号；舞台演唱和收尾欢呼以整体摇摆、弹跳与双马尾摆动为主，分别叠加音符和爱心星星。每个动作的首帧保持中性姿态，悬浮装饰均落在角色轮廓之内，`still: 0` 为动效减弱时显示的首帧。

`docs/miku/mascot-idle.webp` 是坐姿待机动画预览，`docs/miku/preview-sit.webp` 是加了浅青底的同款预览；`docs/miku/preview-working.webp`、`preview-thinking.webp`、`preview-exclaim.webp`、`preview-music.webp`、`preview-happy.webp` 分别是伏案书写、托腮思考、惊叹、舞台演唱与收尾欢呼的动态预览。它们只用于文档展示，不参与运行时加载。

## 验证

- 角色包校验：`actions.json` 含 14 个动作、合计 340 帧，30 个场景映射完整；最大单张 spritesheet 为 `idle.webp` 的 1.57 MiB（宿主上限 12 MiB）。坐姿的 `idle`、`sleeping`、`waking` 为 480×640，首帧透明范围 `(28,52)–(457,453)`；其余 11 张为 480×480。书桌与舞台姿势的表分别为 `working.webp` 0.71 MiB（24 帧）、`thinking.webp` 0.73 MiB（24 帧）、`error.webp` 0.58 MiB（20 帧）、`music.webp` 1.29 MiB（32 帧）、`happy.webp` 0.95 MiB（24 帧）、`walk.webp` 0.88 MiB（24 帧）；全息键盘打字动作已停用；宿主读取 `count: 14`、`problems: []`。
- 造型还原：站姿参考图上的站姿首帧比较（78,427 个核心像素），RGB 平均绝对误差 2.75/255，像素吻合度 98.92%，灰度 SSIM 0.9875；与抠出的参考轮廓相比 IoU 为 99.54%。坐姿待机直接取用户提供的坐姿参考图角色像素，去掉长凳、投影与背景后仅保留角色本体。
- 真实播放：在本机 DSH Web GUI 中刷新角色目录后，`miku` 角色包报告 `count: 14`、`problems: []`、`rev: 2d8cd3ee9a90b6a2`。工作会话页面自动加载了 `working` 伏案书写动画，页面无报错；点击角色在测试中由宿主切换到 `poke`（15 个关键帧）后回到当前动作。坐姿显示在真实页面上做了强制载入检查：`idle` 规则下 `.dsh-claude-pack-crop` 为 `overflow: visible` 且无遮罩，根节点层级为 9，角色髋部落在输入框上沿，悬垂的靴子完整可见。新的托腮思考与惊叹动作由宿主校验并通过动态预览确认。
- 验证环境：本机 DeepSeek Harness Web GUI（`http://127.0.0.1:54168`，无界面 Edge 读取实际带令牌地址），1440×900 视口；浅色与深色主题下角色透明背景边缘正常。

原主题的字体、Clawd 与 Deepy 素材的许可说明继续保留在 `docs/NOTICE.md` 与 `docs/THIRD_PARTY_NOTICES.md`。`miku-pack/` 的初音未来人物造型由用户提供的参考图确定，动画帧由本主题脚本绑定绘制，仅供本地个人使用；`docs/miku/reference-sheet.png` 仅作造型对照，不进入角色包；`miku-mark.svg`、`miku-word.svg` 与 MIKU 配色为本主题新增素材。
