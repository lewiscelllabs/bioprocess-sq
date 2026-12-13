"use strict";

// A transient view of the public index. Study assignment is never evidence of
// generation. Keep each run and each assessment attached to its own source.
function portfolioProgress(index) {
    const {shared_study_plan: plan, execution_pilot: pilot, prototype, corpus, qualification} = index;
    const pin = plan?.catalog_pin;
    const ready = view => view?.version === 1 && view.state === "ready" && view.pin?.commit === pin?.commit;
    const entries = new Map(index.evaluations.map(e => [e.instance_id, e]));
    return plan.mappings.map(mapping => {
        const {sq_id: sq, sqi_id: sqi, eval_id: id} = mapping;
        const live = entries.get(sqi);
        const current = mapping.current && live?.question_id === sq &&
            live.evaluation.id === id && live.evaluation.instance_id === sqi;
        const entry = current ? live : null;
        const data = entry && index.datasets[entry.dataset_id];
        const fixture = data?.available && data.distribution === "public" && data.dataset_type === "computational-fixture";
        const tags = new Set([mapping.mapping_status]);
        const runs = [], assessments = [];
        const add = (source, status, href, extra = {}) => {
            const outcome = {"verified-pass": "passed", "verified-fail": "failed"}[status];
            const executable = Boolean(outcome || extra.executable);
            tags.add(source);
            if (executable) tags.add("executable");
            if (status === "unverified") tags.add("stale");
            if (outcome) {
                tags.add("recorded").add(outcome);
                if (extra.abstained) tags.add("abstained");
                if (extra.rejected) tags.add("rejected");
            }
            runs.push({source, outcome, href, executable, ...extra});
        };
        if (!current) tags.add("stale");
        if (fixture) {
            add("fixtures", entry.result?.status, "#benchmark-" + id, {
                executable: entry.evaluation.execution_status === "executed-synthetic",
                dataset: data.id,
            });
        }
        if (current && pilot?.state === "ready" && pilot.version === 1) {
            for (const run of pilot.by_evaluation[id] ?? []) {
                add("pilot", run.status, "#benchmark-run-" + id + "-" + run.id, {
                    label: run.template.replaceAll("-", " "), abstained: run.source === "method_abstained",
                    rejected: run.source === "scorer_rejected", disputed: run.disputed,
                    limit: run.limitations, scope: run.provisional ? "provisional" : run.qualification,
                });
            }
        }
        for (const view of [prototype, corpus]) {
            if (!ready(view)) continue;
            for (const context of view.contexts) {
                if (context.sqi !== sqi) continue;
                if (!current || context.sq !== sq || context.evaluation !== id ||
                    (view === corpus && context.link !== "current")) {
                    tags.add("stale");
                    continue;
                }
                if (view === prototype) {
                    const status = {matched: "verified-pass", failed: "verified-fail"}[context.status];
                    add("prototype", status, "#benchmark-prototype-" + context.id, {
                        label: prototypeLabel(context), abstained: context.abstained, scope: context.scope,
                    });
                } else {
                    if (context.available) tags.add("generated");
                    add("shared", context.execution.status, "#benchmark-context-" + context.id, {
                        label: context.template.replaceAll("-", " "), studies: context.available ? context.studies : [],
                        executable: context.execution.status === "executable",
                        scope: context.qualification.status, abstained: context.execution.source === "method_abstained",
                        rejected: context.execution.source === "scorer_rejected",
                    });
                }
            }
        }
        for (const record of qualification?.by_instance[sqi] ?? []) {
            if (!current || qualification.catalog_pin.commit !== pin.commit || record.evidence_status !== "current" ||
                record.evaluation.id !== id || record.sqi.id !== sqi) {
                tags.add("stale");
                continue;
            }
            const scope = {"qualified-for-stated-scope": "qualified", "qualified-with-limitations": "limited"};
            const status = scope[record.assessment] ?? record.assessment;
            tags.add(status);
            assessments.push({record, status});
        }
        // Prototype scope is a walkthrough limitation, never an assessment.
        for (const run of runs) {
            if (run.source === "prototype") tags.add("pending");
            else if (run.scope && run.scope !== "unsupported") tags.add(run.scope);
        }
        if (!tags.has("recorded")) tags.add("missing");
        if (!tags.has("generated")) tags.add("noData");
        if (!assessments.length && !runs.some(r => r.source === "shared" &&
            ["qualified", "limited", "unsuitable", "provisional"].includes(r.scope))) tags.add("unassessed");
        return {mapping, entry, tags, runs, assessments};
    });
}

