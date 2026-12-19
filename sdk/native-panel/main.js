// Native bindings work before the first script invocation.
if (input.event !== "ui.input" || input.control !== "detail") return {};
const expanded = input.value === "true";
const blocks = [
    {kind:"metric", col:0, row:0, span:5, label:"正在播放", bind:"title"},
    {kind:"text", col:5, row:0, span:4, label:"艺人", bind:"artist"},
    {kind:"switch", col:9, row:0, span:3, action:"event:detail", label:"详细信息", value:input.value}
];
if (expanded) blocks.push(
    {kind:"text", col:0, row:1, span:5, label:"当前专辑", bind:"album"},
    {kind:"progress", col:5, row:1, span:7, label:"播放进度"}
);
return {blocks};
