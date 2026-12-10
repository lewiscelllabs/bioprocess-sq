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

function showInformationRequirements(requirements) {
    const container = byId("requirements");
    container.hidden = !requirements;
    const content = byId("requirement-contents");
    content.replaceChildren();
    if (!requirements) return;
    append(content, "p", requirements.review_basis);
    for (const kind of ["measurement", "study context", "linkage"]) {
        const entries = requirements.inputs.filter(entry => entry.kind === kind);
        if (!entries.length) continue;
        const label = kind === "measurement" ? "Measurements or derived values" :
            kind === "study context" ? "Study context" : "Provenance and linkage";
        append(content, "h3", label);
        const list = append(content, "ul");
        for (const entry of entries) {
            const qualifiers = [entry.entity, entry.unit, entry.time].filter(Boolean).join(" · ");
            append(list, "li", entry.concept + " (" + qualifiers + "). " + entry.use);
        }
    }
    if (requirements.linkage_alternatives) {
        append(content, "h3", "Alternative linkage paths to test");
        const list = append(content, "ul");
        for (const path of requirements.linkage_alternatives) {
            append(list, "li", path.map(entry => entry.concept).join(" + "));
        }
    }
    append(content, "h3", "Reference evidence for scoring");
    append(content, "p", requirements.reference_policy);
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
        showInformationRequirements(example.information_requirements);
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

function bindPatterns(schema, vocabulary, objective, status) {
    const labels = Object.fromEntries(vocabulary.map(row => [row.id, row.id + " · " + row.template]));
    const spec = schema.pattern_ids;
    const chooser = addField(byId("sq-linked-patterns"), "sq-pattern_ids",
        {...spec, enum: spec.items.enum}, false, labels);
    const linkedList = byId("sq-pattern-list");
    const proposals = byId("sq-pattern-proposals");
    const linked = new Set();
    const drafts = [];
    let nextDraft = 0;

    function renderLinks() {
        const slots = new Set(vocabulary.filter(row => linked.has(row.id)).flatMap(row =>
            Array.from(row.template.matchAll(/\{([^{}]+)\}/g), match => match[1].replaceAll("_", " "))));
        const suggested = byId("sq-pattern-slots");
        suggested.hidden = slots.size === 0;
        suggested.textContent = "Pattern slots to guide the linked SQI: " + [...slots].join(", ") + ".";
        linkedList.replaceChildren();
        for (const id of linked) {
            const item = append(linkedList, "li", labels[id]);
            item.append(" ");
            const remove = append(item, "button", "Remove " + id);
            remove.type = "button";
            remove.onclick = () => {
                linked.delete(id);
                renderLinks();
                status("");
                chooser.focus();
            };
        }
    }

    chooser.addEventListener("change", () => {
        const id = chooser.value;
        chooser.value = "";
        if (!id) return;
        const suggested = vocabulary.find(row => row.id === id).objective_id;
        if (objective.value && objective.value !== "unsure" && objective.value !== suggested) {
            status("This pattern uses a different objective. Review the objective before linking it.");
            return;
        }
        if (!objective.value) {
            objective.value = suggested;
            status("Objective suggested from the selected pattern.");
        } else {
            status("");
        }
        linked.add(id);
        renderLinks();
    });

    function proposalField(group, key, title, tag) {
        const row = append(group, "div");
        row.className = "field";
        const label = append(row, "label", title);
        label.htmlFor = key;
        const input = append(row, tag);
        input.id = key;
        input.required = true;
        if (tag === "textarea") input.rows = 2;
        return input;
    }

    function addProposal(saved = {}) {
        const prefix = "pattern-draft-" + ++nextDraft;
        const panel = append(proposals, "fieldset");
        append(panel, "legend", "Proposed reusable pattern");
        append(panel, "p", "Use names in braces, such as {intervention} or {outcome}. Each name needs a definition.");
        const template = proposalField(panel, prefix + "-template", "Pattern template", "textarea");
        template.value = saved.template ?? "";
        const slotPanel = append(panel, "div");
        const alternative = proposalField(panel, prefix + "-example", "Another canonical question that fits", "textarea");
        alternative.value = saved.alternative_example ?? "";
        const rationale = proposalField(panel, prefix + "-rationale", "Gap in existing patterns", "textarea");
        rationale.value = saved.rationale ?? "";
        const remove = append(panel, "button", "Remove pattern proposal");
        remove.type = "button";

        const slots = new Map();
        function refreshSlots() {
            const names = [...new Set([...template.value.matchAll(/\{([a-z][a-z0-9_]*)\}/g)].map(match => match[1]))];
            for (const [name, entry] of slots) {
                if (!names.includes(name)) {
                    entry.panel.remove();
                    slots.delete(name);
                }
            }
            for (const name of names) {
                if (slots.has(name)) continue;
                const slot = append(slotPanel, "fieldset");
                append(slot, "legend", "Slot " + name);
                const definition = proposalField(slot, prefix + "-" + name, name + " meaning", "input");
                const type = proposalField(slot, prefix + "-" + name + "-type", name + " value type", "select");
                for (const value of ["", ...schema.proposed_patterns.items.properties.slots.items.properties.value_type.enum]) {
                    append(type, "option", value || "Select an option").value = value;
                }
                const requiredLabel = append(slot, "label");
                const required = append(requiredLabel, "input");
                required.type = "checkbox";
                required.checked = true;
                requiredLabel.append(" Required slot");
                const original = saved.slots?.find(item => item.name === name);
                if (original) {
                    definition.value = original.definition;
                    type.value = original.value_type;
                    required.checked = original.required;
                }
                slots.set(name, {panel: slot, definition, type, required});
            }
            const unmatchedBraces = /[{}]/.test(template.value.replace(/\{[a-z][a-z0-9_]*\}/g, ""));
            template.setCustomValidity(!names.length || unmatchedBraces
                ? "Enter a template with named slots, such as {outcome}." : "");
        }

        template.addEventListener("input", refreshSlots);
        refreshSlots();
        const draft = {panel, template, alternative, rationale, slots, refreshSlots};
        drafts.push(draft);
        remove.onclick = () => {
            drafts.splice(drafts.indexOf(draft), 1);
            panel.remove();
            byId("sq-add-pattern").focus();
        };
        return template;
    }

    byId("sq-add-pattern").onclick = () => addProposal().focus();

    function fill(question) {
        linked.clear();
        // The first pilot draft stored a single pattern under pattern_id.
        for (const id of question.pattern_ids ?? (question.pattern_id ? [question.pattern_id] : [])) {
            if (labels[id]) linked.add(id);
        }
        renderLinks();
        chooser.value = "";
        proposals.replaceChildren();
        drafts.length = 0;
        for (const proposal of question.proposed_patterns ?? []) addProposal(proposal);
    }

    function read(question) {
        const mismatch = vocabulary.some(row =>
            linked.has(row.id) && objective.value !== "unsure" && row.objective_id !== objective.value);
        if (mismatch) {
            chooser.focus();
            status("Linked patterns must match the selected objective.");
            return null;
        }
        const normalize = value => value.trim().replace(/\s+/g, " ").toLowerCase();
        const templates = new Set(vocabulary.map(row => normalize(row.template)));
        const proposed = [];
        for (const item of drafts) {
            item.refreshSlots();
            const template = item.template.value.trim();
            const key = normalize(template);
            if (templates.has(key)) {
                item.template.focus();
                status("Reuse the existing pattern or keep one copy of the proposal.");
                return null;
            }
            templates.add(key);
            const alternative = item.alternative.value.trim();
            if (normalize(alternative) === normalize(question)) {
                item.alternative.focus();
                status("Give a second, distinct question that fits this pattern.");
                return null;
            }
            proposed.push({
                template, alternative_example: alternative, rationale: item.rationale.value.trim(),
                slots: [...item.slots].map(([name, slot]) => ({
                    name, definition: slot.definition.value.trim(),
                    value_type: slot.type.value, required: slot.required.checked
                }))
            });
        }
        return {pattern_ids: [...linked], proposed_patterns: proposed};
    }

    return {fill, read};
}

const olderQuestionFields = {
    target_or_estimand: "Target or estimand",
    experimental_unit: "Experimental or observational unit",
    explanatory_variables: "Factors or predictors",
    comparator: "Comparator",
    temporal_scope: "Temporal scope",
    evidence_standard: "Evidence standard",
    related_and_novelty: "Related questions and scientific novelty",
    references_and_context: "References and contribution context"
};

function githubQuestionUrl(draft, example, objectiveLabel) {
    const {question} = draft;
    const signature = {
        "Objective": objectiveLabel,
        "Target or estimand": question.target_or_estimand,
        "Experimental or observational unit": question.experimental_unit,
        "Unit type": question.experimental_unit_kind,
        "Factors or predictors": question.explanatory_variables,
        "Comparator": question.comparator,
        "Temporal scope": question.temporal_scope,
        "Constraints across instances": question.constraints,
        "Evidence standard": question.evidence_standard
    };
    const proposed = question.proposed_patterns.map(pattern => [
        pattern.template,
        ...pattern.slots.map(slot => `- {${slot.name}}: ${slot.definition} · ${slot.value_type} · ${slot.required ? "required" : "optional"}`),
        "Additional canonical example: " + pattern.alternative_example,
        "Gap: " + pattern.rationale
    ].join("\n")).join("\n\n");
    const url = new URL(catalogUrl + "/issues/new");
    url.search = new URLSearchParams({
        template: "scientific_question.yml",
        title: "[SQ] " + question.question.split("\n")[0].slice(0, 245),
        question: question.question,
        objective: objectiveLabel,
        domains: question.domain_ids.join(", "),
        pattern: question.pattern_ids.join(", "),
        proposed_patterns: proposed,
        signature: Object.entries(signature).filter(([, value]) => value)
            .map(([key, value]) => key + ": " + value).join("\n"),
        instance: "Linked pilot example " + example.id + ": " + example.instance.question,
        evaluation: example.evaluation.result.label + "\n" + example.evaluation.metric,
        overlap: [
            question.related_question_ids?.length ? "Related SQs: " + question.related_question_ids.join(", ") : "",
            question.rationale,
            question.related_and_novelty
        ].filter(Boolean).join("\n\n"),
        sources: [...(question.reference_urls ?? []), question.references_and_context].filter(Boolean).join("\n")
    });
    return url.href;
}

function bindQuestionForm(manifest, schema, current, status) {
    const form = byId("sq");
    form.addEventListener("submit", event => event.preventDefault());
    const vocabulary = manifest.sq_vocabularies;
    const labels = {objective_id: Object.fromEntries(vocabulary.objectives.map(row => [row.id, row.label]))};
    labels.objective_id.unsure = "Unsure";

    const groups = {
        question: "sq-intent",
        objective_id: "sq-intent",
        experimental_unit_kind: "sq-signature",
        constraints: "sq-signature",
        rationale: "sq-context",
        related_question_ids: "sq-context",
        reference_urls: "sq-context"
    };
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
        const group = groups[key];
        if (group) fields[key] = addField(byId(group), "sq-" + key, spec, schema.required.includes(key), labels[key]);
    }

    const patterns = bindPatterns(schema.properties, vocabulary.patterns, fields.objective_id, status);

    let olderNotes = {};
    function fill(question, reopen = false) {
        olderNotes = reopen ? Object.fromEntries(Object.keys(olderQuestionFields)
            .filter(key => question[key]).map(key => [key, question[key]])) : {};
        const notesPanel = byId("sq-older-notes");
        const notesList = byId("sq-older-note-list");
        notesList.replaceChildren();
        for (const [key, value] of Object.entries(olderNotes)) {
            append(notesList, "dt", olderQuestionFields[key]);
            append(notesList, "dd", value);
        }
        notesPanel.hidden = notesList.children.length === 0;
        notesPanel.open = false;
        fillFields(fields, {
            ...question,
            related_question_ids: question.related_question_ids?.join(", "),
            reference_urls: question.reference_urls?.join("\n")
        });
        for (const domain of domains) domain.checked = question.domain_ids.includes(domain.value);
        patterns.fill(question);
    }

    function draft() {
        for (const input of form.elements) {
            if (input.type === "text" || input.tagName === "TEXTAREA") input.value = input.value.trim();
        }
        const patternData = patterns.read(fields.question.value);
        if (!patternData) return null;
        const selectedDomains = domains.filter(box => box.checked).map(box => box.value);
        const relatedIds = [...new Set(fields.related_question_ids.value.split(/[\s,]+/).filter(Boolean))];
        const referenceUrls = [...new Set(fields.reference_urls.value.split("\n").map(url => url.trim()).filter(Boolean))];
        const validReference = value => {
            try {
                return /^https?:\/\//.test(value) && !/\s/.test(value) && Boolean(new URL(value).hostname);
            } catch {
                return false;
            }
        };
        fields.related_question_ids.setCustomValidity(relatedIds.every(id => /^SQ-[0-9]{4,}$/.test(id))
            ? "" : "Use canonical question IDs such as SQ-0092.");
        fields.reference_urls.setCustomValidity(referenceUrls.every(validReference)
            ? "" : "Enter one complete HTTP or HTTPS link per line.");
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
            question: {
                ...olderNotes,
                ...packFields(fields),
                domain_ids: selectedDomains,
                related_question_ids: relatedIds,
                reference_urls: referenceUrls,
                ...patternData
            }
        };
    }

    const storageKey = () =>
        ["bioprocess-sq-pilot-sq", manifest.format_version, manifest.source_sha, current().instance.parent].join(":");
    bindDraftActions("sq-", storageKey, draft, saved => fill(saved.question, true),
        () => "pilot-" + current().instance.parent, status);

    byId("open-sq-proposal").onclick = () => {
        if (!byId("public-proposal").checked) {
            byId("public-proposal").focus();
            status("Confirm that you have permission to share the draft.");
            return;
        }
        const prepared = draft();
        if (prepared) {
            const label = labels.objective_id[prepared.question.objective_id];
            window.open(githubQuestionUrl(prepared, current(), label), "_blank", "noopener");
            status("Review the prefilled issue on GitHub before submitting.");
        }
    };

    return () => {
        const example = current();
        byId("public-proposal").checked = false;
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
