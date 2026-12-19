# Music Provider · API 2

Use `kind: "provider"` and `requires: ["javascript"]`. This is separate from the lyrics-only `js-provider`. The first implementation targets Side B 2.0.9. See [wire types](music.d.ts) and the [schema](manifest-v2.schema.json).

```json
{
  "api": 2, "kind": "provider", "id": "example-stream",
  "name": "Example", "description": "Example music source", "version": "1.0.0",
  "compatibility": {"host": ">=2.0.9"},
  "requires": ["javascript"], "domains": ["music.example.org", "media.example.org"],
  "provider": {"protocol": 1, "auth": "qr", "actions": ["favorite"]}
}
```

Package plugin.json and main.js with `python sdk/pack.py path/to/plugin example.sbp`. The host launches the JS engine on demand. The script body receives `input` and returns JSON synchronously. Each invocation is independent. Use `input.replyBytes ?? 8192` for the maximum UTF-8 JSON response. A session-capable engine with Side B 2.1 allows 65,536 bytes for a list operation. All other operations keep the smaller limit.

## Request lifecycle

Return a result directly or issue an HTTPS request. The second invocation receives the successful HTTP status in input.status and the decoded data in input.response. Check status presence, since an empty body returns null. Errors and redirects stop the request. The host never retries an uncertain write.

### Domain selection

Add the optional provider.network map to plugin.json to separate destinations. All four keys are required when present. Each array lists exact hosts in priority order, with the default first. The union must equal domains. Only auth needs a nonempty array. The first auth host must be granted to start a session. Empty groups disable HTTP for that role.

```json
{
  "domains": ["accounts.example.org", "catalog.example.org", "api.example.org", "cdn.example.org"],
  "provider": {
    "protocol": 1, "auth": "qr", "actions": ["rename"],
    "network": {
      "auth": ["accounts.example.org"],
      "catalog": ["catalog.example.org", "api.example.org"],
      "write": ["api.example.org"],
      "media": ["cdn.example.org"]
    }
  }
}
```

The host chooses auth for login, poll, account and QR links, catalog for list, favorites and resolve, write for mutations, and media for audio. API hosts require an exact match and a user grant. Media supports authorized subdomains. Omitting network keeps the original first-domain default, with media on subsequent domains. Login cookies are isolated per session and exact API host. They never follow a media URL.

### Request examples

```js
if (input.op === "rename") {
    if (input.status !== undefined) return {applied: true};
    if (!input.features?.includes("http.json")) return {error: "Update Side B"};
    return {http: {
        domain: "api.example.org",
        method: "PATCH",
        path: "/playlists/" + encodeURIComponent(input.target),
        json: {name: input.value},
        responseType: "empty"
    }};
}
```

- The default method is GET without a body and POST with one. Use body for URL-encoded form text or json for a JSON value. GET and HEAD cannot carry bodies. Reads accept GET, HEAD, POST and OPTIONS. Declared mutations also accept PUT, PATCH, DELETE and uppercase extension methods (up to 32 bytes). CONNECT and TRACE are unavailable.
- responseType defaults to json. Use text for UTF-8 or empty to discard a response. API responses are limited to 4 MiB.
- Both HTTP plans and media objects accept up to eight unique headers, with names up to 64 bytes and values up to 1024 bytes. The host owns Cookie, Host, Content-Type, connection and framing fields. Do not place secrets in error messages or labels.
- Detect available features via input.features before using new fields. Feature keys are http.method, http.json, http.domain, http.text and stream.headers. Existing string streams and form plans remain valid.

```js
// Return from resolve after obtaining the authorized URL.
return {stream: input.features?.includes("stream.headers")
    ? {url, headers: {Accept: "audio/mpeg"}}
    : url};
```

### Continuing a request

Check for `http.steps`. An operation starts at step 0. To permit another request after the response, include a non-null state in the plan. The next invocation receives that state, the most recent response and an incremented step. Up to four requests are allowed. Identical request plans are rejected. State is limited to 2048 serialized bytes and expires with the operation. For mutations perform any lookups first and write last.

```js
if (input.op === "resolve") {
    if (!input.step) return {http:{path:"/tracks/"+encodeURIComponent(input.target)}, state:"metadata"};
    if (input.state === "metadata") {
        const id = encodeURIComponent(input.response.asset);
        return {http:{path:"/assets/"+id+"?quality="+encodeURIComponent(input.quality || "auto")}};
    }
    return {stream: input.response.url};
}
```

### Per-account settings and audio quality

Declare these options in the account result. They require no manifest changes. Neither is required for existing providers.

```js
return {
    account: "demo", title: "Example",
    storage: true,
    qualities: [{id:"auto",title:"自动"},{id:"original",title:"原始"}]
};
```

- With `account.storage`, mounted operations receive input.storage. Include store in a final successful result to merge settings by key. For example, `{rows,store:{sort:"date",obsolete:null}}` writes sort and deletes obsolete. Use ASCII letters, digits, dots, hyphens or underscores in keys (1–128 bytes). The host allows 64 keys and 16 KiB on disk including the quality preference. Settings are local plaintext JSON scoped by plugin ID, primary auth domain and account. Never store credentials, session cookies, signed links or personal history. Settings survive disconnect. No files are created until a change is saved.
- With `stream.quality`, advertise up to 12 unique IDs and labels (20 characters maximum). The first item is the default. Two or more choices enable the native selector. The selected ID is input.quality. Resolve the next playback using that choice. Report an error if that quality is unavailable. The host does not transcode or interrupt the current track.

