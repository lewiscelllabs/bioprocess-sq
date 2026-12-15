"use strict";

function commitDisclosure(prefix, sha) {
    const details = document.createElement("details");
    const summary = document.createElement("summary");
    const abbreviation = document.createElement("code");
    abbreviation.textContent = sha.slice(0, 7);
    summary.append(prefix, abbreviation);
    const fullSha = document.createElement("code");
    fullSha.textContent = sha;
    details.append(summary, message("shared.full-commit-sha"), fullSha);
    return details;
}

const stopWords = new Set("a an and are at be can could did do does for from how i in is it my of on or that the this to was were what when where which why will with would".split(" "));
const vocabulary = [
    [/\b(vcd|viable[ -]cell density|live cell concentration)\b/g, "viablecelldensity"],
    [/\b(run(?:s|ning)? out|deplet\w*|exhaust\w*)\b/g, "depletion"],
    [/\b(forecast\w*|anticipat\w*|predict\w*)\b/g, "forecast"],
    [/\b(lose viability|viability loss|cell death|viability drop)\b/g, "viability decline"],
    [/\b(rca|root[ -]cause analysis|troubleshoot\w*)\b/g, "diagnosis"],
    [/\b(fed[ -]batch|fedbatch)\b/g, "fedbatch"],
];

function tokens(text) {
    let normalized = text.normalize("NFKC").toLowerCase();
    for (const [pattern, replacement] of vocabulary) normalized = normalized.replace(pattern, replacement);
    return new Set((normalized.match(/[\p{L}\p{N}]+/gu) || []).filter(word => !stopWords.has(word)));
}

function strings(value) {
    if (Array.isArray(value)) return value.flatMap(strings);
    if (value && typeof value === "object") return Object.values(value).flatMap(strings);
    return value == null ? [] : [String(value)];
}

function makeSearch(index) {
    const frequency = new Map();
    const records = index.questions.map(sq => {
        const fields = [
            [sq.question, 3],
            ...strings(sq.signature).map(text => [text, 1.4]),
            [index.objectives[sq.objective_id].label, 1],
            ...sq.domain_ids.map(id => [index.domains[id].label, 1]),
            ...sq.pattern_ids.map(id => [index.patterns[id].template, .6]),
            ...sq.instances.flatMap(sqi => [
                [sqi.question, 2.6, sqi.id],
                ...strings(sqi.bindings).map(text => [text, 1.3, sqi.id]),
            ]),
        ].map(([text, weight, child]) => ({text, weight, child, words: tokens(text)}));
        for (const word of new Set(fields.flatMap(field => [...field.words]))) {
            frequency.set(word, (frequency.get(word) || 0) + 1);
        }
        return {sq, fields};
    });

    return query => {
        const exact = query.trim().toUpperCase();
        if (!exact) return records.map(({sq}) => ({sq, evidence: []}));
        if (/^SQI?-\d+$/.test(exact)) {
            return records.flatMap(({sq}) => {
                if (sq.id === exact) return [{sq, evidence: []}];
                const instance = sq.instances.find(child => child.id === exact);
                return instance ? [{sq, evidence: [{text: instance.question, child: exact}]}] : [];
            });
        }
        const words = [...tokens(query)];
        return records.flatMap(({sq, fields}) => {
            const weights = new Map();
            const evidence = [];
            for (const field of fields) {
                let score = 0;
                for (const word of words) {
                    if (!field.words.has(word)) continue;
                    const weight = field.weight * Math.log1p(records.length / frequency.get(word));
                    weights.set(word, Math.max(weights.get(word) || 0, weight));
                    score += weight;
                }
                if (score) evidence.push({...field, score});
            }
            const score = [...weights.values()].reduce((sum, weight) => sum + weight, 0);
            if (!score) return [];
            evidence.sort((a, b) => b.score - a.score);
            const best = [...new Map(evidence.slice().reverse().map(item => [item.child || "parent", item])).values()];
            best.sort((a, b) => b.score - a.score);
            return [{sq, score, evidence: best.slice(0, 4)}];
        }).sort((a, b) => b.score - a.score || a.sq.id.localeCompare(b.sq.id));
    };
}

