"use strict";

// Exercise the real Pages directory (including its review chunks) and the
// standalone artifact. Never follow an external link or submit a decision.
const assert = require("node:assert/strict");
const {once} = require("node:events");
const {readFileSync, readdirSync, mkdirSync} = require("node:fs");
const {createServer} = require("node:http");
const {join} = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright");

const [offline, site, screenshots] = process.argv.slice(2);
const pin = "95b6d11cb7ebdc3f0b9634b53038e535495b6dfe";
const prefix = "/bioprocess-sq/";
const read = file => readFileSync(file, "utf8");
const sensitive = /REF-feed-|REF-phosphate-|BIND-0099-|BIND-0217-|interface-v0\/oracle|planted-effects\.yaml|deliberately_non_identifiable|withheld_pathways|pass_criterion/;

async function inspect(page, url, hosted) {
    await page.goto(url + "#benchmark-corpus");
    const index = await page.locator("#catalog-data").evaluate(node => JSON.parse(node.textContent));
    const corpus = index.benchmark.corpus;
    assert.equal(corpus.state, "ready");
    assert.equal(corpus.pin.commit, pin);
    const panel = page.locator("#benchmark-corpus");
    assert(await panel.evaluate(node => node.open));
    assert.equal(await panel.locator("tbody tr").count(), corpus.preview.rows.length);
    assert.equal(await panel.locator(".corpus-time").count(), corpus.preview.rows.length);
    assert(await panel.getByText("Delayed result").isVisible());
    assert.equal(await panel.locator('a[href*="/' + pin + '/catalog/questions.yaml"]').count(), 1);
    const rows = corpus.contexts;
    const distinct = new Set(rows.map(row => row.sqi)).size;
    assert(rows.length > distinct);
    assert.equal(corpus.coverage.proposed.sqi, distinct);
    assert.equal(corpus.coverage.available.sqi, 0);
    assert.match(await panel.locator(".corpus-counts").innerText(), new RegExp(distinct + " / 286 SQIs"));
    const context = rows.find(row => row.link === "current");
    const fragment = "#benchmark-context-" + context.id;
    await page.goto(url + fragment);
    const detail = page.locator(fragment);
    assert(await detail.evaluate(node => node.open && node.querySelector("summary") === document.activeElement));
    assert.match(await detail.innerText(), /Pending assessment/);
    assert.match(await detail.innerText(), /Computational independence/);
    for (const width of [320, 390, 1280]) {
        await page.setViewportSize({width, height: 1450});
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }
    if (screenshots && hosted) {
        mkdirSync(screenshots, {recursive: true});
        await panel.evaluate(node => node.scrollIntoView({block: "center"}));
        await panel.screenshot({path: join(screenshots, "shared-study-pilot.png")});
    }
    for (const target of ["#" + context.sqi, "#benchmark-" + context.evaluation]) {
        await detail.locator('a[href="' + target + '"]').click();
        const links = page.locator(target + ' a[href^="#benchmark-context-"]');
        assert.equal(await links.count(), rows.filter(row => row.sqi === context.sqi).length);
        await page.locator(target + ' a[href="' + fragment + '"]').click();
        assert(await detail.isVisible());
    }
    await page.goto(url + "#benchmark-context-removed");
    assert.match(await panel.locator('[role="status"]').innerText(), /unavailable/);
    if (!hosted || !index.hosted_review) return;
    const review = JSON.parse(read(join(site, "review/index.json")));
    assert.equal(review.session.source_sha, index.build_provenance.sha);
    const status = new Map(index.questions.flatMap(q => [q, ...q.instances].map(r => [r.id, r.review_status])));
    for (const row of review.session.scope.exclude) status.delete(row.id);
    assert.deepEqual(new Map(review.queue.map(r => [r.id, r.review_status])), status);
    await page.goto(url + "#review-" + context.sqi);
    await page.locator("#review-hosted").click();
    await page.locator('#review-detail a[href="' + fragment + '"]').waitFor();
    assert.equal(await page.locator("#review-queue a").count(), review.queue.filter(r => r.kind === "SQI").length);
    assert(await page.locator("#review-source").textContent().then(t => t.includes(review.session.source_sha)));
    // A historical offline packet might have been current at its own build.
    // On Pages a comparison with another revision permits inspection only.
    const id = context.sqi;
    const chunk = JSON.parse(read(join(site, "review", review.chunks[id] + ".json")));
    const historical = {
        version: 1, revision: {status: "current", comparison_sha: pin}, advisory_findings: [],
        session: {...review.session, source_sha: pin, prior_decisions: [], scope: {include: [{id}], exclude: []}},
        queue: review.queue.filter(r => r.id === id), packets: {[id]: chunk.packet},
    };
    await page.locator('#review-detail a[href="' + fragment + '"]').click();
    assert(await detail.isVisible());
    await page.goto(url + "#review-" + id);
    await page.locator("#review-packet").setInputFiles({
        name: "historical.json", mimeType: "application/json", buffer: Buffer.from(JSON.stringify(historical)),
    });
    await page.locator("#review-revision").filter({hasText: "different build"}).waitFor();
    assert(await page.locator("#review-import").isDisabled());
    assert.equal(await page.locator("#review-detail .review-form").count(), 0);
    assert.equal(await page.locator('#review-detail a[href^="#benchmark-context-"]').count(), 0);
    assert(await page.locator("#review-submit").isHidden());
}

