"use strict";

const assert = require("node:assert/strict");
const {once} = require("node:events");
const {readFile} = require("node:fs/promises");
const {createServer} = require("node:http");
const {join, resolve} = require("node:path");
const {chromium} = require("playwright");

const root = resolve(process.argv[2] || "explorer/pilot");
const prefix = "/bioprocess-sq/pilot/";
const files = {
    "": ["index.html", "text/html"],
    "pilot.css": ["pilot.css", "text/css"],
    "pilot.js": ["pilot.js", "text/javascript"],
    "manifest.json": ["manifest.json", "application/json"],
    "schema.json": ["schema.json", "application/json"],
};
const server = createServer(async (request, response) => {
    const file = request.url.startsWith(prefix) && files[request.url.slice(prefix.length)];
    if (!file) { response.writeHead(404).end(); return; }
    const [name, mime] = file;
    response.writeHead(200, {"Content-Type": mime});
    response.end(await readFile(join(root, name)));
});

async function run() {
    server.listen(0, "127.0.0.1");
    await once(server, "listening");
    const launchOptions = process.env.PILOT_CHROMIUM ? {executablePath: process.env.PILOT_CHROMIUM} : {};
    const browser = await chromium.launch(launchOptions);
    try {
        const page = await browser.newPage();
        const url = "http://127.0.0.1:" + server.address().port + prefix;
        await page.goto(url);
        const chooser = page.getByLabel("Pilot example", {exact: true});
        await chooser.waitFor();
        await page.getByLabel("Assigned units per condition", {exact: true}).waitFor();
        assert.equal(await page.getByLabel("Parent SQ", {exact: true}).inputValue(), "SQ-0092");
        assert.match(await page.getByRole("region", {name: "Evaluation for the source example"}).innerText(), /EVAL-0099/);
        await page.getByText("Field guide", {exact: true}).click();
        const windowHelp = page.locator("#help-window-start");
        assert(!(await windowHelp.isVisible()));
        await page.getByRole("checkbox", {name: "Observation window"}).check();
        assert(await windowHelp.isVisible());
        await page.getByRole("checkbox", {name: "Observation window"}).uncheck();
        assert(!(await windowHelp.isVisible()));

        await page.getByRole("button", {name: "Scientific question (SQ)", exact: true}).click();
        const sq = page.getByRole("form", {name: "Scientific question", exact: true});
        const objective = sq.getByLabel("Scientific objective", {exact: true});
        const pattern = sq.getByLabel("Related question pattern (SQP)", {exact: true});
        assert.equal(await objective.inputValue(), "explanation");
        assert(await sq.getByRole("checkbox", {name: "Feeding", exact: true}).isChecked());
        assert(await page.locator("#help-sq-target_or_estimand").isVisible());
        assert(!(await page.locator("#help-intervention-assignment_unit").isVisible()));
        await objective.selectOption("");
        await pattern.selectOption("");
        await pattern.selectOption("SQP-010");
        assert.equal(await objective.inputValue(), "explanation");
        await objective.selectOption("association");
        assert(!(await pattern.evaluate(input => input.validity.valid)));
        await objective.selectOption("explanation");
        await sq.getByLabel("Target or estimand", {exact: true}).fill("Specified production outcome");
        await sq.getByRole("button", {name: "Save on this browser"}).click();
        await sq.getByLabel("Target or estimand", {exact: true}).fill("Unsaved edit");
        await sq.getByRole("button", {name: "Reopen saved draft"}).click();
        const sqDownload = page.waitForEvent("download");
        await sq.getByRole("button", {name: "Download JSON"}).click();
        const sqDraft = JSON.parse(await readFile(await (await sqDownload).path(), "utf8"));
        assert.equal(sqDraft.source_question, "SQ-0092");
        assert.equal(sqDraft.question.target_or_estimand, "Specified production outcome");
        assert.deepEqual(sqDraft.question.domain_ids, ["feeding"]);
        await page.getByRole("button", {name: "Open question instance"}).click();
        await page.getByLabel("Assigned units per condition", {exact: true}).fill("12");
        await page.getByRole("link", {name: "Help for What gets assigned to each condition?"}).click();
        assert(await page.getByRole("link", {name: "NC3Rs guide to experimental units"}).isVisible());
        await page.getByRole("button", {name: "Save on this browser"}).click();
        await page.reload();
        await page.getByRole("button", {name: "Reopen saved draft"}).click();
        assert.equal(await page.getByLabel("Assigned units per condition", {exact: true}).inputValue(), "12");

        await page.getByRole("checkbox", {name: "Forecast timing"}).check();
        await page.getByLabel("Time origin", {exact: true}).fill("Inoculation");
        await page.getByLabel("Observation cutoff", {exact: true}).fill("4");
        await page.getByLabel("Forecast horizon", {exact: true}).fill("2");
        await page.getByLabel("Forecast time unit", {exact: true}).selectOption("h");
        const download = page.waitForEvent("download");
        await page.getByRole("button", {name: "Download JSON"}).click();
        const exportPath = await (await download).path();
        const draft = JSON.parse(await readFile(exportPath, "utf8"));
        assert.equal(draft.instance.intervention.units_per_condition, 12);
        assert.equal(draft.instance.forecast.horizon, 2);
        assert.equal(draft.source_evaluation, "EVAL-0099");
        assert.match(draft.source_sha, /^[a-f0-9]{40}$/);
        await page.getByLabel("Forecast horizon", {exact: true}).fill("0");
        await page.getByRole("button", {name: "Save on this browser"}).click();
        assert(await page.getByLabel("Forecast horizon", {exact: true}).evaluate(input => !input.validity.valid));
        await page.getByLabel("Forecast horizon", {exact: true}).fill("2");
        await page.getByRole("button", {name: "Save on this browser"}).click();
        assert(await page.getByLabel("Forecast horizon", {exact: true}).evaluate(input => input.validity.valid));

        await chooser.selectOption("SQI-0216");
        assert(await page.getByLabel("Forecast horizon", {exact: true}).isVisible());
        assert(!(await page.getByLabel("Assigned units per condition", {exact: true}).isVisible()));
        assert.equal(await page.getByLabel("Forecast horizon", {exact: true}).inputValue(), "3");
        await chooser.selectOption("SQI-0221");
        await page.getByRole("button", {name: "Run fixture"}).click();
        assert.equal(await page.locator("#result").textContent(), "Pass · A, B, E");
        await chooser.selectOption("PILOT-SQI-BACTERIA");
        assert.equal(await page.getByLabel("Host organism ID", {exact: true}).inputValue(), "NCBITaxon:562");
        assert.equal(await page.getByLabel("Cell line, clone, or strain", {exact: true}).inputValue(), "K-12");
        await chooser.selectOption("PILOT-SQI-YEAST");
        assert.equal(await page.getByLabel("Host organism ID", {exact: true}).inputValue(), "NCBITaxon:4932");
        assert(await page.getByLabel("Window end", {exact: true}).isVisible());
        await page.setViewportSize({width: 390, height: 844});
        await chooser.selectOption("SQI-0221");
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
        console.log("Pilot forms, composition, help, saved drafts, JSON types, set scoring and mobile route passed.");
    } finally {
        await browser.close();
    }
}

run().catch(error => {
    console.error(error);
    process.exitCode = 1;
}).finally(() => server.close());