### Paging

With `list.cursor`, return `{rows,nextCursor:"opaque-token"}` or `{rows,more:true}`. The host uses the returned row count to advance offset and passes the token as input.cursor. Omit the token and more on the last page. Tokens are 1–512 bytes. Return up to input.limit rows (64) within the advertised byte budget. A non-final page must contain at least one row. Queue prefetch and navigation retain independent boundaries. Do not store cursors in account settings.

## Native navigation

Return direct entries from list(root). Set section:true on a folder to expand its playlist names into the sidebar immediately. A section title is a label, never an extra navigation step. The optional icon is heart, star, list or music. Account references are scoped by plugin and account. Scripts may request a form POST during login and poll only before mounting. The host keeps the HTTP session in memory.

## Operations

Every call receives `input.client` with Side B's real name, build version and operating system. The request ID changes on each call. The installation ID is a random local value stored under `ProviderIdentities` in the active profile, scoped to the plugin ID and API domain. It is shared across accounts of that provider, contains no hardware identifiers and cannot be used as proof of authorization. Use requestId to correlate a request with its response.

- `login` returns an HTTPS QR URL and an opaque challenge. The QR host must exactly match a declared domain with a separate user grant. The API and QR hosts may differ. Ports, user information and fragments are rejected. `poll` receives the challenge in target. Report waiting, scanned, expired, authorized or a terminal error. No embedded browser. `account` returns a stable account identifier and title. With auth none the host invokes account directly.
- `list` starts with target root. Use offset and more, or nextCursor when available. Older builds expect 15 rows per full page. A single redirect may resolve a logical collection to a service ID. IDs are opaque strings. Account and track keys use 1 to 128 ASCII letters, digits, dots, hyphens or underscores.
- `favorites` filters the supplied track IDs to the liked subset. `favorite` takes a boolean target state, never a toggle. This has no effect on Side B local favorites.
- `create` and `rename` take a name. `delete` targets a playlist. `add` and `remove` take a playlist key and a track ID as value. The current picker requests target pick. `subscribe` accepts a boolean. Successful mutations return applied true. Authorize only supported actions per node.
- `resolve` takes a track ID. Return a short-lived authorized media URL or an error. Do not substitute another recording.

This development revision keeps account sessions in memory. It has no credential import or automatic retry of uncertain writes. Host-only storage, offline reconciliation and future protocol changes are described in the player design document.

## VFS 挂载

可打包示例见[远端多根目录](remote-library/plugin.json)和[只读文件夹](directory/plugin.json)。远端示例只需允许 mdn.github.io。

API 2 的 provider.vfs 是可选的音乐虚拟文件系统。既有来源可继续动态发现目录。声明挂载后，侧栏直接读取 roots，连接时只打开第一个根，其余根等用户选中后调用 list。单个来源最多 16 个入口，key 必须唯一。每个账号独立保存浏览和播放引用。

```json
{
  "backend": "remote",
  "roots": [
    {"key":"favorites","title":"我喜欢的音乐","icon":"heart"},
    {"key":"albums","title":"云端专辑","icon":"album"}
  ]
}
```

- remote 继续使用账号、授权域名和 HTTPS 请求协议。插件用 list 把目录转换成 folder、playlist、track 节点，用 resolve 把曲目标识解析为音频流。支持 PROPFIND 和 text 响应。业务写入仍受 actions 及用户操作约束。
- directory 见 [只读目录示例](directory/plugin.json)。在系统选择器中选择本地文件夹、系统已挂载的网络盘或同步目录。只允许一个 root，auth 为 none，actions 为空，不声明 domains 或 network。插件包沿用 provider 的 JavaScript 依赖，浏览和播放走宿主，无需唤起脚本。
- 每页最多 64 项。目录后端只枚举打开的一级目录，以相对独立的标识引用原生支持的音频。单目录和会话内累计句柄上限均为十万项。不会导入本地曲库，不向脚本提供原始路径。断开、更新或停用后须重新选目录。
- 这是应用内的音乐目录协议。它不提供系统盘符、通用文件写入、任意脚本文件读取或绕过网络授权的通道。

## Paginating a music source

Put the directive in the **first line** of a provider's `main.js`. The SDK packer and debugger include [the helper](music-page.js) only for that script. The installed package stays self-contained.

```js
// @sideb/music-page
if (input.op === "list") {
    // A local example has the entire array. A server page starts at input.offset already.
    const rows = allRows.slice(input.offset);
    return sideBPage(input, rows);
}
```

Check for `list.cursor` in `input.features` before using the continuation fields. The helper accounts for string escaping, separators, the envelope and the cursor. It never cuts a title or a token in half. For server data, pass only the remaining rows and optionally `{more: hasAnotherPage, cursorAt: count => tokenAfter(count)}`. The callback must resume after exactly the emitted rows. An end-of-page token cannot replace an intermediate offset. A single oversized row raises a field-specific error without copying the field value into diagnostics.

The [remote library example](remote-library/main.js) exercises the build path. Run `node sdk/test_page.cjs` to verify the 8 KiB and 64 KiB paths.

For a host-managed directory source in 2.1, declare `declarative: true`, `auth: "none"`, one root named `root`, the `directory` backend, empty domain lists, and no script, actions or JavaScript requirement. Only the user selects the underlying folder.
