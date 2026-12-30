// Run in a JavaScript engine with the matching Unicode property tables.
// Independent of the HIA source, build tools and receipts.
const classify = (cp) => {
    if (cp >= 0xd800 && cp <= 0xdfff) return 16
    const point = String.fromCodePoint(cp)
    if (cp === 0x22 || cp === 0x5c) return 15
    if (cp === 0x20) return 0
    return /[\p{C}\p{Z}\p{Grapheme_Extend}]/u.test(point) ? 15 : 0
}

function intervals() {
    const groups = []
    let from = -1
    for (let cp = 0; cp <= 0x110000; ++cp) {
        const escaped = cp !== 0x110000 && classify(cp) === 15
        if (escaped && from === -1) from = cp
        if (!escaped && from !== -1) {
            groups.push([from, cp - 1])
            from = -1
        }
    }
    return groups
}

console.log(JSON.stringify(intervals()))
