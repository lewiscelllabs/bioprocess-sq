"use strict";

const assert = require("node:assert/strict");
const {execFileSync} = require("node:child_process");
const {createServer} = require("node:http");
const {readFileSync, statSync} = require("node:fs");
const {join} = require("node:path");
const {chromium} = require("playwright");

async function main() {
    const [directory] = process.argv.slice(2);
    const files = [];
    const server = createServer((req, res) => {
        const url = new URL(req.url, "http://localhost");
        const path = url.pathname;
        files.push(path + url.search);
        if (path === "/index.html" || /^\/review\/(index|[a-f0-9]{64})\.json$/.test(path)) {
            res.end(readFileSync(join(directory, path)));
        } else {
            res.writeHead(404).end();
        }
    }).listen(0, "127.0.0.1");
    try {
        await new Promise(resolve => server.once("listening", resolve));
        const url = `http://127.0.0.1:${server.address().port}/index.html`;
        const browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH});
        try {
            const page = await browser.newPage();
            const errors = [];
            page.on("pageerror", error => errors.push(error.message));
            const index = JSON.parse(readFileSync(join(directory, "review", "index.json")));
            const [sq, sqi] = ["SQ", "SQI"].map(kind => index.queue.find(row => row.kind === kind).id);
            const large = join(directory, "large-packet.json");
            assert(statSync(large).size > 5 * 1024 * 1024);
            await page.goto(url + "#scientific-review");
            await page.locator("#review-packet").setInputFiles(large);
            await page.getByRole("status").filter({hasText: /exceeds 5 MiB.*Load catalog.*--offline-batches.*Open review packet/}).waitFor();
            await page.route(url => url.pathname === "/review/index.json", async route => {
                const stale = JSON.parse(JSON.stringify(index));
                stale.session.source_sha = "f".repeat(40);
                await route.fulfill({json: stale});
            }, {times: 1});
            const load = page.getByRole("button", {name: "Load catalog"});
            await load.click();
            await page.getByText("Could not load a hosted review", {exact: false}).waitFor();
            await load.click();
            await page.getByText("Review packet opened.", {exact: true}).waitFor();
            assert.equal(await page.locator("#review-queue a").count(), index.queue.filter(row => row.kind === "SQ").length);
            assert.deepEqual(files.filter(path => path.startsWith("/review/")), ["/review/index.json?revision=" + index.session.source_sha]);

            const detail = page.locator("#review-detail");
            const select = id => page.locator("#review-queue").getByRole("link", {name: id, exact: true}).click();
            const edit = async (id, disposition) => {
                await detail.getByLabel("Proposed status").selectOption(disposition);
                await detail.getByLabel("Evidence references").fill(`${id} review packet, target and eligibility.`);
                await detail.getByLabel("Rationale", {exact: true}).fill("The target is clear. Validation is pending.");
            };

            await page.route("**/" + index.chunks[sq] + ".json", route => route.fulfill({json: {packet: {}}}), {times: 1});
            await select(sq);
            await detail.getByText("Could not verify or open the evidence", {exact: false}).waitFor();
            assert.equal(await detail.getByLabel("Proposed status").count(), 0);
            await detail.getByRole("button", {name: "Retry evidence"}).click();
            await edit(sq, "reviewed");
            await page.locator('#review-queue-types input[value="SQI"] + span').click();
            await select(sqi);
            await edit(sqi, "deferred");
            const download = page.waitForEvent("download");
            await page.locator("#review-debug summary").click();
            await page.getByRole("button", {name: "Download draft JSON"}).click();
            const draftPath = join(directory, "large-draft.json");
            await (await download).saveAs(draftPath);
            const draft = JSON.parse(readFileSync(draftPath));
            assert.deepEqual(draft.scope_ids, index.queue.map(row => row.id).sort());
            assert.equal(draft.source_sha, index.session.source_sha);
            assert.deepEqual(draft.decisions.map(row => row.record_id), [sq, sqi]);
            assert.deepEqual(files.filter(path => /^\/review\/[a-f0-9]{64}\.json$/.test(path)),
                [sq, sqi].map(id => "/review/" + index.chunks[id] + ".json"));

            const patch = execFileSync(process.env.PYTHON || "python", [
                "scripts/preview_review_decisions.py", join(directory, "large-manifest.json"), draftPath,
                "--compare-to", index.session.source_sha,
            ], {encoding: "utf8", maxBuffer: 16 * 1024 * 1024});
            assert.match(patch, /\+ {2}review_status: reviewed/);
            assert.match(patch, /\+ {2}review_status: deferred/);
            console.log(`Two-decision browser export: ${statSync(draftPath).size.toLocaleString("en-US")} bytes`);

            await page.goto(url + "#scientific-review");
            await load.click();
            await page.getByText("Review packet opened.", {exact: true}).waitFor();
            await page.locator("#review-import").setInputFiles(draftPath);
            await page.getByText("Drafts imported.", {exact: true}).waitFor();
            await select(sq);
            assert.equal(await detail.getByLabel("Proposed status").inputValue(), "reviewed");
            assert.deepEqual(errors, []);
            console.log("Large review browser and decision preview passed.");
        } finally {
            await browser.close();
        }
    } finally {
        server.close();
    }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
