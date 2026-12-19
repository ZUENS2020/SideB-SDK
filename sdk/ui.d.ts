import type {Track, EventName} from "./index";
export type PlacementTarget = "home" | "sidebar" | "track" | "player" | "settings"
    | "selection" | "album" | "playlist" | "cache";
export type PageTarget = "page-home" | "page-library" | "page-songs" | "page-albums"
    | "page-artists" | "page-recent" | "page-album" | "page-source";
type Layout<Region extends string> = {
    order: (Region|"custom")[]; heading?:string; blocks?:Block[]; append?: false;
} | ({ append:true; order:["custom"]; blocks:Block[]; heading?:never } &
    ({ before?:string; after?:never } | { before?:never; after?:string }));
export type Placement = {id:string; title:string} & (
    {target:PlacementTarget;layout?:never}
    | {target:"page-home";layout:Layout<"featured"|"recent">}
    | {target:Exclude<PageTarget,"page-home">; layout:Layout<"content">}
);
export type LiveBinding = "title" | "artist" | "album" | "playing" | "elapsed"
    | "remaining" | "volume" | "lyric" | "translation";
export type LocalAction = "previous" | "toggle" | "next" | "mute" | "listen" | "queue"
    | "like-now" | "mode";
export type CommandSurface = "track" | "library" | "mini" | "player" | "sidebar"
    | "queue" | "lyrics" | "double-click";
export type ColumnField = "format" | "plays" | "number" | "lyrics" | "favorite";
export type Column = {field:ColumnField; title:string; badge?:boolean} &
    ({before?:ColumnField; after?:never} | {after?:ColumnField; before?:never});
export type NativeAction = LocalAction | "volume-up" | "volume-down" | "mini" | "lyrics"
    | "translation" | "full" | "stop" | "home" | "songs" | "albums" | "artists"
    | "recent" | "favorites" | "settings" | "plugins";
export interface Command {
    id: string; title: string; action: NativeAction | `widget:${string}`;
    when?: "track" | "selection" | "playing" | "paused" | "";
    surfaces?: CommandSurface[]; shortcut?: string;
}
export interface Contributions {
    declarative?: boolean; commands?: Command[]; columns?: Column[];
    depends?: Record<string, string>; conflicts?: Record<string, string>;
    placements?: Placement[]; appearance?: Appearance;
}
export type ControlEvent = `event:${string}`;
interface Cell {
    col:number; row:number; span:number; label?:string; value?:string; bind?:LiveBinding;
}
type Display = Cell & {kind:"text"|"metric"|"volume"|"progress"|"art"};
export type SlotBlock = Display | (Cell & {kind:"button"; action:LocalAction|`command:${string}`});
export type Block = SlotBlock
    | (Cell & {kind:"button"|"switch"|"slider"|"input"; action:ControlEvent})
    | (Cell & {kind:"menu"; action:ControlEvent; options:string[]});
export type SidebarIcon = "grid"|"folder"|"music"|"album"|"artist"|"list"|"heart"|"star"|"time"|"lyrics"|"plugin";
export type SidebarRoute = "home"|"recent"|"artists"|"albums"|"songs"|"favorites"|"history"|"frequent"|"cache"|`widget:${string}`;
export interface Navigation {
    order: ("library"|"online"|"folders"|"lists"|"extensions")[];
    items: ({key:SidebarRoute; title?:string; icon?:SidebarIcon} | {key:"group"; title:string})[];
}
export interface Appearance {
    navigation?: Navigation;
    accent?:number; sidebar?:number; canvas?:number; sidebar_width?:number;
    tile_width?:number; radius?:number; heading?:string;
    style?: {
        font?:string; gap?:number; shadow?:number; duration?:number;
        material?:"glass"|"solid"|"tint"; motion?:"spring"|"slide"|"fade"|"none";
        slots?:Partial<Record<"cover"|"lyrics"|"dock",SlotBlock[]>>;
    };
}
export type Choice = {label:string} & (
    {kind:LocalAction|"close"|"mini"|"full"} |
    {kind:"search"|"source-list";value:string} |
    {kind:"navigate";value:"songs"|"artists"|"home"|"albums"|"plugins"|"settings"
        |"eq"|"display"|"playback"|"favorites"|"recent"});
export interface Panel<State=unknown> {
    title?:string; summary?:string; badge?:string; page?:boolean; blocks?:Block[];
    actions?:Choice[]; rows?:{label:string;value:string}[]; state?:State; reactive?:boolean;
}
export interface UiInput<State=unknown> {
    api:2; event:EventName; page:number; target?:PlacementTarget|PageTarget; sourceKey?:string; id?:string;
    state?:State; trigger?:EventName; control?:string; value?:string;
    line?: {index:number; start:number; end:number};
    track:(Track & {plays:number;favorite:boolean})|null;
    playback:{playing:boolean;position:number;volume:number;speed:number};
    queue:{count:number;index:number}; library:{tracks:number;playlists:number};
    lyrics:{count:number;timed:boolean;bilingual:boolean};
    selection?:{count:number;tracks:Pick<Track,"artist"|"title"|"album">[]};
    group?:{name:string;count:number}; cache?:{count:number};
}
