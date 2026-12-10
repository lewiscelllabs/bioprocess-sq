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
        const pattern = sq.getByLabel("Existing question patterns (SQPs)", {exact: true});
        assert.equal(await objective.inputValue(), "explanation");
        assert(await sq.getByRole("checkbox", {name: "Feeding", exact: true}).isChecked());
        assert(await page.locator("#help-sq-constraints").isVisible());
        assert.equal(await sq.getByLabel("Target or estimand", {exact: true}).count(), 0);
        assert.match(await page.locator("#sq-pattern-slots").textContent(), /intervention, outcome/);
        assert(!(await page.locator("#help-intervention-assignment_unit").isVisible()));
        assert(await sq.getByRole("button", {name: "Remove SQP-010"}).isVisible());
        await sq.getByRole("button", {name: "Remove SQP-010"}).click();
        assert(!(await page.locator("#sq-pattern-slots").isVisible()));
        await objective.selectOption("");
        await pattern.selectOption("SQP-010");
        assert.equal(await objective.inputValue(), "explanation");
        await pattern.selectOption("SQP-011");
        assert(await sq.getByRole("button", {name: "Remove SQP-011"}).isVisible());

        await objective.selectOption("association");
        await sq.getByRole("button", {name: "Save on this browser"}).click();
        assert.match(await page.locator("#status").textContent(), /match the selected objective/);
        await objective.selectOption("explanation");

        await sq.getByRole("button", {name: "Draft a new pattern"}).click();
        const template = sq.getByLabel("Pattern template", {exact: true});
        await template.fill("How does the effect of {intervention} on {outcome} change as the reference changes?");
        await sq.getByLabel("intervention meaning", {exact: true}).fill("Deliberately varied process condition");
        await sq.getByLabel("outcome meaning", {exact: true}).fill("Measured response");
        await sq.getByLabel("intervention value type", {exact: true}).selectOption("concept");
        await sq.getByLabel("outcome value type", {exact: true}).selectOption("quantity");
        await sq.getByLabel("Another canonical question that fits", {exact: true}).fill("How does the effect of a media change on viability vary with the reference formulation?");
        await sq.getByLabel("Gap in existing patterns", {exact: true}).fill("The reference definition changes between comparisons.");
        const rationale = sq.getByLabel("Short rationale", {exact: true});
        const constraints = sq.getByLabel("Constraints across instances", {exact: true});
        const related = sq.getByLabel("Related SQ IDs", {exact: true});
        const references = sq.getByLabel("Reference links", {exact: true});
        await rationale.fill("Compare feeding schedules without changing the amount fed.");
        await constraints.fill("Hold total feed fixed.");
        await related.fill("invalid ID");
        await sq.getByRole("button", {name: "Save on this browser"}).click();
        assert(!(await related.evaluate(input => input.validity.valid)));
        await related.fill("SQ-0001, SQ-0002 SQ-0001");
        await references.fill("abc");
        await sq.getByRole("button", {name: "Save on this browser"}).click();
        assert(!(await references.evaluate(input => input.validity.valid)));
        await references.fill("https://doi.org/10.1000/example\nhttps://example.org/reference\nhttps://example.org/reference");
        await sq.getByRole("button", {name: "Save on this browser"}).click();
        await rationale.fill("Unsaved edit");
        await sq.getByRole("button", {name: "Reopen saved draft"}).click();
        const sqDownload = page.waitForEvent("download");
        await sq.getByRole("button", {name: "Download JSON"}).click();
        const sqDraft = JSON.parse(await readFile(await (await sqDownload).path(), "utf8"));
        assert.equal(sqDraft.source_question, "SQ-0092");
        assert.equal(sqDraft.question.rationale, "Compare feeding schedules without changing the amount fed.");
        assert.deepEqual(sqDraft.question.related_question_ids, ["SQ-0001", "SQ-0002"]);
        assert.deepEqual(sqDraft.question.reference_urls, ["https://doi.org/10.1000/example", "https://example.org/reference"]);
        assert.equal(sqDraft.question.constraints, "Hold total feed fixed.");
        assert.equal(sqDraft.question.target_or_estimand, undefined);
        assert.deepEqual(sqDraft.question.domain_ids, ["feeding"]);
        assert.deepEqual(sqDraft.question.pattern_ids, ["SQP-010", "SQP-011"]);
        assert.deepEqual(sqDraft.question.proposed_patterns[0].slots.map(slot => slot.name), ["intervention", "outcome"]);
        assert.equal(await template.inputValue(), sqDraft.question.proposed_patterns[0].template);

        await page.evaluate(() => {
            window.openedProposal = null;
            window.open = url => { window.openedProposal = url; };
        });
        await sq.getByText("Prepare a public GitHub proposal", {exact: true}).click();
        await sq.getByRole("button", {name: "Open GitHub SQ proposal"}).click();
        assert.equal(await page.evaluate(() => window.openedProposal), null);
        await sq.getByLabel("I have permission to share this draft publicly.", {exact: true}).check();
        await sq.getByRole("button", {name: "Open GitHub SQ proposal"}).click();
        const proposal = new URL(await page.evaluate(() => window.openedProposal));
        assert.equal(proposal.pathname, "/lewiscelllabs/bioprocess-sq/issues/new");
        assert.equal(proposal.searchParams.get("template"), "scientific_question.yml");
        assert.equal(proposal.searchParams.get("pattern"), "SQP-010, SQP-011");
        assert.match(proposal.searchParams.get("proposed_patterns"), /outcome.*Measured response/);
        assert.equal(proposal.searchParams.get("permission"), null);
        assert.match(proposal.searchParams.get("overlap"), /Related SQs: SQ-0001, SQ-0002/);
        assert.match(proposal.searchParams.get("sources"), /https:\/\/doi.org/);
        assert.match(proposal.searchParams.get("signature"), /Constraints across instances: Hold total feed fixed/);

        await page.evaluate(draft => {
            const key = ["bioprocess-sq-pilot-sq", draft.format_version, draft.source_sha, draft.source_question].join(":");
            const older = {
                question: draft.question.question,
                domain_ids: draft.question.domain_ids,
                objective_id: "explanation",
                pattern_ids: ["SQP-010"],
                target_or_estimand: "Compare mean harvest titer",
                related_and_novelty: "Earlier contributor notes"
            };
            localStorage.setItem(key, JSON.stringify({...draft, question: older}));
        }, sqDraft);
        await sq.getByRole("button", {name: "Reopen saved draft"}).click();
        await sq.getByText("Notes from the earlier draft", {exact: true}).click();
        assert(await sq.getByText("Earlier contributor notes", {exact: true}).isVisible());
        const olderDownload = page.waitForEvent("download");
        await sq.getByRole("button", {name: "Download JSON"}).click();
        const olderDraft = JSON.parse(await readFile(await (await olderDownload).path(), "utf8"));
        assert.equal(olderDraft.question.target_or_estimand, "Compare mean harvest titer");
        assert.equal(olderDraft.question.related_and_novelty, "Earlier contributor notes");
        await page.setViewportSize({width: 390, height: 844});
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
        await page.setViewportSize({width: 1280, height: 800});
        await page.getByRole("button", {name: "Open question instance"}).click();
        await page.getByText("Candidate information requirements", {exact: true}).click();
        assert(await page.getByRole("heading", {name: "Alternative linkage paths to test"}).isVisible());
        assert.match(await page.locator("#requirements").innerText(), /planted effect is independent reference evidence/);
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
        assert(!(await page.getByText("Candidate information requirements", {exact: true}).isVisible()));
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
