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
        const page = await browser.newPage({offline: true, viewport: {width: 1280, height: 920}});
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
        const pinned = page.locator("#review-source details");
        const summaryLine = pinned.locator("summary");
        const exactSha = pinned.locator(":scope > code");
        await page.setViewportSize({width: 320, height: 920});
        assert((await summaryLine.textContent()).includes(packet.session.catalog_version));
        assert.equal(await summaryLine.locator("code").textContent(), packet.session.source_sha.slice(0, 7));
        assert(!(await exactSha.isVisible()));
        await summaryLine.focus();
        await page.keyboard.press("Space");
        assert(await exactSha.isVisible());
        assert.equal(await exactSha.textContent(), packet.session.source_sha);
        assert(await exactSha.evaluate(node => node.getBoundingClientRect().right <= innerWidth));
        await page.keyboard.press("Enter");
        assert(!(await exactSha.isVisible()));
        await page.setViewportSize({width: 1280, height: 920});
        const queue = page.locator("#review-queue");
        const switchQueue = kind => page.locator(`#review-queue-types input[value="${kind}"] + span`).click();
        assert(await review.getByText("Open review packet").isVisible());
        assert.equal(await queue.getByRole("link").count(), 2);
        await review.getByLabel("Objective", {exact: true}).selectOption("forecasting");
        assert.equal(await queue.getByRole("link").count(), 1);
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
        async function checkHelp(dispositions) {
            for (const [label, help] of Object.entries({
                "Evidence references": /source or packet section/,
                "Rationale": /how the evidence led/,
                "Exclusions": /leaves out and why/,
            })) {
                const control = detail.getByLabel(label, {exact: true});
                const id = await control.getAttribute("aria-describedby");
                assert.match(await detail.locator("#" + id).textContent(), help);
            }
            const control = detail.getByLabel("Proposed status");
            const id = await control.getAttribute("aria-describedby");
            assert.deepEqual(await control.locator("option[value]:not([value=\"\"])").evaluateAll(
                options => options.map(option => option.value)), dispositions);
            assert.deepEqual(await detail.locator("#" + id + " li").allTextContents()
                .then(help => help.map(item => item.split(" ")[0].toLowerCase())), dispositions);
        }
        await checkHelp(["pending", "reviewed", "deferred", "approved", "rejected"]);
        await detail.getByLabel("Proposed status").selectOption("reviewed");
        await detail.getByLabel("Rationale", {exact: true}).fill("Compare fixed and event-defined horizons.");
        const downloadButton = review.getByRole("button", {name: "Download draft JSON"});
        const summary = page.locator("#review-validation-summary");
        const evidence = detail.getByLabel("Evidence references");
        let downloadCount = 0;
        page.on("download", () => downloadCount++);
        await downloadButton.click();
        assert(await summary.isVisible());
        assert(await summary.evaluate(node => node === document.activeElement));
        assert.deepEqual(await summary.getByRole("link").allTextContents(), ["SQ-0127"]);
        assert.match(await summary.textContent(), /Evidence references/);
        assert.equal(await evidence.getAttribute("aria-invalid"), "true");
        assert(await evidence.evaluate(node => node.required));
        assert(await detail.locator("label").filter({has: page.getByLabel("Evidence references")}).locator(".review-validation").isVisible());
        assert.equal(downloadCount, 0);
        await evidence.fill("Pinned temporal scope and pair assessment.");
        const pair = detail.locator(".review-more-fields details").filter({has: page.getByText("Draft equivalence decision with SQ-0128", {exact: true})});
        await detail.getByText("More decision fields", {exact: true}).click();
        await pair.locator("summary").click();
        const relation = pair.getByLabel("Proposed relation");
        const pairRationale = pair.getByLabel("Equivalence rationale");
        assert(!(await relation.evaluate(node => node.required)));
        await pairRationale.fill("Target timing requires maintainer adjudication.");
        assert(await relation.evaluate(node => node.required));
        assert.equal(await relation.getAttribute("aria-invalid"), "true");
        await relation.selectOption("disputed");
        await pairRationale.fill("   ");
        await detail.getByText("More decision fields", {exact: true}).click();
        await downloadButton.click();
        assert(await pairRationale.isVisible());
        assert.match(await summary.textContent(), /Equivalence rationale \(SQ-0128\)/);
        assert.equal(await pairRationale.getAttribute("aria-invalid"), "true");
        assert.equal(downloadCount, 0);
        await pairRationale.fill("Target timing requires maintainer adjudication.");
        if (screenshots) {
            await pair.scrollIntoViewIfNeeded();
            await page.screenshot({path: screenshots + "/scientific-review-decision.png"});
        }
        await detail.getByText("SQI-0132 · Evaluation evidence planned", {exact: true}).click();
        await detail.getByRole("link", {name: "Review this instance separately"}).click();
        await checkHelp(["pending", "reviewed", "deferred", "approved", "rejected"]);
        assert(await page.getByRole("radio", {name: "SQIs (2)"}).isChecked());
        await status("Evaluation evidence planned");
        const decision = detail.getByLabel("Proposed status");
        assert.equal(await decision.locator("option[value=reviewed]").count(), 1);
        assert.equal(await decision.locator("option[value=rejected]").count(), 1);
        assert.equal(await decision.inputValue(), "");
        await decision.selectOption("deferred");
        await evidence.fill("   ");
        await downloadButton.click();
        assert.deepEqual(await summary.getByRole("link").allTextContents(), ["SQI-0132"]);
        assert.match(await summary.textContent(), /Rationale, Evidence references/);
        assert.equal(downloadCount, 0);

        // A portable save preserves incomplete work and is rejected as a patch input.
        const [progressDownload] = await Promise.all([
            page.waitForEvent("download"), review.getByRole("button", {name: "Save progress"}).click(),
        ]);
        const progressPath = await progressDownload.path();
        const progress = JSON.parse(readFileSync(progressPath, "utf8"));
        assert.equal(progress.progress.decisions[1].evidence, "   ");
        assert.throws(() => execFileSync(process.env.PYTHON || "python", [
            "scripts/preview_review_decisions.py", "review/example-review-manifest.yaml", progressPath,
            "--compare-to", packet.revision.comparison_sha,
        ], {stdio: "pipe"}), /invalid or incomplete decision export/);
        const resumed = await browser.newPage({offline: true});
        await resumed.goto(url + "#review-SQI-0132");
        await resumed.locator("#review-packet").setInputFiles(packetPath);
        await resumed.locator("#review-import").setInputFiles(progressPath);
        await resumed.getByText("Drafts imported.").waitFor();
        assert.equal(await resumed.getByLabel("Evidence references").inputValue(), "   ");
        assert.equal(await resumed.getByLabel("Proposed status").inputValue(), "deferred");
        await resumed.close();

        // A complete draft with a filtered-out error in another record still blocks export.
        await detail.getByLabel("Rationale", {exact: true}).fill("Await evidence.");
        await switchQueue("SQ");
        await queue.getByRole("link", {name: "SQ-0127", exact: true}).click();
        await evidence.fill("");
        await downloadButton.click();
        assert.deepEqual(await summary.getByRole("link").allTextContents(), ["SQ-0127", "SQI-0132"]);
        await summary.getByRole("link", {name: "SQI-0132"}).click();
        assert.equal(await decision.inputValue(), "deferred");
        assert.equal(await evidence.getAttribute("aria-invalid"), "true");
        await evidence.fill("Pinned SQI binding and evaluation plan.");
        await summary.getByRole("link", {name: "SQ-0127"}).click();
        assert.equal(await detail.getByLabel("Rationale", {exact: true}).inputValue(),
            "Compare fixed and event-defined horizons.");
        await evidence.fill("Pinned temporal scope and pair assessment.");
        assert(!(await summary.isVisible()));
        await status("deferred 1");
        await status("Draft changes are in this tab.");
        await review.getByLabel("Finding rule").selectOption("");
        await review.getByLabel("Objective", {exact: true}).selectOption("");
        await switchQueue("SQI");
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
        assert.match(patch.toString(), /\+ {2}review_status: deferred/);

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
                [readiness.base_sha.slice(0, 7), readiness.base_sha, readiness.artifacts["release.patch"]]);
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
        await upload("import", {...draft, source_sha: packet.session.source_sha.slice(0, 7)});
        await status("differs from the open packet");
        await upload("import", {...draft, catalog_version: "wrong"});
        await status("differs from the open packet");
        await upload("import", {...draft, decisions: [...draft.decisions, {...draft.decisions[1], record_id: "SQI-9999"}]});
        await status("Could not import drafts.");
        await upload("import", draft);
        await status("Drafts imported.");
        await switchQueue("SQI");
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
        await clean.getByText(/exceeds 5 MiB.*--offline-batches/).waitFor();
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
        assert.equal(await clean.getByLabel("Proposed status").count(), 0);
        assert.deepEqual(errors, []);
        assert.deepEqual(requests, [url, url]);
        console.log("Scientific review browser flows passed.");
    } finally {
        await browser.close();
    }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
