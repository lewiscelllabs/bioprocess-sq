"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const {makeSearch, matches} = require("../explorer/explorer");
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