function mountProgress(catalog, {element, link}) {
    const root = document.getElementById("benchmark-progress");
    const index = catalog.benchmark;
    const plan = index.shared_study_plan;
    const pin = plan?.catalog_pin;
    const distinct = (rows, key) => new Set(rows.map(r => r.mapping[key])).size;
    const rows = plan ? portfolioProgress(index) : [];
    if (!pin || rows.length !== pin.instances || distinct(rows, "sqi_id") !== pin.instances ||
        distinct(rows, "sq_id") !== pin.questions) {
        element("p", root, message("progress.unavailable"));
        return;
    }
    const labels = {
        planned: message("benchmark.plan-status-planned"), partial: message("benchmark.plan-status-partial"),
        unsupported: message("benchmark.plan-status-unsupported"), generated: message("progress.generated"),
        noData: message("progress.no-data"), fixtures: message("progress.fixtures"), pilot: message("progress.pilot"),
        shared: message("progress.shared"), prototype: message("progress.prototype"),
        executable: message("progress.executable"), recorded: message("progress.recorded"),
        passed: message("progress.passed"), failed: message("progress.failed"),
        abstained: message("progress.abstained"), rejected: message("progress.rejected"),
        qualified: message("progress.scoped"), limited: message("corpus.limited"),
        provisional: message("corpus.provisional"), unsuitable: message("corpus.unsuitable"),
        pending: message("progress.pending"), missing: message("progress.missing"),
        stale: message("progress.stale"), unassessed: message("progress.no-assessment"),
    };
    const repo = "https://github.com/lewiscelllabs/bioprocess-sq/";
    const frozen = repo + "blob/" + pin.commit + "/catalog/";
    const studies = [...new Set(rows.map(r => r.mapping.study))].sort();
    const head = element("div", root);
    head.className = "progress-heading";
    const title = element("div", head);
    element("span", title, message("progress.scope"));
    element("h3", title, message("progress.title"));
    element("div", title, formatMessage("progress.population", {
        sq: pin.questions, sqi: pin.instances, studies: studies.length,
    }));
    const nav = element("div", head);
    link(nav, message("progress.table-link"), "#benchmark-assignments");
    nav.append(" · ");
    link(nav, message("progress.library-link"), "#benchmark-library");
    const history = element("details", nav);
    history.className = "progress-history";
    element("summary", history, formatMessage("progress.provenance", {date: catalog.built_at.slice(0, 16).replace("T", " ")}));
    const sha = catalog.build_provenance?.sha;
    for (const [label, revision] of [[message("progress.build"), sha], [message("progress.pin"), pin.commit]]) {
        const line = element("div", history, label + " · ");
        if (revision) link(line, revision, repo + "commit/" + revision);
        else line.append(message("shared.unknown"));
    }
    element("div", history, message("progress.design") + " · " + plan.version);
    element("div", history, message("progress.digest") + " · " + catalog.benchmark_revision);
    if (index.prototype?.revision) element("div", history, labels.prototype + " · " + index.prototype.revision);


    function button(parent, text, act) {
        const node = element("button", parent, text);
        node.type = "button";
        node.addEventListener("click", act);
        return node;
    }
    const grid = element("div", root);
    grid.className = "progress-grid";
    const matching = key => rows.filter(r => !key || r.tags.has(key));
    for (const [heading, keys] of [
        [message("progress.design-group"), ["planned", "partial", "unsupported", "generated", "noData", "stale"]],
        [message("progress.tests"), ["executable", "recorded", "passed", "failed", "abstained", "rejected"]],
        [message("progress.suitability"), ["qualified", "limited", "unsuitable", "provisional", "pending", "unassessed"]],
    ]) {
        const card = element("div", grid);
        const header = element("div", card);
        element("strong", header, heading);
        element("span", header, message("progress.sq"));
        element("span", header, message("catalog.sqis"));
        for (const key of keys) {
            const subset = matching(key);
            const sq = distinct(subset, "sq_id"), sqi = subset.length;
            const metric = button(card, undefined, () => selectMetric(key));
            metric.dataset.metric = key;
            metric.setAttribute("aria-label", labels[key] + " · " + formatMessage("progress.ratio", {
                sq, totalSq: pin.questions, sqi, totalSqi: pin.instances,
            }));
            element("span", metric, labels[key]);
            for (const [n, total] of [[sq, pin.questions], [sqi, pin.instances]]) {
                const cell = element("span", metric);
                element("b", cell, n);
                element("small", cell, "/" + total);
            }
        }
    }
    element("p", root, message("progress.definition"));
    const sources = element("div", root);
    sources.className = "progress-sources";
    for (const [source, view] of [["fixtures", null], ["pilot", index.execution_pilot],
        ["prototype", index.prototype], ["shared", index.corpus]]) {
        const runs = rows.flatMap(r => r.runs.filter(run => run.source === source));
        const totals = {contexts: runs.filter(r => r.executable).length, runs: runs.filter(r => r.outcome).length};
        const card = button(sources, undefined, () => selectMetric(source));
        card.dataset.source = source;
        element("strong", card, labels[source]);
        let summary;
        if (source === "fixtures") summary = formatMessage("progress.counts", {
            ...totals, data: new Set(runs.map(r => r.dataset)).size,
        });
        else if (source === "pilot" && view?.state === "stale") {
            summary = executionEvidenceNotice(view);
        } else if (view?.state === "stale" || (view?.pin && view.pin.commit !== pin.commit)) {
            summary = message("progress.changed");
        } else if (view?.state !== "ready" || view.version !== 1) summary = message("progress.no-preview");
        else if (source === "shared") summary = formatMessage("progress.shared-counts", {
            ...totals, studies: new Set(runs.flatMap(r => r.studies)).size,
        });
        else summary = formatMessage("progress.pilot-counts", totals);
        element("span", card, summary);
        if (source === "pilot" && view?.state === "ready") {
            const notice = executionEvidenceNotice(view);
            if (notice) element("span", card, notice);
        }
        if (!runs.length) card.disabled = true;
    }
    element("p", root, message("progress.qualification-help"));
    element("p", root, message("progress.boundary")).className = "progress-note";

    function select(parent, id, name, options) {
        const node = element("select", element("label", parent, name));
        node.id = "progress-" + id;
        for (const [key, text] of Object.entries(options)) element("option", node, text).value = key;
        return node;
    }
    const coverage = element("div", root);
    coverage.className = "progress-coverage";
    const controls = element("div", coverage);
    element("h3", controls, message("progress.coverage"));
    element("p", controls, message("progress.breakdown"));
    const axis = select(controls, "axis", message("progress.axis"), {
        objective: message("shared.objective"), domains: message("shared.domain"),
    });
    const level = select(controls, "level", message("progress.level"), {
        sqi_id: message("benchmark.concrete-sqis"), sq_id: message("shared.canonical-sqs"),
    });
    const measure = select(controls, "measure", message("progress.measures"), labels);
    measure.value = "recorded";
    const chart = element("div", coverage);
    chart.className = "progress-chart";
    const block = element("div", root);
    block.id = "benchmark-assignments";
    block.tabIndex = -1;
    element("h3", block, message("progress.details"));
    const filters = element("div", block);
    filters.className = "filters";
    const filter = select(filters, "status", message("progress.filter"), {"": message("progress.all"), ...labels});
    const study = select(filters, "study", message("progress.study"), {"": message("benchmark.plan-all-studies"),
        ...Object.fromEntries(studies.map(s => [s, s + " · " + plan.studies[s]]))});
    const group = select(filters, "group", message("progress.group"), {});
    const search = element("input", element("label", filters, message("progress.find")));
    search.id = "progress-find";
    button(filters, message("progress.reset"), () => selectMetric(""));
    const count = element("p", block);
    count.setAttribute("role", "status");
    const table = element("table", block);
    table.setAttribute("aria-label", message("progress.details"));
    const header = element("tr", element("thead", table));
    const columns = [message("progress.assignments"), message("progress.evidence"), message("progress.limits")];
    for (const title of columns) element("th", header, title).scope = "col";
    const body = element("tbody", table);
    let offset = 0;
    const size = 8;
    const prev = button(block, message("progress.earlier"), () => page(-size));
    const next = button(block, message("progress.more"), () => page(size));
    link(block, message("progress.title"), "#benchmark");

    function selectMetric(key, category = "") {
        filter.value = key;
        group.value = category;
        study.value = search.value = "";
        offset = 0;
        page(0);
    }
    function page(change) {
        offset += change;
        render();
        block.focus();
        block.scrollIntoView();
    }
    function includes(row, key) {
        return !key || (axis.value === "objective" ? row.mapping.objective === key : row.mapping.domains.includes(key));
    }
    function drawChart() {
        chart.replaceChildren();
        const selected = group.value;
        group.replaceChildren();
        element("option", group, message("progress.clear-group")).value = "";
        const vocabulary = axis.value === "objective" ? catalog.objectives : catalog.domains;
        const keys = new Set(rows.flatMap(r => r.mapping[axis.value]));
        for (const key of [...keys].sort()) {
            const title = vocabulary[key]?.label ?? key;
            const subset = rows.filter(r => includes(r, key));
            const n = distinct(subset.filter(r => r.tags.has(measure.value)), level.value);
            const total = distinct(subset, level.value);
            const bar = button(chart, undefined, () => selectMetric(measure.value, key));
            bar.dataset.group = key;
            element("span", bar, title);
            const track = element("span", bar);
            element("i", track).style.width = 100 * n / total + "%";
            element("b", bar, fraction(n, total));
            const option = element("option", group, title);
            option.value = key;
            option.selected = selected === key;
        }
    }
    function render() {
        const query = search.value.trim().toLowerCase();
        const priorities = ["failed", "stale", "unsupported", "unsuitable", "partial", "recorded"];
        const priority = r => priorities.findIndex(key => r.tags.has(key)) + 1 || priorities.length + 1;
        const matches = matching(filter.value).filter(({mapping: m, entry}) =>
            (!study.value || m.study === study.value) && includes({mapping: m}, group.value) &&
            [m.sqi_id, m.sq_id, m.eval_id, entry?.question, m.panel].join(" ").toLowerCase().includes(query))
            .sort((a, b) => priority(a) - priority(b));
        count.textContent = matches.length ? formatMessage("progress.page", {
            first: offset + 1, last: Math.min(offset + size, matches.length), count: matches.length,
        }) : message("progress.no-match");
        prev.disabled = !offset;
        next.disabled = offset + size >= matches.length;
        body.replaceChildren();
        for (const row of matches.slice(offset, offset + size)) drawRow(row);
    }
    function drawRow({mapping: m, entry, runs, assessments, tags}) {
        const tr = element("tr", body);
        tr.dataset.sqi = m.sqi_id;
        const [design, evidence, limits] = columns.map(text => {
            const cell = element("td", tr);
            element("strong", cell, text).className = "progress-mobile";
            return cell;
        });
        element("strong", design, [m.study, m.panel, labels[m.mapping_status]].join(" · "));
        const links = element("div", design);
        if (entry) {
            link(links, m.sq_id, "#" + m.sq_id);
            links.append(" · ");
            link(links, m.sqi_id, "#" + m.sqi_id);
            links.append(" · ");
            link(links, m.eval_id, "#benchmark-" + m.eval_id);
            element("div", design, entry.question);
        } else {
            link(links, m.sqi_id, frozen + m.sqi_source);
            element("div", design, message("progress.incompatible"));
        }
        link(design, message("progress.frozen"), frozen + m.eval_source);
        if (tags.has("stale")) element("div", limits, message("progress.changed"));
        if (tags.has("missing")) element("div", evidence, message("progress.no-run"));
        for (const run of runs) {
            const line = element("div", evidence);
            const source = run.source === "shared" && !run.studies.length && !run.executable
                ? message("progress.interface") : labels[run.source];
            const text = [source, run.label, labels[run.outcome],
                run.abstained && labels.abstained, run.rejected && labels.rejected].filter(Boolean).join(" · ");
            const anchor = link(line, run.source === "pilot" ? text + " · " + message("progress.reference") : text, run.href);
            anchor.dataset.outcome = run.outcome ?? "";
            if (run.dataset) {
                line.append(" · ");
                link(line, message("progress.dataset"), "#benchmark-" + run.dataset);
            }

            if (run.source === "shared") {
                line.append(" · ");
                link(line, message("progress.observations"), "#benchmark-corpus");
            }
            if (run.disputed) element("div", line, message("prototype.disputed"));
            if (run.source === "prototype") {
                line.append(" · ");
                link(line, message("progress.plots"), "#benchmark-prototype");
            }
            if (run.limit && run.limit.length > 160) {
                const note = element("details", line);
                element("summary", note, message("execution.limits"));
                element("small", note, run.limit);
            } else if (run.limit) element("small", line, run.limit);
            if (run.scope) {
                const scope = run.source === "prototype" ? message("prototype.pending") :
                    run.scope === "pending" ? message("corpus.pending") : labels[run.scope] ?? message("shared.unknown");
                element("small", line, scope);
            }
        }
        if (m.mapping_status !== "planned") element("div", limits, m.unsupported_condition);
        if (tags.has("unassessed")) element("div", limits, labels.unassessed);
        for (const {record, status} of assessments) {
            const target = "#benchmark-" + m.eval_id;
            const suffix = "-" + record.id + "-r" + record.revision;
            const line = element("div", limits);
            link(line, [labels[status], record.dataset.id, "r" + record.revision].join(" · "),
                target + suffix);
            element("small", line, record.rationale);
        }
    }
    for (const input of [axis, level, measure]) input.addEventListener("change", () => {
        if (input === axis) group.value = "";
        drawChart();
        offset = 0;
        render();
    });
    filters.addEventListener("input", () => { offset = 0; render(); });
    drawChart();
    render();
}
