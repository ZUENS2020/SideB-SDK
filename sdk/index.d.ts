export interface Track { title:string; artist:string; album:string; seconds:number }
export type EventName = 'ui.open'|'ui.input'|'ui.refresh'|'app.ready'|'library.changed'|'track.changed'|'playback.play'|'playback.pause'|'playback.seek'|'queue.changed'|'lyrics.loaded'|'page.changed';
export interface ProviderInput { api:2; protocol:2; sourceId:string; operation:"lyrics.fetch"|"lyrics.refresh"; grants:string[]; track:Track; state?:unknown; response?:string|null }
export interface ProviderReply { sequence?:boolean; state?:unknown; request?:{domain:string;path:string}; lyric?:string; translation?:string; missing?:boolean }
export * from "./ui";
export type { MountPoint, Vfs, MusicProviderInput, MusicProviderReply, SourceNode, MusicNetwork, MusicFeature, MusicHttp, MusicStream, MusicQuality } from "./music";
