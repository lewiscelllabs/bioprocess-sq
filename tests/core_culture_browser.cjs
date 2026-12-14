"use strict";

const assert = require("node:assert/strict");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright");

async function main() {
    const [review, standard] = process.argv.slice(2).map(path => pathToFileURL(path).href);
    const browser = await chromium.launch({executablePath: process.env.CORE_TEST_CHROMIUM || undefined});
    try {
        const page = await browser.newPage({viewport: {width: 390, height: 840}});
        const errors = [];
        page.on("pageerror", error => errors.push(error.message));
        await page.goto(review + "#benchmark-core-culture");
        const panel = page.locator("#benchmark-core-culture");
        assert(await panel.evaluate(node => node.open));
        assert.equal(await panel.locator("svg[role=img]").count(), 5);
        assert.equal(await panel.locator("polyline").count(), 15);
        assert.match(await panel.locator("table").first().innerText(), /Harvest titer distribution/);
        assert.equal(await panel.locator("table").first().locator("tbody tr").count(), 3);
        await panel.getByText("View trajectory values and ranges").click();
        assert.equal(await panel.locator("table").nth(1).locator("tbody tr").count(), 18);
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
        const view = await page.locator("#catalog-data").evaluate(
            node => JSON.parse(node.textContent).benchmark.core_culture);
        assert.deepEqual(Object.keys(view).sort(), ["counts", "distribution", "series", "sha256", "units", "version"]);
        assert.deepEqual(view.counts, {early: 4, late: 4, sham: 4});
        assert(!/oracle|latent|seed|run-[a-f0-9]{20}/.test(JSON.stringify(view)));
        await page.goto(standard + "#benchmark-prototype");
        assert.equal(await page.locator("#benchmark-core-culture").count(), 0);
        assert(await page.locator("#benchmark-prototype").evaluate(node => node.open));
        assert.deepEqual(errors, []);
        console.log("Core review and standard Explorer build passed");
    } finally {
        await browser.close();
    }
}
main().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
