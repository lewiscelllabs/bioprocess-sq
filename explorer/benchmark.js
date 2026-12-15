"use strict";

function executionEvidenceNotice(view) {
    if (view?.state === "ready") {
        return view.environment === "changed" ? message("execution.environment-changed") : null;
    }
    if (view?.state === "missing") return message("execution.missing");
    if (view?.reason === "inputs-changed") return message("execution.inputs-changed");
    return message("execution.stale");
}

function renderQualifications(parent, records) {
    if (!records?.length) return;
    const element = (tag, container, text) => {
        const node = document.createElement(tag);
        if (text !== undefined) node.textContent = text;
        container.append(node);
        return node;
    };
    const fields = (container, pairs) => {
        const list = element("dl", container);
        for (const [label, value] of pairs) {
            element("dt", list, label);
            element("dd", list, value);
        }
    };
    const statusLabels = {
        pending: message("qualification.pending"),
        "qualified-for-stated-scope": message("qualification.scoped"),
        "qualified-with-limitations": message("qualification.limited"),
        unsuitable: message("qualification.unsuitable"),
        approved: message("qualification.approved"),
        rejected: message("qualification.rejected"),
    };
    const criteriaLabels = {
        experimental_design: message("qualification.design"),
        independent_units: message("qualification.units"),
        statistical_adequacy: message("qualification.adequacy"),
        target_context_contrast: message("qualification.target"),
        units_assay: message("qualification.assay"),
        controls_assignment: message("qualification.assignment"),
        timing_censoring: message("qualification.timing"),
        confounding: message("qualification.confounding"),
        representativeness: message("qualification.representativeness"),
        leakage: message("qualification.leakage"),
        reference_correctness: message("qualification.correctness"),
        computational_independence: message("qualification.independence"),
        estimand_identifiability: message("qualification.identifiability"),
    };
    const criterionStates = {
        supported: message("qualification.supported"),
        partially_supported: message("qualification.partial"),
        not_supported: message("qualification.unsupported"),
        not_applicable: message("qualification.inapplicable"),
        unknown: message("shared.unknown"),
    };
    const wrapper = element("details", parent);
    wrapper.className = "benchmark-qualification-records";
    element("summary", wrapper, message("qualification.title"));
    for (const record of records) {
        const panel = element("details", wrapper);
        if (parent.id.startsWith("benchmark-EVAL-")) {
            panel.id = parent.id + "-" + record.id + "-r" + record.revision;
        }
        const label = record.evidence_status === "stale"
            ? message("qualification.stale") : statusLabels[record.assessment];
        element("summary", panel, formatMessage("qualification.record-summary", {
            id: record.id, revision: record.revision, status: label + " · " + record.dataset.id,
        }));
        const versions = element("details", panel);
        element("summary", versions, message("qualification.versions"));
        fields(versions, [record.dataset, record.sqi, record.evaluation].map(ref => [ref.id, ref.sha256]));
        if (record.evidence_status === "stale") {
            element("p", panel, message("qualification.stale-help"));
            continue;
        }
        fields(panel, [
            [message("qualification.scope"), record.scope.replaceAll("-", " ")],
            [message("qualification.estimand"), record.estimand],
            [message("qualification.expected"), record.expected_result === "insufficient_evidence"
                ? message("qualification.insufficient-evidence") : message("qualification.value")],
            [message("qualification.advisory"), label],
            [message("qualification.human"), [statusLabels[record.human_review.status],
                statusLabels[record.human_review.decision], record.human_review.date].filter(Boolean).join(" · ")],
            [message("qualification.rationale"), record.rationale],
        ]);
        if (record.dataset.id === "stub-FEED") element("p", panel, message("prototype.stub"));
        if (record.id === "QUAL-0099-CONFOUNDED") element("p", panel, message("prototype.control"));
        if (record.id === "QUAL-0008-FIXTURE") element("p", panel, message("prototype.ambiguous"));
        const limits = element("ul", panel);
        for (const item of record.limitations) element("li", limits, item);
        const criteria = element("details", panel);
        element("summary", criteria, message("qualification.criteria"));
        for (const [key, assessment] of Object.entries(record.criteria)) {
            const item = element("details", criteria);
            element("summary", item, criteriaLabels[key] + " · " + criterionStates[assessment.status]);
            const evidence = [
                [message("qualification.evidence"), assessment.evidence],
                [message("qualification.uncertainty"), assessment.uncertainty],
            ];
            if (assessment.assumptions.length) evidence.push(
                [message("benchmark.assumptions"), assessment.assumptions.join(" · ")]);
            fields(item, evidence);
        }
        const diagnostics = element("details", panel);
        element("summary", diagnostics, message("qualification.diagnostics"));
        element("code", diagnostics, JSON.stringify(record.diagnostics, null, 2)).style.whiteSpace = "pre-wrap";
        if (Object.keys(record.diagnostic_constraints).length) {
            element("p", diagnostics, message("qualification.constraints"));
            element("code", diagnostics, JSON.stringify(record.diagnostic_constraints, null, 2)).style.whiteSpace = "pre-wrap";
        }
        const sources = element("details", panel);
        element("summary", sources, message("qualification.sources"));
        fields(sources, record.evidence_sources.map(source => [source.kind.replaceAll("_", " "), source.source]));
    }
}

function renderFrozenQualification(parent, record) {
    if (!record) return;
    const element = (tag, container, text) => {
        const node = document.createElement(tag);
        if (text !== undefined) node.textContent = text;
        container.append(node);
        return node;
    };
    const detail = element("details", parent);
    detail.className = "frozen-qualification";
    const decisions = {eligible: message("qualification.scoped"), limited: message("qualification.limited"),
        unsuitable: message("qualification.unsuitable")};
    const status = record.evidence_status === "stale" ? message("qualification.stale") : decisions[record.decision];
    element("summary", detail, message("qualification.frozen-title") + " · " + status);
    if (record.evidence_status === "stale") {
        element("p", detail, message("qualification.stale-help"));
        return;
    }
    element("p", detail, message("qualification.frozen-advisory"));
    const fields = (container, rows) => {
        const list = element("dl", container);
        for (const [label, value] of rows) {
            element("dt", list, label);
            element("dd", list, value);
        }
    };
    const referenceLabels = {
        separate_implementation: message("qualification.reference-separate-implementation"),
        analytic: message("qualification.reference-analytic"),
        held_back_truth: message("qualification.reference-held-back-truth"),
        external_reference_assay: message("qualification.reference-external-reference-assay"),
    };
    fields(detail, [
        [message("qualification.estimand"), record.estimand],
        [message("qualification.scope"), record.scope],
        [message("qualification.design"), record.design],
        [message("qualification.applicability"), record.applicability],
        [message("qualification.leakage"), record.leakage],
        [message("execution.reference"), referenceLabels[record.reference_kind]],
    ]);
    for (const [property, label] of [
        ["reference_correctness", message("qualification.correctness")], ["computational_independence", message("qualification.independence")],
        ["estimand_identifiability", message("qualification.identifiability")],
    ]) {
        const item = element("details", detail);
        const evidence = record.properties[property];
        element("summary", item, label + " · " +
            (evidence.status === "supported" ? message("qualification.supported") : message("qualification.partial")));
        fields(item, [
            [message("qualification.evidence"), evidence.evidence],
            [message("benchmark.assumptions"), evidence.assumptions.join(" · ")],
            [message("qualification.uncertainty"), evidence.uncertainty],
        ]);
    }
    const views = element("details", detail);
    element("summary", views, message("qualification.views"));
    fields(views, [[record.view, message("qualification.baseline")], ...Object.entries(record.views).map(
        ([id, view]) => [id, view.status === "inapplicable" ? message("qualification.inapplicable") :
            formatMessage("qualification.view-counts", {
                required: view.same_required_readings, auxiliary: view.changed_auxiliary_readings,
            })],
    )]);
    if (record.negative_control) {
        element("p", detail, message("qualification.unsuitable") + " · " +
            record.negative_control.condition + ". " + record.negative_control.reason);
    }
    const diagnostics = element("details", detail);
    element("summary", diagnostics, message("qualification.diagnostics"));
    const countLabels = {
        vessels: message("qualification.count-vessels"),
        declared_units: message("qualification.count-declared-units"),
        blocks: message("qualification.count-blocks"),
        complete_blocks: message("qualification.count-complete-blocks"),
        cells_per_block: message("qualification.count-cells-per-block"),
        required_readings: message("qualification.count-required-readings"),
        last_sample_hour: message("qualification.count-last-sample-hour"),
        last_release_hour: message("qualification.count-last-release-hour"),
        readings_unavailable_at_last_sample: message("qualification.count-readings-unavailable-at-last-sample"),
        reference_checks: message("qualification.count-reference-checks"),
        founders: message("qualification.count-founders"),
        clones: message("qualification.count-clones"),
        clone_passages: message("qualification.count-clone-passages"),
        vessels_per_clone_passage: message("qualification.count-vessels-per-clone-passage"),
        matched_harvests: message("qualification.count-matched-harvests"),
        preparations_per_harvest: message("qualification.count-preparations-per-harvest"),
    };
    const counts = Object.entries(record.diagnostics).filter(([, value]) => Number.isInteger(value));
    fields(diagnostics, counts.map(([key, value]) => [countLabels[key], value]));
}

