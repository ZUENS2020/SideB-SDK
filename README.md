# Side B 插件 SDK · API 2

`.sbp` 是一个 ZIP，根目录必须有 UTF-8 编码的 `plugin.json`。播放器自带整个界面。音乐文件夹中的可执行文件、脚本和插件包不会自动加载。从文件安装或更新的插件初始停用。通过市场安装时由用户选择功能，依赖项需单独启用。启用不授予任何联网权限。

## 组合界面与命令

Side B 2.1.0 支持只写清单的插件。试试 [快捷播放](sdk/quick-controls/plugin.json)，它同时添加主页按钮、菜单和快捷键。运行 `python sdk/pack.py sdk/quick-controls quick-controls.sbp` 后，从播放器的「设置 → 插件」安装并启用。这个示例可在关闭脚本引擎的状态下运行。

[曲目信息](sdk/song-columns/plugin.json) 演示了歌曲列、标签和多入口命令。列表滚动使用原生组件，打开详情时才运行 [脚本](sdk/song-columns/main.js)。

[编写原生界面](sdk/ui.md) · [声明命令和依赖](sdk/composition.md) · [清单格式](sdk/manifest-v2.schema.json)

## 音乐来源

[音乐来源协议](sdk/music.md) 使用独立的 `provider` 类别，可声明账号登录、虚拟目录、歌曲播放和账号内编辑。类型定义见 [music.d.ts](sdk/music.d.ts)。在线歌词插件仍使用 `js-provider`。音乐来源不需要 WebView。

## 版本约束

API 2 的插件可以声明所需的播放器版本，以及每项能力的版本范围。以下是清单片段。

```json
{
  "compatibility": { "host": ">=2.0.8" },
  "requires": [
    { "capability": "javascript", "version": ">=2.0.0, <3.0.0" }
  ]
}
```

版本使用稳定的 `X.Y.Z`。条件支持 `>=`、`>`、`<=`、`<`、`=`、`^` 和 `~`，省略运算符等同于 `^`。逗号连接的条件必须同时满足，最多八项。只要求最低版本时请显式写 `>=`。示例中的版本仅用于说明。

没有播放器限制时省略 `compatibility`。不限制依赖版本时可以写 `"requires": ["javascript"]`。同一能力只能声明一次。依赖版本指提供该能力的插件版本。旧播放器会跳过使用新字段的整个插件包，发布市场更新时应保留旧版记录。

## 按声明发现插件

`id` 用于识别安装包、版本和授权记录。播放器通过 `kind` 选择调用协议，通过 `requires` 查找可用的功能。插件换名字或由其他作者提供时，功能入口不变。

| kind | 声明及作用 |
| --- | --- |
| `decoder` | `extensions` 列出可处理的格式，`priority` 和 `fallback` 影响调用次序，`probe_batch` 表示可批量读取标签 |
| `lyrics` | `suffixes` 列出本地歌词文件后缀，工作进程负责解析 |
| `sidecar` | 关联额外的同名文本后缀，交给已启用的歌词解析器 |
| `js-lyrics` | 用脚本解析声明的同名歌词文件 |
| `js-provider` | `sources` 分别声明站点、域名、拉取与刷新能力、返回的时间轴及译文 |
| `translation` | 声明译文后缀和依赖，按时间轴对齐已有译文 |
| `effects` | 提供隔离音效处理协议，Windows 版支持 VST3 |
| `javascript` | 按需执行脚本 |
| `js-command` | 注册手动命令，需要联网时声明 `domains` |
| `js-ui` | `placements` 声明入口，`hooks` 订阅事件，`appearance` 声明主题参数 |

脚本声明 `"requires": ["javascript"]`。依赖 `lyrics` 时，本地解析器、歌词脚本或在线来源均可提供歌词能力。具体任务仍由匹配协议的插件处理。缺失、停用或循环依赖无法凭空提供功能。声明域名不会获得联网授权。

