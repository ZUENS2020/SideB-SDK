// Bundled by pack.py only when the provider requests it.
// rows[0] is the first unsent item. cursorAt(n) resumes after n returned rows.
function sideBPage(input, rows, { more = false, cursorAt } = {}) {
    const budget = input.replyBytes ?? 8192;
    const limit = Math.min(input.limit ?? 64, 64, rows.length);
    // Boa has no platform TextEncoder. Count actual serialized UTF-8 including
    // quotes, backslashes and escaped control characters without extra buffers.
    function bytes(text) {
        let n = 0;
        for (let i = 0; i < text.length; i++) {
            const c = text.codePointAt(i);
            n += c <= 0x7f ? 1 : c <= 0x7ff ? 2 : c <= 0xffff ? 3 : 4;
            if (c > 0xffff) i++;
        }
        return n;
    }
    if (!limit) {
        if (more) throw new Error("A non-final page needs at least one row");
        return {rows: []};
    }
    let used = 0;
    let count = 0;
    const sizes = [];
    while (count < limit) {
        const size = bytes(JSON.stringify(rows[count]));
        if (used + size > budget) break;
        sizes.push(size);
        used += size;
        count++;
    }
    while (count) {
        const page = {rows: []};
        if (more || count < rows.length) {
            if (cursorAt) {
                const cursor = cursorAt(count);
                if (typeof cursor !== "string" || !cursor || bytes(cursor) > 512)
                    throw new Error("Invalid nextCursor");
                page.nextCursor = cursor;
            } else {
                page.more = true;
            }
        }
        if (bytes(JSON.stringify(page)) + used + count - 1 <= budget) {
            page.rows = rows.slice(0, count);
            return page;
        }
        used -= sizes[--count];
    }
    // Give the author an actionable field name without recording any value.
    let largest = "row", max = 0;
    for (const key of Object.keys(rows[0])) {
        const n = bytes(JSON.stringify(rows[0][key]) ?? "");
        if (n > max) { largest = key; max = n; }
    }
    throw new Error("Row exceeds " + budget + " bytes including pagination. Check " + largest);
}
