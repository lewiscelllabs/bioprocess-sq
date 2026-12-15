"use strict";

// Shared by the live SQI, legacy EVAL and same-revision review panels.
function appendCorpusLinks(parent, catalog, id) {
    const corpus = catalog.benchmark?.corpus;
    if (corpus?.version !== 1 || corpus.state !== "ready") return;
    for (const row of corpus.v1_execution?.records ?? []) {
        if (row.sqi !== id || row.view !== "reference-complete") continue;
        const anchor = document.createElement("a");
        anchor.href = "#benchmark-context-v1-" + row.sqi;
        anchor.textContent = message("corpus.v1-execution-title");
        parent.append(document.createElement("br"), anchor);
    }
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

    const execution = corpus.v1_execution;
    if (execution) {
        const statuses = {
            "matched": message("corpus.v1-status-matched"),
            "diagnostic": message("corpus.v1-status-diagnostic"),
            "failed": message("corpus.v1-status-failed"),
            "abstained": message("corpus.v1-status-abstained"),
            "inapplicable": message("corpus.v1-status-inapplicable"),
            "error": message("corpus.v1-status-error"),
        };
        const effects = {
            "reference-complete": message("corpus.v1-effect-reference-complete"),
            "same_required_evidence": message("corpus.v1-effect-same-required-evidence"),
            "inapplicable": message("corpus.v1-effect-inapplicable"),
        };
        const decisions = {
            "eligible": message("corpus.v1-qualification-eligible"),
            "limited": message("corpus.v1-qualification-limited"),
            "unsuitable": message("corpus.v1-qualification-unsuitable"),
        };
        const metrics = {
            "compared": message("corpus.v1-metrics-compared"),
            "matched": message("corpus.v1-metrics-matched"),
            "max_absolute_error": message("corpus.v1-metrics-max-absolute-error"),
            "mean_observed": message("corpus.v1-metrics-mean-observed"),
            "last_required_result_hour": message("corpus.v1-metrics-last-required-result-hour"),
            "clone_passages": message("corpus.v1-metrics-clone-passages"),
            "founders": message("corpus.v1-metrics-founders"),
            "mean_absolute_error_to_verification": message("corpus.v1-metrics-mean-absolute-error-to-verification"),
            "intervals_containing_model_fraction": message("corpus.v1-metrics-intervals-containing-model-fraction"),
            "observed_readback_error": message("corpus.v1-metrics-observed-readback-error"),
            "model_step_halving_change": message("corpus.v1-metrics-model-step-halving-change"),
            "interval_contains_model_reference": message("corpus.v1-metrics-interval-contains-model-reference"),
            "unresolved": message("corpus.v1-metrics-unresolved"),
            "discordant": message("corpus.v1-metrics-discordant"),
            "estimate": message("corpus.v1-metrics-estimate"),
            "lower_95": message("corpus.v1-metrics-lower-95"),
            "upper_95": message("corpus.v1-metrics-upper-95"),
            "blocks": message("corpus.v1-metrics-blocks"),
        };
        const group = element("section", panel);
        element("h3", group, message("corpus.v1-execution-title"));
        element("p", group, message("corpus.v1-execution-scope"));
        for (const row of execution.records.filter(item => item.view === "reference-complete")) {
            const details = element("details", group);
            details.id = "benchmark-context-v1-" + row.sqi;
            routes.set(details.id, details);
            element("summary", details, [row.sqi, row.evaluation,
                statuses[row.status],
                decisions[row.qualification]].join(" · "));
            element("p", details, row.limitation);
            const views = execution.records.filter(item => item.sqi === row.sqi);
            table(details, message("corpus.v1-views"),
                [message("corpus.assembly-view"), message("corpus.execution"),
                    message("corpus.v1-view-effect"), message("corpus.run")],
                views.map(item => [item.view, statuses[item.status],
                    effects[item.view_effect], item.runs]));
            if (row.negative_control) {
                element("p", details, formatMessage("corpus.v1-negative", {condition: row.negative_control.condition}));
            }
            if (Object.keys(row.metrics).length) {
                fields(details, Object.entries(row.metrics).map(([key, value]) =>
                    [metrics[key], value]));
            }
        }
        element("p", group, formatMessage("corpus.v1-digest", {sha: execution.aggregate_sha256}));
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
