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
        const service = "https://review-test.invalid";
        const browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH});
        try {
            const context = await browser.newContext();
            const requests = [];
            await context.route(service + "/login", route => route.fulfill({
                contentType: "text/html",
                body: `<script>window.opener.postMessage({session:"test",login:"maintainer"},${JSON.stringify(origin)});window.close()</script>`,
            }));
            await context.route(service + "/submit", route => {
                const headers = {
                    "Access-Control-Allow-Origin": origin,
                    "Access-Control-Allow-Methods": "POST",
                    "Access-Control-Allow-Headers": "Authorization, Content-Type",
                };
                if (route.request().method() === "OPTIONS") return route.fulfill({status: 204, headers});
                assert.equal(route.request().headers().authorization, "Bearer test");
                requests.push(route.request().postDataJSON());
                if (requests.length === 1) {
                    return route.fulfill({status: 400, headers, json: {error: "Pinned review evidence is stale."}});
                }
                return route.fulfill({headers, json: {url: "https://github.com/lewiscelllabs/bioprocess-sq/pull/1"}});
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
            await dialog.getByRole("button", {name: "Sign in with GitHub"}).click();
            await dialog.getByText("Signed in as maintainer.").waitFor();
            await dialog.getByRole("button", {name: "Create pull request"}).click();
            await dialog.getByText("Pinned review evidence is stale.").waitFor();
            assert(await first.isChecked() && await second.isChecked());
            await dialog.getByRole("button", {name: "Create pull request"}).click();
            await dialog.getByRole("link", {name: "View review pull request"}).waitFor();
            assert.deepEqual(requests[0], requests[1]);
            assert.equal(requests[0].source_sha, index.session.source_sha);
            assert.equal(requests[0].catalog_version, index.session.catalog_version);
            assert.deepEqual(requests[0].decisions.map(row => [row.record_id, row.decision]), [[sq, "reviewed"], [sqi, "deferred"]]);
            await first.uncheck();
            await dialog.getByRole("button", {name: "Create pull request"}).click();
            await dialog.getByRole("link", {name: "View review pull request"}).waitFor();
            assert.deepEqual(requests[2].decisions.map(row => row.record_id), [sqi]);
            assert.deepEqual(errors, []);
            console.log("Hosted Pages selection, sign-in, stale error, retry, and one-record submission passed.");
        } finally {
            await browser.close();
        }
    } finally {
        server.close();
    }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
