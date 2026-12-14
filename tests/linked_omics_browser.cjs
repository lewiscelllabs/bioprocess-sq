const assert = require("node:assert/strict");
const {resolve} = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright");

async function main() {
    const [preview, normal, core, joint] = process.argv.slice(2);
    const browser = await chromium.launch(process.env.OMICS_CHROMIUM_PATH ?
        {executablePath: process.env.OMICS_CHROMIUM_PATH} : {});
    try {
        const page = await browser.newPage();
        const errors = [];
        page.on("pageerror", error => errors.push(error.message));
        await page.goto(pathToFileURL(resolve(preview)).href);
        await page.getByRole("tab", {name: "Benchmark Explorer"}).click();
        const panel = page.locator("#benchmark-linked-omics");
        await panel.locator("summary").click();
        assert.equal(await panel.locator("table").count(), 2);
        assert.match(await panel.innerText(), /0\.8481/);
        assert.equal(await panel.locator("svg[role=img]").count(), 3);
        assert.equal(await panel.locator("polyline").count(), 6);
        assert.equal(await panel.getByText("36 × 96", {exact: true}).count(), 1);
        assert.equal(await panel.locator("a").count(), 0);
        await page.goto(pathToFileURL(resolve(normal)).href);
        assert.equal(await page.locator("#benchmark-linked-omics").count(), 0);
        if (core) {
            await page.goto(pathToFileURL(resolve(core)).href);
            await page.getByRole("tab", {name: "Benchmark Explorer"}).click();
            await panel.locator("summary").click();
            assert.match(await panel.innerText(), /a6c993e6eec081a085e90b4a708c3ff61b72b676/);
            assert.equal(await panel.locator("polyline").count(), 9);
            assert.equal(await panel.getByText("144 × 96", {exact: true}).count(), 1);
        }
        if (joint) {
            await page.goto(pathToFileURL(resolve(joint)).href);
            await page.getByRole("tab", {name: "Benchmark Explorer"}).click();
            await panel.locator("summary").click();
            assert.match(await panel.innerText(), /97ee2def144b6e3c20aa7835d5a402ef34ada57b/);
            assert.equal(await panel.locator("polyline").count(), 6);
            assert.equal(await panel.getByText("432 × 96", {exact: true}).count(), 1);
        }
        assert.deepEqual(errors, []);
        console.log("Linked omics graphs and training aggregates verified in the offline preview");
    } finally {
        await browser.close();
    }
}

main().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
