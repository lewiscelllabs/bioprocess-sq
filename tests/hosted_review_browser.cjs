"use strict";

const assert = require("node:assert/strict");
const {createServer} = require("node:http");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const {chromium} = require("playwright");

async function main() {
    const [directory] = process.argv.slice(2);
    const paths = [];
    const index = JSON.parse(readFileSync(join(directory, "review", "index.json")));
    const [sq, sqi] = ["SQ", "SQI"].map(kind => index.queue.find(row => row.kind === kind).id);
    const server = createServer((req, res) => {
        const path = req.url.replace(/^\/bioprocess-sq\//, "");
        paths.push(path);
        if (/^(index\.html|review\/(index|[a-f0-9]{64})\.json)$/.test(path)) {
            res.setHeader("Content-Type", path === "index.html" ? "text/html" : "application/json");
            res.end(readFileSync(join(directory, path)));
        } else {
            res.writeHead(404).end();
        }
    }).listen(0, "127.0.0.1");
    try {
        await new Promise(resolve => server.once("listening", resolve));
        const origin = `http://127.0.0.1:${server.address().port}`;
        const browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH});
        try {
            const context = await browser.newContext();
            const requests = [];
            await context.route("https://github.com/lewiscelllabs/bioprocess-sq/issues/new?*", route => {
                const url = new URL(route.request().url());
                assert.equal(url.searchParams.get("template"), "scientific_review.yml");
                requests.push(JSON.parse(url.searchParams.get("review-decisions")));
                return route.fulfill({body: "Prefilled GitHub issue"});
            });
            const page = await context.newPage();
            const errors = [];
            page.on("pageerror", error => errors.push(error.message));
            await page.goto(origin + "/bioprocess-sq/index.html#scientific-review");
            await page.getByRole("button", {name: "Load catalog"}).click();
            await page.getByText("Review packet opened.", {exact: true}).waitFor();
            assert.match(await page.locator("#review-source").textContent(), new RegExp(index.session.source_sha));
            assert.equal(await page.locator("#review-queue a").count(), index.queue.length);
            assert.deepEqual(paths.filter(path => path.startsWith("review/")), ["review/index.json"]);
            for (const [id, disposition] of [[sq, "reviewed"], [sqi, "deferred"]]) {
                await page.locator("#review-queue").getByRole("link", {name: id, exact: true}).click();
                const detail = page.locator("#review-detail");
                await detail.getByLabel("Proposed disposition").selectOption(disposition);
                await detail.getByLabel("Evidence references").fill(id + " pinned packet");
                await detail.getByLabel("Rationale", {exact: true}).fill("Maintainer test for the hosted workflow.");
            }
            assert.deepEqual(paths.filter(path => /^review\/[a-f0-9]{64}\.json$/.test(path)),
                [sq, sqi].map(id => "review/" + index.chunks[id] + ".json"));
            await page.getByRole("button", {name: "Submit for review"}).click();
            const dialog = page.getByRole("dialog");
            const first = dialog.getByRole("checkbox", {name: sq + " · reviewed"});
            const second = dialog.getByRole("checkbox", {name: sqi + " · deferred"});
            assert(await first.isChecked());
            assert(await second.isChecked());
            const open = dialog.getByRole("button", {name: "Open GitHub issue"});
            const next = dialog.getByRole("link", {name: "Reopen prefilled GitHub issue"});
            async function handoff() {
                const popup = context.waitForEvent("page");
                await open.click();
                await next.waitFor();
                const tab = await popup;
                await tab.getByText("Prefilled GitHub issue").waitFor();
                await tab.close();
            }
            await handoff();
            await handoff();
            assert.deepEqual(requests[0], requests[1]);
            assert.equal(requests[0].source_sha, index.session.source_sha);
            assert.equal(requests[0].catalog_version, index.session.catalog_version);
            assert.deepEqual(requests[0].scope_ids, [sq, sqi]);
            assert.deepEqual(requests[0].decisions.map(row => [row.record_id, row.decision]), [[sq, "reviewed"], [sqi, "deferred"]]);
            await first.uncheck();
            await handoff();
            assert.deepEqual(requests[2].decisions.map(row => row.record_id), [sqi]);

            await dialog.getByRole("button", {name: "Close"}).click();
            await page.locator("#review-detail").getByLabel("Rationale", {exact: true}).fill("é".repeat(1000));
            await page.getByRole("button", {name: "Submit for review"}).click();
            await open.click();
            await dialog.getByText("This submission is too large", {exact: false}).waitFor();
            assert.equal(requests.length, 3);
            assert(await second.isChecked());
            assert.deepEqual(errors, []);
            console.log("Hosted Pages mixed and one-record issue handoff, retry, and size check passed.");
        } finally {
            await browser.close();
        }
    } finally {
        server.close();
    }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
