"use strict";

// Shared by the live SQI, legacy EVAL and same-revision review panels.
function appendCorpusLinks(parent, catalog, id) {
    const corpus = catalog.benchmark?.corpus;
    if (corpus?.version !== 1 || corpus.state !== "ready") return;
    for (const row of corpus.contexts) {
        if (row.sqi !== id || row.link === "mismatch") continue;
        const anchor = document.createElement("a");
        anchor.href = "#benchmark-context-" + row.id;
        anchor.textContent = formatMessage("corpus.open", {id: row.id.slice(0, 6), template: row.template});
        parent.append(document.createElement("br"), anchor);
    }
}

function mountCorpus(catalog, {element, link, fields, disclosure, table, evidenceLabels}) {
    const corpus = catalog.benchmark.corpus;
    const panel = document.getElementById("benchmark-corpus");
    const routes = new Map([[panel.id, panel]]);
    const notice = element("p", panel);
    notice.setAttribute("role", "status");
    function reveal(fragment) {
        if (fragment !== panel.id && !fragment.startsWith("benchmark-context-")) return;
        panel.open = true;
        const target = routes.get(fragment);
        notice.textContent = target ? "" : message("corpus.unknown-context");
        if (target) target.open = true;
        return target ?? panel;
    }
    if (corpus?.version !== 1 || corpus.state !== "ready") {
        element("p", panel, corpus?.state === "stale" ? message("corpus.stale") : message("corpus.unavailable"));
        return reveal;
    }
    const {pin, source, preview, contexts, comparison} = corpus;
    const base = "https://github.com/lewiscelllabs/bioprocess-sq/blob/";
    const frozen = base + pin.commit + "/catalog/";
    const provenance = element("p", panel);
    link(provenance, formatMessage("corpus.frozen", {sha: pin.commit.slice(0, 7)}), frozen + "questions.yaml");
    provenance.append(" · ");
    link(provenance, formatMessage("corpus.preview-source", {version: corpus.schema, sha: source.slice(0, 7)}),
        base + source + "/benchmarks/synthetic/interface-v0/analyst/entities.yaml");
    element("p", panel, formatMessage("corpus.scope", {
        questions: pin.questions, instances: pin.instances, evaluations: pin.evaluations, patterns: pin.patterns,
    }));
    if (Object.values(comparison).some(Boolean)) {
        element("p", panel, formatMessage("corpus.changes", {
            newSq: comparison.added_sq, newSqi: comparison.added_sqi,
            changedSq: comparison.changed_sq, changedSqi: comparison.changed_sqi,
        })).className = "corpus-warning";
    }
    const coverage = element("div", panel);
    coverage.className = "corpus-counts";
    for (const [key, label] of [["proposed", message("corpus.proposed")], ["available", message("corpus.available")],
        ["executed", message("corpus.executed")], ["qualified", message("corpus.qualified")]]) {
        const counts = corpus.coverage[key];
        const cell = element("div", coverage);
        element("strong", cell, label);
        element("div", cell, formatMessage("corpus.totals", {
            sq: counts.sq, sqi: counts.sqi, questions: pin.questions, instances: pin.instances,
        }));
    }
    element("p", panel, message("corpus.definitions"));
    element("h3", panel, message("corpus.relationships"));
    element("p", panel, formatMessage("corpus.cohort", {shown: preview.rows.length, total: preview.total}));
    if (!preview.rows.length) element("p", panel, message("corpus.empty"));
    else {
        const grid = table(panel, message("corpus.measurements"), [
            message("corpus.study"), message("corpus.campaign"), message("corpus.arm"), message("corpus.run"),
            message("corpus.sample"), message("corpus.assay"), message("corpus.sampled"),
            message("corpus.available-at"), message("benchmark.observed"),
        ], preview.rows.map(row => [
            row.study, row.cohort, row.arm, row.run, row.sample, row.assay, row.sampled_at,
            row.available_at, row.value + " " + row.unit,
        ]));
        // Encode timing only. Different analytes and assay scales are not comparable.
        const end = Math.max(1, ...preview.rows.map(row => row.available_at));
        preview.rows.forEach((row, i) => {
            const cell = grid.rows[i + 1].lastElementChild.previousElementSibling;
            const bar = element("span", cell);
            bar.className = "corpus-time";
            bar.setAttribute("aria-hidden", "true");
            bar.style.setProperty("--sampled", 100 * row.sampled_at / end + "%");
            bar.style.setProperty("--available", 100 * row.available_at / end + "%");
            if (row.available_at > row.sampled_at) element("small", cell, message("corpus.lag"));
        });
    }

    const assembly = corpus.assembly;
    if (assembly && ["assembly-smoke", "frozen-v1"].includes(assembly.status)) {
        const integrated = assembly.status === "frozen-v1";
        const summary = element("section", panel);
        element("h3", summary, integrated ? message("corpus.assembly-integrated") :
            message("corpus.assembly-title"));
        element("p", summary, formatMessage("corpus.assembly-scope", {
            studies: assembly.counts.studies, runs: assembly.counts.runs,
            pairs: assembly.catalog_pin.evaluations, pending: assembly.coverage.generation.pending,
            unsupported: assembly.coverage.generation.unsupported,
        }));
        if (integrated) element("p", summary, formatMessage("corpus.assembly-generated", {
            count: assembly.coverage.generated_contexts,
        }));
        const columns = [message("corpus.assembly-view"), message("corpus.assembly-reported"),
            message("corpus.assembly-censored"), message("corpus.assembly-released")];
        const grid = table(summary, formatMessage("corpus.assembly-cutoff", {hours: assembly.cutoff_hours}),
            columns, assembly.views.map(view => [view.id, view.observations.observed || 0,
                view.observations.below_limit || 0, view.released_by_cutoff]));
        assembly.views.forEach((view, i) => {
            const total = Object.values(view.observations).reduce((a, b) => a + b, 0);
            const meter = element("meter", grid.rows[i + 1].lastElementChild);
            meter.max = Math.max(total, 1);
            meter.value = view.released_by_cutoff;
            meter.setAttribute("aria-label", formatMessage("corpus.assembly-meter", {
                view: view.id, released: view.released_by_cutoff, total,
            }));
        });
        if (assembly.matrix_shapes.length) table(summary, message("corpus.assembly-matrices"),
            [message("corpus.assembly-modality"), message("corpus.assembly-assays"), message("corpus.assembly-features")],
            assembly.matrix_shapes.map(matrix => [matrix.modality, matrix.assays, matrix.features]));
    }

    const frozenQualification = catalog.benchmark.frozen_qualification;
    if (frozenQualification?.catalog_pin.commit === pin.commit) {
        const section = element("section", panel);
        element("h3", section, message("qualification.frozen-title"));
        element("p", section, message("qualification.frozen-advisory"));
        const statuses = {eligible: message("qualification.scoped"), limited: message("qualification.limited"),
            unsuitable: message("qualification.unsuitable"), pending: message("qualification.pending"),
            unsupported: message("qualification.unsupported")};
        table(section, message("qualification.frozen-denominator"), [
            message("benchmark.qualification"), message("qualification.sq-column"), message("qualification.sqi-column"),
        ], Object.entries(statuses).map(([status, label]) => [
            label,
            frozenQualification.coverage[status].sq + " / " + pin.questions,
            frozenQualification.coverage[status].sqi + " / " + pin.instances,
        ]));
        const portable = link(element("p", section), message("qualification.frozen-manifest"),
            base + "318c375e2c392f14fd09d053e6fa0b0d28670cc4/benchmarks/synthetic/assembly/portable-content-manifest.json");
        portable.title = frozenQualification.portable_manifest_sha256;
        const formatRange = range => range.map(value => (100 * value).toFixed(2) + "%").join("–");
        const scenarioLabels = {balanced: message("qualification.scenario-balanced"),
            commercial: message("qualification.scenario-commercial"), scientific: message("qualification.scenario-scientific")};
        table(section, message("qualification.weighted"), [
            message("qualification.scenario"), message("qualification.scoped"), message("qualification.including-limited"),
        ], Object.entries(frozenQualification.weighted.sq_only).map(([scenario, values]) => [
            scenarioLabels[scenario],
            formatRange(values.eligible), formatRange(values.including_limited),
        ]));
        element("p", section, message("qualification.weighted-help"));
        for (const record of frozenQualification.contexts) {
            const item = element("div", section);
            link(item, record.sqi + " · " + record.evaluation, "#benchmark-" + record.evaluation);
            renderFrozenQualification(item, record);
        }
    }
    const qualification = {
        pending: message("corpus.pending"), provisional: message("corpus.provisional"),
        qualified: message("corpus.qualified"), limited: message("corpus.limited"),
        unsuitable: message("corpus.unsuitable"), unsupported: message("corpus.unsupported"),
    };
    const properties = {
        reference_correctness: message("corpus.correctness"),
        computational_independence: message("corpus.independence"),
        estimand_identifiability: message("corpus.identifiability"),
    };
    element("h3", panel, formatMessage("corpus.contexts", {count: contexts.length}));
    element("p", panel, message("corpus.context-help"));
    if (!contexts.length) element("p", panel, message("corpus.no-contexts"));
    for (const row of contexts) {
        const item = disclosure(panel, "benchmark-context-" + row.id,
            [row.sqi, row.template, row.id.slice(0, 6), evidenceLabels[row.execution.status]].join(" · "));
        routes.set(item.id, item);
        const links = element("p", item);
        link(links, message("corpus.permalink"), "#" + item.id);
        links.append(" · ");
        link(links, message("corpus.historical"), frozen + "instances.yaml");
        if (row.link === "mismatch") {
            element("p", item, message("corpus.mismatch")).className = "corpus-warning";
        } else {
            links.append(" · ");
            link(links, row.sq, "#" + row.sq);
            links.append(" · ");
            link(links, row.sqi, "#" + row.sqi);
            if (row.link === "current") {
                links.append(" · ");
                link(links, row.evaluation, "#benchmark-" + row.evaluation);
            } else element("p", item, message("corpus.revised")).className = "corpus-warning";
        }
        fields(item, [
            [message("corpus.study"), row.studies.join(", ") || message("corpus.unassigned")],
            [message("corpus.mapping"), row.mapping === "proposed" ? message("corpus.proposed") : message("corpus.unsupported")],
            [message("corpus.template"), row.template + " · " + row.version],
            [message("corpus.inputs"), row.inputs.join(", ")],
            [message("corpus.reference"), row.reference.requires.map(key => properties[key]).join(", ")],
            [message("corpus.data"), row.available ? message("corpus.available") : message("evaluation.no-dataset-linked")],
            [message("benchmark.qualification"), qualification[row.qualification.status]],
            [message("corpus.execution"), evidenceLabels[row.execution.status]],
        ]);
    }
    return reveal;
}
