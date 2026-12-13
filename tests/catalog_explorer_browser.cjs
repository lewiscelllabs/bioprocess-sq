"use strict";
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {createServer} = require("node:http");
const {once} = require("node:events");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright");

async function assertContributionLinks(page) {
    const repo = "https://github.com/lewiscelllabs/bioprocess-sq";
    const links = [
        ["contribution guide", repo + "/blob/main/CONTRIBUTING.md"],
        ["Propose a scientific question (SQ)", repo + "/issues/new?template=scientific_question.yml"],
        ["Propose a question instance (SQI)", repo + "/issues/new?template=question_instance.yml"],
        ["Propose a question pattern (SQP)", repo + "/issues/new?template=question_pattern.yml"],
        ["Give catalog feedback", repo + "/issues/new?template=catalog_feedback.yml"],
    ];
    const section = page.getByRole("region", {name: "Contribute to the catalog"});
    assert(await section.evaluate(node => node.closest("main").querySelector("header").contains(document.querySelector("#build-provenance"))
        && node.nextElementSibling.getAttribute("aria-labelledby") === "overview-heading"));
    assert.equal(await section.getByRole("link").count(), links.length);
    assert.equal(await section.getByRole("listitem").count(), links.length - 1);
    for (const width of [1280, 320]) {
        await page.setViewportSize({width, height: 850});
        await page.getByRole("link", {name: "Skip to question browser"}).focus();
        const buildSummary = page.locator("#build-provenance summary");
        if (await buildSummary.count()) {
            await page.keyboard.press("Tab");
            assert(await buildSummary.evaluate(node => node === document.activeElement));
        }
        await page.keyboard.press("Tab"); // Active explorer tab.
        await page.keyboard.press("Tab"); // Active explorer panel.
        for (const [name, href] of links) {
            const link = section.getByRole("link", {name, exact: true});
            assert(await link.isVisible());
            assert.equal(await link.evaluate(node => node.href), href);
            await page.keyboard.press("Tab");
            assert(await link.evaluate(node => node === document.activeElement), name + " should be next in Tab order");
            const box = await link.boundingBox();
            assert(box.x >= 0 && box.x + box.width <= width, name + " should fit at " + width + " px");
        }
    }
    await page.setViewportSize({width: 390, height: 850});
}

async function assertSharedStudyPlan(page, plan) {
    const section = page.locator("#benchmark-shared-study-plan");
    if (!plan) {
        assert(!await section.isVisible());
        return;
    }
    const {catalog_pin: pin, mappings} = plan;
    await section.getByText("Shared-study coverage plan", {exact: true}).click();
    assert.match(await section.locator("#benchmark-plan-pin").textContent(), new RegExp(pin.commit.slice(0, 7)));
    const count = section.locator("#benchmark-plan-count");
    assert.equal(await count.textContent(), `${pin.questions} of ${pin.questions} canonical SQs · ${pin.instances} of ${pin.instances} SQIs`);
    assert.equal(await section.locator("#benchmark-plan-rows details").count(), 12);
    await section.getByRole("button", {name: "Show more"}).click();
    assert.equal(await section.locator("#benchmark-plan-rows details").count(), 24);

    const status = section.getByLabel("Mapping status");
    await status.selectOption("unsupported");
    const gaps = mappings.filter(row => row.mapping_status === "unsupported");
    assert.equal(await section.locator("#benchmark-plan-rows details").count(), gaps.length);
    const first = gaps[0];
    const record = section.locator("#benchmark-plan-" + first.sqi_id);
    await record.locator("summary").click();
    assert(await record.getByText(first.unsupported_condition, {exact: true}).isVisible());
    assert.match(await record.getByRole("link", {name: first.eval_id}).getAttribute("href"), new RegExp(pin.commit));
    await section.getByLabel("Study family").selectOption(first.study);
    await section.getByLabel("Objective").selectOption(first.objective);
    await section.getByLabel("Domain").selectOption(first.domains[0]);
    assert(await record.isVisible());
    assert.equal(await section.locator("progress").last().getAttribute("max"), String(pin.instances));
    await status.selectOption("partial");
    assert(await section.getByText("No matching study assignments.").isVisible());
    assert(!await section.getByRole("button", {name: "Show more"}).isVisible());
    await page.setViewportSize({width: 320, height: 850});
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.setViewportSize({width: 390, height: 850});
    await section.getByText("Shared-study coverage plan", {exact: true}).click();
}

async function assertCoverageMatrix(page, index) {
    const matrix = page.getByRole("region", {name: "Scrollable objective by domain coverage"});
    const table = matrix.getByRole("table");
    const objective = Object.keys(index.objectives)[0];
    const [domain, count] = Object.entries(index.coverage[objective]).filter(([, total]) => total > 0).at(-1);
    const objectiveLabel = index.objectives[objective].label;
    const domainLabel = index.domains[domain].label;
    const cell = table.getByRole("button", {name: objectiveLabel + ", " + domainLabel + ": " + count, exact: true});
    const expectedIds = index.questions.filter(sq => sq.objective_id === objective && sq.domain_ids.includes(domain))
        .map(sq => sq.id).sort();

    for (const [width, key] of [[1280, "Enter"], [320, "Space"]]) {
        await page.setViewportSize({width, height: 850});
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
            "The page should fit at " + width + " px");
        assert(await matrix.evaluate(node => node.scrollWidth > node.clientWidth),
            "The matrix should scroll locally at " + width + " px");

        const splitWords = await table.locator("th").evaluateAll(headers => headers.flatMap(header => {
            const label = header.firstChild;
            return Array.from(label.textContent.matchAll(/\S+/g)).filter(word => {
                const range = document.createRange();
                range.setStart(label, word.index);
                range.setEnd(label, word.index + word[0].length);
                return range.getClientRects().length !== 1;
            }).map(word => word[0]);
        }));
        assert.deepEqual(splitWords, [], "Header words should stay intact at " + width + " px");

        await matrix.evaluate(node => { node.scrollLeft = 0; node.scrollTop = 0; });
        await matrix.focus();
        await page.keyboard.press("ArrowRight");
        await page.waitForFunction(() => document.getElementById("matrix").scrollLeft > 0);
        await page.keyboard.press("Tab");
        assert(await table.getByRole("button").first().evaluate(button => button === document.activeElement));

        await cell.focus();
        const rowHeader = table.getByRole("rowheader", {name: objectiveLabel, exact: true});
        const columnHeader = table.getByRole("columnheader", {name: domainLabel, exact: true});
        const frame = await matrix.boundingBox();
        const pinned = await rowHeader.boundingBox();
        const column = await columnHeader.boundingBox();
        const button = await cell.boundingBox();
        assert(Math.abs(pinned.x - frame.x) <= 2, "The objective label should stay at the left edge");
        assert(button.x >= pinned.x + pinned.width && button.x + button.width <= frame.x + frame.width,
            "Keyboard focus should bring the count into view beside the pinned label");
        assert(button.x >= column.x && button.x + button.width <= column.x + column.width,
            "The count should be aligned with its domain header");

        await page.keyboard.press(key);
        assert.deepEqual(await page.locator("#results details[id^=SQ-]").evaluateAll(nodes =>
            nodes.map(node => node.id).sort()), expectedIds);
        await page.getByRole("button", {name: "Clear search and filters"}).click();
    }
    await page.setViewportSize({width: 390, height: 850});
}

