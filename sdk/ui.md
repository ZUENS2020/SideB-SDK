# 在 Side B 原页面中定制界面

基础布局适用于 API 2，2.0.9 起。只需追加控件时，直接看 [2.1 的组合与命令](composition.md)。使用 [类型定义](ui.d.ts) 和 [完整示例](native-panel/plugin.json)。从 SDK 根目录运行 `python sdk/pack.py sdk/native-panel native-panel.sbp`，在隔离配置中安装并启用 JavaScript 引擎和示例插件。

## 修改首页

在 `placements` 中声明下列对象。启用后原首页直接显示播放信息，接着是最近添加，最后是为你精选。删除 order 中的 featured 就会隐藏精选。不会新增侧栏按钮，也不会打开浮层。

```json
{
  "target":"page-home", "id":"start", "title":"首页布局",
  "layout":{
    "heading":"我的主页",
    "order":["custom","recent","featured"],
    "blocks":[
      {"kind":"metric","col":0,"row":0,"span":8,"bind":"title","label":"正在播放"},
      {"kind":"progress","col":8,"row":0,"span":4,"label":"进度"}
    ]
  }
}
```

| 目标 | 可排列区域 |
|---|---|
| page-home | featured、recent、custom |
| page-library | 通用曲库模板，content、custom |
| page-recent、page-artists、page-albums、page-album、page-songs | 分别覆盖最近添加、艺人、专辑、专辑详情和歌曲列表。可排 content、custom |
| page-source | 来源页的 content、custom。来源插件只能改自己的账号页面 |

区域不能重复。未声明 `append` 且 order 中只有 custom 时隐藏原内容区。窗口控制、系统导航和授权流程保留在宿主。每个目标只能声明一次。特定页面优先于通用曲库模板，来源自己的布局优先于通用来源布局，同级由用户在插件设置里选择优先项，未指定时按稳定顺序选取。追加布局不会取得页面标题或主区域顺序。每次只挂载当前浏览页的模型。

## 控件与交互

每行 12 列，col 和 row 从零开始，span 为 1 到 12。一个区域至多 48 个控件，不允许重叠。首页最多 20 行，其他内嵌区域最多 2 行。

- text、metric、art、progress、volume 由宿主更新。文本可绑定 title、artist、album、playing、elapsed、remaining、volume、lyric、translation。
- button 可触发 toggle、next、previous、like-now、mode、listen、queue、mute。只有点击才能发起动作。
- input 按回车提交，menu 设置 options，slider 拖动结束后提交 0 到 100，switch 提交 true 或 false。事件值使用字符串。为这些控件或按钮指定 action 为 `event:名称`。
- 首次显示读清单，不调用脚本。交互时 `input.event` 为 ui.input，脚本收到 id、target、control、value 和上一次的 state，可返回新的 blocks 和不超过 2048 字节的 state。回复上限 8192 字节。离开页面或更新所属插件后旧回复失效。其他插件的热更新保留当前组件的状态。示例见 [main.js](native-panel/main.js)。
- 音乐来源同时实现 UI 和音乐协议时，应先分流 ui.input，再处理音乐操作。UI 事件不携带授权 Cookie，不能直接联网。

## 替换播放组件

js-ui 的 appearance.style.slots 可设置 dock、cover 和 lyrics。每个插槽使用相同网格。播放栏限一行且必须保留 toggle，封面和歌词最多六行。插槽只允许展示控件和原生按钮。播放与歌词时钟直接驱动绑定，不向脚本逐帧发送事件。

appearance.style 可选字体 font、间距 gap（0–24）、面板阴影 shadow（0–40）、材质 material（glass、tint、solid）、入场 motion（spring、slide、fade、none）和 duration（0–600 毫秒）。2.1 按单个属性合并外观，播放栏、封面和歌词插槽分别选取提供者。用户关闭动效后跳过入场动画。

## 热更新

通过安装器或开发测试程序完整替换包，重新启用。监听器合并短时间内的文件变更，并重新校验清单和文件摘要。直接改安装目录的脚本会导致摘要不匹配。停用插件即可恢复内置布局。不要订阅不需要的 hooks，后台事件会唤起脚本。

旧的 home、sidebar 等入口用于独立面板。修改原页面请使用上面的 page-* 目标。

## 左侧目录

在 js-ui 的 appearance.navigation 中配置原侧栏。仅定制侧栏时可省略 placements。示例见 [页面布局示例](native-panel/plugin.json)。

```json
{
  "order": ["library", "lists", "online", "folders", "extensions"],
  "items": [
    {"key":"home","title":"探索"},
    {"key":"group","title":"我的音乐"},
    {"key":"favorites","title":"我的收藏","icon":"heart"},
    {"key":"songs"},
    {"key":"history"}
  ]
}
```

order 从上到下排列资料库、本地歌单、已挂载的来源、本地文件夹和扩展。省略分区会隐藏该分区。items 最多 32 项，其中 home 是固定在搜索框下方的入口，其他项按顺序显示在 library。分组标题用 group。也可以用 widget:入口ID 引用同一插件声明的 sidebar 入口。可选图标与内置路由见 [类型定义](ui.d.ts)。搜索、窗口控制和设置始终可用。

第一份生效的 navigation 控制目录。插件更新时重新计算位置和文件拖放目标。禁用后恢复默认结构，隐藏和重排均不会删歌。
