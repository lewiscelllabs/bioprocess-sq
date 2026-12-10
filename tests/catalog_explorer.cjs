"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const {performance} = require("node:perf_hooks");
const {makeSearch, makeExplorerSearch, matches} = require("../explorer/explorer");
const file = process.argv[2] || "explorer/index.html";
const html = fs.readFileSync(file, "utf8");
const index = JSON.parse(html.split('type="application/json">')[1].split("</script>")[0]);
const search = makeSearch(index);

const cases = [
    ["exact ID", "sq-0001", "SQ-0001"],
    ["exact child ID", "sqi-0134", "SQ-0130"],
    ["plain language", "Can I predict when glucose will run out in a fed-batch culture?", "SQ-0130"],
    ["paraphrase with curated synonyms", "Anticipate sugar exhaustion", "SQ-0130"],
    ["acronym", "peak VCD", "SQ-0001"],
    ["child text", "glucose through day 5 and follow-up to day 10", "SQ-0130"],
];
let hits = 0;
for (const [name, query, expected] of cases) {
    const results = search(query).slice(0, 5).map(({sq}) => sq.id);
    hits += Number(results.includes(expected));
    console.log(name, results.join(", "));
}
console.log("Mean Recall@5 on six targeted examples:", hits / cases.length);
assert.equal(hits, cases.length);
assert.deepEqual(search("sq-0001").map(({sq}) => sq.id), ["SQ-0001"]);
assert.deepEqual(search("sqi-0134").map(({sq}) => sq.id), ["SQ-0130"]);
assert(search(cases[5][1])[0].evidence.some(item => item.child === "SQI-0134"));
assert.equal(search("").length, index.counts.questions);
assert.deepEqual(search("zzzxxyy"), []);
const multi = index.questions.find(sq => sq.domain_ids.length > 1);
for (const domain of multi.domain_ids) assert(matches(multi, {domain, objective: multi.objective_id}));
assert(!matches(multi, {domain: "absent", objective: multi.objective_id}));
assert(!matches(multi, {scope: "absent"}));

const hybrid = makeExplorerSearch(index);
if (index.semantic) {
    const paraphrases = [
        ["peak density without canonical terms", "Topmost living cells per milliliter", "SQ-0001"],
        ["depletion without canonical terms", "Foresee food supply disappearance", "SQ-0130"],
        ["harvest titer", "Antibody concentration at collection", "SQ-0014"],
        ["lactate switch timing", "When does lactic acid switch from secretion to uptake?", "SQ-0010"],
    ];
    for (const [name, query, id] of paraphrases.slice(0, 2)) {
        const canonical = index.questions.find(sq => sq.id === id).question;
        const terms = canonical.toLowerCase().match(/[a-z]+/g);
        assert(query.toLowerCase().match(/[a-z]+/g).every(word => !terms.includes(word)), name);
    }
    const misses = [];
    for (const [group, fixtures] of [["lexical fixtures", cases], ["paraphrases", paraphrases]]) {
        let lexicalHits = 0;
        let hybridHits = 0;
        for (const [name, query, expected] of fixtures) {
            const lexicalIds = search(query).slice(0, 5).map(({sq}) => sq.id);
            const hybridIds = hybrid(query).slice(0, 5).map(({sq}) => sq.id);
            lexicalHits += Number(lexicalIds.includes(expected));
            hybridHits += Number(hybridIds.includes(expected));
            if (!hybridIds.includes(expected)) {
                misses.push(`${name} ("${query}"): expected ${expected}, got ${hybridIds.join(", ")}`);
            }
        }
        console.log(`${group} Recall@5: lexical ${(lexicalHits / fixtures.length).toFixed(2)}, hybrid ${(hybridHits / fixtures.length).toFixed(2)}`);
    }
    assert.equal(misses.length, 0, misses.join("\n"));
    assert.deepEqual(hybrid("sqi-0134"), search("sqi-0134"));
    assert.deepEqual(hybrid("zzzxxyy"), []);
    assert.equal(hybrid(cases[5][1])[0].sq.id, "SQ-0130");
    console.log("Embedded semantic index bytes:", Buffer.byteLength(JSON.stringify(index.semantic)));
    for (const [name, retrieve] of [["lexical", search], ["hybrid", hybrid]]) {
        const queries = [...cases, ...paraphrases].map(([, query]) => query);
        for (const query of queries) retrieve(query);
        const times = Array.from({length: 20}, () => queries.map(query => {
            const start = performance.now();
            retrieve(query);
            return performance.now() - start;
        })).flat().sort((a, b) => a - b);
        console.log(`${name} query latency (Node, 200 samples): p50 ${times[99].toFixed(2)} ms, p95 ${times[189].toFixed(2)} ms`);
    }
} else {
    for (const [, query] of cases) assert.deepEqual(hybrid(query), search(query));
}