function mountBenchmarks(catalog) {
    const index = catalog.benchmark;
    if (!index) return;
    const byId = id => document.getElementById(id);
    function element(tag, parent, text) {
        const node = document.createElement(tag);
        if (text !== undefined) node.textContent = text;
        parent.append(node);
        return node;
    }
    function link(parent, text, href) {
        const anchor = element("a", parent, text);
        anchor.href = href;
        return anchor;
    }
    function show(value) {
        if (value === null || value === undefined || value === "") return message("shared.unknown");
        return typeof value === "object" ? JSON.stringify(value, null, 2) : String(value);
    }
    function fields(parent, entries) {
        const list = element("dl", parent);
        for (const [label, value] of entries) {
            element("dt", list, label);
            element("dd", list, show(value));
        }
    }
    function table(parent, title, headers, values) {
        const region = element("div", parent);
        region.className = "benchmark-table";
        region.tabIndex = 0;
        region.setAttribute("role", "region");
        region.setAttribute("aria-label", title);
        const grid = element("table", region);
        element("caption", grid, title);
        const header = element("tr", element("thead", grid));
        headers.forEach(name => { element("th", header, name).scope = "col"; });
        const body = element("tbody", grid);
        values.forEach(values => {
            const row = element("tr", body);
            values.forEach(value => element("td", row, show(value)));
        });
        return grid;
    }
    function disclosure(parent, id, title) {
        const item = element("details", parent);
        item.id = id;
        element("summary", item, title).tabIndex = 0;
        return item;
    }
    const lineagePreview = index.lineage_preview && renderLineagePreview(index.lineage_preview);
    function status(entry) {
        if (entry.result) return entry.result.status;
        if (entry.evaluation.execution_status === "planned") return "planned";
        if (entry.evaluation.execution_status === "executed-synthetic") return "missing-result";
        return entry.evaluation.execution_status;
    }
    const evidenceLabels = {
        planned: message("evaluation.planned"),
        "verified-pass": message("evaluation.verified-pass"),
        "verified-fail": message("evaluation.verified-fail"),
        unverified: message("evaluation.unverified"),
        "missing-result": message("evaluation.missing-result"),
    };
    const revealPrototype = mountPrototype(catalog, {element, link, fields, disclosure});
    mountMediaFeeding(catalog.benchmark.media_feeding, element);
    const revealCorpus = mountCorpus(catalog, {element, link, fields, disclosure, table, evidenceLabels});
    if (index.linked_omics) {
        const data = index.linked_omics;
        const panel = disclosure(byId("benchmark-prototype").parentNode, "benchmark-linked-omics",
            message("benchmark.omics-title"));
        byId("benchmark-prototype").after(panel);
        element("p", panel, message("benchmark.omics-scope"));
        if (data.process_revision) element("p", panel, message("benchmark.omics-limits"));
        if (data.process_revision) fields(panel, [[message("benchmark.omics-core"), data.process_revision]]);
        if (data.lineage_revision) fields(panel, [[message("benchmark.omics-lineage"), data.lineage_revision]]);
        fields(panel, [
            [message("benchmark.omics-runs"), data.runs],
            [message("benchmark.omics-triplets"), data.complete_triplets],
        ]);
        table(panel, message("benchmark.omics-matrices"), [
            message("benchmark.omics-modality"), message("benchmark.omics-shape"),
            message("benchmark.omics-observed"), message("benchmark.omics-below-limit"),
            message("benchmark.omics-missing"), message("benchmark.omics-quantiles"),
        ], Object.entries(data.matrices).map(([name, row]) => [
            name, row.shape.join(" × "), row.states.observed, row.states.below_limit,
            row.states.not_measured, Object.entries(row.quantiles).map(([unit, values]) =>
                unit + " (" + (values?.join(", ") ?? message("shared.unknown")) + ")").join(" · "),
        ]));
        table(panel, message("benchmark.omics-correlations"), [
            message("benchmark.omics-pair"), message("benchmark.omics-samples"), "r",
        ], Object.entries(data.correlations).map(([label, row]) => [label, row.n, row.pearson_r]));
        const grid = element("div", panel);
        grid.className = "prototype-plots";
        for (const [modality, label] of [
            ["rna", message("benchmark.omics-rna")], ["protein", message("benchmark.omics-protein")],
            ["metabolite", message("benchmark.omics-lactate")],
        ]) {
            const series = data.trajectories.filter(row => row.modality === modality);
            const figure = element("figure", grid);
            element("strong", figure, label);
            const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
            svg.setAttribute("viewBox", "0 0 380 190");
            svg.setAttribute("role", "img");
            svg.setAttribute("aria-label", label);
            figure.append(svg);
            function mark(tag, attrs, label) {
                const node = document.createElementNS(svg.namespaceURI, tag);
                Object.entries(attrs).forEach(([name, value]) => node.setAttribute(name, value));
                if (label !== undefined) node.textContent = label;
                svg.append(node);
            }
            const hours = [...new Set(series.flatMap(row => row.points.map(point => point[0])))].sort((a, b) => a - b);
            const max = Math.max(1, ...series.flatMap(row => row.points.map(point => point[1])));
            const x = hour => 57 + (hour - hours[0]) * 258 / Math.max(1, hours.at(-1) - hours[0]);
            const y = value => 135 - 111 * value / max;
            for (const value of [0, max / 2, max]) {
                mark("line", {x1: 52, x2: 318, y1: y(value), y2: y(value), stroke: "#ccd9db"});
                mark("text", {x: 47, y: y(value) + 4, "text-anchor": "end", "font-size": 12}, +value.toPrecision(3));
            }
            for (const hour of hours) {
                mark("text", {x: x(hour), y: 154, "text-anchor": "middle", "font-size": 12}, hour);
            }
            series.forEach(({arm, points}, position) => {
                const color = ["#006d64", "#a44819", "#5d4392"][position];
                const dash = ["none", "5 3", "2 2"][position];
                mark("polyline", {points: points.map(([hour, value]) => x(hour) + "," + y(value)).join(" "),
                    fill: "none", stroke: color, "stroke-width": 2, "stroke-dasharray": dash});
                points.forEach(([hour, value]) => mark("circle", {cx: x(hour), cy: y(value), r: 3, fill: color}));
                const start = 25 + position * 115;
                mark("line", {x1: start, x2: start + 21, y1: 175, y2: 175, stroke: color,
                    "stroke-width": 2, "stroke-dasharray": dash});
                mark("text", {x: start + 26, y: 179, fill: color, "font-size": 13}, arm);
            });
            element("figcaption", figure, message("benchmark.omics-clock"));
        }
    }
    const core = index.core_culture;
    const corePanel = core && disclosure(document.getElementById("benchmark-prototype").parentElement,
        "benchmark-core-culture", message("core-culture.title"));
    if (corePanel) {
        element("p", corePanel, message("core-culture.scope"));
        element("p", corePanel, formatMessage("core-culture.source", {sha: core.sha256}));
        const arms = [
            ["early", message("prototype.early")],
            ["late", message("prototype.late")],
            ["sham", message("core-culture.sham")],
        ];
        const armLabel = message("core-culture.arm");
        const titles = [
            ["vcd", message("core-culture.vcd")],
            ["viability", message("core-culture.viability")],
            ["volume", message("core-culture.volume")],
            ["glucose", message("core-culture.glucose")],
            ["lactate", message("core-culture.lactate")],
        ];
        table(corePanel, message("core-culture.harvest"), [armLabel, message("core-culture.vessels"),
            message("core-culture.minimum"), message("core-culture.q1"), message("core-culture.median"),
            message("core-culture.q3"), message("core-culture.maximum")],
        arms.map(([arm, name]) => [name, core.counts[arm], ...core.distribution[arm]]));
        const chartGrid = element("div", corePanel);
        chartGrid.className = "prototype-plots";
        const colors = ["#006d64", "#a44819", "#414a82"];
        const dashes = ["none", "5 3", "2 3"];
        for (const [feature, title] of titles) {
            const label = `${title} (${core.units[feature]})`;
            const figure = element("figure", chartGrid);
            element("strong", figure, label);
            const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
            svg.setAttribute("viewBox", "0 0 340 160");
            svg.setAttribute("role", "img");
            svg.setAttribute("aria-label", label + ". " + message("core-culture.median-chart"));
            figure.append(svg);
            function draw(tag, attrs, text) {
                const node = document.createElementNS(svg.namespaceURI, tag);
                for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
                if (text != null) node.textContent = text;
                svg.append(node);
                return node;
            }
            const points = arms.flatMap(([arm]) => core.series[arm][feature]);
            const maximum = Math.max(...points.map(point => point[3]), 0.000001);
            const x = hour => 47 + hour * 2.2;
            const y = value => 126 - 103 * value / maximum;
            for (const tick of [0, maximum / 2, maximum]) {
                draw("line", {x1: 47, x2: 313, y1: y(tick), y2: y(tick), stroke: "#d2dfdc"});
                draw("text", {x: 43, y: y(tick) + 4, "text-anchor": "end", "font-size": 12},
                    Number(tick.toPrecision(3)));
            }
            for (const hour of [0, 24, 48, 72, 96, 120]) {
                draw("text", {x: x(hour), y: 145, "text-anchor": "middle", "font-size": 12}, hour);
            }
            arms.forEach(([arm, name], i) => {
                const line = core.series[arm][feature].map(([hour, value]) => [x(hour), y(value)].join(","));
                const curve = draw("polyline", {points: line.join(" "), fill: "none", stroke: colors[i],
                    "stroke-width": 2, "stroke-dasharray": dashes[i]});
                const hover = document.createElementNS(svg.namespaceURI, "title");
                hover.textContent = name;
                curve.append(hover);
            });
            element("figcaption", figure, message("core-culture.median-chart"));
        }
        const values = element("details", corePanel);
        element("summary", values, message("core-culture.values"));
        for (const [feature, title] of titles) {
            table(values, `${title} (${core.units[feature]})`,
                [armLabel, message("core-culture.hour"), message("core-culture.median"),
                    message("core-culture.minimum"), message("core-culture.maximum")],
                arms.flatMap(([arm, name]) => core.series[arm][feature].map(point => [name, ...point])));
        }
    }
    const quality = index.quality_review;
    const qualityPanel = quality && disclosure(document.getElementById("benchmark-prototype").parentElement,
        "benchmark-quality-review", message("quality-review.title"));
    if (qualityPanel) {
        for (const [name, label] of [
            ["deviation", message("quality-review.deviation")],
            ["handling", message("quality-review.handling")],
        ]) {
            const figure = element("figure", qualityPanel);
            const plot = element("img", figure);
            plot.alt = label;
            plot.src = "data:image/svg+xml;base64," + quality[name];
            plot.style.maxWidth = "100%";
            element("figcaption", figure, plot.alt);
        }
    }
    const statusLabel = entry => evidenceLabels[status(entry)];
    function pilotPlot(parent, metrics) {
        const figure = element("figure", parent);
        const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
        svg.setAttribute("viewBox", "0 0 440 90");
        svg.setAttribute("aria-hidden", "true");
        figure.append(svg);
        const [lo, hi] = metrics.bounds;
        const scale = x => 124 + x * 230 / Math.max(hi, metrics.baseline_rmse, Number.EPSILON);
        function mark(tag, attrs, text) {
            const node = document.createElementNS(svg.namespaceURI, tag);
            for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
            if (text) node.textContent = text;
            svg.append(node);
        }
        for (const [y, label, value, fill] of [
            [24, message("execution.rmse"), metrics.test_rmse, "#15645a"],
            [64, message("benchmark.baseline-rmse"), metrics.baseline_rmse, "#526681"],
        ]) {
            mark("text", {x: 6, y: y + 5, "font-size": 13}, label);
            mark("rect", {x: 124, y: y - 9, width: scale(value) - 124, height: 18, fill});
            mark("text", {x: 434, y: y + 5, "text-anchor": "end", "font-size": 13}, value.toPrecision(3));
        }
        mark("path", {d: `M${scale(lo)} 36 v8 m0 -4 H${scale(hi)} m0 -4 v8`, stroke: "#142e39", "stroke-width": 2});
        element("figcaption", figure, message("execution.plot"));
    }
    const pilot = index.execution_pilot;
    function renderExecutions(parent, id) {
        const contexts = pilot?.by_evaluation?.[id];
        if (!contexts) return;
        const section = element("section", parent);
        section.className = "execution-pilot";
        element("h4", section, message("execution.title"));
        element("p", section, message("execution.introduction"));
        for (const row of contexts) {
            const panel = element("details", section);
            panel.id = "benchmark-run-" + id + "-" + row.id;
            const passed = row.status === "verified-pass";
            const labels = [row.template + " v" + row.version];
            if (row.source === "method_abstained") labels.push(message("execution.declined"));
            if (row.source === "scorer_rejected") labels.push(message("execution.rejected"));
            labels.push(passed ? message("execution.pass") : message("execution.failed"));
            if (row.disputed) labels.push(message("prototype.disputed"));
            if (row.provisional) labels.push(message("prototype.provisional-control"));
            element("summary", panel, labels.join(" · "));
            if (row.disputed) element("p", panel, message("prototype.counterexample")).className = "corpus-warning";
            if (row.provisional) element("p", panel, message("prototype.control-limits")).className = "corpus-warning";
            if (row.unit_conflict) {
                element("p", panel, formatMessage("execution.conflict", row.unit_conflict));
            }
            const m = row.metrics;
            if (m.test_rmse != null) pilotPlot(panel, m);
            const format = value => typeof value === "number" ? Number(value.toPrecision(5)) : value;
            fields(panel, [
                [message("benchmark.observed"), format(m.estimate)],
                [message("prototype.dataset"), row.dataset],
                [message("execution.rmse"), format(m.test_rmse)],
                [message("benchmark.baseline-rmse"), format(m.baseline_rmse)],
                [message("execution.interval"), m.bounds?.map(format).join(" – ")],
                [message("execution.correlation"), format(m.spearman)],
                [message("execution.unit"), row.unit],
                [message("execution.reference"), row.kind.replaceAll("_", " ")],
                [message("execution.split"), row.split.replaceAll("_", " ")],
                ...propertyFields(row.properties, row.basis),
                [message("execution.limits"), row.limitations],
                [message("execution.fingerprint"), row.id],
            ].filter(([, value]) => value != null));
            if (row.related) qualificationLink(panel, link, id, row.related);
        }
    }
    function evaluation(parent, entry) {
        const id = entry.evaluation.id;
        const item = disclosure(parent, "benchmark-" + id, id + " · " + entry.instance_id + " · " + statusLabel(entry));
        element("p", item, show(entry.question));
        if (entry.dataset_id && index.datasets[entry.dataset_id]?.available) {
            link(item, index.datasets[entry.dataset_id].title ?? entry.dataset_id, "#benchmark-" + entry.dataset_id);
            element("br", item);
        }
        link(item, formatMessage("navigation.open-instance", {id: entry.instance_id}), "#" + entry.instance_id);
        appendCorpusLinks(item, catalog, entry.instance_id);
        appendPrototypeLinks(item, catalog, entry.instance_id);
        fields(item, [
            [message("benchmark.canonical-question"), entry.canonical_question],
            [message("benchmark.bindings"), entry.bindings],
            [message("benchmark.sqi-review-status"), entry.review_status],
            [message("benchmark.eligibility"), entry.evaluation.eligibility],
            [message("benchmark.analysis-plan"), entry.evaluation.analysis_plan],
            [message("benchmark.split-policy"), entry.evaluation.split_policy],
            [message("benchmark.expected-output"), entry.evaluation.expected_output],
            [message("benchmark.metric"), entry.evaluation.metric],
            [message("benchmark.acceptance-criterion"), entry.evaluation.acceptance_criterion],
            [message("benchmark.catalog-reference-oracle"), entry.evaluation.oracle],
            [message("benchmark.recorded-reference"), entry.result?.recorded_reference],
            [message("benchmark.observed"), entry.result?.observed],
            [message("benchmark.baseline-rmse"), entry.result?.baseline_rmse],
            [message("benchmark.execution-provenance"), entry.result?.provenance],
        ]);
        renderExecutions(item, id);
        renderQualifications(item, index.qualification?.by_instance[entry.instance_id]);
        renderFrozenQualification(item, index.frozen_qualification?.contexts.find(row => row.sqi === entry.instance_id));
    }
    function numeric(value) {
        return value?.trim() ? Number(value) : NaN;
    }
    function variableLabel(dataset, key) {
        const metadata = dataset.variables?.[key] ?? {};
        const role = {"reference-outcome": message("benchmark.reference-outcome"), prediction: message("benchmark.prediction")}[metadata.role];
        const description = metadata.description ?? key;
        const unitLabel = metadata.unit
            ? formatMessage("benchmark.variable-unit", {variable: description, unit: metadata.unit})
            : formatMessage("benchmark.variable-unit-unknown", {variable: description});
        return role ? [unitLabel, role].join(" · ") : unitLabel;
    }
    function plot(parent, dataset, compact = false) {
        const variables = Object.keys(dataset.columns).filter(key => dataset.columns[key].quantitative);
        if (!variables.length || dataset.row_count < 3) {
            if (!compact) element("p", parent, message("benchmark.plot-unavailable"));
            return;
        }
        const featured = variables.includes(dataset.featured_variable) ? dataset.featured_variable : variables[0];
        const label = compact ? null : element("label", parent, message("benchmark.plot-variable"));
        const select = label ? element("select", label) : null;
        if (select) {
            variables.forEach(key => { element("option", select, dataset.variables?.[key]?.description ?? key).value = key; });
            select.value = featured;
        }
        const chart = element("div", parent);
        if (compact) chart.className = "benchmark-mini";
        function draw() {
            chart.replaceChildren();
            const key = select?.value ?? featured;
            const series = new Map();
            const time = dataset.headers.indexOf(dataset.time_key);
            const unit = dataset.headers.indexOf(dataset.unit_key);
            const groupColumns = (dataset.group_keys ?? []).map(key => dataset.headers.indexOf(key));
            const column = dataset.headers.indexOf(key);
            const chartRows = dataset.chart_rows.length ? dataset.chart_rows : dataset.preview;
            if (time >= 0) chartRows.forEach(row => {
                const x = numeric(row[time]), y = numeric(row[column]);
                const run = unit >= 0 ? row[unit] : message("benchmark.unlabeled-series");
                if (!run || !Number.isFinite(x) || !Number.isFinite(y)) return;
                const seriesName = [run, ...groupColumns.map(i => row[i])].join(" · ");
                if (!series.has(seriesName)) series.set(seriesName, []);
                series.get(seriesName).push([x, y]);
            });
            const coherent = [...series.values()].every(points =>
                new Set(points.map(([x]) => x)).size === points.length);
            if ((unit >= 0 || groupColumns.length === 0) && coherent &&
                    [...series.values()].some(points => points.length > 1)) {
                const scope = dataset.chart_rows.length ? formatMessage("benchmark.trajectory-sample", {sample: chartRows.length, total: dataset.row_count}) :
                    formatMessage("benchmark.trajectory-full", {count: dataset.row_count});
                trajectories(chart, variableLabel(dataset, key), variableLabel(dataset, dataset.time_key), series, scope);
            } else if (dataset.columns[key].bins) {
                histogram(chart, variableLabel(dataset, key), dataset.columns[key]);
            } else if (!compact) {
                element("p", chart, message("benchmark.distribution-unavailable"));
            }
        }
        select?.addEventListener("change", draw);
        draw();
    }
    function histogram(parent, key, summary) {
        const {min: low, max: high, numeric: n, bins} = summary;
        const group = element("div", parent);
        group.className = "benchmark-histogram";
        element("h4", group, formatMessage("benchmark.histogram-title", {variable: key, count: n}));
        const boundary = fraction => (low * (1 - fraction) + high * fraction).toPrecision(5);
        bins.forEach((count, i) => {
            const range = "[" + boundary(i / bins.length) + ", " + boundary((i + 1) / bins.length) +
                (i === bins.length - 1 ? "]" : ")");
            const row = element("div", group, formatMessage("benchmark.histogram-bin", {range: range, count: count}));
            const bar = element("progress", row);
            bar.max = Math.max(...bins);
            bar.value = count;
            bar.setAttribute("aria-hidden", "true");
        });
    }
    function trajectories(parent, key, timeKey, series, scope) {
        const points = [...series.values()].flat();
        const xs = points.map(point => point[0]), ys = points.map(point => point[1]);
        const xmin = Math.min(...xs), xmax = Math.max(...xs), ymin = Math.min(...ys), ymax = Math.max(...ys);
        function scale(value, low, high) {
            if (low === high) return .5;
            const span = high - low;
            return Number.isFinite(span) ? (value - low) / span :
                (value / 2 - low / 2) / (high / 2 - low / 2);
        }
        const colors = ["#15594f", "#9d4322", "#3d529d", "#66561e", "#7b3878", "#45692e"];
        const figure = element("figure", parent);
        element("figcaption", figure, formatMessage("benchmark.trajectory-caption", {variable: key, ymin: ymin, ymax: ymax, time: timeKey, xmin: xmin, xmax: xmax, scope: scope}));
        function svgNode(tag, container, attributes) {
            const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
            Object.entries(attributes).forEach(([name, value]) => node.setAttribute(name, value));
            container.append(node);
            return node;
        }
        const svg = svgNode("svg", figure, {viewBox: "0 0 480 150", "aria-hidden": "true"});
        const legend = element("ul", figure);
        [...series].forEach(([run, values], i) => {
            const color = colors[i % colors.length];
            const coordinates = values.sort((a, b) => a[0] - b[0]).map(([x, y]) => [
                8 + scale(x, xmin, xmax) * 464, 142 - scale(y, ymin, ymax) * 134,
            ]);
            svgNode("polyline", svg, {points: coordinates.join(" "), stroke: color, fill: "none", "stroke-width": 2,
                "stroke-dasharray": i >= colors.length ? "5 3" : "none"});
            coordinates.forEach(([cx, cy]) => svgNode("circle", svg, {cx, cy, r: 2.5, fill: color}));
            element("li", legend, run).style.borderInlineStartColor = color;
        });
    }
    function renderLineagePreview(preview) {
        const prototype = byId("benchmark-prototype");
        const panel = disclosure(prototype.parentElement, "benchmark-lineage", message("lineage.title"));
        prototype.after(panel);
        element("p", panel, formatMessage("lineage.scope", {runs: preview.nested_runs}));
        const grid = element("div", panel);
        grid.className = "prototype-plots";
        const labels = {
            dosage: message("lineage.dosage"),
            composition: message("lineage.composition"),
            expression: message("lineage.expression"),
            productivity: message("lineage.productivity"),
        };
        for (const [variable, clones] of Object.entries(preview.plots)) {
            const series = new Map(clones.map((points, index) =>
                [formatMessage("lineage.clone", {number: index + 1}), points]));
            trajectories(grid, labels[variable], message("lineage.passage"), series,
                message("lineage.scope-short"));
        }
        return panel;
    }
    function datasetDetail(parent, dataset, linked) {
        const item = disclosure(parent, "benchmark-" + dataset.id,
            dataset.title ?? dataset.id);
        let built = false;
        function populate() {
            if (built) return;
            built = true;
            link(item, message("benchmark.link-to-this-dataset"), "#benchmark-" + dataset.id);
            fields(item, [
                [message("benchmark.dataset-id"), dataset.id],
                [message("benchmark.dataset-path"), dataset.path],
                [message("benchmark.source-or-revision-reference"), dataset.source_ref],
                [message("benchmark.dataset-sha-256"), dataset.sha256],
                [message("benchmark.distribution"), dataset.distribution],
                [message("benchmark.access-conditions"), dataset.access_conditions],
                [message("benchmark.generation-method"), dataset.generation_method],
                [message("benchmark.seed"), dataset.seed],
                [message("benchmark.experimental-design"), dataset.design],
                [message("benchmark.intended-use"), dataset.intended_use ?? dataset.description],
                [message("benchmark.assumptions"), dataset.assumptions],
                [message("benchmark.reference-truth"), dataset.reference_truth],
                [message("benchmark.qualification-status"), dataset.qualification_status],
                [message("benchmark.limitations"), dataset.limitations],
            ]);
            element("h3", item, message("benchmark.suitability-for-scientific-questions"));
            element("p", item, (dataset.source_type === "synthetic" ?
                message("benchmark.fixture-suitability") : "") +
                message("benchmark.suitability-description"));
            linked.forEach(entry => evaluation(item, entry));
            if (dataset.distribution === "aggregate-only") return;
            if (!dataset.available) {
                element("p", item, message("benchmark.observations-unavailable"));
                return;
            }
            element("h3", item, message("benchmark.design-and-observations"));
            fields(item, [
                [message("benchmark.observation-rows"), dataset.row_count],
                [message("benchmark.independent-unit-key"), dataset.unit_key],
                [message("benchmark.distinct-independent-units"), dataset.unit_count],
                [message("benchmark.rows-without-unit-identifiers"), dataset.unit_key ? dataset.missing_unit_rows : null],
                [message("benchmark.sampling-schedule"), dataset.schedule],
                [message("benchmark.group-keys"), dataset.group_keys],
            ]);
            if (dataset.group_keys?.length && dataset.groups) {
                table(item, message("benchmark.design-balance"), [...dataset.group_keys, message("benchmark.observation-rows"), message("benchmark.distinct-units")],
                    dataset.groups.map(([group, rows, units]) => [...group, rows, units]));
            }
            table(item, message("benchmark.full-data-variable-statistics"), [message("benchmark.variable"), message("benchmark.description"), message("benchmark.role"), message("benchmark.unit"), message("benchmark.missing-rows"), message("benchmark.minimum"), message("benchmark.maximum"), message("benchmark.mean"), message("benchmark.sample-variance"), message("benchmark.rows-beyond-3-sd")],
                Object.entries(dataset.columns).map(([key, stats]) => [
                    key, dataset.variables?.[key]?.description, dataset.variables?.[key]?.role,
                    dataset.variables?.[key]?.unit, stats.missing,
                    stats.quantitative ? stats.min : null, stats.quantitative ? stats.max : null, stats.mean, stats.variance, stats.beyond_three_sd,
                ]));
            plot(item, dataset);
            table(item, formatMessage("benchmark.preview-caption", {preview: dataset.preview.length, total: dataset.row_count}),
                dataset.headers, dataset.preview);
        }
        item.addEventListener("toggle", () => { if (item.open) populate(); });
        return {item, populate};
    }
    function datasetCard(parent, dataset, entries) {
        const card = element("article", parent);
        card.className = "benchmark-dataset";
        element("h4", card, dataset.title ?? dataset.id);
        element("p", card, dataset.description ?? message("benchmark.scientific-description-unavailable"));
        if (dataset.distribution === "aggregate-only") {
            for (const [id, rows] of Object.entries(pilot?.by_evaluation ?? {})) {
                if (rows.some(row => row.dataset === dataset.sha256)) link(card, id, "#benchmark-" + id);
            }
            const detail = datasetDetail(card, dataset, entries);
            detail.item.querySelector("summary").textContent = dataset.id;
            return detail;
        }
        element("p", card, [dataset.design ?? message("benchmark.design-unknown"), typeLabel(dataset),
            dataset.qualification_status ?? message("benchmark.qualification-unknown")].join(" · "));
        element("p", card, formatMessage("benchmark.dataset-counts", {rows: dataset.row_count, units: show(dataset.unit_count), questions: sqCountLabel(new Set(entries.map(row => row.question_id)).size), instances: sqiCountLabel(new Set(entries.map(row => row.instance_id)).size)}));
        const variables = Object.keys(dataset.columns).filter(key => dataset.columns[key].quantitative);
        if (variables.length) element("p", card, variables.slice(0, 5).map(key => variableLabel(dataset, key)).join(" · "));
        if (entries.length) element("p", card, [...new Set(entries.map(statusLabel))].join(" · "));
        plot(card, dataset, true);
        if (dataset.schedule?.length) {
            element("p", card, formatMessage("benchmark.sampling-range", {count: dataset.schedule.length, variable: dataset.time_key, start: String(dataset.schedule[0]), end: String(dataset.schedule.at(-1))}));
        }
        const detail = datasetDetail(card, dataset, entries);
        detail.item.querySelector("summary").textContent = message("benchmark.inspect-data-design-and-evidence");
        return detail;
    }

    const form = byId("benchmark-filters");
    const query = byId("benchmark-query");
    const filter = byId("benchmark-status");
    const source = byId("benchmark-source");
    const family = byId("benchmark-family");
    const objective = byId("benchmark-objective");
    const domain = byId("benchmark-domain");
    const qualification = byId("benchmark-qualification");
    const output = byId("benchmark-results");
    const qualificationCoverage = index.qualification?.coverage.find(
        row => row.objective === null && row.domain === null && row.scope === null);
    if (pilot) {
        const intro = element("details", byId("benchmark-qualification-coverage"));
        element("summary", intro, message("execution.title"));
        if (pilot.state === "ready") {
            const entries = Object.entries(pilot.by_evaluation);
            element("p", intro, formatMessage("execution.overview", {
                count: entries.flatMap(([, rows]) => rows).length, plans: entries.length,
            }));
            for (const [id] of entries.sort()) {
                link(intro, id, "#benchmark-" + id);
                intro.append(" ");
            }
        }
        const notice = executionEvidenceNotice(pilot);
        if (notice) element("p", intro, notice);
        if (catalog.build_provenance?.sha) {
            element("br", intro);
            link(intro, message("execution.methods"), "https://github.com/lewiscelllabs/bioprocess-sq/blob/" +
                catalog.build_provenance.sha + "/docs/benchmark-execution.md");
        }
    }
    if (qualificationCoverage) {
        const pin = index.qualification.catalog_pin;
        element("p", byId("benchmark-qualification-coverage"), formatMessage("qualification.coverage", {
            sq: qualificationCoverage.sq, sqi: qualificationCoverage.sqi,
            totalSq: pin.questions, totalSqi: pin.instances, pin: pin.commit.slice(0, 7),
        }));
    }

    const browseResults = byId("benchmark-browse-results");
    const linkedRecord = byId("benchmark-linked-record");
    const more = byId("benchmark-more");
    const datasets = Object.values(index.datasets);
    const available = datasets.filter(dataset => dataset.available);
    const linked = new Map();
    const viewButtons = [...document.querySelectorAll("#benchmark [data-view]")];
    const unclassified = "__unclassified__";
    const families = dataset => dataset.families?.length ? dataset.families : [unclassified];
    const familyLabel = name => name !== unclassified ? name : message("benchmark.unclassified");
    const familyNames = [...new Set(available.flatMap(families))].sort();
    const hasData = entry => Boolean(index.datasets[entry.dataset_id]?.available);
    const isGap = entry => !hasData(entry) || entry.evaluation.execution_status === "planned";
    let view = "datasets";
    let scope = null;
    let limit = 12;

    function typeLabel(dataset) {
        return {"computational-fixture": message("benchmark.computational-fixture"), "synthetic-simulation": message("benchmark.synthetic-simulation"),
            "experimental-dataset": message("benchmark.experimental-dataset")}[dataset.dataset_type] ?? message("benchmark.type-unknown");
    }
    function options(select, choices) {
        choices.forEach(([key, label]) => { element("option", select, label).value = key; });
    }
    const choices = values => [...new Set(values)].sort().map(value => [value, value]);
    const evidenceOptions = new Map(index.evaluations.map(entry => [status(entry), statusLabel(entry)]));
    options(filter, [...evidenceOptions].sort(([, a], [, b]) => a.localeCompare(b)));
    const sourceLabels = {
        synthetic: message("benchmark.source-synthetic"),
        experimental: message("benchmark.source-experimental"),
    };
    options(source, choices(datasets.map(dataset => dataset.source_type))
        .map(([code]) => [code, sourceLabels[code] ?? code]));
    options(family, familyNames.map(name => [name, familyLabel(name)]));
    options(objective, Object.entries(catalog.objectives).map(([key, record]) => [key, record.label]));
    options(domain, Object.entries(catalog.domains).map(([key, record]) => [key, record.label]));
    const missingQualification = "__missing__";
    options(qualification, choices(available.map(dataset => dataset.qualification_status ?? missingQualification))
        .map(([code, label]) => [code, code === missingQualification ? message("shared.unknown") : label]));
    for (const entry of index.evaluations) {
        if (!linked.has(entry.dataset_id)) linked.set(entry.dataset_id, []);
        linked.get(entry.dataset_id).push(entry);
    }
    function navigate(next, settings = {}, overview = null) {
        form.reset();
        Object.entries(settings).forEach(([key, val]) => { byId("benchmark-" + key).value = val; });
        scope = overview;
        selectView(next);
        query.focus();
    }
    function selectView(next) {
        view = next;
        viewButtons.forEach(button => button.setAttribute("aria-pressed",
            !scope && button.dataset.view === view));
        refresh();
    }
    function tile(parent, label, count, help, action, guide = false) {
        const card = element("div", byId(parent));
        element("dt", card, label);
        const value = element("dd", card);
        const button = element("button", value, String(count));
        button.setAttribute("aria-label", formatMessage("shared.value-name", {label: label, value: String(count)}));
        button.addEventListener("click", action);

        const details = element("details", element("dd", card));
        details.className = "explorer-help";
        element("summary", details, message("shared.help")).setAttribute("aria-label", helpName(label));
        element("p", details, help);
        if (guide) {
            const revision = catalog.build_provenance?.sha ?? "main";
            link(details, message("benchmark.benchmark-data-and-evidence-guide"),
                "https://github.com/lewiscelllabs/bioprocess-sq/blob/" + revision + "/benchmarks/README.md");
        }
    }

    const overview = "benchmark-cards";
    const evidenceStrip = "benchmark-evidence-strip";
    const documented = available.filter(dataset => dataset.unit_count != null);
    const withUnitCount = dataset => dataset.unit_count != null;
    const fileCount = documented.length === 1
        ? formatMessage("benchmark.file-count-one", {count: documented.length})
        : formatMessage("benchmark.file-count-many", {count: documented.length});
    const unitCount = documented.reduce((sum, dataset) => sum + dataset.unit_count, 0);
    const coverageHelp = message("benchmark.coverage-definition");
    const verification = message("benchmark.verification-definition");
    const evaluationHelp = message("benchmark.evaluation-definition");

    tile(overview, message("benchmark.available-datasets"), available.length,
        message("benchmark.available-datasets-help"),
        () => navigate("datasets"));
    for (const [code, label, help] of [
        ["computational-fixture", message("benchmark.computational-fixtures"),
            message("benchmark.computational-fixtures-help")],
        ["synthetic-simulation", message("benchmark.synthetic-simulations"),
            message("benchmark.synthetic-simulations-help")],
        ["experimental-dataset", message("benchmark.experimental-datasets"),
            message("benchmark.experimental-datasets-help")],
    ]) {
        const matches = dataset => dataset.dataset_type === code;
        tile(overview, label, available.filter(matches).length, help + message("benchmark.empty-dataset-type-help"),
            () => navigate("datasets", {}, {label, matches}));
    }
    for (const [kind, label, denominator] of [
        ["sq", message("benchmark.sqs-with-available-data"), message("benchmark.sq-coverage-denominator")],
        ["sqi", message("benchmark.sqis-with-available-data"), message("benchmark.sqi-coverage-denominator")],
    ]) {
        tile(overview, label, fraction(...index.coverage[kind]),
            formatMessage("benchmark.coverage-help", {record: kind === "sq" ? message("shared.sq") : message("shared.sqi"), denominator: denominator, definition: coverageHelp}),
            () => navigate(kind, {}, {label, matches: hasData}));
    }
    const unitLabel = message("benchmark.runs-lots-or-other-units-counted");
    tile(overview, unitLabel, (documented.length ? unitCount : message("shared.unknown")) + " · " + fileCount,
        message("benchmark.unit-count-help"),
        () => navigate("datasets", {}, {label: unitLabel, matches: withUnitCount}), true);

    for (const [label, matches, help, guide] of [
        [message("benchmark.verified-passes"), entry => status(entry) === "verified-pass",
            message("benchmark.verified-passes-help") + verification, true],
        [message("benchmark.verified-failures"), entry => status(entry) === "verified-fail",
            message("benchmark.verified-failures-help") + verification, false],
        [message("benchmark.stale-or-unverified"), entry => status(entry) === "unverified",
            message("benchmark.unverified-help"), false],
        [message("benchmark.planned-evaluations"), entry => entry.evaluation.execution_status === "planned",
            evaluationHelp + message("benchmark.planned-help"), false],
        [message("benchmark.evaluations-without-available-data"), entry => !hasData(entry),
            message("benchmark.missing-dataset-help"), false],
        [message("benchmark.runs-listed-without-saved-results"), entry => status(entry) === "missing-result",
            message("benchmark.missing-result-help"), false],
    ]) {
        tile(evidenceStrip, label, index.evaluations.filter(matches).length,
            help + message("benchmark.empty-evidence-help"),
            () => navigate("all-evaluations", {}, {label, matches}), guide);
    }

    for (const name of familyNames) {
        const rows = available.filter(dataset => families(dataset).includes(name));
        const known = rows.filter(dataset => dataset.unit_count !== null);
        const linkedRows = rows.flatMap(dataset => linked.get(dataset.id) ?? []);
        const card = element("div", byId("benchmark-families"));
        card.className = "benchmark-family";
        const button = element("button", card, formatMessage("benchmark.family-count", {family: familyLabel(name), count: rows.length}));
        button.addEventListener("click", () => navigate("datasets", {family: name}));
        const bar = element("progress", card);
        bar.value = rows.length;
        bar.max = available.length;
        bar.setAttribute("aria-hidden", "true");
        const variables = [...new Set(rows.flatMap(dataset =>
            Object.keys(dataset.columns).filter(key => dataset.columns[key].quantitative)))];
        const longitudinal = rows.filter(dataset => dataset.time_key).length;
        const passes = linkedRows.filter(entry => status(entry) === "verified-pass").length;
        const unitText = known.length ? formatMessage("benchmark.known-units", {units: known.reduce((sum, dataset) => sum + dataset.unit_count, 0), files: known.length}) : message("benchmark.independent-units-unknown");
        element("small", card, formatMessage("benchmark.family-summary", {units: unitText, longitudinal: longitudinal, instances: sqiCountLabel(new Set(linkedRows.map(entry => entry.instance_id)).size), passes: passes}));
        element("small", card, variables.join(", ") || message("benchmark.quantitative-measurements-unavailable"));
    }

    const level = byId("benchmark-level");
    function drawCoverage() {
        const matrix = byId("benchmark-matrix");
        matrix.replaceChildren();
        const grid = element("table", matrix);
        element("caption", grid, level.value === "sq" ? message("benchmark.canonical-sqs-with-available-data") : message("benchmark.concrete-sqis-with-available-data"));
        const head = element("tr", element("thead", grid));
        element("th", head, message("shared.objective")).scope = "col";
        const totals = new Map(Object.entries(catalog.domains).map(([key]) => [
            key, Object.values(index.coverage.cells).reduce((sum, row) =>
                sum + (row[key]?.[level.value][0] ?? 0), 0),
        ]));
        const domains = Object.entries(catalog.domains)
            .sort(([a, first], [b, second]) => totals.get(b) - totals.get(a) || first.label.localeCompare(second.label));
        domains.forEach(([, record]) => { element("th", head, record.label).scope = "col"; });
        const body = element("tbody", grid);
        for (const [key, record] of Object.entries(catalog.objectives)) {
            const row = element("tr", body);
            element("th", row, record.label).scope = "row";
            for (const [domainKey, domainRecord] of domains) {
                const [covered, total] = index.coverage.cells[key]?.[domainKey]?.[level.value] ?? [0, 0];
                const cell = element("td", row);
                if (!total) {
                    cell.textContent = "—";
                    continue;
                }
                const button = element("button", cell, fraction(covered, total));
                button.className = covered ? "benchmark-covered" : "benchmark-gap";
                if (covered) button.style.backgroundColor = "rgba(106, 181, 155, " + (.2 + .65 * covered / total) + ")";
                button.setAttribute("aria-label", formatMessage("benchmark.matrix-cell-name", {objective: record.label, domain: domainRecord.label, covered: covered, total: total}));
                button.addEventListener("click", () =>
                    navigate(covered ? "datasets" : "gaps", {objective: key, domain: domainKey}));
            }
        }
    }
    level.addEventListener("change", drawCoverage);
    drawCoverage();

    function drawSharedStudyPlan(plan) {
        const section = byId("benchmark-shared-study-plan");
        const pin = plan.catalog_pin;
        const catalogBase = "https://github.com/lewiscelllabs/bioprocess-sq/blob/" + pin.commit + "/catalog/";
        const studyFilter = byId("benchmark-plan-study");
        const objectiveFilter = byId("benchmark-plan-objective");
        const domainFilter = byId("benchmark-plan-domain");
        const statusFilter = byId("benchmark-plan-status");
        const chart = byId("benchmark-plan-chart");
        const results = byId("benchmark-plan-rows");
        const more = byId("benchmark-plan-more");
        const statusLabels = {
            planned: message("benchmark.plan-status-planned"),
            partial: message("benchmark.plan-status-partial"),
            unsupported: message("benchmark.plan-status-unsupported"),
        };
        const evidenceLabels = {
            protocol_only: message("benchmark.plan-evidence-protocol-only"),
            standalone_executable_fixture: message("benchmark.plan-evidence-standalone-executable-fixture"),
            shared_study_smoke_only: message("benchmark.plan-evidence-shared-study-smoke-only"),
        };
        let rowLimit = 12;
        section.hidden = false;
        byId("benchmark-plan-pin").textContent = formatMessage("benchmark.plan-pin", {
            commit: pin.commit.slice(0, 7), version: plan.version,
            sqs: pin.questions, sqis: pin.instances, evals: pin.evaluations,
        });
        options(studyFilter, Object.entries(plan.studies).map(([id, title]) => [id, id + " · " + title]));
        options(objectiveFilter, choices(plan.mappings.map(row => row.objective))
            .map(([id]) => [id, catalog.objectives[id]?.label ?? id]));
        options(domainFilter, choices(plan.mappings.flatMap(row => row.domains))
            .map(([id]) => [id, catalog.domains[id]?.label ?? id]));
        options(statusFilter, Object.entries(statusLabels));

        function refresh() {
            chart.replaceChildren();
            results.replaceChildren();
            const matches = plan.mappings.filter(row =>
                (!studyFilter.value || row.study === studyFilter.value) &&
                (!objectiveFilter.value || row.objective === objectiveFilter.value) &&
                (!domainFilter.value || row.domains.includes(domainFilter.value)) &&
                (!statusFilter.value || row.mapping_status === statusFilter.value));
            const sqiCount = rows => new Set(rows.map(row => row.sqi_id)).size;
            byId("benchmark-plan-count").textContent = formatMessage("benchmark.plan-count", {
                sqs: new Set(matches.map(row => row.sq_id)).size, totalSqs: pin.questions,
                sqis: sqiCount(matches), totalSqis: pin.instances,
            });
            for (const code of Object.keys(statusLabels)) {
                const count = sqiCount(matches.filter(row => row.mapping_status === code));
                const line = element("div", chart);
                line.className = "benchmark-family";
                element("small", line, formatMessage("benchmark.plan-bar", {
                    status: statusLabels[code], count, total: pin.instances,
                }));
                const bar = element("progress", line);
                bar.max = pin.instances;
                bar.value = count;
                bar.setAttribute("aria-hidden", "true");
            }

            if (!matches.length) element("p", results, message("benchmark.plan-empty"));
            for (const row of matches.slice(0, rowLimit)) {
                const item = disclosure(results, "benchmark-plan-" + row.sqi_id,
                    [row.sqi_id, row.study + "/" + row.panel, statusLabels[row.mapping_status]].join(" · "));
                const links = element("p", item);
                link(links, row.sq_id + " / " + row.sqi_id, catalogBase + row.sqi_source);
                links.append(" · ");
                link(links, row.eval_id, catalogBase + row.eval_source);
                fields(item, [
                    [message("benchmark.plan-unit"), row.unit],
                    [message("benchmark.plan-evidence"), evidenceLabels[row.current_evidence]],
                    [message("benchmark.plan-gap"), row.unsupported_condition],
                ]);
            }
            more.hidden = matches.length <= rowLimit;
        }
        [studyFilter, objectiveFilter, domainFilter, statusFilter].forEach(select => {
            select.addEventListener("change", () => { rowLimit = 12; refresh(); });
        });
        more.addEventListener("click", () => { rowLimit += 12; refresh(); });
        refresh();
    }
    mountProgress(catalog, {element, link});
    if (index.shared_study_plan) drawSharedStudyPlan(index.shared_study_plan);

    const completeness = byId("benchmark-completeness");
    completeness.addEventListener("toggle", () => {
        const root = byId("benchmark-missingness");
        if (!completeness.open || root.childElementCount) return;
        const label = element("label", root, message("benchmark.dataset-for-completeness"));
        const choice = element("select", label);
        const inspectable = available.filter(dataset => dataset.distribution !== "aggregate-only");
        options(choice, inspectable.map(dataset => [dataset.id, dataset.title ?? dataset.id]));
        const holder = element("div", root);
        function showCompleteness() {
            holder.replaceChildren();
            const dataset = index.datasets[choice.value];
            if (!dataset) return;
            const peers = inspectable.filter(row => families(row).some(name => families(dataset).includes(name)));
            const columns = [...new Set(peers.flatMap(row => row.headers))].sort();
            table(holder, message("benchmark.variable-completeness-compared-with-family-members"), [message("benchmark.column"), message("benchmark.observations-missing"), message("benchmark.unit-metadata")],
                columns.map(key => [key, dataset.columns[key] ? fraction(dataset.columns[key].missing, dataset.row_count) :
                    message("benchmark.column-absent"), dataset.columns[key] ? dataset.variables?.[key]?.unit ?? message("benchmark.unknown-applicability-unspecified") : message("benchmark.not-applicable")]));
        }
        choice.addEventListener("change", showCompleteness);
        showCompleteness();
    });

    function datasetMatches(dataset) {
        return (!source.value || source.value === dataset?.source_type) &&
            (!family.value || (dataset?.available && families(dataset).includes(family.value))) &&
            (!qualification.value || (dataset?.available && qualification.value === (dataset.qualification_status ?? missingQualification)));
    }
    function textMatches(dataset, entry, terms) {
        const text = [dataset?.title, dataset?.description, dataset?.design, dataset?.id,
            dataset?.headers?.join(" "), dataset?.families?.join(" "), JSON.stringify(dataset?.variables),
            entry?.question_id, entry?.instance_id, entry?.evaluation.id, entry?.question, entry?.canonical_question,
            entry && statusLabel(entry), catalog.objectives[entry?.objective_id]?.label,
            ...(entry?.domain_ids ?? []).map(key => catalog.domains[key]?.label)].join(" ").toLowerCase();
        return terms.every(term => text.includes(term));
    }
    function matches(entry, dataset, terms) {
        return (!filter.value || filter.value === status(entry)) &&
            (!objective.value || objective.value === entry.objective_id) &&
            (!domain.value || entry.domain_ids.includes(domain.value)) && textMatches(dataset, entry, terms);
    }
    function clearLinkedRecord() {
        browseResults.hidden = false;
        linkedRecord.hidden = true;
        linkedRecord.replaceChildren();
    }
    function update() {
        clearLinkedRecord();
        output.replaceChildren();
        const scopeLabel = byId("benchmark-result-scope");
        scopeLabel.hidden = !scope;
        scopeLabel.textContent = scope?.label ?? "";
        const terms = query.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
        if (view === "datasets") {
            const filtered = available.filter(dataset => (!scope || scope.matches(dataset)) && datasetMatches(dataset) &&
                ((linked.get(dataset.id) ?? []).some(entry => matches(entry, dataset, terms)) ||
                    (!filter.value && !objective.value && !domain.value && textMatches(dataset, null, terms))));
            const sections = new Map();
            for (const dataset of filtered.slice(0, limit)) {
                const name = family.value || families(dataset)[0];
                if (!sections.has(name)) {
                    const group = element("section", output);
                    group.className = "benchmark-group";
                    const heading = element("h3", group);
                    const toggle = element("button", heading, familyLabel(name));
                    const grid = element("div", group);
                    grid.id = "benchmark-family-results-" + sections.size;
                    toggle.setAttribute("aria-controls", grid.id);
                    toggle.setAttribute("aria-expanded", "true");
                    toggle.addEventListener("click", () => {
                        grid.hidden = !grid.hidden;
                        toggle.setAttribute("aria-expanded", String(!grid.hidden));
                    });
                    sections.set(name, grid);
                }
                datasetCard(sections.get(name), dataset, linked.get(dataset.id) ?? []);
            }
            byId("benchmark-count").textContent = formatMessage("benchmark.matching-datasets", {count: filtered.length});
            more.hidden = filtered.length <= limit;
            return;
        }
        const filtered = index.evaluations.filter(entry => {
            const dataset = index.datasets[entry.dataset_id];
            return (!scope || scope.matches(entry)) &&
                (view !== "gaps" || isGap(entry)) && (view !== "evaluations" || !isGap(entry)) &&
                datasetMatches(dataset) && matches(entry, dataset, terms);
        });
        if (view === "sq" || view === "sqi") {
            const records = new Map();
            for (const entry of filtered) {
                const canonical = view === "sq";
                const id = canonical ? entry.question_id : entry.instance_id;
                const question = canonical ? entry.canonical_question : entry.question;
                records.set(id, question);
            }
            const list = element("ul", output);
            for (const [id, question] of [...records].slice(0, limit)) {
                link(element("li", list), id + " · " + question, "#" + id);
            }
            byId("benchmark-count").textContent = view === "sq"
                ? formatMessage("benchmark.matching-questions", {count: records.size})
                : formatMessage("benchmark.matching-instances", {count: records.size});
            more.hidden = records.size <= limit;
            return;
        }
        filtered.slice(0, limit).forEach(entry => evaluation(output, entry));
        byId("benchmark-count").textContent = formatMessage("benchmark.matching-evaluations", {count: filtered.length});
        more.hidden = filtered.length <= limit;
    }
    function refresh() { limit = 12; update(); }
    function reveal(fragment) {
        if (lineagePreview?.id === fragment) {
            clearLinkedRecord();
            lineagePreview.open = true;
            return lineagePreview;
        }
        const run = fragment.match(/^benchmark-run-(EVAL-\d+)-[a-f0-9]{16}$/);
        if (run) {
            const evaluation = reveal("benchmark-" + run[1]);
            const panel = byId(fragment);
            if (!panel) return evaluation;
            panel.open = true;
            return panel;
        }
        clearLinkedRecord();
        if (!fragment.startsWith("benchmark-")) return;
        const studyPanel = [corePanel, qualityPanel].find(panel => panel?.id === fragment);
        if (studyPanel) {
            studyPanel.open = true;
            return studyPanel;
        }
        if (fragment === "benchmark-media-feeding" && catalog.benchmark.media_feeding) {
            const panel = byId(fragment);
            panel.open = true;
            return panel;
        }
        const context = revealPrototype(fragment) ?? revealCorpus(fragment);
        if (context) return context;
        const qualification = fragment.match(/^(benchmark-EVAL-\d+)-QUAL-[A-Z0-9-]+-r\d+$/);
        const target = (qualification?.[1] ?? fragment).slice("benchmark-".length);
        const entry = index.evaluations.find(row => row.evaluation.id === target);
        const dataset = index.datasets[target];
        if (!entry && !dataset) return;

        let item = byId(fragment);
        if (!item) {
            browseResults.hidden = true;
            linkedRecord.hidden = false;
            if (dataset) {
                const detail = dataset.available
                    ? datasetCard(linkedRecord, dataset, linked.get(dataset.id) ?? [])
                    : datasetDetail(linkedRecord, dataset, linked.get(dataset.id) ?? []);
                detail.populate();
            } else {
                evaluation(linkedRecord, entry);
            }
            item = linkedRecord.querySelector("#" + CSS.escape(fragment));
            if (!item && qualification) item = linkedRecord.querySelector("#" + qualification[1]);
        }
        for (let parent = item.parentElement; parent && parent !== output; parent = parent.parentElement) {
            if (parent.matches("details")) parent.open = true;
            if (parent.hidden && parent.id.startsWith("benchmark-family-results-")) {
                parent.hidden = false;
                parent.previousElementSibling.querySelector("button").setAttribute("aria-expanded", "true");
            }
        }
        item.open = true;
        return item;
    }
    form.addEventListener("submit", event => event.preventDefault());
    form.querySelector('button[type="reset"]').addEventListener("click", () => queueMicrotask(() => {
        if (scope) {
            scope = null;
            selectView("datasets");
        } else {
            refresh();
        }
    }));
    query.addEventListener("input", refresh);
    form.addEventListener("change", event => { if (event.target !== query) refresh(); });
    viewButtons.forEach(button => button.addEventListener("click", () => { scope = null; selectView(button.dataset.view); }));
    more.addEventListener("click", () => { limit += 12; update(); });
    update();
    return reveal;
}
