export interface Track { title:string; artist:string; album:string; seconds:number }
export type EventName = 'ui.open'|'app.ready'|'library.changed'|'track.changed'|'playback.play'|'playback.pause'|'playback.seek'|'queue.changed'|'lyrics.loaded'|'page.changed';
export interface ProviderInput { api:1; track:Track; response?:string }
export interface ProviderReply { request?:{domain:string;path:string}; lyric?:string; translation?:string; missing?:boolean }
export interface Block { kind:'metric'|'text'|'volume'|'progress'; col:number; row:number; span:number; label?:string; value?:string }
export interface Panel { title?:string; badge?:string; page?:boolean; blocks?:Block[] }
