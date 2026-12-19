const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const helper = fs.readFileSync(path.join(__dirname, "music-page.js"), "utf8");
const page = new Function('"use strict";\n' + helper + '\nreturn sideBPage;')();
const rows = Array.from({length: 64}, (_, i) => ({
    type: "track", key: String(i), title: '雨と風🎧\n"夜"\\'.repeat(9), detail: "含有转义字符"
}));
for (const replyBytes of [undefined, 8192, 65536]) {
    const result = [];
    const budget = replyBytes ?? 8192;
    while (result.length < rows.length) {
        const cursorAt = n => String(result.length + n) + "好".repeat(158);
        const p = page({limit: 64, replyBytes}, rows.slice(result.length), {cursorAt});
        assert.ok(Buffer.byteLength(JSON.stringify(p)) <= budget);
        assert.ok(p.rows.length);
        if (budget === 65536) assert.equal(p.rows.length, 64);
        if (p.nextCursor) assert.equal(p.nextCursor, cursorAt(p.rows.length));
        else assert.equal(result.length + p.rows.length, rows.length);
        result.push(...p.rows);
    }
    assert.deepEqual(result, rows);
}
assert.deepEqual(page({}, []), {rows: []});
assert.throws(() => page({}, [], {more:true}), /non-final/);
assert.throws(() => page({}, rows, {cursorAt: () => "界".repeat(171)}), /nextCursor/);
assert.throws(() => page({}, [{key:"1", title:"x".repeat(9000)}]), /title/);
const exact = Buffer.byteLength(JSON.stringify({rows:rows.slice(0,2)}));
assert.equal(page({replyBytes:exact}, rows.slice(0,2)).rows.length, 2);
assert.equal(page({replyBytes:exact-1}, rows.slice(0,2)).rows.length, 1);
assert.equal(page({limit: 1}, rows).more, true);
console.log("UTF-8 pagination passed at both limits");