function makeSemanticSearch(index) {
    const semantic = index.semantic;
    if (semantic?.version !== 1) return null;
    const normalize = text => " " + (text.toLowerCase().match(/[a-z0-9]+/g) || []).join(" ") + " ";
    const axes = semantic.axes.map(terms => terms.map(normalize));
    const records = index.questions.map(sq => ({
        sq,
        fields: semantic.rows[sq.id].map((vector, position) => {
            const instance = sq.instances[position - 1];
            return {
                vector,
                norm: Math.sqrt(vector.reduce((sum, bit) => sum + bit, 0)),
                text: instance?.question ?? sq.question,
                child: instance?.id,
            };
        }),
    }));
    return query => {
        const text = normalize(query);
        const vector = axes.map(terms => Number(terms.some(term => text.includes(term))));
        const norm = Math.sqrt(vector.reduce((sum, bit) => sum + bit, 0));
        if (!norm) return [];
        return records.flatMap(({sq, fields}) => {
            let best;
            for (const field of fields) {
                if (!field.norm) continue;
                const overlap = vector.reduce((sum, bit, i) => sum + bit * field.vector[i], 0);
                const score = overlap / (norm * field.norm);
                if (score > (best?.score ?? 0)) best = {text: field.text, child: field.child, score};
            }
            return best ? [{sq, score: best.score, evidence: [best]}] : [];
        }).sort((a, b) => b.score - a.score || a.sq.id.localeCompare(b.sq.id));
    };
}

function makeExplorerSearch(index) {
    const lexical = makeSearch(index);
    const semantic = makeSemanticSearch(index);
    if (!semantic) return lexical;
    return query => {
        const matches = lexical(query);
        if (!query.trim() || /^SQI?-\d+$/i.test(query.trim())) return matches;
        const byId = new Map(matches.map((result, rank) => [
            result.sq.id, {result, score: 1 / (5 + rank)},
        ]));
        semantic(query).forEach((result, rank) => {
            const combined = byId.get(result.sq.id) ?? {result, score: 0};
            combined.score += 0.6 * result.score / (5 + rank);
            byId.set(result.sq.id, combined);
        });
        return [...byId.values()].sort((a, b) => b.score - a.score).map(({result}) => result);
    };
}

const multiplicity = sq => sq.instances.length > 1 ? "2+" : String(sq.instances.length);
const evaluationStatus = sqi => sqi.evaluation?.execution_status ?? "missing-plan";

const facets = {
    objective: [() => message("shared.objective"), sq => [sq.objective_id]],
    domain: [() => message("shared.domain"), sq => sq.domain_ids],
    scope: [() => message("search.scope"), sq => [sq.scope]],
    pattern: [() => message("search.pattern"), sq => sq.pattern_ids],
    review: [() => message("search.sq-review-status"), sq => [sq.review_status]],
    evaluation: [() => message("search.evaluation-status"), sq => sq.instances.length ? sq.instances.map(evaluationStatus) : ["missing-plan"]],
    instances: [() => message("search.instances-per-sq"), sq => [multiplicity(sq)]],
};

function matches(sq, filters) {
    return Object.entries(filters).every(([key, value]) => !value || facets[key][1](sq).includes(value));
}