async function assertObjectiveNavigation(page, url, index) {
    await page.goto("about:blank");
    await page.goto(url + "#browser");
    const nav = page.getByRole("navigation", {name: "Scientific objectives"});
    const toggle = page.getByRole("button", {name: "Browse by objective", exact: true});
    const results = page.locator("#results");
    const cards = results.locator("details[id^=SQ-]");
    const heading = page.locator("#results-heading");
    const search = page.locator("#query");
    const objectives = Object.entries(index.objectives);
    const first = index.questions.find(sq => sq.instances.length && sq.objective_id === objectives[0][0]);
    const [secondId, {label: secondLabel}] = objectives[1];
    const secondName = new RegExp("^" + secondLabel + ", ");
    const group = results.locator(".objective-group").first();

    await page.setViewportSize({width: 1280, height: 850});
    assert(await nav.isVisible());
    assert.equal(await toggle.isVisible(), false);
    async function assertCounts(questions) {
        const rows = [["", {label: "All objectives"}], ...objectives];
        const buttons = nav.getByRole("button");
        assert.equal(await buttons.count(), rows.length);
        for (const [id, {label}] of rows) {
            const matching = id ? questions.filter(sq => sq.objective_id === id) : questions;
            const sqTotal = new Set(matching.map(sq => sq.id)).size;
            const sqiTotal = new Set(matching.flatMap(sq => sq.instances.map(sqi => sqi.id))).size;
            const sqLabel = sqTotal + (sqTotal === 1 ? " SQ" : " SQs");
            const sqiLabel = sqiTotal + (sqiTotal === 1 ? " SQI" : " SQIs");
            const button = nav.getByRole("button", {name: label + ", " + sqLabel + ", " + sqiLabel, exact: true});
            assert(await button.isVisible());
            assert.equal(await button.locator("span").last().textContent(), sqLabel + " · " + sqiLabel);
        }
    }
    const multi = index.questions.find(sq => sq.instances.length > 1 && sq.objective_id !== secondId);
    assert(multi, "Expected a canonical SQ with multiple SQIs outside the selected objective");
    await assertCounts(index.questions);

    await group.locator(":scope > summary").focus();
    await page.keyboard.press("Space");
    assert.equal(await group.getAttribute("open"), null);
    assert.equal(await page.locator("#" + first.id).isVisible(), false);
    await page.evaluate(id => { location.hash = id; }, first.id);
    await page.locator("#" + first.id + "[open]").waitFor();
    assert(await group.getAttribute("open") !== null);

    for (const [width, key] of [[1280, "Enter"], [320, "Space"]]) {
        await page.setViewportSize({width, height: 850});
        const mobile = width === 320;
        if (mobile) {
            assert.equal(await nav.isVisible(), false);
            await toggle.focus();
            await page.keyboard.press("Enter");
            assert.equal(await toggle.getAttribute("aria-expanded"), "true");
            await page.keyboard.press("Tab");
            assert(await nav.getByRole("button").first().evaluate(node =>
                node === document.activeElement && node.matches(":focus-visible")));
            await page.keyboard.press("Escape");
            assert.equal(await nav.isVisible(), false);
            assert(await toggle.evaluate(node => node === document.activeElement));
            await toggle.tap();
        }
        await assertCounts(index.questions);
        const second = nav.getByRole("button", {name: secondName});
        await second.focus();
        await page.keyboard.press(key);
        assert.equal(await heading.textContent(), secondLabel);
        assert(await heading.evaluate(node => {
            const box = node.getBoundingClientRect();
            return document.activeElement === node && box.top >=
                document.querySelector(".explorer-tabs").getBoundingClientRect().bottom && box.bottom < innerHeight;
        }));
        assert.deepEqual(await cards.evaluateAll(nodes => nodes.map(node => node.id).sort()),
            index.questions.filter(sq => sq.objective_id === secondId).map(sq => sq.id).sort());
        const firstResult = cards.first();
        await firstResult.locator(":scope > summary").click();
        const resultId = await firstResult.getAttribute("id");
        const instanceId = index.questions.find(sq => sq.id === resultId).instances[0].id;
        await firstResult.locator("#" + instanceId + " > summary").click();
        assert.equal(await firstResult.getByRole("link", {name: "Link to " + instanceId}).getAttribute("href"),
            "#" + instanceId);

        await search.fill(multi.instances[0].id);
        assert(await results.getByText("No matching questions.").isVisible());
        await page.evaluate(id => { location.hash = id; }, multi.instances[0].id);
        await page.locator("#sq-linked-record #" + multi.instances[0].id + "[open]").waitFor();
        await page.getByRole("tab", {name: "Benchmark Explorer", exact: true}).click();
        await page.getByRole("tab", {name: "SQ Explorer", exact: true}).click();
        assert.equal(await heading.textContent(), secondLabel);
        assert.equal(await search.inputValue(), multi.instances[0].id);
        if (mobile) {
            assert.equal(await nav.isVisible(), false);
            await toggle.tap();
        }
        assert.equal(await second.getAttribute("aria-pressed"), "true");
        await assertCounts([multi]);
        if (mobile) await toggle.tap();
        const scope = page.locator("#selects").getByLabel("Scope");
        await scope.selectOption(multi.scope);
        if (mobile) await toggle.tap();
        await assertCounts([multi]);
        await nav.getByRole("button", {name: /^All objectives, /}).click();
        assert.equal(await cards.first().getAttribute("id"), multi.id);
        await search.fill("");
        if (mobile) await toggle.tap();
        await assertCounts(index.questions.filter(sq => sq.scope === multi.scope));
        await page.getByRole("button", {name: "Clear search and filters"}).click();
        assert.equal(await heading.textContent(), "All objectives");
        assert.equal(await cards.count(), index.counts.questions);
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }
    await page.setViewportSize({width: 390, height: 850});
    await page.goto("about:blank");
    await page.goto(url + "#SQI-0134");
}

