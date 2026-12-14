"use strict";

const assert = require("node:assert/strict");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright");

async function main() {
    const [review, standard] = process.argv.slice(2).map(path => pathToFileURL(path).href);
    const browser = await chromium.launch({executablePath: process.env.CORE_TEST_CHROMIUM || undefined});
    try {
        const page = await browser.newPage({viewport: {width: 390, height: 840}});
        await page.goto(review + "#benchmark-quality-review");
        const panel = page.locator("#benchmark-quality-review");
        assert(await panel.evaluate(node => node.open));
        const images = panel.locator("img");
        assert.equal(await images.count(), 2);
        for (const image of await images.all()) {
            await image.evaluate(node => node.decode());
            assert(await image.evaluate(node => node.naturalWidth > 0 && node.alt.length > 0));
        }
        const plots = await page.locator("#catalog-data").evaluate(
            node => JSON.parse(node.textContent).benchmark.quality_review);
        assert.deepEqual(Object.keys(plots).sort(), ["deviation", "handling"]);
        for (const plot of Object.values(plots)) {
            assert(!/reference|oracle|run-[a-f0-9]{20}/i.test(Buffer.from(plot, "base64").toString("utf8")));
        }
        await page.goto(standard + "#benchmark-prototype");
        assert.equal(await page.locator("#benchmark-quality-review").count(), 0);
        console.log("Offline quality plots passed");
    } finally {
        await browser.close();
    }
}

main().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
