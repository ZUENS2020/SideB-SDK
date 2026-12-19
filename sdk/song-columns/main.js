// The host pins the selection for this panel. Opening another song or
// refreshing the library cannot turn the panel into a different selection.
const track = input.track;
if (!track) return { title: "曲目信息", summary: "先选择一首歌" };
const rows = [
    { label: "专辑", value: Array.from(track.album).slice(0, 100).join("") || "—" },
    { label: "播放次数", value: String(track.plays) }
];
if (input.line) {
    const { index, start, end } = input.line;
    rows.push({ label: "第 " + (index + 1) + " 行", value: start.toFixed(2) + " – " + end.toFixed(2) + " 秒" });
}
return {
    title: Array.from(track.title).slice(0, 64).join(""),
    summary: Array.from(track.artist).slice(0, 100).join(""),
    rows, actions: [{ kind: "close", label: "完成" }]
};