async function assertBuildProvenance(page, sha) {
    const disclosure = page.locator("#build-provenance details");
    const summary = disclosure.locator("summary");
    const full = disclosure.locator(":scope > code");
    for (const tab of ["SQ Explorer", "Benchmark Explorer", "Scientific Review"]) {
        await page.getByRole("tab", {name: tab, exact: true}).click();
        assert(await summary.isVisible());
        assert.equal(await summary.locator("code").textContent(), sha.slice(0, 7));
        assert(!(await full.isVisible()));
        await summary.focus();
        await page.keyboard.press("Enter");
        assert(await full.isVisible());
        assert.equal(await full.textContent(), sha);
        assert(await full.evaluate(node => node.getBoundingClientRect().right <= innerWidth));
        await page.keyboard.press("Space");
        assert(!(await full.isVisible()));
    }
}

async function assertExplorerTabs(page, url) {
    const sq = page.getByRole("tab", {name: "SQ Explorer", exact: true});
    const benchmark = page.getByRole("tab", {name: "Benchmark Explorer", exact: true});
    async function active(tab, other) {
        const panel = page.locator("#" + await tab.getAttribute("aria-controls"));
        assert.equal(await tab.getAttribute("aria-selected"), "true");
        assert.equal(await other.getAttribute("aria-selected"), "false");
        assert.equal(await other.getAttribute("tabindex"), "-1");
        assert(await panel.isVisible());
        assert.equal(await page.locator("#" + await other.getAttribute("aria-controls")).isVisible(), false);
    }
    async function headingInView(id) {
        assert(await page.locator(id).evaluate(node => {
            const tabs = document.querySelector(".explorer-tabs").getBoundingClientRect();
            const heading = node.getBoundingClientRect();
            return heading.top >= tabs.bottom - 1 && heading.bottom < innerHeight;
        }));
    }
    await page.goto(url);
    await active(sq, benchmark);
    const search = page.locator("#query");
    const grouping = page.getByLabel("Browse by");
    const benchmarkSearch = page.locator("#benchmark-query");
    const level = page.getByLabel("Coverage level");
    await search.fill("zzzxxyy");
    await grouping.selectOption("domain");
    for (const width of [1280, 320]) {
        await page.setViewportSize({width, height: 850});
        await page.locator("#support").evaluate(node => node.scrollIntoView());
        assert(await sq.evaluate(node => node.getBoundingClientRect().top < 20));
        await sq.focus();
        await page.keyboard.press("ArrowRight");
        await active(benchmark, sq);
        assert.equal(page.url(), url + "#benchmark");
        assert(await benchmark.evaluate(node => node === document.activeElement && node.matches(":focus-visible")));
        await headingInView("#benchmark-heading");
        if (width === 1280) {
            await benchmarkSearch.fill("zzzxxyy");
            await level.selectOption("sqi");
            await page.getByRole("button", {name: "Coverage gaps", exact: true}).click();
        }
        assert.equal(await benchmarkSearch.inputValue(), "zzzxxyy");
        assert.equal(await level.inputValue(), "sqi");
        assert.equal(await page.getByRole("button", {name: "Coverage gaps", exact: true}).getAttribute("aria-pressed"), "true");
        await benchmark.focus();
        await page.keyboard.press("Home");
        await active(sq, benchmark);
        await headingInView("#sq-heading");
        assert.equal(await search.inputValue(), "zzzxxyy");
        assert.equal(await grouping.inputValue(), "domain");
    }
    await page.goBack();
    await active(benchmark, sq);
    await page.goForward();
    await active(sq, benchmark);
    await page.evaluate(() => { location.hash = "SQI-0001"; });
    const instance = page.locator("#SQI-0001[open]");
    await instance.waitFor();
    await instance.getByRole("link", {name: "Inspect benchmark evidence"}).click();
    const evaluation = page.locator("#benchmark-EVAL-0001[open]");
    await evaluation.waitFor();
    await active(benchmark, sq);
    await page.goBack();
    await instance.waitFor();
    await active(sq, benchmark);
    assert.equal(await search.inputValue(), "zzzxxyy");
    await page.goForward();
    await evaluation.waitFor();
    assert.equal(await benchmarkSearch.inputValue(), "zzzxxyy");
    await page.reload();
    await evaluation.waitFor();
    await active(benchmark, sq);
    await page.goto(url + "#benchmark-fixture-SQI-0004");
    await page.locator("#benchmark-fixture-SQI-0004[open]").getByRole("table", {name: "Design balance"}).waitFor();
    await sq.tap();
    await active(sq, benchmark);
    await headingInView("#sq-heading");
    await benchmark.tap();
    await active(benchmark, sq);
    await headingInView("#benchmark-heading");
    await page.goto(url + "#SQ-0001");
    await page.locator("#SQ-0001[open]").waitFor();
    await active(sq, benchmark);
    await page.setViewportSize({width: 390, height: 850});
}

