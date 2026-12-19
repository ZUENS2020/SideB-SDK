// @sideb/music-page
// Public samples from https://github.com/mdn/webaudio-examples
const tracks = [
    {key: "outfoxing", title: "Outfoxing", file: "audio-basics/outfoxing.mp3"},
    {key: "viper", title: "Viper", file: "audio-analyser/viper.mp3"}
];
const {op, target} = input;
if (op === "account") return {account: "public", title: "MDN"};
if (op === "list") {
    if (target === "albums") return {rows: [{type:"folder", key:"samples", title:"Web Audio"}]};
    const entries = target === "samples" ? tracks : target === "picks" ? tracks.slice(1) : [];
    const rows = entries.slice(input.offset || 0).map(({key, title}) => ({type:"track", key, title, detail:"MDN"}));
    return sideBPage(input, rows);
}
if (op === "resolve") {
    const song = tracks.find(t => t.key === target);
    if (song) return {stream:"https://mdn.github.io/webaudio-examples/" + song.file};
}
return {error:"Unknown item or operation"};