async function variants(page) {
    const replace = async mutate => {
        const html = read(offline).replace(/(<script id="catalog-data" type="application\/json">)([^<]*)/,
            (_, start, data) => {
                const index = JSON.parse(data);
                mutate(index.benchmark.corpus);
                return start + JSON.stringify(index).replaceAll("<", "\\u003c");
            });
        await page.goto("about:blank");
        await page.setContent(html);
        await page.locator("#benchmark-tab").click();
        await page.locator("#benchmark-corpus > summary").click();
    };
    const panel = page.locator("#benchmark-corpus");
    await replace(c => {
        c.comparison.added_sq++;
        c.contexts[0].link = "mismatch";
        c.contexts[1].link = "revised";
        c.contexts[0].execution.status = "verified-fail";
        c.contexts[0].qualification.status = "unsupported";
        c.contexts[1].execution.status = "verified-pass";
        c.contexts[1].qualification.status = "provisional";
    });
    assert.match(await panel.innerText(), /Outside V1/);
    for (const [i, warning, label] of [[0, /superseded/, /Unsupported/], [1, /has changed/, /Provisional/]]) {
        const detail = panel.locator("details").nth(i);
        await detail.locator("summary").click();
        assert.equal(await detail.locator('a[href^="#benchmark-EVAL-"]').count(), 0);
        assert.match(await detail.innerText(), warning);
        assert.match(await detail.innerText(), label);
        assert.match(await detail.innerText(), i ? /test passed/ : /test failed/);
    }
    await replace(c => { c.contexts = []; c.preview = {rows: [], total: 0}; });
    assert.match(await panel.innerText(), /No public observations/);
    assert.match(await panel.innerText(), /No evaluation contexts/);
    for (const state of ["stale", "unavailable"]) {
        await replace(c => { c.state = state; });
        assert.match(await panel.innerText(), /withheld|unavailable/);
        assert.equal(await panel.locator("table, details").count(), 0);
        await page.locator("#sq-tab").click();
        assert(await page.locator("#cards").isVisible());
    }
}

async function main() {
    const files = [offline, join(site, "index.html"), ...readdirSync(join(site, "review")).map(f => join(site, "review", f))];
    for (const file of files) assert(!sensitive.test(read(file)), "Unexpected restricted field in " + file);
    const server = createServer((req, res) => {
        const path = new URL(req.url, "http://localhost").pathname;
        const file = path.slice(prefix.length) || "index.html";
        if (!path.startsWith(prefix) || !/^(index\.html|review\/(index|[a-f0-9]{64})\.json)$/.test(file)) {
            return res.writeHead(404).end();
        }
        res.setHeader("Content-Type", file.endsWith("html") ? "text/html" : "application/json");
        res.end(read(join(site, file)));
    }).listen(0, "127.0.0.1");
    await once(server, "listening");
    let browser;
    try {
        browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH});
        const errors = [];
        for (const hosted of [false, true]) {
            const page = await browser.newPage({offline: !hosted});
            page.setDefaultTimeout(8000);
            page.on("pageerror", err => errors.push(err.message));
            const url = hosted ? "http://127.0.0.1:" + server.address().port + prefix : pathToFileURL(offline).href;
            await inspect(page, url, hosted);
            if (!hosted) await variants(page);
            await page.close();
        }
        assert.deepEqual(errors, []);
        console.log("Pilot, historical links, review scope and disclosure checks passed across", files.length, "files.");
    } finally {
        await browser?.close();
        server.close();
    }
}

main().catch(err => {console.error(err); process.exitCode = 1;});