async function assertBenchmarkOverview(page, index) {
    const {datasets, evaluations, coverage} = index.benchmark;
    const available = Object.values(datasets).filter(dataset => dataset.available);
    const contributing = available.filter(dataset => dataset.unit_count !== null);
    const units = contributing.reduce((sum, dataset) => sum + dataset.unit_count, 0);
    const count = page.locator("#benchmark-count");
    const tiles = page.locator("#benchmark-cards > div, #benchmark-evidence-strip > div");
    const withStatus = status => evaluations.filter(entry => entry.result?.status === status);
    const missingData = evaluations.filter(entry => !datasets[entry.dataset_id]?.available);
    const missingResults = evaluations.filter(entry =>
        entry.evaluation.execution_status === "executed-synthetic" && !entry.result);
    const planned = evaluations.filter(entry => entry.evaluation.execution_status === "planned");
    const checks = [
        ["Available datasets", available.length, available.length, "datasets"],
        ...[["Computational fixtures", "computational-fixture"], ["Synthetic simulations", "synthetic-simulation"],
            ["Experimental datasets", "experimental-dataset"]].map(([label, type]) => {
            const total = available.filter(dataset => dataset.dataset_type === type).length;
            return [label, total, total, "datasets"];
        }),
        ["SQs with available data", coverage.sq.join(" / "), coverage.sq[0], "SQs"],
        ["SQIs with available data", coverage.sqi.join(" / "), coverage.sqi[0], "SQIs"],
        ["Runs, lots or other units counted across files",
            (contributing.length ? units : "Unknown") + " · " + contributing.length +
            (contributing.length === 1 ? " file" : " files"), contributing.length, "datasets"],
        ...[
            ["Verified passes", withStatus("verified-pass")],
            ["Verified failures", withStatus("verified-fail")],
            ["Stale or unverified", withStatus("unverified")],
            ["Planned evaluations", planned],
            ["Evaluations without available data", missingData],
            ["Runs listed without saved results", missingResults],
        ].map(([label, rows]) => [label, rows.length, rows.length, "evaluations", rows]),
    ];
    assert.equal(await tiles.count(), checks.length);
    for (const [label, value, total, noun, rows] of checks) {
        const tile = tiles.filter({has: page.getByText(label, {exact: true})});
        const help = tile.locator("summary");
        const explanation = tile.locator(".explorer-help p");
        assert.equal(await help.getAttribute("aria-label"), label + " help");
        const drillDown = tile.getByRole("button", {name: label + ": " + value, exact: true});
        await drillDown.focus();
        await page.keyboard.press("Tab");
        assert(await help.evaluate(node => node === document.activeElement));
        assert.equal(await explanation.isVisible(), false);
        await page.keyboard.press("Enter");
        assert(await explanation.isVisible());
        await page.keyboard.press("Space");
        assert.equal(await explanation.isVisible(), false);
        await page.locator("#benchmark-query").fill("no-match-query");
        await drillDown.press("Space");
        assert.equal(await count.textContent(), total + " matching " + noun);
        if (rows) {
            assert.deepEqual(await page.locator("#benchmark-results > details").evaluateAll(nodes =>
                nodes.map(node => node.id)), rows.slice(0, 12).map(entry => "benchmark-" + entry.evaluation.id));
        }
        if (noun === "SQs" || noun === "SQIs") {
            const key = noun === "SQs" ? "question_id" : "instance_id";
            const expected = [...new Set(evaluations.filter(entry => datasets[entry.dataset_id]?.available)
                .map(entry => "#" + entry[key]))].slice(0, 12);
            assert.deepEqual(await page.locator("#benchmark-results li > a").evaluateAll(nodes =>
                nodes.map(node => node.getAttribute("href"))), expected);
        }
        if (label.startsWith("Runs, lots") && contributing.length) {
            const details = page.locator("#benchmark-results #benchmark-" + contributing[0].id);
            await details.locator(":scope > summary").click();
            await details.getByText("Distinct independent units", {exact: true}).waitFor();
        }
    }
    const unitHelp = page.locator('summary[aria-label="Runs, lots or other units counted across files help"]');
    await unitHelp.tap();
    assert(await page.getByRole("link", {name: "Benchmark data and evidence guide"}).isVisible());
    await unitHelp.click();
    await page.getByRole("button", {name: "Clear filters", exact: true}).click();
    assert.equal(await count.textContent(), available.length + " matching datasets");
}

async function assertEvaluationDatasetLinks(page, revision) {
    const datasetPath = "synthetic/generated/SQI-0008.csv";
    await page.evaluate(() => { location.hash = "SQI-0008"; });
    const instance = page.locator("#SQI-0008");
    const dataset = instance.locator('dt:text-is("dataset ref") + dd');
    const source = dataset.getByRole("link", {name: datasetPath, exact: true});
    await source.waitFor();
    assert.equal(await source.textContent(), datasetPath);
    assert.equal(await source.evaluate(link => link.href),
        "https://github.com/lewiscelllabs/bioprocess-sq/blob/" + revision + "/" + datasetPath);
    await instance.getByRole("link", {name: "Source YAML", exact: true}).focus();
    await page.keyboard.press("Tab");
    assert(await source.evaluate(link => link === document.activeElement
        && link.matches(":focus-visible") && getComputedStyle(link).outlineStyle !== "none"));
    await page.keyboard.press("Tab");
    const evidence = instance.getByRole("link", {name: "Inspect benchmark evidence"});
    assert(await evidence.evaluate(link => link === document.activeElement));

    await page.evaluate(() => { location.hash = "SQI-0132"; });
    const missing = page.locator('#SQI-0132 dt:text-is("dataset ref") + dd');
    await missing.waitFor();
    assert.equal(await missing.textContent(), "No dataset linked");
    assert.equal(await missing.getByRole("link").count(), 0);
}