function mount(index) {
    const catalogSourceBase = index.catalog_source_base || "../catalog/";
    const byId = id => document.getElementById(id);
    function element(tag, text, parent) {
        const node = document.createElement(tag);
        if (text != null) node.textContent = text;
        if (parent) parent.append(node);
        return node;
    }
    const search = makeExplorerSearch(index);
    if (index.semantic?.version === 1) {
        byId("search-mode").textContent = message("search.hybrid-mode");
        byId("search-help-text").textContent = message("search.hybrid-help");
    }
    const query = byId("query");
    const selects = {};
    const results = byId("results");
    const resultsHeading = byId("results-heading");
    const objectiveToggle = byId("objective-toggle");
    const objectiveList = byId("objective-list");
    const objectiveIds = Object.keys(index.objectives);
    let selectedObjective = "";
    const collapsedObjectives = new Set();
    const labels = {
        objective: id => index.objectives[id].label,
        domain: id => index.domains[id].label,
    };
    const label = (key, id) => labels[key]?.(id) ?? id;
    const evaluationLabels = {
        planned: message("evaluation.planned"),
        "executed-synthetic": message("evaluation.executed-synthetic"),
        "missing-plan": message("evaluation.missing-plan"),
    };
    const evaluationLabel = code => evaluationLabels[code];
    labels.evaluation = evaluationLabel;
    const groupBy = element("select", null, element("label", message("search.browse-by"), byId("selects")));
    function option(select, value, caption) {
        element("option", caption, select).value = value;
    }
    for (const key of ["objective", "domain"]) option(groupBy, key, facets[key][0]());
    for (const [key, [title, values]] of Object.entries(facets)) {
        if (key === "objective") continue;
        const select = element("select", null, element("label", title(), byId("selects")));
        selects[key] = select;
        option(select, "", message("search.all"));
        const available = key === "domain" ? Object.keys(index.domains)
            : [...new Set(index.questions.flatMap(values))].sort();
        for (const value of available) option(select, value, label(key, value));
    }

    const objectiveButtons = new Map();
    function setDrawer(open) {
        objectiveToggle.setAttribute("aria-expanded", String(open));
    }
    objectiveToggle.addEventListener("click", () => {
        setDrawer(objectiveToggle.getAttribute("aria-expanded") === "false");
    });
    objectiveList.addEventListener("keydown", event => {
        if (event.key !== "Escape" || !objectiveToggle.getClientRects().length) return;
        setDrawer(false);
        objectiveToggle.focus();
    });
    for (const id of ["", ...objectiveIds]) {
        const row = element("li", null, byId("objective-options"));
        const button = element("button", null, row);
        button.type = "button";
        element("span", id ? label("objective", id) : message("shared.all-objectives"), button);
        const count = element("span", null, button);
        objectiveButtons.set(id, {button, count});
        button.addEventListener("click", () => {
            selectedObjective = id;
            setDrawer(false);
            update();
            resultsHeading.focus({preventScroll: true});
            resultsHeading.scrollIntoView({block: "nearest"});
        });
    }

    const provenance = index.build_provenance;
    if (provenance) {
        const details = byId("build-provenance");
        const tag = provenance.release_tag;
        const release = tag ? (provenance.at_release
            ? formatMessage("catalog.release-tag", {tag: tag})
            : formatMessage("catalog.previous-release-tag", {tag: tag}))
            : message("catalog.release-tag-missing");
        if (provenance.candidate_patch_sha256) {
            details.append(commitDisclosure(message("catalog.candidate-base"), provenance.sha));
            details.append(message("catalog.candidate-patch"));
            element("code", provenance.candidate_patch_sha256, details);
        } else {
            details.append(commitDisclosure(formatMessage("catalog.provenance", {release: release}), provenance.sha));
        }
    }
    const repositorySourceBase =
        "https://github.com/lewiscelllabs/bioprocess-sq/blob/" + (provenance?.sha || "main") + "/";
    const overviewSourceBase = index.catalog_source_base || repositorySourceBase + "catalog/";
    const overview = byId("cards");
    if (!index.catalog_source_base && !provenance?.sha) {
        overview.before(element("p",
            message("catalog.source-revision-unavailable")));
    }
    function overviewLink(parent, text, file, name) {
        const link = element("a", text, parent);
        link.href = overviewSourceBase + file;
        link.setAttribute("aria-label", name);
    }

    const counts = index.counts;
    function evaluationFraction(status) {
        return fraction(index.evaluation_statuses[status] ?? 0, counts.evaluations);
    }
    const denominatorHelp = message("evaluation.overview-denominator");
    const reviewGuide = "https://github.com/lewiscelllabs/bioprocess-sq/blob/main/docs/catalog-review.md";
    const cards = [
        [message("catalog.catalog-version"), index.catalog_version, null, {
            description: message("catalog.release-version-help"),
            label: message("catalog.release-checklist"), section: "release-checklist",
        }],
        [message("shared.canonical-sqs"), counts.questions, "questions.yaml"],
        [message("catalog.objectives"), counts.objectives, "objectives.yaml"],
        [message("catalog.domains"), counts.domains, "domains.yaml"],
        [message("catalog.patterns"), counts.patterns, "patterns.yaml"],
        [message("catalog.sqis"), counts.instances, "instances.yaml"],
        [message("evaluation.evaluation-plans"), counts.evaluations, "evaluations.yaml"],
        [message("evaluation.evaluations-planned"), evaluationFraction("planned"), "evaluations.yaml", {
            description: message("evaluation.planned-definition") + denominatorHelp,
        }],
        [message("evaluation.synthetic-evaluations-run"), evaluationFraction("executed-synthetic"), "evaluations.yaml", {
            description: message("evaluation.execution-definition") + denominatorHelp,
        }],
        [message("catalog.sqs-with-instances"), fraction(index.covered, counts.questions), null, {showSources: true}],
        [message("catalog.catalog-review"), index.status, null, {
            description: message("catalog.review-status-help"),
            label: message("catalog.review-scope-and-decisions"), section: "review-scope-and-decisions",
        }],
    ];
    for (const [title, value, file, help] of cards) {
        const card = element("div", null, overview);
        const label = element("dt", file ? null : title, card);
        if (file) overviewLink(label, title, file, formatMessage("shared.source-link-name", {label: title, file: file}));
        element("dd", value, card);
        if (help?.showSources) {
            const sources = element("dd", message("catalog.sources"), card);
            overviewLink(sources, "questions.yaml", "questions.yaml", formatMessage("shared.coverage-source-link-name", {label: title, file: "questions.yaml"}));
            sources.append(message("catalog.and"));
            overviewLink(sources, "instances.yaml", "instances.yaml", formatMessage("shared.coverage-source-link-name", {label: title, file: "instances.yaml"}));
        }
        if (help?.description) {
            const details = element("details", null, element("dd", null, card));
            details.className = "explorer-help";
            const control = element("summary", message("shared.help"), details);
            control.setAttribute("aria-label", helpName(title));
            element("p", help.description, details);
            if (help.section) element("a", help.label, details).href = reviewGuide + "#" + help.section;
        }
    }

    function selectFilters(changes) {
        selectedObjective = changes.objective || "";
        for (const [key, select] of Object.entries(selects)) select.value = changes[key] || "";
        update();
        query.focus();
        byId("browser").scrollIntoView();
    }

    for (const key of ["objective", "scope", "instances"]) {
        const panel = element("div", null, byId("charts"));
        element("h3", facets[key][0](), panel);
        const values = {};
        for (const sq of index.questions) {
            for (const value of facets[key][1](sq)) values[value] = (values[value] || 0) + 1;
        }
        for (const [value, count] of Object.entries(values)) {
            const row = element("div", null, panel);
            row.className = "bar";
            const button = element("button", countLabel(label(key, value), count), row);
            button.addEventListener("click", () => selectFilters({[key]: value}));
            const bar = element("progress", null, row);
            bar.max = counts.questions;
            bar.value = count;
            bar.setAttribute("aria-hidden", "true");
        }
    }

    const table = element("table", null, byId("matrix"));
    element("caption", message("catalog.canonical-sqs-by-objective-and-domain"), table);
    table.setAttribute("aria-describedby", "matrix-note");
    const columns = element("tr", null, element("thead", null, table));
    element("th", message("shared.objective"), columns).scope = "col";
    for (const domain of Object.values(index.domains)) element("th", domain.label, columns).scope = "col";
    const tbody = element("tbody", null, table);
    const maxCount = Math.max(1, ...Object.values(index.coverage).flatMap(Object.values));
    for (const [objective, cells] of Object.entries(index.coverage)) {
        const row = element("tr", null, tbody);
        element("th", label("objective", objective), row).scope = "row";
        for (const [domain, count] of Object.entries(cells)) {
            const cell = element("td", count ? null : "0", row);
            if (!count) continue;
            const button = element("button", count, cell);
            const lightness = 97 - 63 * count / maxCount;
            button.style.backgroundColor = "hsl(165 45% " + lightness + "%)";
            if (lightness < 50) button.style.color = "white";
            button.setAttribute("aria-label", formatMessage("catalog.matrix-cell-name", {objective: label("objective", objective), domain: label("domain", domain), count: count}));
            button.addEventListener("click", () => selectFilters({objective, domain}));
        }
    }

    function link(parent, caption, href) {
        element("a", caption, parent).href = href;
    }
    function fields(parent, record) {
        const list = element("dl", null, parent);
        for (const [key, value] of Object.entries(record)) {
            element("dt", key.replaceAll("_", " "), list);
            const description = element("dd", null, list);
            if (key === "dataset_ref") {
                if (value) {
                    const path = value.split("/").map(encodeURIComponent).join("/");
                    link(description, value, repositorySourceBase + path);
                } else {
                    description.textContent = message("evaluation.no-dataset-linked");
                }
            } else {
                description.textContent = value == null ? message("catalog.null-unbound-or-unspecified")
                    : typeof value === "object" ? JSON.stringify(value, null, 2) : String(value);
            }
        }
    }
    function detail(parent, record) {
        const node = element("details", null, parent);
        node.id = record.id;
        const summary = element("summary", record.id + " · " + record.question, node);
        return {node, summary};
    }
    function showRecords(parent, collection, record) {
        const nav = element("p", null, parent);
        link(nav, formatMessage("navigation.record-link", {id: record.id}), "#" + record.id);
        nav.append(" · ");
        link(nav, message("catalog.source-yaml"), catalogSourceBase + collection + ".yaml");
    }
    function highlight(parent, text, words) {
        // Token normalization provides highlighting for acronyms and single-word synonyms.
        for (const chunk of text.split(/([\p{L}\p{N}]+(?:[- ][\p{L}\p{N}]+){0,2})/gu)) {
            if (!chunk) continue;
            const normalized = [...tokens(chunk)];
            if (normalized.length && normalized.every(word => words.has(word))) element("mark", chunk, parent);
            else for (const part of chunk.split(/(\p{L}+|\p{N}+)/gu)) {
                if ([...tokens(part)].some(word => words.has(word))) element("mark", part, parent);
                else parent.append(part);
            }
        }
    }
    function renderQuestion(sq, evidence, parent) {
        const {node, summary} = detail(parent, sq);
        const tags = [label("objective", sq.objective_id), ...sq.domain_ids.map(id => label("domain", id)), sq.scope];
        const statuses = new Map();
        for (const sqi of sq.instances) {
            const status = evaluationStatus(sqi);
            statuses.set(status, (statuses.get(status) || 0) + 1);
        }
        element("small", [...tags, sqiCountLabel(sq.instances.length), reviewLabel(sq.review_status),
            ...Array.from(statuses, ([status, count]) => formatMessage("evaluation.status-count", {count: count, status: evaluationLabel(status)}))].join(" · "), summary);
        const words = tokens(query.value);
        for (const match of evidence) {
            const line = element("p", null, parent);
            line.className = "evidence";
            if (match.child) {
                link(line, match.child, "#" + match.child);
                line.append(" · ");
            }
            highlight(line, match.text, words);
        }

        // Expand on demand to keep the initial full-catalog view small.
        let body;
        function expand() {
            if (body) return body;
            body = element("div", null, node);
            body.className = "details-body";
            showRecords(body, "questions", sq);
            appendPrototypeLinks(body, index, sq.id);
            element("h3", message("catalog.scientific-signature"), body);
            fields(body, sq.signature);
            element("h3", message("catalog.language-patterns"), body);
            fields(body, Object.fromEntries(sq.pattern_ids.map(id => [id, index.patterns[id].template])));
            element("h3", message("catalog.question-instances"), body);
            if (!sq.instances.length) element("p", message("catalog.no-linked-instances"), body);
            for (const sqi of sq.instances) {
                const child = detail(body, sqi);
                element("small", [evaluationLabel(evaluationStatus(sqi)), reviewLabel(sqi.review_status)].join(" · "), child.summary);
                const section = element("div", null, child.node);
                section.className = "details-body";
                showRecords(section, "instances", sqi);
                const {evaluation, ...instance} = sqi;
                fields(section, instance);
                element("h3", message("evaluation.evaluation-plan"), section);
                if (evaluation) {
                    fields(section, evaluation);
                    if (index.benchmark) link(section, message("evaluation.inspect-benchmark-evidence"), "#benchmark-" + evaluation.id);
                    link(section, message("evaluation.evaluation-source-yaml"), catalogSourceBase + "evaluations.yaml");
                    appendCorpusLinks(section, index, sqi.id);
                    renderFrozenQualification(section, index.benchmark?.frozen_qualification?.contexts.find(row => row.sqi === sqi.id));
                    appendPrototypeLinks(section, index, sqi.id);
                    const runs = index.benchmark?.execution_pilot?.by_evaluation?.[evaluation.id];
                    if (runs?.length) element("p", formatMessage("prototype.executions", {
                        count: runs.length, failed: runs.filter(r => r.status === "verified-fail").length,
                    }), section);
                    if (index.benchmark?.qualification) {
                        renderQualifications(section, index.benchmark.qualification.by_instance[sqi.id]);
                    }
                } else {
                    element("p", message("evaluation.no-linked-evaluation-plan"), section);
                }
            }
            return body;
        }
        node.addEventListener("toggle", () => { if (node.open) expand(); });
        return expand;
    }

    const expanders = new Map();
    const browseResults = byId("sq-browse-results");
    const linkedRecord = byId("sq-linked-record");
    function clearLinkedRecord() {
        browseResults.hidden = false;
        linkedRecord.hidden = true;
        linkedRecord.replaceChildren();
    }
    function update() {
        clearLinkedRecord();
        const filters = Object.fromEntries(Object.entries(selects).map(([key, select]) => [key, select.value]));
        const eligible = search(query.value).filter(({sq}) => matches(sq, filters));
        const byObjective = new Map(objectiveIds.map(id => [id, []]));
        for (const result of eligible) byObjective.get(result.sq.objective_id).push(result);
        for (const [id, {button, count}] of objectiveButtons) {
            const matchingQuestions = id ? byObjective.get(id) : eligible;
            const sqCount = new Set(matchingQuestions.map(({sq}) => sq.id)).size;
            const sqiCount = new Set(matchingQuestions.flatMap(({sq}) => sq.instances.map(sqi => sqi.id))).size;
            const sqLabel = sqCountLabel(sqCount);
            const sqiLabel = sqiCountLabel(sqiCount);
            count.textContent = sqLabel + " · " + sqiLabel;
            button.setAttribute("aria-label", formatMessage("search.objective-button-name", {objective: button.firstElementChild.textContent, questions: sqLabel, instances: sqiLabel}));
            button.setAttribute("aria-pressed", String(id === selectedObjective));
        }
        const ranked = selectedObjective ? byObjective.get(selectedObjective) : eligible;
        resultsHeading.textContent = selectedObjective ? label("objective", selectedObjective) : message("shared.all-objectives");
        byId("count").textContent = formatMessage("search.result-count", {count: ranked.length, total: counts.questions});
        results.replaceChildren();
        expanders.clear();
        if (!ranked.length) element("p", message("search.no-matching-questions"), results);
        // Keep relevance ranks global during search.
        if (selectedObjective || query.value.trim()) {
            for (const {sq, evidence} of ranked) expanders.set(sq.id, renderQuestion(sq, evidence, results));
            return;
        }
        if (groupBy.value === "objective") {
            for (const id of objectiveIds) {
                const group = byObjective.get(id);
                if (!group.length) continue;
                const section = element("details", null, results);
                section.className = "objective-group";
                section.open = !collapsedObjectives.has(id);
                element("summary", countLabel(label("objective", id), group.length), section);
                section.addEventListener("toggle", () => {
                    if (!section.isConnected) return;
                    if (section.open) collapsedObjectives.delete(id);
                    else collapsedObjectives.add(id);
                });
                const body = element("div", null, section);
                for (const {sq, evidence} of group) expanders.set(sq.id, renderQuestion(sq, evidence, body));
            }
            return;
        }
        const groups = new Map();
        for (const {sq, evidence} of ranked) {
            // Link secondary domain groups back to a single canonical card.
            const primary = filters.domain || sq.domain_ids[0];
            const destinations = filters.domain ? [primary] : sq.domain_ids;
            for (const key of destinations) {
                if (!groups.has(key)) {
                    const section = element("div", null, results);
                    element("h3", label("domain", key), section);
                    groups.set(key, section);
                }
                const section = groups.get(key);
                if (key === primary) expanders.set(sq.id, renderQuestion(sq, evidence, section));
                else link(element("p", null, section), sq.id + " · " + sq.question, "#" + sq.id);
            }
        }
    }

    for (const record of index.supporting) {
        const {node} = detail(byId("support"), record);
        showRecords(node, "supporting", record);
        fields(node, record);
    }
    function reveal(id) {
        clearLinkedRecord();
        if (!/^SQI?-\d+$/.test(id)) return;
        const parent = index.questions.find(sq => sq.id === id || sq.instances.some(sqi => sqi.id === id));
        if (!parent) return;

        let expand = expanders.get(parent.id);
        if (!expand) {
            browseResults.hidden = true;
            linkedRecord.hidden = false;
            expand = renderQuestion(parent, [], linkedRecord);
        }
        expand();
        const question = byId(parent.id);
        const group = question.closest(".objective-group");
        if (group) group.open = true;
        question.open = true;
        const target = byId(id);
        target.open = true;
        return target;
    }
    byId("filters").addEventListener("submit", event => { event.preventDefault(); update(); });
    query.addEventListener("input", update);
    byId("selects").addEventListener("change", update);
    byId("clear").addEventListener("click", () => {
        byId("filters").reset();
        selectedObjective = "";
        setDrawer(false);
        update();
        query.focus();
    });
    update();
    return reveal;
}

if (typeof module !== "undefined") module.exports = {makeSearch, makeExplorerSearch, matches};