现有协议内可以增加格式、站点、命令和界面入口。新增调用协议或原生控件仍需播放器支持。播放器负责签名、权限、输入限制和原生绘制，插件不能自行放宽限制。

## 五分钟制作一个自定义命令

在源码或 SDK 解压目录中运行以下命令。打包脚本仅用 Python 标准库。

```sh
python sdk/pack.py sdk/artist find-artist.sbp
python sdk/pack.py sdk/lined lines-json.sbp
python sdk/pack.py sdk/sidecar local-karaoke.sbp
python sdk/pack.py sdk/track-inspector track-inspector.sbp
python sdk/pack.py sdk/lrclib lrclib.sbp
```

在「设置 → 插件 → 从文件安装」选择 `javascript.sbp` 和 `find-artist.sbp`，先启用引擎，再启用命令。选择一首歌，打开「设置 → 脚本」，执行「查找同一艺人」示例。修改源文件后重新打包、安装和启用。脚本只在本地运行。

### 插件描述

```json
{
  "api": 2,
  "id": "my-artist",
  "name": "查看同一艺人",
  "kind": "js-command",
  "version": "1.0.0",
  "description": "用当前曲目的艺人名称检索本地音乐",
  "requires": ["javascript"]
}
```

`id` 长度为 1 至 64，首字符为小写英文字母，后续允许小写字母、数字和连字符。避免 Windows 保留名。`requires` 匹配能力类型，禁用依赖时下游包自动失效。脚本包只可包含 `plugin.json`、`main.js`。打包器计算脚本的 SHA-256 并写入 `files`。脚本最大 128 KiB，禁止额外代码文件及原生程序。脚本以严格模式函数体执行，使用 `return` 返回普通 JSON 数据。

```js
const artist = input.track?.artist?.trim()
if (!artist) return { message: "歌曲缺少艺人信息" }
return { message: "正在查找 " + artist, search: "artist:" + artist }
```

输入包含 `api`、`track` 和 `eq`。没有选中歌曲时 `track` 为 null，否则包含曲名 `title`、艺人 `artist`、专辑 `album` 和时长 `seconds`。没有媒体路径、账号或 Cookie。输出必须含 `message`，可选 `search` 和 `eq`。前两项各限 256 UTF-8 字节。`eq` 是十个 -12 至 12 的整数。命令输出上限 8 KiB。脚本无法向宿主提交进程命令或文件写入请求。

### 联网授权

`js-command` 和 `js-provider` 可以声明 `"domains": ["example.org"]`，最多八个不同的完整域名。默认无授权。卸载、更新或更换脚本后原授权失效。用户在「设置 → 插件 → 联网权限」逐项允许或撤销。允许后，该脚本可以把输入中的信息放进请求路径。仅授权可信脚本及域名。

