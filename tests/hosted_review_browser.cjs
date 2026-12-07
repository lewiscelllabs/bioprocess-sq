"use strict";

const assert = require("node:assert/strict");
const {createServer} = require("node:http");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const {chromium} = require("playwright");

async function main() {
    const [directory, privateRepo] = process.argv.slice(2);
    const target = `https://github.com/${privateRepo}/issues/new`;
    const template = "moderator-review.yml";
    const paths = [];
    const index = JSON.parse(readFileSync(join(directory, "review", "index.json")));
    const [sq, sqi] = ["SQ", "SQI"].map(kind => index.queue.find(row => row.kind === kind && row.review_status === "pending").id);
    const server = createServer((req, res) => {
        const url = new URL(req.url, "http://localhost");
        const path = url.pathname.replace(/^\/bioprocess-sq\//, "");
        paths.push(path + url.search);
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
            await context.route("https://github.com/**/issues/new?*", route => {
                const url = new URL(route.request().url());
                assert.equal(url.origin + url.pathname, target);
                assert.equal(url.searchParams.get("template"), template);
                const payload = JSON.parse(url.searchParams.get("review-decisions"));
                assert.equal(url.searchParams.get("title"), "[Scientific review] " + payload.scope_ids.join(", "));
                requests.push(payload);
                return route.fulfill({body: "Prefilled GitHub issue"});
            });
            const page = await context.newPage();
            const errors = [];
            page.on("pageerror", error => errors.push(error.message));
            await page.goto(origin + "/bioprocess-sq/index.html#scientific-review");
            await page.getByRole("button", {name: "Load catalog"}).click();
            await page.getByText("Review packet opened.", {exact: true}).waitFor();
            const pinned = page.locator("#review-source details");
            assert.equal(await pinned.locator("summary code").textContent(), index.session.source_sha.slice(0, 7));
            assert(!(await pinned.locator(":scope > code").isVisible()));
            await pinned.locator("summary").click();
            assert(await pinned.locator(":scope > code").isVisible());
            assert.equal(await pinned.locator(":scope > code").textContent(), index.session.source_sha);
            await pinned.locator("summary").click();
            assert.equal(await page.locator("#review-queue a").count(), index.queue.filter(row => row.kind === "SQ").length);
            assert.deepEqual(paths.filter(path => path.startsWith("review/")), ["review/index.json?revision=" + index.session.source_sha]);
            const debug = page.locator("#review-debug");
            assert(!(await debug.evaluate(node => node.open)));
            assert(!(await page.getByText("Open review packet", {exact: true}).isVisible()));
            assert(await page.getByRole("button", {name: "Save progress"}).isVisible());
            assert(await page.locator("#review-queue .review-preview").first().isVisible());
            const progress = page.locator("#review-progress");
            const queue = page.locator("#review-queue");
            for (const kind of ["SQ", "SQI"]) {
                const report = progress.locator(":scope > div").nth(kind === "SQ" ? 0 : 1);
                for (const status of ["Pending", "Reviewed", "Deferred", "Approved", "Rejected"]) {
                    const expected = index.queue.filter(row => row.kind === kind && row.review_status === status.toLowerCase());
                    await report.getByRole("button", {name: status + " " + expected.length, exact: true}).click();
                    assert.deepEqual(await queue.getByRole("link").allTextContents(), expected.map(row => row.id));
                }
            }
            const sqReport = progress.locator(":scope > div").first();
            await sqReport.getByRole("button", {name: /^Pending /}).click();
            for (const [id, disposition] of [[sq, "reviewed"], [sqi, "deferred"]]) {
                if (id === sqi) {
                    await page.getByRole("radio", {name: /^SQs/}).focus();
                    await page.keyboard.press("ArrowRight");
                    assert(await page.getByRole("radio", {name: /^SQIs/}).isChecked());
                }
                await page.locator("#review-queue").getByRole("link", {name: id, exact: true}).click();
                const detail = page.locator("#review-detail");
                const heading = detail.getByRole("heading", {level: 3});
                await heading.waitFor();
                assert.notEqual(await heading.textContent(), id);
                assert(await detail.getByRole("heading", {name: "Draft decision"}).isVisible());
                assert(!(await detail.getByLabel("Reviewer", {exact: true}).isVisible()));
                assert.equal(await detail.locator(".review-form").evaluate(form => form.firstElementChild.textContent), "Draft decision");
                assert.equal(await detail.getByText("GitHub account", {exact: true}).count(), 0);
                await detail.getByText("More decision fields", {exact: true}).click();
                assert.equal(await detail.getByLabel("Reviewer", {exact: true}).count(), 0);
                assert.equal(await detail.getByLabel("Decision date").count(), 0);
                await detail.getByText("More decision fields", {exact: true}).click();
                await detail.getByLabel("Proposed status").selectOption(disposition);
                await detail.getByLabel("Evidence references").fill(id + " pinned packet");
                await detail.getByLabel("Rationale", {exact: true}).fill("Maintainer test for the hosted workflow.");
            }
            assert.deepEqual(paths.filter(path => /^review\/[a-f0-9]{64}\.json$/.test(path)),
                [sq, sqi].map(id => "review/" + index.chunks[id] + ".json"));
            assert.match(await progress.textContent(), /Local draft dispositionsreviewed 1.*Local draft dispositionsdeferred 1/);
            assert.equal(await page.locator('#review-detail a[href*="/catalog/"]').count(), 0);
            const download = page.waitForEvent("download");
            await page.getByRole("button", {name: "Save progress"}).click();
            const saved = JSON.parse(readFileSync(await (await download).path()));
            for (const draft of saved.progress.decisions) {
                assert.match(draft.date, /^\d{4}-\d{2}-\d{2}$/);
                assert.equal(draft.reviewer, index.session.reviewers[0]);
            }
            const legacy = structuredClone(saved);
            legacy.progress.decisions[1].date = "2024-02-29";
            legacy.progress.decisions[1].reviewer = "@octocat";
            const restored = await context.newPage();
            await restored.goto(origin + "/bioprocess-sq/index.html#review-" + sqi);
            await restored.getByRole("button", {name: "Load catalog"}).click();
            await restored.getByRole("heading", {name: "Draft decision"}).waitFor();
            assert(await restored.getByRole("radio", {name: /^SQIs/}).isChecked());
            await restored.locator("#review-debug summary").click();
            assert(await restored.locator('#review-debug a[href*="/catalog/"]').first().isVisible());
            await restored.getByLabel("Import draft JSON").setInputFiles({
                name: "progress.json", mimeType: "application/json", buffer: Buffer.from(JSON.stringify(legacy)),
            });
            await restored.getByText("Drafts imported.", {exact: true}).waitFor();
            await restored.getByLabel("Rationale", {exact: true}).fill("Edited the restored draft.");
            const resavedDownload = restored.waitForEvent("download");
            await restored.getByRole("button", {name: "Save progress"}).click();
            const resaved = JSON.parse(readFileSync(await (await resavedDownload).path()));
            const draft = resaved.progress.decisions.find(decision => decision.record_id === sqi);
            assert.equal(draft.date, "2024-02-29");
            assert.equal(draft.reviewer, "@octocat");
            assert.equal(draft.rationale, "Edited the restored draft.");
            await restored.close({runBeforeUnload: false});
            if (!privateRepo) {
                assert(!(await page.locator("#review-submit").isVisible()));
                assert.equal(requests.length, 0);
                return;
            }
            await page.getByRole("button", {name: "Submit for review"}).click();
            assert.equal(requests.length, 0);
            const dialog = page.getByRole("dialog");
            const guidance = dialog.getByText(privateRepo ? "You need access to the private repository" :
                "The submission issue and its contents are public", {exact: false});
            assert(await guidance.isVisible());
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
                if (privateRepo) {
                    assert(await dialog.getByRole("status").getByText("Confirm publication clearance", {exact: false}).isVisible());
                    assert(await dialog.getByText("ask a maintainer for access", {exact: false}).isVisible());
                }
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
            assert.deepEqual(requests[0].decisions, JSON.parse(readFileSync(await (await download).path())).progress.decisions);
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
            await dialog.getByRole("button", {name: "Close"}).click();
            const matching = index.queue.filter(row => row.kind === "SQI" && row.review_status === "pending");
            await queue.getByRole("link", {name: matching[0].id, exact: true}).click();
            await page.getByRole("link", {name: "Next matching record"}).click();
            await page.waitForURL(url => url.hash === "#review-" + matching[1].id);
            await page.getByRole("button", {name: "Return to filtered list"}).click();
            assert.equal(await queue.locator("a:focus").textContent(), matching[1].id);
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
