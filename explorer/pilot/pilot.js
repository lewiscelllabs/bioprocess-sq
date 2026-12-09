"use strict";

const byId = id => document.getElementById(id);
const catalogUrl = "https://github.com/lewiscelllabs/bioprocess-sq";
const references = {
    organism: ["NCBI Taxonomy", "https://www.ncbi.nlm.nih.gov/taxonomy"],
    "intervention-assignment_unit": ["NC3Rs guide to experimental units", "https://eda.nc3rs.org.uk/experimental-design-unit"]
};

function append(parent, tag, text) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    parent.append(node);
    return node;
}

function link(parent, text, href) {
    append(parent, "a", text).href = href;
}

function helpLink(parent, key, title) {
    const anchor = append(parent, "a", "Help");
    anchor.href = "#help-" + key;
    anchor.setAttribute("aria-label", "Help for " + title);
    anchor.addEventListener("click", () => { byId("help").open = true; });
}

function addHelp(key, spec) {
    const guide = byId("field-guide");
    const term = append(guide, "dt", spec.title);
    term.id = "help-" + key;
    term.dataset.field = key;
    const detail = append(guide, "dd", spec.description);
    detail.dataset.field = key;
    if (references[key]) {
        detail.append(" ");
        link(detail, ...references[key]);
    }
}

function refreshFieldGuide() {
    for (const entry of byId("field-guide").children) {
        entry.hidden = Boolean(byId(entry.dataset.field).closest("[hidden]"));
    }
}

function addField(parent, key, spec, required, labels = {}) {
    const row = append(parent, "div");
    row.className = "field";
    const label = append(row, "label", spec.title);
    label.htmlFor = key;
    let input;
    if (spec.enum) {
        input = append(row, "select");
        for (const value of ["", ...spec.enum]) {
            append(input, "option", labels[value] || value || "Select an option").value = value;
        }
    } else if (key === "question" || key.startsWith("sq-")) {
        input = append(row, "textarea");
        input.rows = 3;
    } else {
        input = append(row, "input");
        if (spec.type === "number" || spec.type === "integer") {
            input.type = "number";
            input.step = spec.type === "integer" ? "1" : "any";
            if (spec.minimum !== undefined) input.min = spec.minimum;
        }
        if (spec.pattern) input.pattern = spec.pattern;
    }
    input.id = key;
    input.required = required;
    if (key === "parent") input.readOnly = true;
    if (key === "organism") {
        input.setAttribute("list", "organisms");
        const suggestions = append(row, "datalist");
        suggestions.id = "organisms";
        for (const [id, name] of Object.entries({
            "NCBITaxon:10029": "Chinese hamster",
            "NCBITaxon:4932": "Saccharomyces cerevisiae",
            "NCBITaxon:562": "Escherichia coli"
        })) {
            const option = append(suggestions, "option", name);
            option.value = id;
        }
    }
    helpLink(row, key, spec.title);
    addHelp(key, spec);
    return input;
}

function fieldValue(input) {
    if (input.type === "number") return input.valueAsNumber;
    return input.value.trim();
}

function referenceAnswer(answer) {
    return Array.isArray(answer) ? answer.join(", ") : String(answer);
}

function paretoFront(fixture) {
    const feasible = fixture.candidates.filter(row => row.viability_pct >= fixture.viability_floor_pct);
    return feasible.filter(candidate => !feasible.some(other =>
        other.integrated_vcd >= candidate.integrated_vcd &&
        other.acidic_variant_pct <= candidate.acidic_variant_pct &&
        (other.integrated_vcd > candidate.integrated_vcd || other.acidic_variant_pct < candidate.acidic_variant_pct)
    )).map(candidate => candidate.id).sort();
}

function showEvaluation(evaluation) {
    const list = byId("evaluation-values");
    list.replaceChildren();
    const properties = {
        "Evaluation": evaluation.id + " · " + evaluation.status,
        "Result type": evaluation.result.type,
        "Answer to compute": evaluation.result.label,
        "Reference": evaluation.reference.kind,
        "Metric": evaluation.metric
    };
    if (evaluation.reference.label) properties["Reference detail"] = evaluation.reference.label;
    if (evaluation.reference.answer !== undefined) {
        properties["Reference answer"] = referenceAnswer(evaluation.reference.answer);
    }
    if (evaluation.acceptance) {
        const {operator, threshold, unit} = evaluation.acceptance;
        properties["Acceptance tolerance"] = [operator, threshold, unit].join(" ");
    }
    for (const [key, value] of Object.entries(properties)) {
        append(list, "dt", key);
        append(list, "dd", value);
    }
    append(list, "dt", "Information used");
    const information = append(append(list, "dd"), "ul");
    for (const item of evaluation.information) append(information, "li", item);
    const fixture = evaluation.fixture;
    byId("fixture").hidden = !fixture;
    byId("result").textContent = "";
    if (!fixture) return;
    byId("fixture-rule").textContent =
        "Retain candidates with viability ≥ " + fixture.viability_floor_pct +
        "%. Maximize integrated VCD and minimize acidic variant. Tied nondominated candidates are both retained.";
    const rows = byId("fixture-rows");
    rows.replaceChildren();
    for (const row of fixture.candidates) {
        const tr = append(rows, "tr");
        for (const key of ["id", "integrated_vcd", "acidic_variant_pct", "viability_pct"]) {
            append(tr, "td", row[key]);
        }
    }
    byId("run-fixture").onclick = () => {
        const result = paretoFront(fixture);
        const passed = JSON.stringify(result) === JSON.stringify([...evaluation.reference.answer].sort());
        byId("result").textContent = (passed ? "Pass" : "Fail") + " · " + referenceAnswer(result);
    };
}

