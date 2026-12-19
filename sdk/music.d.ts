/** API 2 music source. One invocation computes a plan or maps its response. */
export type MountPoint = {key:string;title:string;icon?:import("./ui").SidebarIcon};
export type Vfs = {backend:"remote";roots:MountPoint[]}
    | {backend:"directory";roots:[MountPoint & {key:"root"}]};
export type Operation = "login" | "poll" | "account" | "list" | "favorites" | "resolve"
    | "favorite" | "create" | "rename" | "delete" | "add" | "remove" | "subscribe";
export type MusicNetwork = Record<"auth" | "catalog" | "write" | "media", string[]>;
export type MusicFeature = "http.domain" | "http.method" | "http.json" | "http.text" | "stream.headers"
    | "http.steps" | "account.storage" | "list.cursor" | "stream.quality";
type Json = null | boolean | number | string | Json[] | {[key: string]: Json};
export type MusicHttp = {
    path: string;
    domain?: string;
    method?: string;
    headers?: Record<string, string>;
    responseType?: "json" | "text" | "empty";
} & ({body?: string; json?: never} | {json: Json; body?: never});
export type MusicStream = string | {url: string; headers?: Record<string,string>};
export interface MusicProviderInput {
    features?: readonly MusicFeature[];
    /** Reply limit for this call, including JSON escaping and UTF-8 encoding. */
    replyBytes?: number;
    /** Present on successful HTTP responses, including when response is null. */
    status?: number;
    step?: number;
    state?: Json;
    quality?: string;
    storage?: Record<string, Json>;
    cursor?: string | null;
    limit?: number;
    api: 2;
    protocol: 1;
    op: Operation;
    account: string;
    target: string;
    value: string | boolean | string[] | null;
    offset: number;
    time: number;
    /** Host identity supplied on every request. Random local installation ID scoped to plugin and API host. */
    client?: {name:string; version:string; os:string; installation:string; requestId:string};
    response?: unknown;
}
export interface SourceNode {
    key: string;
    type: "folder" | "track" | "playlist";
    title: string;
    detail?: string;
    actions?: Operation[];
    section?: boolean;
    icon?: import("./ui").SidebarIcon;
    album?: string;
    seconds?: number;
}
export interface MusicQuality {id: string; title: string}
export type MusicProviderReply =
    | {http: MusicHttp; state?: Json}
    | {error: string}
    | (MusicResult & {store?: Record<string,Json>});
type MusicResult =
    | {qr: string; challenge: string}
    | {waiting: true; scanned?: boolean}
    | {expired: true}
    | {authorized: true}
    | {account: string; title: string; storage?: boolean; qualities?: MusicQuality[]}
    | {rows: SourceNode[]; more?: boolean; nextCursor?: string | null}
    | {redirect: string}
    | {liked: string[]}
    | {stream: MusicStream}
    | {applied: true};

