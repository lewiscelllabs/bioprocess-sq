"use strict";

const assert = require("node:assert/strict");
const {mkdirSync} = require("node:fs");
const {join} = require("node:path");

// Run inside the existing Pages-path / disconnected-file harness.
module.exports = async function inspectProgress(page, url, hosted, screenshots) {
    await page.goto(url + "#benchmark");
    const catalog = await page.locator("#catalog-data").evaluate(node => JSON.parse(node.textContent));
    const {shared_study_plan: plan, execution_pilot: pilot, prototype, evaluations, qualification} = catalog.benchmark;
    const root = page.locator("#benchmark-progress");
    const metric = key => root.locator('[data-metric="' + key + '"]');
    const record = id => root.locator('[data-sqi="' + id + '"]');
    const pin = plan.catalog_pin;
    const check = async (key, ids) => {
        const rows = plan.mappings.filter(m => ids.has(m.sqi_id));
        assert.deepEqual(await metric(key).locator("b").allTextContents(), [
            String(new Set(rows.map(m => m.sq_id)).size), String(rows.length),
        ]);
        assert.deepEqual(await metric(key).locator("small").allTextContents(), ["/" + pin.questions, "/" + pin.instances]);
    };
    for (const key of ["planned", "partial", "unsupported"]) {
        await check(key, new Set(plan.mappings.filter(m => m.mapping_status === key).map(m => m.sqi_id)));
    }
    const recorded = new Set(evaluations.filter(e => e.result?.status === "verified-pass").map(e => e.instance_id));
    const failed = new Set();
    for (const m of plan.mappings) {
        for (const run of pilot.by_evaluation[m.eval_id] ?? []) {
            recorded.add(m.sqi_id);
            if (run.status === "verified-fail") failed.add(m.sqi_id);
        }
    }
    for (const run of prototype?.contexts ?? []) recorded.add(run.sqi);
    for (const run of catalog.benchmark.corpus.contexts) {
        if (["verified-pass", "verified-fail"].includes(run.execution.status)) recorded.add(run.sqi);
    }
    await check("recorded", recorded);
    await check("failed", failed);
    await check("limited", new Set(Object.values(qualification.by_instance).flat()
        .filter(q => q.evidence_status === "current" && q.assessment === "qualified-with-limitations").map(q => q.sqi.id)));
    assert.match(catalog.benchmark_revision, /^[0-9a-f]{64}$/);
    for (const revision of [catalog.build_provenance.sha, pin.commit, catalog.benchmark_revision]) {
        assert((await root.locator(".progress-history").textContent()).includes(revision));
    }
    if (screenshots) mkdirSync(screenshots, {recursive: true});
    for (const width of [320, 390, 1280]) {
        await page.setViewportSize({width, height: 960});
        await page.locator("#benchmark-tab").click();
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
        if (screenshots && hosted && width === 1280) await page.screenshot({path: join(screenshots, "benchmark-progress.png")});
    }
    await metric("failed").focus();
    await page.keyboard.press("Enter");
    assert.deepEqual(new Set(await root.locator("tbody tr").evaluateAll(nodes => nodes.map(n => n.dataset.sqi))), failed);
    assert.match(await record("SQI-0122").innerText(), /Passed[\s\S]*Failed · Rejected/);
    const miss = record("SQI-0005");
    assert.match(await miss.innerText(), /Limited/);
    if (screenshots && !hosted) await page.locator("#benchmark-assignments").screenshot({path: join(screenshots, "benchmark-failures.png")});
    await miss.locator('a[data-outcome="failed"]').click();
    assert.match(await page.locator('.execution-pilot details[open]').innerText(), /Reference type/);
    await page.reload();
    await page.locator('.execution-pilot details[open]').waitFor();
    await page.goto(url + "#benchmark");
    await metric("failed").click();
    await miss.locator('a[href^="#benchmark-fixture-"]').click();
    await page.locator("#benchmark-fixture-SQI-0005[open]").waitFor();
    await miss.locator("td:last-child a").click();
    await page.locator("#benchmark-EVAL-0005 .benchmark-qualification-records[open]").waitFor();
    await metric("abstained").click();
    assert.match(await record("SQI-0008").innerText(), /Provisional/);
    if (prototype?.state === "ready") {
        await root.locator('[data-source="prototype"]').click();
        for (const {sqi} of prototype.contexts) assert(await record(sqi).isVisible());
        assert.match(await record("SQI-0099").innerText(), /No matching prototype qualification/);
        await root.locator('a[href^="#benchmark-prototype-"]').first().click();
        await page.locator("#benchmark-prototype details[open]").waitFor();
    }
    await page.setViewportSize({width: 390, height: 960});
    await metric("unsupported").click();
    const gap = plan.mappings.find(r => r.mapping_status === "unsupported");
    assert((await record(gap.sqi_id).innerText()).includes(gap.unsupported_condition));
    assert((await record(gap.sqi_id).innerText()).includes("No verified execution"));
    assert((await record(gap.sqi_id).locator("a").last().getAttribute("href")).includes(pin.commit));
    if (screenshots && hosted) await page.screenshot({path: join(screenshots, "benchmark-gaps.png")});
    await root.locator("#progress-axis").selectOption("domains");
    await root.locator("#progress-level").selectOption("sq_id");
    await root.locator("#progress-measure").selectOption("unsupported");
    await root.locator('[data-group="' + gap.domains[0] + '"]').click();
    assert(await record(gap.sqi_id).isVisible());
    await root.locator("#progress-find").fill(gap.sqi_id);
    assert.equal(await root.locator("tbody tr").count(), 1);
    // Simulated future and stale states never touch the build or published data.
    await page.evaluate(() => {
        const b = JSON.parse(document.querySelector("#catalog-data").textContent).benchmark;
        const context = b.corpus.contexts[0];
        context.available = true;
        context.execution.status = "verified-pass";
        context.qualification.status = "provisional";
        const row = () => portfolioProgress(b).find(r => r.mapping.sqi_id === context.sqi);
        if (!["generated", "provisional", "passed"].every(tag => row().tags.has(tag))) throw Error("New evidence missing");
        context.link = "revised";
        if (row().tags.has("generated") || !row().tags.has("stale")) throw Error("Stale binding counted");
        b.execution_pilot.state = "stale";
        b.qualification.by_instance["SQI-0005"][0].evidence_status = "stale";
        const miss = portfolioProgress(b).find(r => r.mapping.sqi_id === "SQI-0005");
        if (!miss.tags.has("stale") || miss.tags.has("limited") || miss.tags.has("failed")) throw Error("Stale data counted");
    });
    await page.reload();
};