function setSection(section, enabled) {
    section.toggle.checked = enabled;
    section.panel.hidden = !enabled;
    section.panel.disabled = !enabled;
    refreshFieldGuide();
}

function packFields(fields) {
    return Object.fromEntries(Object.entries(fields)
        .filter(([, input]) => input.value.trim() !== "")
        .map(([key, input]) => [key, fieldValue(input)]));
}

function fillFields(fields, values) {
    for (const [key, input] of Object.entries(fields)) input.value = values[key] ?? "";
}

function bindPilot(manifest, schema) {
    const options = byId("examples");
    const fields = {};
    const sections = {};
    const provenance = byId("provenance");
    provenance.append("Source catalog ");
    link(provenance, manifest.source_sha, catalogUrl + "/commit/" + manifest.source_sha);
    provenance.append(" · Pilot format " + manifest.format_version);

    for (const [key, spec] of Object.entries(schema.properties)) {
        if (spec.type !== "object") {
            fields[key] = addField(byId("common"), key, spec, schema.required.includes(key));
            continue;
        }
        const label = append(byId("section-picker"), "label");
        const toggle = append(label, "input");
        toggle.type = "checkbox";
        label.append(spec.title);
        const panel = append(byId("design"), "fieldset");
        append(panel, "legend", spec.title);
        const controls = {};
        for (const [name, detail] of Object.entries(spec.properties)) {
            controls[name] = addField(panel, key + "-" + name, detail, spec.required.includes(name));
        }
        sections[key] = {toggle, panel, controls};
        toggle.addEventListener("change", () => setSection(sections[key], toggle.checked));
    }
    for (const example of manifest.cases) {
        append(options, "option", example.id + " · " + example.label).value = example.id;
    }

    const form = byId("instance");
    form.addEventListener("submit", event => event.preventDefault());
    const status = message => { byId("status").textContent = message; };
    const current = () => manifest.cases.find(example => example.id === options.value);
    const storageKey = () => ["bioprocess-sq-pilot", manifest.format_version, manifest.source_sha, current().id].join(":");

    function fill(instance) {
        fillFields(fields, instance);
        for (const [key, section] of Object.entries(sections)) {
            fillFields(section.controls, instance[key] ?? {});
            setSection(section, key in instance);
        }
    }

    function loadCase() {
        const example = current();
        fill(example.instance);
        byId("canonical").textContent = example.instance.parent + " · " + example.canonical +
            " Objective: " + example.objective + ".";
        showEvaluation(example.evaluation);
        status("");
    }

    function draft() {
        for (const input of form.elements) {
            if (input.type === "text" || input.tagName === "TEXTAREA") input.value = input.value.trim();
        }
        const window = sections.window;
        const start = fieldValue(window.controls.start);
        const end = window.controls.end;
        end.setCustomValidity(window.toggle.checked && fieldValue(end) < start ?
            "End must be on or after the window start." : "");
        const horizon = sections.forecast.controls.horizon;
        horizon.setCustomValidity(sections.forecast.toggle.checked && fieldValue(horizon) <= 0 ?
            "Enter a horizon greater than zero." : "");
        if (!form.reportValidity()) return null;
        const instance = packFields(fields);
        for (const [key, section] of Object.entries(sections)) {
            if (section.toggle.checked) instance[key] = packFields(section.controls);
        }
        return {
            format_version: manifest.format_version,
            source_sha: manifest.source_sha,
            source_example: current().id,
            source_evaluation: current().evaluation.id,
            instance
        };
    }

    bindDraftActions("", storageKey, draft, saved => fill(saved.instance),
        () => "pilot-" + current().id, status);
    const loadQuestion = bindQuestionForm(manifest, schema.$defs.sq, current, status);
    const showView = showQuestion => {
        byId("sq").hidden = !showQuestion;
        byId("linked-instance").hidden = !showQuestion;
        form.hidden = showQuestion;
        byId("evaluation").hidden = showQuestion;
        byId("show-sq").setAttribute("aria-pressed", showQuestion);
        byId("show-sqi").setAttribute("aria-pressed", !showQuestion);
        status("");
        refreshFieldGuide();
    };
    byId("show-sq").onclick = () => showView(true);
    byId("show-sqi").onclick = () => showView(false);
    byId("open-linked-instance").onclick = () => {
        showView(false);
        byId("show-sqi").focus();
    };
    byId("show-sq").disabled = false;
    byId("show-sqi").disabled = false;
    options.addEventListener("change", () => { loadCase(); loadQuestion(); });
    options.disabled = false;
    showView(false);
    loadCase();
    loadQuestion();
}

