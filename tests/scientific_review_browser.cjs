"use strict";

const assert = require("node:assert/strict");
const {execFileSync} = require("node:child_process");
const {readFileSync, mkdirSync} = require("node:fs");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright");

async function main() {
    const [html, packetPath, screenshots, releaseInspection] = process.argv.slice(2);
    const packet = JSON.parse(readFileSync(packetPath, "utf8"));
    const browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH});
    try {
        const page = await browser.newPage({viewport: {width: 1280, height: 920}});
        page.setDefaultTimeout(7000);
        const errors = [];
        const requests = [];
        page.on("pageerror", error => errors.push(error.message));
        page.on("request", request => requests.push(request.url()));
        const url = pathToFileURL(html).href;
        await page.goto(url);
        await page.locator("#benchmark-tab").click();
        await page.keyboard.press("ArrowRight");
        assert.equal(await page.locator("#review-tab").getAttribute("aria-selected"), "true");
        const review = page.locator("#scientific-review");
        const detail = page.locator("#review-detail");
        const upload = (id, data) => page.locator("#review-" + id).setInputFiles({
            name: id + ".json", mimeType: "application/json", buffer: Buffer.from(JSON.stringify(data)),
        });
        const status = text => review.getByText(text, {exact: false}).waitFor();
        await upload("packet", packet);
        await status("Review packet opened.");
        assert.match(await page.locator("#review-source").textContent(), new RegExp(packet.session.source_sha));
        const queue = page.locator("#review-queue");
        assert.equal(await queue.getByRole("link").count(), 4);
        await review.getByLabel("Objective", {exact: true}).selectOption("forecasting");
        assert.equal(await queue.getByRole("link").count(), 2);
        await review.getByLabel("Domain", {exact: true}).selectOption("growth");
        assert.equal(await queue.getByRole("link").count(), 0);
        await review.getByLabel("Domain", {exact: true}).selectOption("");
        await review.getByLabel("Finding rule").selectOption("recorded-overlap");
        assert.equal(await queue.getByRole("link").count(), 1);
        await queue.getByRole("link", {name: "SQ-0127", exact: true}).click();
        assert.equal(page.url(), url + "#review-SQ-0127");
        assert(await detail.evaluate(node => node === document.activeElement));
        await detail.getByText("Advisory and preflight findings", {exact: true}).click();
        assert(await detail.getByText("recorded-overlap", {exact: true}).isVisible());
        if (screenshots) {
            mkdirSync(screenshots, {recursive: true});
            await page.evaluate(() => window.scrollTo(0, 0));
            await page.screenshot({path: screenshots + "/scientific-review-queue.png"});
        }
        await detail.getByLabel("Proposed disposition").selectOption("reviewed");
        await detail.getByLabel("Rationale", {exact: true}).fill("Compare fixed and event-defined horizons.");
        await detail.getByLabel("Evidence references").fill("Pinned temporal scope and pair assessment.");
        const pair = detail.locator("details").filter({has: page.getByText("Draft equivalence decision with SQ-0128", {exact: true})});
        await pair.locator("summary").click();
        await pair.getByLabel("Proposed relation").selectOption("disputed");
        await pair.getByLabel("Equivalence rationale").fill("Target timing requires maintainer adjudication.");
        if (screenshots) {
            await pair.scrollIntoViewIfNeeded();
            await page.screenshot({path: screenshots + "/scientific-review-decision.png"});
        }
        await detail.getByText("SQI-0132 · Evaluation evidence planned", {exact: true}).click();
        await detail.getByRole("link", {name: "Review this instance separately"}).click();
        await status("Evaluation evidence planned");
        const decision = detail.getByLabel("Proposed disposition");
        assert.equal(await decision.locator("option[value=reviewed]").count(), 0);
        assert.equal(await decision.locator("option[value=rejected]").count(), 1);
        assert.equal(await decision.inputValue(), "");
        await decision.selectOption("deferred");
        await detail.getByLabel("Rationale").fill("Await evidence.");
        await detail.getByLabel("Evidence references").fill("Pinned SQI binding and evaluation plan.");
        await status("1 deferred in drafts");
        await status("Draft changes are in this tab.");
        await review.getByLabel("Finding rule").selectOption("");
        await review.getByLabel("Objective", {exact: true}).selectOption("");
        await queue.getByRole("link", {name: "SQI-0001", exact: true}).click();
        await status("Evaluation evidence verified-pass");
        await status("executed-synthetic");
        assert.equal(await decision.inputValue(), "");

        const [download] = await Promise.all([
            page.waitForEvent("download"), review.getByRole("button", {name: "Download draft JSON"}).click(),
        ]);
        const draftPath = await download.path();
        const draft = JSON.parse(readFileSync(draftPath, "utf8"));
        assert.equal(draft.source_sha, packet.session.source_sha);
        assert.deepEqual(draft.decisions.map(row => [row.record_id, row.decision]),
            [["SQ-0127", "reviewed"], ["SQI-0132", "deferred"]]);
        assert.equal(draft.decisions[0].equivalence[0].relation, "disputed");
        const patch = execFileSync(process.env.PYTHON || "python", [
            "scripts/preview_review_decisions.py", "review/example-review-manifest.yaml", draftPath,
            "--compare-to", packet.revision.comparison_sha,
        ]);
        assert.match(patch.toString(), /diff --git a\/review\/decisions\/existing-catalog-inspection.md/);
        assert.match(patch.toString(), /\+ {2}review_status: reviewed/);
        assert.doesNotMatch(patch.toString(), /diff --git a\/catalog\/instances.yaml/);

        if (releaseInspection) {
            execFileSync(process.env.PYTHON || "python", [
                "scripts/prepare_catalog_release.py", "dry-run", "review/example-review-manifest.yaml",
                draftPath, "--version", "0.0.0-issue62-demo", "--status", "review-demo",
                "--tag", "v0.0.0-issue62-demo", "--output", releaseInspection,
            ]);
            const readiness = JSON.parse(readFileSync(releaseInspection + "/readiness.json", "utf8"));
            const releaseDiff = readFileSync(releaseInspection + "/release.patch", "utf8");
            assert.equal(readiness.technical_checks_passed, true);
            assert(readiness.release_blockers.length > 0);
            assert.equal(readiness.evidence_sha, packet.session.source_sha);
            assert.equal(readiness.base_sha, packet.revision.comparison_sha);
            assert.deepEqual(readiness.newly_approved_ids, []);
            assert.match(releaseDiff, /\+ {2}review_status: reviewed/);
            const candidate = await browser.newPage({offline: true});
            await candidate.goto(pathToFileURL(releaseInspection + "/index.html").href);
            const source = candidate.locator("#build-provenance");
            assert.deepEqual(await source.locator("code").allTextContents(),
                [readiness.base_sha, readiness.artifacts["release.patch"]]);
            assert(await candidate.locator("#cards").getByText("0.0.0-issue62-demo", {exact: true}).isVisible());
            assert(await candidate.locator("#cards").getByText("review-demo", {exact: true}).isVisible());
            if (screenshots) {
                await candidate.screenshot({path: screenshots + "/scoped-release-preview.png"});
            }
            await candidate.close();
        }

        await page.reload();
        await upload("packet", packet);
        await status("Review packet opened.");
        await status("Evaluation evidence verified-pass");
        await upload("import", {...draft, source_sha: "f".repeat(40)});
        await status("differs from the open packet");
        await upload("import", {...draft, catalog_version: "wrong"});
        await status("differs from the open packet");
        await upload("import", {...draft, decisions: [...draft.decisions, {...draft.decisions[1], record_id: "SQI-9999"}]});
        await status("Could not import drafts.");
        await upload("import", draft);
        await status("Drafts imported.");
        await queue.getByRole("link", {name: "SQI-0132", exact: true}).click();
        assert.equal(await decision.inputValue(), "deferred");
        await detail.getByRole("link", {name: "Open SQI-0132 in SQ Explorer"}).click();
        assert.equal(page.url(), url + "#SQI-0132");
        await page.goBack();
        assert.equal(await decision.inputValue(), "deferred");
        await page.setViewportSize({width: 320, height: 840});
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));

        // A replacement keeps drafts when canceled. Test drift and hostile text on a fresh tab.
        page.once("dialog", dialog => dialog.dismiss());
        await upload("packet", packet);
        assert.equal(await decision.inputValue(), "deferred");
        const clean = await browser.newPage();
        clean.on("pageerror", error => errors.push(error.message));
        await clean.goto(url + "#review-SQI-0001");
        await clean.locator("#review-packet").setInputFiles({
            name: "oversize.json", mimeType: "application/json", buffer: Buffer.alloc(5 * 1024 * 1024 + 1),
        });
        await clean.getByText("Could not open this packet.", {exact: false}).waitFor();
        packet.revision.status = "evidence-drift";
        packet.preflight.revision_status = "evidence-drift";
        packet.advisory_findings.push({code: "evidence-drift"}, {id: "SQI-0001", code: "missing"});
        const record = packet.packets["SQI-0001"];
        record.catalog_records.instances[0].instance.question = "<img src=x onerror=alert(1)>";
        record.sources.evil = "javascript:alert(1)";
        await clean.locator("#review-packet").setInputFiles({
            name: "drift.json", mimeType: "application/json", buffer: Buffer.from(JSON.stringify(packet)),
        });
        await clean.getByText("The comparison revision changes the evidence.", {exact: false}).waitFor();
        assert(await clean.getByText("<img src=x onerror=alert(1)>", {exact: true}).first().isVisible());
        assert.equal(await clean.locator("#review-detail img, #review-detail a[href^='javascript:']").count(), 0);
        assert(await clean.locator("#review-import").isDisabled());
        assert.equal(await clean.getByLabel("Proposed disposition").count(), 0);
        assert.deepEqual(errors, []);
        assert.deepEqual(requests, [url, url]);
        console.log("Scientific review browser flows passed.");
    } finally {
        await browser.close();
    }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
