"use strict";
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const C = require("../explorer/miaybe.js");
const html = readFileSync(process.argv[2], "utf8");
const data = JSON.parse(html.match(/id="catalog-data" type="application\/json">([^]*?)<\/script>/)[1]).miaybe_capture;
const example = JSON.parse(readFileSync("review/miaybe-proposal/provisional-examples.json", "utf8"));
assert.equal(data.elements.length, 11);
assert.equal(data.version, example.version);
for (const claim of example.examples) assert.equal(C.assess(data, claim), claim.expected, claim.id);
assert.deepEqual(C.parseCSV('\uFEFFa,b\r\n"x,y","line\n""quote"""\r\n'), {headers: ["a", "b"], rows: [["x,y", 'line\n"quote"']]});
for (const csv of ['a,a\n1,2', 'a,b\n1', 'a,b\n"x"bad,2', 'a,b\n"x,2', 'a,b\n', 'a,b\n1,2,3']) {
    assert.throws(() => C.parseCSV(csv));
}
const table = C.parseCSV('rec,vessel,sample,assay,t,v\nobs1,run1,s1,a1,0,0\nobs2,run1,s2,a2,24,\nobs3,run1,s3,a3,48,invalid');
const map = Object.fromEntries(C.columns.map((k, i) => [k, table.headers[i]]));
const p = C.preview(table, map);
assert.equal(p.records[0].value, 0);
assert.equal(p.records[1].value, null);
assert.equal(p.missing, 1);
assert.equal(p.invalid, 1);
assert.equal(C.preview(table, {...map, assay: "sample"}).mappingReady, false);
const context = {study:"study", revision:"1", artifact:"sample.csv", unit:"custom-unknown", quantity:"custom", basis:"basis",
    clock:"clock", origin:"inoculation", scope:"experimental-unit", timeUnit:"h"};
const claims = C.autoClaims(data, p.records, context, "Needs qualification");
assert.equal(claims.filter(c => c.proposal_id === "MIAYBE-P001").length, 1, "Shared unit grain");
assert.equal(claims.filter(c => c.proposal_id === "MIAYBE-P002").length, 3, "Observation grain");
assert(claims.every(c => ["unresolved-evidence", "not-applicable"].includes(c.expected)));
assert.equal(claims.find(c => c.proposal_id === "MIAYBE-P002").value.code, "custom-unknown");
assert.equal(C.autoClaims(data, p.records, {...context, unit:""}, "missing").find(c => c.proposal_id === "MIAYBE-P002").expected, "unresolved-value");
const sampleTime = data.elements.find(e => e.role === "sample-time").value_schema;
assert(!C.validValue(sampleTime, {timestamp:"2026-01-01T10:00:00"}));
assert(!C.validValue(sampleTime, {elapsed: "0", unit: "h", clock_id:"clock"}));
assert(C.validValue(sampleTime, {elapsed: 0, unit: "h", clock_id:"clock"}));
const duplicates = C.parseCSV('rec,vessel,sample,assay,t,v\nobs1,run1,s1,a1,0,0\nobs1,run1,s2,a2,24,1');
assert.equal(C.preview(duplicates, map).invalid, 2);
const distinctVessels = p.records.map((r,i)=> ({...r, raw:{...r.raw, vessel:"v"+i}}));
assert.equal(C.autoClaims(data, distinctVessels, context, "conflict").find(c=>c.proposal_id==="MIAYBE-P004").status,"unknown");
console.log("Capture model: all 24 provisional example dispositions and negative/CSV/grain checks passed.");