function bindDraftActions(prefix, storageKey, draft, restore, filename, status) {
    byId(prefix + "save").onclick = () => {
        const result = draft();
        if (!result) return;
        try {
            localStorage.setItem(storageKey(), JSON.stringify(result));
            status("Draft saved on this browser.");
        } catch {
            status("Browser storage is unavailable. Download JSON to keep your draft.");
        }
    };
    byId(prefix + "reopen").onclick = () => {
        try {
            const saved = localStorage.getItem(storageKey());
            if (!saved) { status("No draft saved for this example."); return; }
            restore(JSON.parse(saved));
            status("Saved draft reopened.");
        } catch {
            status("The saved draft could not be reopened.");
        }
    };
    byId(prefix + "export").onclick = () => {
        const result = draft();
        if (!result) return;
        const blob = new Blob([JSON.stringify(result, null, 2) + "\n"], {type: "application/json"});
        const url = URL.createObjectURL(blob);
        const anchor = document.createElement("a");
        anchor.href = url;
        anchor.download = filename() + ".json";
        anchor.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
        status("Draft exported as JSON.");
    };
}

function bindQuestionForm(manifest, schema, current, status) {
    const form = byId("sq");
    form.addEventListener("submit", event => event.preventDefault());
    const vocabulary = manifest.sq_vocabularies;
    const labels = {
        objective_id: Object.fromEntries(vocabulary.objectives.map(row => [row.id, row.label])),
        pattern_id: Object.fromEntries(vocabulary.patterns.map(row => [row.id, row.id + " · " + row.template]))
    };
    labels.objective_id.unsure = "Unsure";

    const fields = {};
    const domains = [];
    for (const [key, spec] of Object.entries(schema.properties)) {
        if (key === "domain_ids") {
            const group = append(byId("sq-intent"), "fieldset");
            group.id = "sq-domain_ids";
            append(group, "legend", spec.title);
            const grid = append(group, "div");
            grid.className = "domain-options";
            for (const domain of vocabulary.domains) {
                const label = append(grid, "label");
                const box = append(label, "input");
                box.type = "checkbox";
                box.value = domain.id;
                label.append(domain.label);
                domains.push(box);
            }
            helpLink(group, group.id, spec.title);
            addHelp(group.id, spec);
            continue;
        }
        let group = "sq-signature";
        if (["question", "objective_id", "pattern_id"].includes(key)) group = "sq-intent";
        if (["related_and_novelty", "references_and_context"].includes(key)) group = "sq-context";
        fields[key] = addField(byId(group), "sq-" + key, spec, schema.required.includes(key), labels[key]);
    }

    const objective = fields.objective_id;
    const pattern = fields.pattern_id;
    function validatePattern() {
        const suggested = vocabulary.patterns.find(row => row.id === pattern.value)?.objective_id;
        const mismatch = suggested && objective.value && objective.value !== "unsure" && objective.value !== suggested;
        pattern.setCustomValidity(mismatch ? "Choose a pattern that matches the objective, or clear the pattern." : "");
        return suggested;
    }

    pattern.addEventListener("change", () => {
        const suggested = validatePattern();
        if (suggested && !objective.value) {
            objective.value = suggested;
            status("Objective suggested from the selected pattern.");
        }
    });
    objective.addEventListener("change", validatePattern);

    function fill(question) {
        fillFields(fields, question);
        for (const domain of domains) domain.checked = question.domain_ids.includes(domain.value);
        validatePattern();
    }

    function draft() {
        for (const input of Object.values(fields)) input.value = input.value.trim();
        const selectedDomains = domains.filter(box => box.checked).map(box => box.value);
        if (!form.reportValidity()) return null;
        if (!selectedDomains.length) {
            domains[0].focus();
            status("Select at least one domain tag.");
            return null;
        }
        return {
            format_version: manifest.format_version,
            source_sha: manifest.source_sha,
            source_question: current().instance.parent,
            source_example: current().id,
            question: {...packFields(fields), domain_ids: selectedDomains}
        };
    }

    const storageKey = () =>
        ["bioprocess-sq-pilot-sq", manifest.format_version, manifest.source_sha, current().instance.parent].join(":");
    bindDraftActions("sq-", storageKey, draft, saved => fill(saved.question),
        () => "pilot-" + current().instance.parent, status);

    return () => {
        const example = current();
        byId("sq-source").textContent = "Source question " + example.instance.parent;
        byId("linked-instance-label").textContent = example.id + " · " + example.label;
        fill({question: example.canonical, objective_id: example.objective, ...example.sq});
    };
}

async function readJson(path) {
    const response = await fetch(path);
    if (!response.ok) throw new Error("Could not read " + path);
    return response.json();
}

Promise.all([readJson("./manifest.json"), readJson("./schema.json")])
    .then(([manifest, schema]) => bindPilot(manifest, schema))
    .catch(() => { byId("status").textContent = "Pilot files could not be loaded. Serve this directory over HTTP."; });