示例位于 `sdk/domain-example`，需要自行打包安装和手动运行。脚本可返回 `{"request":{"domain":"example.org","path":"/"}}`。获得授权后，普通命令和单次查询由宿主代理至多一次 HTTPS GET，再用包含 `input.response` 的输入执行一次脚本。域名必须精确匹配，使用公开 IPv4、443 端口、固定解析结果和系统 curl。禁用代理、重定向与 curl 配置文件，响应体上限为 1 MiB。实现参数可参照 [curl 手册](https://curl.se/docs/manpage.html)。其他脚本类别无此权限。授权按插件和精确域名保存，命令与自动歌词来源相互独立。

运行引擎为独立进程中的 Boa。没有 Node、浏览器、任意文件访问或原生模块接口。限制递归、循环次数、输出和响应时间。隔离不等于完整的恶意代码防护。建议只安装可审计的脚本。

## 目录扩展

通过 [侧栏声明](sdk/ui.md) 定制现有导航，通过 [VFS](sdk/music.md) 接入本地目录和远端曲库。安装界面插件可更改目录显示顺序，停用后恢复。播放器自带的本地文件夹和播放列表无需安装插件。

| 示例 | 打包命令 |
|---|---|
| 侧栏和原页面 | `python sdk/pack.py sdk/native-panel navigation.sbp` |
| 只读文件夹 | `python sdk/pack.py sdk/directory directory.sbp` |
| 远端多根目录 | `python sdk/pack.py sdk/remote-library remote.sbp` |

## 原生界面扩展

[开发指南](sdk/ui.md) · [类型定义](sdk/ui.d.ts) · [可安装示例](sdk/native-panel)

从 2.0.9起，在 [原页面布局](sdk/ui.md) 中可以重排首页、替换曲库和来源页内容、定制播放栏、封面和歌词。原页面直接显示插件内容，无需打开额外面板。示例可通过 `python sdk/pack.py sdk/native-panel native-panel.sbp` 打包。界面扩展按需启用，关闭后恢复默认界面。

## 给现有界面增加入口

`js-ui` 类型的示例为 `sdk/track-inspector`。脚本运行在工作进程中，只能返回展示数据。主程序保留绘制、动画、焦点、输入和导航。旧版 `frontend` 不再注册。

```json
{
  "api":2, "id":"listen-card", "kind":"js-ui", "version":"1.0.0",
  "name":"播放详情", "description":"查看正在播放的歌曲",
  "requires":["javascript"],
  "hooks":["track.changed","playback.play","playback.pause"],
  "placements":[{"id":"show","target":"player","title":"查看详情"}]
}
```

`placements` 需要 1 至 8 个不同的入口，`id` 在包内唯一，标题最多 32 个字符。`target` 可选 `sidebar` 侧栏、`track` 所选歌曲菜单、`player` 沉浸页菜单、`settings` 设置页、`home` 主页工具区。一个位置有多个扩展时可从列表选择。

事件有 `app.ready`、`library.changed`、`track.changed`、`playback.play`、`playback.pause`、`playback.seek`、`queue.changed`、`lyrics.loaded`、`page.changed`。通知只更新徽标，不触发操作。宿主不会逐帧调用扩展，高负荷时允许丢弃过期通知。用户打开入口时收到 `event: "ui.open"`、`target` 与入口 `id`。输入另有 `api`、`page`、`track`、`playback`、`queue`、`library` 和 `lyrics`。`track` 入口使用当前选中的歌曲，其他入口优先使用当前播放项。无歌曲时为 null。参见 `src/hooks.rs` 的 `context`。

```js
if (input.event !== "ui.open") return {badge:input.playback.playing ? "播放中" : ""};
return {
  title:"播放详情",
  summary:input.track ? input.track.title.slice(0,180) : "未选择歌曲",
  rows:[{label:"队列",value:String(input.queue.count)}],
  actions:[{label:"打开队列",kind:"queue"}]
};
```

返回值上限 8 KiB，时限 2 秒。`title`、`summary`、`badge` 上限分别为 72、280、12 个字符。`rows` 最多 48 项，`label` 和 `value` 最长 20 和 144 个字符。`actions` 最多 12 项，标签上限 14 个字符，参数上限 192 个字符。所有文本禁用控制字符。未知字段会被拒绝。只有用户点击按钮才会触发以下动作。

| kind | value |
| --- | --- |
| `navigate` | `home`、`songs`、`albums`、`artists` 、`plugins`、`favorites`、`recent`、`settings`、`playback`、`display` 或 `eq` |
| `search` | 非空的本地搜索表达式 |
| `listen`、`queue`、`toggle`、`close` | 不填写 |

## 运行时布局和热重载

用 `python sdk/pack.py sdk/iris iris.sbp` 生成主题与控制面板示例。Python 仅作为开发打包工具。通过「设置 → 插件 → 从文件安装」安装，启用 JavaScript 引擎后启用鸢尾。打开主页的「听歌面板」才会执行此示例脚本。

- js-ui 清单可包含 appearance 对象。accent、sidebar、canvas 使用十进制 0xRRGGBB 整数，后两者的每通道至少为 190。sidebar_width 为 197–260，tile_width 为 165–285，radius 为 0–36，heading 最多 24 个字符。使用首个已启用且声明主题的扩展。尺寸受窗口宽度约束。
- ui.open 可返回 blocks 数组，布局为 12 列、最多 20 行，最多 48 个不重叠的区块。col 和 row 从 0 起算，span 占 1–12 列。kind 为 metric 或 text 时展示 label、value，为 volume 或 progress 时绑定原生音量与进度滑杆，无需脚本轮询。示例见 [iris/main.js](sdk/iris/main.js)。
- ui.open 回复增加 `page: true` 可展开宽面板。rows 支持纵向滚动，actions 可横向滚动。可新增 next、previous、mode、mute、like-now、mini、full 动作，无需 value，只有点击后执行。脚本只提交数据，不能直接执行任意宿主命令或替换底层渲染代码。
- 宿主监听已安装 Plugins 目录，变更稳定约 400 ms 后校验并更新。修改源码后重新打包安装，或在开发用的独立配置下同步更新 main.js 和清单 files 中对应的 SHA-256。哈希不匹配会停用相应功能。更新安装默认停用，重新启用无需重启。音频处理器在下一次载入时切换。
- 插件市场只在用户打开或刷新时访问固定仓库。索引记录作者 GitHub 仓库、完整提交号、包路径、版本、构建号与 SHA-256。参阅[上架流程](https://github.com/ZUENS2020/SideB-Plugins#提交插件)。只有点击安装才下载对应包。联网权限独立，不由市场代授。

## API 2 能力与来源

所有包必须声明 `api: 2`，旧包需重新打包，原生插件需重新签名。运行入口由 kind 决定。[清单结构](sdk/manifest-v2.schema.json) 覆盖全部十种类型，另有[在线歌词示例](sdk/lrclib/plugin.json)。脚本包必须包含 main.js 的摘要。

每个 sources 条目有独立 id、name、domains、capabilities 和 outputs。域名并集必须等于顶层 domains。每项声明 lyrics.fetch，可额外声明 lyrics.refresh。outputs 取 line、word、translation，至少有一种时间轴。插件只收到当前来源的授权域名。自动请求由宿主去重和选源，手动刷新绑定来源，原来源不可用时由用户重选。不能跨来源兜底。

js-ui 的独立入口支持 sidebar、track、player、settings、home、selection、album、playlist、cache。selection 只提供数量和最多 100 首被选曲目的标题、歌手、专辑。cache 仅提供数量。UI 请求不允许联网。独立页面使用现有原生布局块。

## 自动时间轴来源

`js-provider` 需要 `javascript` 与至少一个声明的域名。用户启用并单独授权后，宿主可在播放或打开当前曲目时，缺少本地时间轴的情况下调用它。手动选定的有效文件优先。输入包含 `api`、`protocol`、`operation`、`sourceId` 和 `track` 的 `title`、`artist`、`album`、`seconds`。首次返回 `request`，同一脚本收到一次 JSON 响应的字符串 `input.response` 后可返回 `{lyric,translation}`。没有可靠匹配返回空对象。无效或不含时间轴的内容不替换本地结果。该协议没有任意进程、账号或文件读取接口。

JavaScript 引擎 2.0.0，在线歌词插件另可读取 input.grants（已授权域名数组）。在第一次返回的对象上设置 sequence 为 true 可在一次调用中最多发起三次 HTTPS GET。每次都须返回 request 和可选的 state，下一步从 input.state 取回状态。每步单独检查权限，响应仅接受 JSON 或包含有效 JSON 的 text/plain。失败时 input.response 为 null，不得切换到其他来源。返回歌词或空对象即终止，仍受播放器总超时约束。参见[聚合歌词示例](https://github.com/ZUENS2020/SideB-Official-Plugins/tree/main/sdk/aggregate-lyrics)。

示例见 `sdk/lrclib/main.js` 及 [LRCLIB 文档](https://lrclib.net/docs.txt)。示例核对歌名、艺人、时长，歧义时放弃。缓存按插件、脚本摘要与曲目元数据区分。切歌或插件状态变更后，过期结果不会覆盖当前曲目。未匹配时按曲目暂缓 6 小时，服务限流时按返回值退避。撤销联网权限后不发新请求，之前的缓存仍可读取。清理可退出后删除用户目录下对应来源的 `LyricCache/<id>`。

## 接入新歌词格式

- **文件关联**。参考 `sdk/sidecar`。类型 `sidecar` 只声明相对后缀，如 `karaoke.lrc`。支持 lrc、ttml、yrc、txt 结尾。需要可解析该类型的歌词来源。无代码。
- **自定义解析器**。参考 `sdk/lined`。类型 `js-lyrics` 只可声明一到四个以 `.lyrics.json` 或 `.lyrics.txt` 结尾的复合后缀。依赖 `javascript`。自动读取同名 UTF-8 普通文件，最大 1 MiB。输入为 `{api:2, text:"文件文本"}`。输出为 `{lyric:"[00:00.00]夜行", translation:"[00:00.00]Night ride"}`。没有翻译时可以省略 `translation`。译文需要启用 `translation.sbp`。
- **已有导出**。网易云本地导出 JSON 用 `cloudmusic.sbp`，可能包含 `yrc`、`lrc`、`ytlrc` 和 `tlyric`。解析器与播放进程分开，不访问外部播放器或账号。

## Windows x64 可选宿主

旧版 Python 与 Node.js 脚本宿主已移除。使用 JavaScript 引擎运行 .sbp 中的轻量脚本。

启用 `effects.sbp` 后，在用户数据目录的 `effects` 放置 x64 单文件 `.vst3`，或含 `Contents/x86_64-win/同名.vst3` 的目录。设置中选择单个立体声效果器，下一次载入曲目时开始处理。只把插件二进制送入临时容器。依赖外部文件、授权服务或专有驱动的插件可能无法加载。同名 `.json` 可传参数 ID 到 0 至 1 归一化值的映射，例如 `{"0":0.5}`。按每块 512 帧立体声 f32 处理，超时则旁路。当下不提供编辑器、效果链和延迟补偿。

## 开发原生扩展

[官方仓库](https://github.com/ZUENS2020/SideB-Official-Plugins) 独立构建原生工作进程。播放器验证随发行版登记的清单摘要或官方 Ed25519 签名，并校验当前平台与每个文件的摘要。发布到市场不会自动获取原生执行权限。第三方扩展请优先使用 JS 或声明式关联包。原生进程具有当前用户权限。

| 类型 | 交互 |
| --- | --- |
| decoder | `probe <path>` 返回 JSON 元数据。声明 `probe_batch` 时 `probe-batch` 从标准输入接收最多 64 个路径，按顺序返回元数据或 null。 `art <path>` 返回原始图片。 `decode <path> <毫秒>` 返回 SBA2、u32 小端采样率、u16 小端声道数和交错 f32 小端 PCM |
| lyrics | `load <path> [手动选择路径]` 从标准输入读取 `Lookup {title, artist, directory}`，返回 `lyric_api::Bundle`，支持嵌入式或同名歌词 |
| translation | `align <path>` 从标准输入读 Bundle，返回 `lyric_api::Sheet` |

Rust 接口见 crates/lyric-api、crates/media-api。crates/lyric-format 提供可选的歌词解析器。使用 node sdk/debug.cjs sdk/artist input.json 调试自己编写的可信脚本，调试工具不具备播放器沙箱。

## 许可

本仓库的原创代码采用 [GNU AGPL v3.0 only](https://github.com/ZUENS2020/SideB-SDK/blob/main/LICENSE)。第三方组件、素材及索引指向的外部项目保留各自许可。