async function test() {
    const file = process.argv[2] || "explorer/index.html";
    const sourceBase = process.env.CATALOG_SOURCE_BASE;
    const projectPath = "/bioprocess-sq/";
    let server;
    let browser;
    try {
        let url = pathToFileURL(file).href;
        if (sourceBase) {
            const html = readFileSync(file);
            server = createServer((request, response) => {
                if (request.url !== projectPath) {
                    response.writeHead(404).end();
                    return;
                }
                response.writeHead(200, {"Content-Type": "text/html; charset=utf-8"}).end(html);
            });
            server.listen(0, "127.0.0.1");
            await once(server, "listening");
            url = `http://127.0.0.1:${server.address().port}${projectPath}`;
        }
        browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH});
        const page = await browser.newPage({viewport: {width: 390, height: 850}, hasTouch: true, offline: !sourceBase});
        const errors = [];
        const network = [];
        page.on("request", request => {
            if (/^https?:/.test(request.url())) network.push(request.url());
        });
        page.on("pageerror", error => errors.push(error.message));
        await assertExplorerTabs(page, url);
        await page.goto("about:blank");
        await page.goto(url + "#SQI-0134");
        const index = await page.locator("#catalog-data").evaluate(node => JSON.parse(node.textContent));
        const expectedSha = process.env.EXPECTED_BUILD_SHA;
        if (expectedSha) {
            assert.equal(index.build_provenance.sha, expectedSha);
            assert.match(await page.locator("#build-provenance").textContent(), /release tag:/i);
        }
        if (index.build_provenance?.sha) {
            await page.setViewportSize({width: 320, height: 850});
            await assertBuildProvenance(page, index.build_provenance.sha);
            await page.setViewportSize({width: 390, height: 850});
            await page.goto("about:blank");
            await page.goto(url + "#SQI-0134");
        }
        await assertObjectiveNavigation(page, url, index);
        await assertContributionLinks(page);
        assert(await page.locator("#cards").getByText(index.catalog_version, {exact: true}).isVisible());
        const evaluations = index.questions.flatMap(sq => sq.instances.map(sqi => sqi.evaluation).filter(Boolean));
        for (const [status, title, explanation] of [
            ["planned", "Evaluations planned", /describe a test and lack a runnable fixture and reference answer/],
            ["executed-synthetic", "Synthetic evaluations run",
                /ran on synthetic fixtures.*does not establish experimental validity or human scientific approval/],
        ]) {
            const tile = page.locator("#cards > div").filter({has: page.getByText(title, {exact: true})});
            const expectedCount = evaluations.filter(evaluation => evaluation.execution_status === status).length;
            assert.equal(await tile.locator("dd").first().textContent(), `${expectedCount} / ${evaluations.length}`);
            const help = tile.locator("summary");
            const text = tile.locator(".explorer-help p");
            assert.equal(await help.getAttribute("aria-label"), title + " help");
            assert.equal(await text.isVisible(), false);
            await help.focus();
            await page.keyboard.press("Enter");
            assert(await text.isVisible());
            assert.match(await text.textContent(), explanation);
            assert.match(await text.textContent(), /denominator is all evaluation records/);
            await page.keyboard.press("Space");
            assert.equal(await text.isVisible(), false);
            await help.tap();
            assert(await text.isVisible());
            await help.click();
            assert.equal(await text.isVisible(), false);
        }
        assert(await page.locator("#SQ-0130[open] #SQI-0134[open]").isVisible());
        assert(await page.locator("#SQI-0134").getByRole("heading", {name: "Evaluation plan", exact: true}).isVisible());
        const guide = "https://github.com/lewiscelllabs/bioprocess-sq/blob/main/docs/catalog-review.md";
        const versionHelp = page.locator('summary[aria-label="Catalog version help"]');
        const releaseLink = page.getByRole("link", {name: "Release checklist"});
        assert.equal(await releaseLink.count(), 0);
        await versionHelp.focus();
        await page.keyboard.press("Enter");
        assert(await releaseLink.isVisible());
        await page.keyboard.press("Tab");
        assert(await releaseLink.evaluate(link => link === document.activeElement));
        assert.equal(await releaseLink.getAttribute("href"), guide + "#release-checklist");
        await versionHelp.click();
        assert.equal(await releaseLink.count(), 0);
        await versionHelp.click();
        assert(await releaseLink.isVisible());
        await versionHelp.click();
        await page.locator('summary[aria-label="Catalog review help"]').tap();
        const reviewLink = page.getByRole("link", {name: "Review scope and decisions"});
        assert(await reviewLink.isVisible());
        assert.equal(await reviewLink.getAttribute("href"), guide + "#review-scope-and-decisions");
        await page.locator('summary[aria-label="Catalog review help"]').tap();
        assert.equal(await reviewLink.count(), 0);
        const expectedBase = sourceBase || "../catalog/";
        const githubBase = "https://github.com/lewiscelllabs/bioprocess-sq/blob/";
        const fallbackText = /Overview source links use the default branch/;
        async function assertOverviewSources(overviewBase, fallback) {
            const cards = page.locator("#cards");
            const sources = [
                ["Canonical SQs", "questions.yaml"], ["Objectives", "objectives.yaml"],
                ["Domains", "domains.yaml"], ["Patterns", "patterns.yaml"],
                ["SQIs", "instances.yaml"], ["Evaluation plans", "evaluations.yaml"],
                ["Evaluations planned", "evaluations.yaml"], ["Synthetic evaluations run", "evaluations.yaml"],
            ];
            for (const [title, file] of sources) {
                const link = cards.getByRole("link", {name: title + " (" + file + ")", exact: true});
                assert(await link.isVisible());
                assert.equal(await link.getAttribute("href"), overviewBase + file);
            }
            for (const file of ["questions.yaml", "instances.yaml"]) {
                const link = cards.getByRole("link", {name: file + " (SQs with instances)", exact: true});
                assert.equal(await link.getAttribute("href"), overviewBase + file);
            }
            await cards.getByRole("link", {name: "Canonical SQs (questions.yaml)", exact: true}).focus();
            await page.keyboard.press("Tab");
            assert(await cards.getByRole("link", {name: "Objectives (objectives.yaml)", exact: true})
                .evaluate(node => document.activeElement === node));
            assert.equal(await page.getByText(fallbackText).isVisible(), fallback);
        }
        await assertOverviewSources(sourceBase || githubBase + (index.build_provenance?.sha || "main") + "/catalog/",
            !sourceBase && !index.build_provenance?.sha);
        const question = page.locator("#SQ-0130");
        const instance = page.locator("#SQI-0134");
        assert.equal(await question.getByRole("link", {name: "Source YAML", exact: true}).first().getAttribute("href"),
            expectedBase + "questions.yaml");
        assert.equal(await instance.getByRole("link", {name: "Source YAML", exact: true}).getAttribute("href"),
            expectedBase + "instances.yaml");
        assert.equal(await instance.getByRole("link", {name: "Evaluation source YAML", exact: true}).getAttribute("href"),
            expectedBase + "evaluations.yaml");
        await instance.getByRole("link", {name: "Link to SQI-0134"}).click();
        assert.equal(page.url(), url + "#SQI-0134");
        assert.equal(await page.locator("#results details[id^=SQ-]").count(), index.counts.questions);
        assert.equal(await page.locator("#support details").count(), index.counts.supporting);
        const supportSection = page.getByRole("region", {name: "Supporting questions", exact: true});
        const supportHelp = supportSection.locator("#support-help summary");
        const supportExample = supportSection.getByText(/Which runs have daily titer measurements through day 8/);
        const supportObjective = supportSection.getByText(/They have no scientific Objective label/);
        assert.equal(await supportHelp.getAttribute("aria-label"), "Supporting questions help");
        assert.equal(await supportExample.isVisible(), false);
        await page.locator("#support summary").first().focus();
        await page.keyboard.press("Shift+Tab");
        assert(await supportHelp.evaluate(node => node === document.activeElement
            && node.matches(":focus-visible") && getComputedStyle(node).outlineStyle !== "none"
            && parseFloat(getComputedStyle(node).outlineWidth) > 0));
        for (const toggle of [
            () => page.keyboard.press("Enter"),
            () => supportHelp.click(),
            () => supportHelp.tap(),
        ]) {
            await toggle();
            assert(await supportExample.isVisible());
            assert.match(await supportObjective.textContent(), /counts them separately from canonical scientific questions/);
            assert(await supportObjective.isVisible());
            await toggle();
            assert.equal(await supportExample.isVisible(), false);
        }
        assert.equal(await page.locator("#matrix").getByRole("table").count(), 1);
        await assertCoverageMatrix(page, index);
        await page.getByLabel("Browse by").selectOption("domain");
        assert.equal(await page.locator("#results details").count(), index.counts.questions);
        const search = page.getByRole("searchbox", {name: "Search canonical questions"});
        const searchHelp = page.locator('#search-help summary[aria-label="Search help"]');
        const searchHelpText = page.locator("#search-help-text");
        assert.equal(await searchHelpText.isVisible(), false);
        await search.focus();
        await page.keyboard.press("Tab");
        assert(await searchHelp.evaluate(node => node === document.activeElement));
        await page.keyboard.press("Enter");
        assert(await searchHelpText.isVisible());
        assert.equal(await searchHelpText.textContent(),
            "Lexical search matches the words you type and supports exact SQ and SQI IDs. "
            + (index.semantic?.version === 1
                ? "Semantic search helps find related questions even when they use different wording. "
                    + "For example, try “When will the culture run out of glucose?” Both run in your browser."
                : "It runs in your browser."));
        await page.keyboard.press("Space");
        assert.equal(await searchHelpText.isVisible(), false);
        await searchHelp.tap();
        assert(await searchHelpText.isVisible());
        await searchHelp.click();
        assert.equal(await searchHelpText.isVisible(), false);
        await search.fill("glucose through day 5 and follow-up to day 10");
        assert.equal(await page.locator("#results details").first().getAttribute("id"), "SQ-0130");
        assert(await page.locator("#results mark").first().isVisible());
        if (sourceBase) assert.equal(index.semantic?.version, 1);
        if (index.semantic) {
            assert.match(await page.locator("#search-mode").textContent(), /Semantic and lexical/);
            await search.fill("Foresee food supply disappearance");
            const topFive = await page.locator("#results details[id^=SQ-]").evaluateAll(nodes =>
                nodes.slice(0, 5).map(node => node.id));
            assert(topFive.includes("SQ-0130"));
        } else {
            assert.match(await page.locator("#search-mode").textContent(), /Lexical search/);
        }
        await search.fill("SQ-0001");
        assert.equal(await page.locator("#count").textContent(), "1 of " + index.counts.questions + " canonical questions");
        await search.fill("zzzxxyy");
        assert(await page.getByText("No matching questions.").isVisible());
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
        const benchmark = page.getByRole("region", {name: "Benchmark Explorer"});
        const benchmarkSearch = benchmark.getByRole("searchbox");
        await page.getByRole("link", {name: "Open Benchmark Explorer"}).click();
        assert.equal(page.url(), url + "#benchmark");
        const datasetCount = Object.values(index.benchmark.datasets).filter(dataset => dataset.available).length;
        assert.equal(await benchmark.locator("#benchmark-count").textContent(), datasetCount + " matching datasets");
        assert.equal(await benchmark.locator(".benchmark-dataset").count(), 12);
        assert.equal(await benchmark.locator("#benchmark-results > [id^=benchmark-EVAL]").count(), 0);
        await assertBenchmarkOverview(page, index);
        await assertSharedStudyPlan(page, index.benchmark.shared_study_plan);
        const matrix = benchmark.getByRole("region", {name: "Benchmark coverage matrix"});
        await benchmark.getByLabel("Coverage level").selectOption("sqi");
        const covered = matrix.locator(".benchmark-covered").first();
        await covered.focus();
        await page.keyboard.press("Enter");
        assert.equal(await benchmark.getByRole("button", {name: "Datasets", exact: true}).getAttribute("aria-pressed"), "true");
        const gap = matrix.locator(".benchmark-gap").first();
        await gap.focus();
        await page.keyboard.press("Space");
        assert.equal(await benchmark.getByRole("button", {name: "Coverage gaps", exact: true}).getAttribute("aria-pressed"), "true");
        await benchmark.getByRole("button", {name: /Planned evaluations:/}).click();
        const plannedCount = index.benchmark.evaluations.filter(entry =>
            entry.evaluation.execution_status === "planned").length;
        assert.equal(await benchmark.locator("#benchmark-count").textContent(), plannedCount + " matching evaluations");
        await benchmark.getByRole("button", {name: "Show more"}).click();
        assert.equal(await benchmark.locator("#benchmark-results > details").count(), 24);
        await benchmark.getByRole("button", {name: "Datasets", exact: true}).click();
        await benchmark.getByRole("button", {name: "Clear filters"}).click();
        await benchmark.locator("#benchmark-filters").getByLabel("Family").selectOption("Media and feed interventions");
        assert.match(await benchmark.locator("#benchmark-count").textContent(), /[1-9] matching datasets/);
        await benchmark.getByRole("button", {name: "Clear filters"}).click();
        await benchmarkSearch.fill("peak viable-cell density");
        const dataset = benchmark.locator("#benchmark-fixture-SQI-0001");
        await dataset.locator(":scope > summary").focus();
        await page.keyboard.press("Enter");
        await dataset.getByRole("table", {name: /Data preview/}).waitFor();
        assert.match(await dataset.locator("figcaption").textContent(), /10\^6 cells\/mL/);
        assert.equal(await dataset.getByRole("table", {name: /Data preview/}).locator("tbody tr").count(), 6);
        await dataset.locator("#benchmark-EVAL-0001 > summary").click();
        await dataset.getByRole("link", {name: "Open SQI-0001 in SQ Explorer"}).click();
        assert.equal(page.url(), url + "#SQI-0001");
        await page.locator("#SQI-0001").getByRole("link", {name: "Inspect benchmark evidence"}).click();
        const directEvaluation = benchmark.locator("#benchmark-EVAL-0001[open]");
        assert.match(await directEvaluation.textContent(), /Synthetic test passed/);
        if (index.benchmark.qualification) {
            const legacy = directEvaluation.locator(".benchmark-qualification-records");
            await legacy.locator(":scope > summary").click();
            await legacy.getByText(/QUAL-0001-FIXTURE .* Qualified for stated scope/).click();
            assert(await legacy.getByText("Human scientific review", {exact: true}).isVisible());
            assert(await legacy.getByText("Pending", {exact: true}).isVisible());
            await legacy.getByText("Review criteria", {exact: true}).click();
            assert(await legacy.getByText(/Independent experimental units · Supported/).isVisible());
            await page.goto(url + "#benchmark-EVAL-0099");
            const stub = page.locator("#benchmark-EVAL-0099[open] .benchmark-qualification-records");
            await stub.locator(":scope > summary").click();
            assert(await stub.getByText(/QUAL-0099-FEED .* Unsuitable/).isVisible());
            await stub.getByText(/QUAL-0099-CONFOUNDED .* Qualified for stated scope/).click();
            assert(await stub.getByText("Insufficient evidence", {exact: true}).isVisible());
            await stub.locator(":scope > details[open]").getByText("Review criteria", {exact: true}).click();
            assert(await stub.getByText("Estimand identifiability · Unsupported", {exact: true}).isVisible());
        }
        if (index.benchmark.execution_pilot?.state === "ready") {
            const pilot = index.benchmark.execution_pilot;
            const notices = await page.evaluate(() => [
                {state: "missing"},
                {state: "stale", reason: "artifact-unverified"},
                {state: "stale", reason: "inputs-changed"},
                {state: "ready", environment: "changed"},
                {state: "ready"},
            ].map(executionEvidenceNotice));
            assert.match(notices[0], /evidence is missing/);
            assert.match(notices[1], /could not be verified.*Scores are withheld/);
            assert.match(notices[2], /inputs differ.*Scores are withheld/);
            assert.match(notices[3], /different runtime.*scores remain available/);
            assert.equal(notices[4], null);
            const notice = benchmark.locator("#benchmark-qualification-coverage").getByText(notices[3], {exact: true});
            const dashboardNotice = benchmark.locator('[data-source="pilot"]').getByText(notices[3], {exact: true});
            assert.equal(await notice.count(), pilot.environment === "changed" ? 1 : 0);
            assert.equal(await dashboardNotice.count(), pilot.environment === "changed" ? 1 : 0);
            assert.equal(Object.values(pilot.by_evaluation).flat().length, 15);
            assert.doesNotMatch(JSON.stringify(pilot), /REF-|BIND-|precision_requirement|harvest_qp|value_source|partitions|oracle_artifact/);
            const openPilot = async id => {
                await page.goto(url + "#benchmark-EVAL-" + id);
                const section = page.locator("#benchmark-EVAL-" + id + "[open] .execution-pilot");
                await section.waitFor();
                return section;
            };
            const screen = await openPilot("0122");
            assert.equal(await screen.locator("details").count(), 2);
            await screen.locator("summary").first().click();
            assert(await screen.locator("figure svg").isVisible());
            assert.match(await screen.textContent(), /0\.86303/);
            assert.match(await screen.textContent(), /0\.61588.*1\.0835/);
            assert.match(await screen.textContent(), /Scorer rejected the answer · Computational failure/);
            assert.match(await screen.textContent(), /qualification is pending/);
            await page.setViewportSize({width: 320, height: 850});
            assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
            const lots = await openPilot("0005");
            await lots.locator("summary").first().click();
            // #33 surfaced a unit-conflict banner here because SQI-0005 specifies uM
            // while the reference manifest specified mg/L. The #203 correction resolved
            // that at the source, so the banner must no longer appear. The rendering
            // capability in benchmark.js and its copy in messages.yaml stay as a live
            // guard for any future disagreement.
            assert.equal(await lots.getByText(/Unit conflict/).count(), 0);
            await lots.locator("summary").last().click();
            assert.match(await lots.textContent(), /paired-bootstrap v1.0.0 · Computational failure/);
            assert.match(await lots.textContent(), /0\.166.*0\.1969/);
            assert.match(await (await openPilot("0008")).textContent(), /Method abstained · Computational pass/);
            assert.match(await (await openPilot("0012")).textContent(), /separate implementation/);
        }
        await page.setViewportSize({width: 320, height: 850});
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
        await page.goto(url + "#benchmark-fixture-SQI-0004");
        const intervention = benchmark.locator("#benchmark-fixture-SQI-0004[open]");
        await intervention.getByRole("table", {name: "Design balance"}).waitFor();
        assert.match(await intervention.locator(".benchmark-histogram").textContent(), /16 rows in full file/);
        await benchmark.getByText("Inspect dataset completeness", {exact: true}).click();
        await benchmark.getByRole("table", {name: /Variable completeness/}).waitFor();
        assert.match(await benchmark.locator("#benchmark-missingness").textContent(), /Column absent/);
        await page.setViewportSize({width: 390, height: 850});
        await assertEvaluationDatasetLinks(page, index.build_provenance?.sha || "main");
        if (!sourceBase && index.build_provenance?.sha) {
            const html = readFileSync(file, "utf8").replace(
                /(<script id="catalog-data" type="application\/json">)([^<]*)/,
                (_, open, json) => open + JSON.stringify({...JSON.parse(json), build_provenance: null})
                    .replaceAll("<", "\\u003c"));
            await page.goto("about:blank");
            await page.setContent(html);
            await assertOverviewSources(githubBase + "main/catalog/", true);
            await assertEvaluationDatasetLinks(page, "main");
        }
        // Changing the displayed evidence label must preserve filter values and tile counts.
        const renamed = 'Passed fixture <strong>as literal text</strong>';
        const revisedCopy = readFileSync(file, "utf8").replace(
            /(<script id="explorer-messages" type="application\/json">)([^<]*)/,
            (_, open, json) => {
                const messages = JSON.parse(json);
                messages["evaluation.verified-pass"] = renamed;
                return open + JSON.stringify(messages).replaceAll("<", "\\u003c");
            });
        await page.goto("about:blank");
        await page.setContent(revisedCopy);
        await page.locator("#benchmark-tab").click();
        const evidenceFilter = page.locator("#benchmark-status");
        assert.equal(await evidenceFilter.locator('option[value="verified-pass"]').textContent(), renamed);
        assert.equal(await evidenceFilter.locator("strong").count(), 0);
        await evidenceFilter.selectOption("verified-pass");
        const passed = new Set(index.benchmark.evaluations
            .filter(entry => entry.result?.status === "verified-pass").map(entry => entry.dataset_id));
        assert.equal(await page.locator("#benchmark-count").textContent(), passed.size + " matching datasets");
        await page.locator("#sq-tab").click();
        assert.equal(await page.locator('#selects option[value="planned"]').textContent(), "Planned");
        assert(await page.evaluate(() => sqCountLabel(1) === "1 SQ" && sqCountLabel(2) === "2 SQs"));
        assert(await page.evaluate(() => {
            try { formatMessage("shared.fraction", {count: "2", total: 3}); }
            catch (error) { return error.message.includes("Invalid parameter count"); }
            return false;
        }));
        // Exercise unavailable data, absent evidence, and zero contributing files.
        const mixed = readFileSync(file, "utf8").replace(
            /(<script id="catalog-data" type="application\/json">)([^<]*)/,
            (_, open, json) => {
                const modified = JSON.parse(json);
                const {datasets, evaluations, coverage} = modified.benchmark;
                const executed = evaluations.filter(entry => entry.evaluation.execution_status === "executed-synthetic");
                datasets[executed[0].dataset_id].available = false;
                executed[0].result = null;
                executed[1].result = null;
                executed[2].result.status = "verified-fail";
                executed[3].result.status = "unverified";
                for (const dataset of Object.values(datasets)) dataset.unit_count = null;
                const covered = evaluations.filter(entry => datasets[entry.dataset_id]?.available);
                coverage.sq[0] = new Set(covered.map(entry => entry.question_id)).size;
                coverage.sqi[0] = new Set(covered.map(entry => entry.instance_id)).size;
                return open + JSON.stringify(modified).replaceAll("<", "\\u003c");
            });
        await page.goto("about:blank");
        await page.setContent(mixed);
        const modified = await page.locator("#catalog-data").evaluate(node => JSON.parse(node.textContent));
        await page.getByRole("tab", {name: "Benchmark Explorer", exact: true}).click();
        await assertBenchmarkOverview(page, modified);
        assert.deepEqual(errors, []);
        if (sourceBase) assert(network.length > 0 && network.every(request => request === url));
        else assert.deepEqual(network, []);
        console.log(`Chromium checks passed at 320, 390, and 1280 px (${sourceBase ? projectPath : "offline"}).`);
    } finally {
        await browser?.close();
        server?.close();
    }
}
test().catch(error => { console.error(error); process.exitCode = 1; });
