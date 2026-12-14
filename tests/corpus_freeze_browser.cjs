"use strict";

const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright");

async function main() {
    const [preview, standard, measured] = process.argv.slice(2);
    const summary = JSON.parse(readFileSync(measured, "utf8"));
    const browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH || undefined});
    try {
        const page = await browser.newPage({viewport: {width: 390, height: 840}});
        const errors = [];
        page.on("pageerror", error => errors.push(error.message));
        await page.goto(pathToFileURL(preview).href + "#benchmark-corpus");
        const section = page.locator("#benchmark-corpus section")
            .filter({has: page.getByRole("heading", {name: "Frozen V1 corpus"})});
        assert(await section.isVisible());
        assert.match(await section.innerText(), new RegExp(summary.coverage.generated_contexts + " generated contexts"));
        const reported = await section.locator("meter").evaluateAll(nodes => nodes.map(node => node.value));
        assert.deepEqual(reported, summary.views.map(view => view.released_by_cutoff));
        assert.equal(await section.locator("table").last().locator("tbody tr").count(), summary.matrix_shapes.length);
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
        const embedded = await page.locator("#catalog-data")
            .evaluate(node => JSON.parse(node.textContent).benchmark.corpus.assembly);
        assert.deepEqual(embedded, summary);
        assert(!/oracle|runner|reference_field|identity_map|sqi_id/i.test(JSON.stringify(embedded)));
        await page.goto(pathToFileURL(standard).href + "#benchmark-corpus");
        assert.equal(await page.getByRole("heading", {name: "Frozen V1 corpus"}).count(), 0);
        assert.deepEqual(errors, []);
        console.log("Frozen corpus availability bars, matrices, counts and offline-only scope passed");
    } finally {
        await browser.close();
    }
}

main().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
