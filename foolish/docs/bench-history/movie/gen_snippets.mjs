// Extracts every code line and every data-format fact the movie shows from git history
// (read only) into snippets.js. Nothing in a code panel is typed by hand.
// Usage: node gen_snippets.mjs [--print]   (run anywhere inside the repo)
// A source is { c: commit, p: path, r: [[from, to], ...] } (line ranges of a blob), or
// { c, p, d: parentCommit, re: /regex/ } for the changed lines of `git diff -U0 d c`
// (removed lines when side is "rem", added lines when side is "add") that match re.
import { execFileSync } from "node:child_process";
import { writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const git = (...a) => execFileSync("git", a, { cwd: here, encoding: "utf8", maxBuffer: 1 << 28 });
const blob = (c, p) => (c === "HEAD" ? git("show", `HEAD:foolish/docs/bench-history/${p}`) : git("show", `${c}:${p}`)).split("\n");
const ranges = s => { const L = blob(s.c, s.p), o = []; for (const [a, b] of s.r) for (let n = a; n <= b; n++) o.push([n, L[n - 1], s.p]); return o; };
function diffLines(s, side) {
    const pa = s.pa ?? s.p;
    const d = git("diff", "-U0", "--no-color", `${s.d}:${pa}`, `${s.c}:${s.p}`).split("\n");
    let ro = 0, no = 0;
    const out = [];
    for (const l of d) {
        const m = /^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/.exec(l);
        if (m) { ro = +m[1]; no = +m[2]; continue; }
        if (l.startsWith("-") && !l.startsWith("---")) { if (side === "rem" && s.re.test(l.slice(1))) out.push([ro, l.slice(1), pa]); ro++; }
        else if (l.startsWith("+") && !l.startsWith("+++")) { if (side === "add" && s.re.test(l.slice(1))) out.push([no, l.slice(1), s.p]); no++; }
    }
    return out;
}
const patchLines = (p, side) => blob("HEAD", p).map((t, i) => [i + 1, t]).filter(x => x[1].startsWith(side === "rem" ? "-" : "+") && !/^(---|\+\+\+)/.test(x[1])).map(x => [x[0], x[1].slice(1), p]);
const take = (srcs, side) => srcs.flatMap(s => s.r ? ranges(s) : s.patch ? patchLines(s.p, side).filter(x => s.re.test(x[1])) : diffLines(s, side));

const R = "supabase/functions/_shared/";
const SPECS = [
    { id: "M-6", rem: [], add: [{ c: "e4245f12e", p: "textVersion/network/server.ts", r: [[1254, 1254], [1256, 1256], [1259, 1262], [1297, 1297]] }], label: "e4245f12e", pr: "the 1 s push timer" },
    { id: "M-5fix", rem: [{ c: "e4245f12e", p: "textVersion/network/server.ts", r: [[1254, 1254], [1256, 1256], [1260, 1261]] }],
      add: [{ c: "956918be2", p: R + "utils.ts", r: [[269, 270], [273, 275]] }], label: "956918be2" },
    { id: "M-4", rem: [{ c: "30a38591b^", p: R + "actions/attack.ts", r: [[103, 103]] }],
      add: [{ c: "30a38591b", p: R + "common_utils.ts", r: [[39, 41], [45, 45], [54, 56]] }, { c: "30a38591b", p: R + "actions/attack.ts", r: [[103, 103]] }], label: "30a38591b" },
    { id: "M-3", rem: [{ c: "30a38591b", p: R + "utils.ts", r: [[24, 24], [29, 31]] }],
      add: [{ c: "8ca788b16", p: R + "utils.ts", r: [[36, 37], [47, 49]] }], label: "5ebe11c8c" },
    { id: "M-2", rem: [{ c: "8ca788b16", p: R + "utils.ts", r: [[237, 237], [243, 243]] }],
      add: [{ c: "53955c78e", p: R + "utils.ts", r: [[226, 226], [230, 230], [237, 242]] }], label: "53955c78e" },
    { id: "M-1", rem: [{ c: "53955c78e", p: R + "auth.ts", r: [[43, 46]] }],
      add: [{ c: "9270d6361", p: R + "auth.ts", r: [[43, 47]] }], label: "55887cf33" },
    { id: "M0", rem: [{ c: "2a2ec5974", d: "9270d6361", pa: "supabase/seed.sql", p: "server/impls/supabase/seed.sql", re: /^  (state|logs_packed) TEXT/ }],
      add: [{ c: "2a2ec5974", d: "9270d6361", pa: "supabase/seed.sql", p: "server/impls/supabase/seed.sql", re: /^  (state|roster|logs_packed) BYTEA/ }], label: "2a2ec5974" },
    { id: "M1", rem: [{ c: "ae2f7d603", d: "ae2f7d603^", p: "server/impls/supabase/seed.sql", re: /^  updated_at TIMESTAMP DEFAULT NOW\(\)$/ }],
      add: [{ c: "ae2f7d603", d: "ae2f7d603^", p: "server/impls/supabase/seed.sql", re: /^  (updated_at TIMESTAMP DEFAULT NOW\(\),|last_commit_at TIMESTAMPTZ|  BEFORE INSERT OR UPDATE ON games|CREATE TRIGGER games_stamp_last_commit)/ }], label: "ae2f7d603 (#176)" },
    { id: "M2fix", rem: [{ patch: 1, c: "HEAD", p: "scripts/patches/M2fix-throttle.patch", re: /Throttling/ }],
      add: [{ patch: 1, c: "HEAD", p: "scripts/patches/M2fix-throttle.patch", re: /Throttling/ }], label: "bench patch", file: "c_base/ops/cbase.yaml" },
    { id: "M3", rem: [{ c: "bea9d1976", p: "c_base/src/store/store_dynamo.c", r: [[9, 11]] }],
      add: [{ c: "63d24ea39", p: "c_base/src/store/store_dynamo.c", r: [[819, 825]] }], label: "#372" },
    { id: "M4", rem: [], add: [{ c: "cef6bcb3b", p: "c_base/providers/local/src/store/store_sqlite.c", r: [[338, 343], [347, 347]] }], label: "#391" },
    { id: "M5", rem: [], add: [{ c: "439020093", p: "foolish/server/src/store/journal.c", r: [[956, 967]] }], label: "#395" },
    { id: "M6", rem: [{ c: "439020093", p: "c_base/core/src/config.h", r: [[74, 74]] }, { c: "439020093", p: "foolish/server/src/store/journal.c", r: [[114, 114]] }],
      add: [{ c: "9c5057b64", p: "c_base/core/src/config.h", r: [[78, 78]] }, { c: "9c5057b64", p: "foolish/server/src/store/journal.c", r: [[120, 120]] }], label: "#412 #413" },
    { id: "M7", rem: [{ c: "8811cc1ae", d: "8811cc1ae^", p: "foolish/server/src/app/fanout.c", re: /rt_publish_view/ }],
      add: [{ c: "8811cc1ae", d: "8811cc1ae^", p: "foolish/server/src/app/fanout.c", re: /view_unheard\) \{|No view when|rt_publish_view/ }], label: "#509 8811cc1ae" },
];

// Table columns read from the CREATE TABLE statements at a commit.
function cols(c, p, table) {
    const t = blob(c, p).join("\n");
    const m = new RegExp(`CREATE TABLE (?:IF NOT EXISTS )?(?:public\\.)?"?${table}"? \\(([\\s\\S]*?)\\n\\);`).exec(t);
    if (!m) throw new Error(`no table ${table} at ${c}:${p}`);
    return m[1].split("\n").map(l => l.replace(/--.*$/, "").trim().replace(/,$/, "")).filter(l => /^[a-z_]+\s+[A-Za-z]/.test(l) && !/^(PRIMARY|UNIQUE|CONSTRAINT|FOREIGN)/i.test(l))
        .map(l => { const [n, ...r] = l.split(/\s+/); return [n, r[0].replace(/\(.*$/, "")]; });
}
const FORMATS = {
    "M-5fix": { games: cols("956918be2", "supabase/seed.sql", "games"), at: "956918be2:supabase/seed.sql" },
    "M-4": { games: cols("30a38591b", "supabase/seed.sql", "games"), at: "30a38591b:supabase/seed.sql", locks: cols("30a38591b", "supabase/seed.sql", "game_locks") },
    "M-3": { games: cols("8ca788b16", "supabase/seed.sql", "games"), at: "8ca788b16:supabase/seed.sql" },
    "M-1": { games: cols("9270d6361", "supabase/seed.sql", "games"), at: "9270d6361:supabase/seed.sql" },
    "M0": { games: cols("2a2ec5974", "server/impls/supabase/seed.sql", "games"), at: "2a2ec5974:server/impls/supabase/seed.sql" },
    "M4": { games: cols("cef6bcb3b", "foolish/server/sql/schema.sql", "games"), at: "cef6bcb3b:foolish/server/sql/schema.sql" },
};
// The DynamoDB item_game attribute names, in write order.
const itemAttrs = (c, from) => [...blob(c, "c_base/src/json_surface.c").slice(from, from + 17).join("\n").matchAll(/av_([a-z]+)\(w, "([a-z_]+)"/g)].map(m => [m[2], m[1]]);
FORMATS["M3"] = { attrs: itemAttrs("63d24ea39", 1219), at: "63d24ea39:c_base/src/json_surface.c item_game()" };
FORMATS["M2fix"] = { attrs: itemAttrs("bea9d1976", 897), at: "bea9d1976:c_base/src/json_surface.c item_game()" };
// The journal header lines: field sizes are the comment's own words.
FORMATS["M5"] = { text: blob("439020093", "foolish/server/src/store/journal.h").slice(39, 41).join("\n"), at: "439020093:foolish/server/src/store/journal.h" };
FORMATS["M6"] = { text: blob("9c5057b64", "foolish/server/src/store/journal.h").slice(40, 53).join("\n"), at: "9c5057b64:foolish/server/src/store/journal.h" };

const dedent = L => {
    const m = Math.min(...L.filter(x => x[1].trim()).map(x => x[1].match(/^ */)[0].length), 99);
    return L.map(([n, t, p]) => [n, (p.endsWith(".sql") ? t.replace(/\s*--.*$/, "") : t).slice(m === 99 ? 0 : m).replace(/\s+$/, ""), p]);
};
const OUT = {};
for (const s of SPECS) {
    const rem = dedent(take(s.rem, "rem")), add = dedent(take(s.add, "add"));
    OUT[s.id] = { rem, add, label: s.label, file: s.file ?? (add[0] ?? rem[0])[2], files: [...new Set([...rem, ...add].map(x => x[2]))] };
}
if (process.argv.includes("--print")) {
    for (const [k, v] of Object.entries(OUT)) {
        console.log(`\n=== ${k}  ${v.file} [${v.label}] files: ${v.files.join(", ")}`);
        v.rem.forEach(x => console.log(`- ${x[0]}: ${x[1]}`));
        v.add.forEach(x => console.log(`+ ${x[0]}: ${x[1]}`));
    }
    console.log(JSON.stringify(FORMATS, null, 1).slice(0, 4000));
} else {
    writeFileSync(join(here, "snippets.js"), "// Generated by gen_snippets.mjs from git history. Do not edit.\nconst SNIPPETS = " + JSON.stringify(OUT) + ";\nconst FORMATS = " + JSON.stringify(FORMATS) + ";\n");
    console.log("wrote snippets.js", Object.keys(OUT).length);
}
