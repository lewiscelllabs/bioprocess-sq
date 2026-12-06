"use strict";

function mountBenchmarks(catalog) {
    const missingResult = "Synthetic execution listed · evidence unavailable";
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
        if (value === null || value === undefined || value === "") return "Unknown";
        return typeof value === "object" ? JSON.stringify(value, null, 2) : String(value);
    }
    function fields(parent, values) {
        const list = element("dl", parent);
        for (const [label, value] of Object.entries(values)) {
            element("dt", list, label.replaceAll("_", " "));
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
    }
    function disclosure(parent, id, title) {
        const item = element("details", parent);
        item.id = id;
        element("summary", item, title).tabIndex = 0;
        return item;
    }
    function status(entry) {
        if (entry.result) return entry.result.status;
        if (entry.evaluation.execution_status === "planned") return "Planned";
        if (entry.evaluation.execution_status === "executed-synthetic") return missingResult;
        return entry.evaluation.execution_status;
    }
    function evaluation(parent, entry) {
        const id = entry.evaluation.id;
        const item = disclosure(parent, "benchmark-" + id, id + " · " + entry.instance_id + " · " + status(entry));
        element("p", item, show(entry.question));
        if (entry.dataset_id && index.datasets[entry.dataset_id]?.available) {
            link(item, index.datasets[entry.dataset_id].title ?? entry.dataset_id, "#benchmark-" + entry.dataset_id);
            element("br", item);
        }
        link(item, "Open " + entry.instance_id + " in SQ Explorer", "#" + entry.instance_id);
        fields(item, {
            "Canonical question": entry.canonical_question,
            "Bindings": entry.bindings,
            "SQI review status": entry.review_status,
            "Eligibility": entry.evaluation.eligibility,
            "Analysis plan": entry.evaluation.analysis_plan,
            "Split policy": entry.evaluation.split_policy,
            "Expected output": entry.evaluation.expected_output,
            "Metric": entry.evaluation.metric,
            "Acceptance criterion": entry.evaluation.acceptance_criterion,
            "Catalog reference (oracle)": entry.evaluation.oracle,
            "Recorded reference": entry.result?.recorded_reference,
            "Observed": entry.result?.observed,
            "Baseline RMSE": entry.result?.baseline_rmse,
            "Execution provenance": entry.result?.provenance,
        });
    }
    function numeric(value) {
        return value?.trim() ? Number(value) : NaN;
    }
    function variableLabel(dataset, key) {
        const metadata = dataset.variables?.[key] ?? {};
        const role = {"reference-outcome": "reference outcome", prediction: "prediction"}[metadata.role];
        return (metadata.description ?? key) + (metadata.unit ? " (" + metadata.unit + ")" : " (unit unknown)") +
            (role ? " · " + role : "");
    }
    function plot(parent, dataset, compact = false) {
        const variables = Object.keys(dataset.columns).filter(key => dataset.columns[key].quantitative);
        if (!variables.length || dataset.row_count < 3) {
            if (!compact) element("p", parent, "The observation table provides the available data. A quantitative plot needs at least three numeric observations.");
            return;
        }
        const featured = variables.includes(dataset.featured_variable) ? dataset.featured_variable : variables[0];
        const label = compact ? null : element("label", parent, "Plot variable");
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
                const run = unit >= 0 ? row[unit] : "Unlabeled series";
                if (!run || !Number.isFinite(x) || !Number.isFinite(y)) return;
                const seriesName = [run, ...groupColumns.map(i => row[i])].join(" · ");
                if (!series.has(seriesName)) series.set(seriesName, []);
                series.get(seriesName).push([x, y]);
            });
            const coherent = [...series.values()].every(points =>
                new Set(points.map(([x]) => x)).size === points.length);
            if ((unit >= 0 || groupColumns.length === 0) && coherent &&
                    [...series.values()].some(points => points.length > 1)) {
                const scope = dataset.chart_rows.length ? chartRows.length + " sampled rows of " + dataset.row_count +
                    " · up to 24 evenly spaced rows per series in file order, first 12 series" :
                    "all " + dataset.row_count + " rows";
                trajectories(chart, variableLabel(dataset, key), variableLabel(dataset, dataset.time_key), series, scope);
            } else if (dataset.columns[key].bins) {
                histogram(chart, variableLabel(dataset, key), dataset.columns[key]);
            } else if (!compact) {
                element("p", chart, "This variable has too few numeric observations for a distribution.");
            }
        }
        select?.addEventListener("change", draw);
        draw();
    }
    function histogram(parent, key, summary) {
        const {min: low, max: high, numeric: n, bins} = summary;
        const group = element("div", parent);
        group.className = "benchmark-histogram";
        element("h4", group, key + " distribution · " + n + " rows in full file");
        const boundary = fraction => (low * (1 - fraction) + high * fraction).toPrecision(5);
        bins.forEach((count, i) => {
            const range = "[" + boundary(i / bins.length) + ", " + boundary((i + 1) / bins.length) +
                (i === bins.length - 1 ? "]" : ")");
            const row = element("div", group, range + " · " + count + " rows ");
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
        element("figcaption", figure, key + " (" + ymin + " to " + ymax + ") by " + timeKey +
            " (" + xmin + " to " + xmax + ") · " + scope);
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
    function datasetDetail(parent, dataset, linked) {
        const item = disclosure(parent, "benchmark-" + dataset.id,
            dataset.title ?? dataset.id);
        let built = false;
        function populate() {
            if (built) return;
            built = true;
            link(item, "Link to this dataset", "#benchmark-" + dataset.id);
            fields(item, {
                "Dataset ID": dataset.id,
                "Dataset path": dataset.path,
                "Source or revision reference": dataset.source_ref,
                "Dataset SHA-256": dataset.sha256,
                "Distribution": dataset.distribution,
                "Access conditions": dataset.access_conditions,
                "Generation method": dataset.generation_method,
                "Seed": dataset.seed,
                "Experimental design": dataset.design,
                "Intended use": dataset.intended_use ?? dataset.description,
                "Assumptions": dataset.assumptions,
                "Reference truth": dataset.reference_truth,
                "Qualification status": dataset.qualification_status,
                "Limitations": dataset.limitations,
            });
            element("h3", item, "Suitability for scientific questions");
            element("p", item, (dataset.source_type === "synthetic" ?
                "Fixture observations and oracle evidence illustrate the linked analysis under its stated assumptions. " : "") +
                "Review eligibility, controls, replication and split policy before using this dataset for an SQI.");
            linked.forEach(entry => evaluation(item, entry));
            if (!dataset.available) {
                element("p", item, "Dataset observations unavailable in this build.");
                return;
            }
            element("h3", item, "Design and observations");
            fields(item, {
                "Observation rows": dataset.row_count,
                "Independent unit key": dataset.unit_key,
                "Distinct independent units": dataset.unit_count,
                "Rows without unit identifiers": dataset.unit_key ? dataset.missing_unit_rows : null,
                "Sampling schedule": dataset.schedule,
                "Group keys": dataset.group_keys,
            });
            if (dataset.group_keys?.length && dataset.groups) {
                table(item, "Design balance", [...dataset.group_keys, "Observation rows", "Distinct units"],
                    dataset.groups.map(([group, rows, units]) => [...group, rows, units]));
            }
            table(item, "Full-data variable statistics", ["Variable", "Description", "Role", "Unit", "Missing rows", "Minimum", "Maximum", "Mean", "Sample variance", "Rows beyond 3 SD"],
                Object.entries(dataset.columns).map(([key, stats]) => [
                    key, dataset.variables?.[key]?.description, dataset.variables?.[key]?.role,
                    dataset.variables?.[key]?.unit, stats.missing,
                    stats.quantitative ? stats.min : null, stats.quantitative ? stats.max : null, stats.mean, stats.variance, stats.beyond_three_sd,
                ]));
            plot(item, dataset);
            table(item, "Data preview · " + dataset.preview.length + " of " + dataset.row_count + " rows",
                dataset.headers, dataset.preview);
        }
        item.addEventListener("toggle", () => { if (item.open) populate(); });
        return {item, populate};
    }
    function datasetCard(parent, dataset, entries) {
        const card = element("article", parent);
        card.className = "benchmark-dataset";
        element("h4", card, dataset.title ?? dataset.id);
        element("p", card, dataset.description ?? "Scientific description unavailable.");
        element("p", card, [dataset.design ?? "Design unknown", typeLabel(dataset),
            dataset.qualification_status ?? "Qualification unknown"].join(" · "));
        element("p", card, dataset.row_count + " observation rows · " + show(dataset.unit_count) +
            " independent units · " + new Set(entries.map(row => row.question_id)).size + " SQs · " +
            new Set(entries.map(row => row.instance_id)).size + " SQIs");
        const variables = Object.keys(dataset.columns).filter(key => dataset.columns[key].quantitative);
        if (variables.length) element("p", card, variables.slice(0, 5).map(key => variableLabel(dataset, key)).join(" · "));
        if (entries.length) element("p", card, [...new Set(entries.map(status))].join(" · "));
        plot(card, dataset, true);
        if (dataset.schedule?.length) {
            element("p", card, dataset.schedule.length + " distinct " + dataset.time_key +
                " values · " + dataset.schedule[0] + " to " + dataset.schedule.at(-1));
        }
        const detail = datasetDetail(card, dataset, entries);
        detail.item.querySelector("summary").textContent = "Inspect data, design and evidence";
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
    const browseResults = byId("benchmark-browse-results");
    const linkedRecord = byId("benchmark-linked-record");
    const more = byId("benchmark-more");
    const datasets = Object.values(index.datasets);
    const available = datasets.filter(dataset => dataset.available);
    const linked = new Map();
    const viewButtons = [...document.querySelectorAll("#benchmark [data-view]")];
    const families = dataset => dataset.families?.length ? dataset.families : ["Unclassified"];
    const familyNames = [...new Set(available.flatMap(families))].sort();
    const hasData = entry => Boolean(index.datasets[entry.dataset_id]?.available);
    const isGap = entry => !hasData(entry) || entry.evaluation.execution_status === "planned";
    let view = "datasets";
    let scope = null;
    let limit = 12;

    function typeLabel(dataset) {
        return {"computational-fixture": "Computational fixture", "synthetic-simulation": "Synthetic simulation",
            "experimental-dataset": "Experimental dataset"}[dataset.dataset_type] ?? "Type unknown";
    }
    function options(select, choices) {
        choices.forEach(([key, label]) => { element("option", select, label).value = key; });
    }
    const choices = values => [...new Set(values)].sort().map(value => [value, value]);
    options(filter, choices(index.evaluations.map(status)));
    options(source, choices(datasets.map(dataset => dataset.source_type)));
    options(family, choices(familyNames));
    options(objective, Object.entries(catalog.objectives).map(([key, record]) => [key, record.label]));
    options(domain, Object.entries(catalog.domains).map(([key, record]) => [key, record.label]));
    options(qualification, choices(available.map(dataset => dataset.qualification_status ?? "Unknown")));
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
        button.setAttribute("aria-label", label + ": " + count);
        button.addEventListener("click", action);

        const details = element("details", element("dd", card));
        details.className = "explorer-help";
        element("summary", details, "Help").setAttribute("aria-label", label + " help");
        element("p", details, help);
        if (guide) {
            const revision = catalog.build_provenance?.sha ?? "main";
            link(details, "Benchmark data and evidence guide",
                "https://github.com/lewiscelllabs/bioprocess-sq/blob/" + revision + "/benchmarks/README.md");
        }
    }

    const overview = "benchmark-cards";
    const evidenceStrip = "benchmark-evidence-strip";
    const documented = available.filter(dataset => dataset.unit_count != null);
    const withUnitCount = dataset => dataset.unit_count != null;
    const fileCount = documented.length + (documented.length === 1 ? " file" : " files");
    const unitCount = documented.reduce((sum, dataset) => sum + dataset.unit_count, 0);
    const coverageHelp = "A record is covered when it links through an evaluation to a dataset available in this build, regardless of execution status. SQ and SQI coverage can look similar when most questions have one instance. Zero covered means no available links.";
    const verification = "Verification checks saved fingerprints against the current result file, runner, evidence writer, evaluation, SQI and input file.";
    const evaluationHelp = "An evaluation specifies how to check an SQI, including its method, expected output and acceptance criterion.";

    tile(overview, "Available datasets", available.length,
        "Dataset files you can inspect in this build, including computational fixtures. Restricted files and files missing from the build are excluded.",
        () => navigate("datasets"));
    for (const [code, label, help] of [
        ["computational-fixture", "Computational fixtures",
            "Small test datasets with known reference answers for checking a computation. These files are included in Available datasets."],
        ["synthetic-simulation", "Synthetic simulations",
            "Model-generated datasets that represent process behavior under stated assumptions. Computational fixtures are designed around checking specific expected answers."],
        ["experimental-dataset", "Experimental datasets",
            "Available datasets with observations from experiments. Availability and scientific qualification are tracked separately."],
    ]) {
        const matches = dataset => dataset.dataset_type === code;
        tile(overview, label, available.filter(matches).length, help + " Zero means no available files of this type.",
            () => navigate("datasets", {}, {label, matches}));
    }
    for (const [kind, label, denominator] of [
        ["sq", "SQs with available data", "all canonical scientific questions (SQs) in the catalog"],
        ["sqi", "SQIs with available data", "all concrete scientific question instances (SQIs) in the catalog"],
    ]) {
        tile(overview, label, index.coverage[kind].join(" / "),
            "The numerator counts distinct " + kind.toUpperCase() + " records with available data. The denominator counts " +
            denominator + ". " + coverageHelp,
            () => navigate(kind, {}, {label, matches: hasData}));
    }
    const unitLabel = "Runs, lots or other units counted across files";
    tile(overview, unitLabel, (documented.length ? unitCount : "Unknown") + " · " + fileCount,
        "Rows with the same run, lot or other unit ID count once per file. A unit can count again in another file. Only available files with a documented unit ID and a complete count within the build limit contribute. Unknown means no file supplied a complete count. Zero units means contributing files contained no units.",
        () => navigate("datasets", {}, {label: unitLabel, matches: withUnitCount}), true);

    for (const [label, matches, help, guide] of [
        ["Verified passes", entry => status(entry) === "Synthetic test passed",
            "Saved synthetic runs that met the evaluation criterion. " + verification, true],
        ["Verified failures", entry => status(entry) === "Synthetic test failed",
            "Saved synthetic runs that missed the evaluation criterion. " + verification, false],
        ["Stale or unverified", entry => status(entry) === "Stale or unverified result",
            "A saved result exists, but its verification fingerprints are missing or do not match this build.", false],
        ["Planned evaluations", entry => entry.evaluation.execution_status === "planned",
            evaluationHelp + " These plans are listed as planned in the catalog.", false],
        ["Evaluations without available data", entry => !hasData(entry),
            "Evaluations with no inspectable linked dataset in this build. A link may be absent, restricted or point to a file missing from the build. This count includes any execution status.", false],
        ["Runs listed without saved results", entry => status(entry) === missingResult,
            "The catalog lists a synthetic run as executed, but this build has no matching saved result to verify. Planned runs have a separate status. Verified failures and stale or unverified results both have a saved result.", false],
    ]) {
        tile(evidenceStrip, label, index.evaluations.filter(matches).length,
            help + " Zero means no matching evaluations in this build.",
            () => navigate("all-evaluations", {}, {label, matches}), guide);
    }

    for (const name of familyNames) {
        const rows = available.filter(dataset => families(dataset).includes(name));
        const known = rows.filter(dataset => dataset.unit_count !== null);
        const linkedRows = rows.flatMap(dataset => linked.get(dataset.id) ?? []);
        const card = element("div", byId("benchmark-families"));
        card.className = "benchmark-family";
        const button = element("button", card, name + " · " + rows.length + " datasets");
        button.addEventListener("click", () => navigate("datasets", {family: name}));
        const bar = element("progress", card);
        bar.value = rows.length;
        bar.max = available.length;
        bar.setAttribute("aria-hidden", "true");
        const variables = [...new Set(rows.flatMap(dataset =>
            Object.keys(dataset.columns).filter(key => dataset.columns[key].quantitative)))];
        const longitudinal = rows.filter(dataset => dataset.time_key).length;
        const passes = linkedRows.filter(entry => status(entry) === "Synthetic test passed").length;
        const unitText = known.length ? known.reduce((sum, dataset) => sum + dataset.unit_count, 0) +
            " units across " + known.length + " files with known keys" : "Independent units unknown";
        element("small", card, unitText + " · " + longitudinal + " longitudinal · " +
            new Set(linkedRows.map(entry => entry.instance_id)).size + " SQIs · " + passes + " verified passes");
        element("small", card, variables.join(", ") || "Quantitative measurements unavailable");
    }

    const level = byId("benchmark-level");
    function drawCoverage() {
        const matrix = byId("benchmark-matrix");
        matrix.replaceChildren();
        const grid = element("table", matrix);
        element("caption", grid, level.value === "sq" ? "Canonical SQs with available data" : "Concrete SQIs with available data");
        const head = element("tr", element("thead", grid));
        element("th", head, "Objective").scope = "col";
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
                const button = element("button", cell, covered + " / " + total);
                button.className = covered ? "benchmark-covered" : "benchmark-gap";
                if (covered) button.style.backgroundColor = "rgba(106, 181, 155, " + (.2 + .65 * covered / total) + ")";
                button.setAttribute("aria-label", record.label + ", " + domainRecord.label + ": " + covered + " of " + total);
                button.addEventListener("click", () =>
                    navigate(covered ? "datasets" : "gaps", {objective: key, domain: domainKey}));
            }
        }
    }
    level.addEventListener("change", drawCoverage);
    drawCoverage();

    const completeness = byId("benchmark-completeness");
    completeness.addEventListener("toggle", () => {
        const root = byId("benchmark-missingness");
        if (!completeness.open || root.childElementCount) return;
        const label = element("label", root, "Dataset for completeness");
        const choice = element("select", label);
        options(choice, available.map(dataset => [dataset.id, dataset.title ?? dataset.id]));
        const holder = element("div", root);
        function showCompleteness() {
            holder.replaceChildren();
            const dataset = index.datasets[choice.value];
            if (!dataset) return;
            const peers = available.filter(row => families(row).some(name => families(dataset).includes(name)));
            const columns = [...new Set(peers.flatMap(row => row.headers))].sort();
            table(holder, "Variable completeness compared with family members", ["Column", "Observations missing", "Unit metadata"],
                columns.map(key => [key, dataset.columns[key] ? dataset.columns[key].missing + " / " + dataset.row_count :
                    "Column absent", dataset.columns[key] ? dataset.variables?.[key]?.unit ?? "Unknown / applicability unspecified" : "Not applicable"]));
        }
        choice.addEventListener("change", showCompleteness);
        showCompleteness();
    });

    function datasetMatches(dataset) {
        return (!source.value || source.value === dataset?.source_type) &&
            (!family.value || (dataset?.available && families(dataset).includes(family.value))) &&
            (!qualification.value || (dataset?.available && qualification.value === (dataset.qualification_status ?? "Unknown")));
    }
    function textMatches(dataset, entry, terms) {
        const text = [dataset?.title, dataset?.description, dataset?.design, dataset?.id,
            dataset?.headers?.join(" "), dataset?.families?.join(" "), JSON.stringify(dataset?.variables),
            entry?.question_id, entry?.instance_id, entry?.evaluation.id, entry?.question, entry?.canonical_question,
            entry && status(entry), catalog.objectives[entry?.objective_id]?.label,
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
                    const toggle = element("button", heading, name);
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
            byId("benchmark-count").textContent = filtered.length + " matching datasets";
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
            byId("benchmark-count").textContent = records.size + " matching " + view.toUpperCase() + "s";
            more.hidden = records.size <= limit;
            return;
        }
        filtered.slice(0, limit).forEach(entry => evaluation(output, entry));
        byId("benchmark-count").textContent = filtered.length + " matching evaluations";
        more.hidden = filtered.length <= limit;
    }
    function refresh() { limit = 12; update(); }
    function reveal(fragment) {
        clearLinkedRecord();
        if (!fragment.startsWith("benchmark-")) return;
        const target = fragment.slice("benchmark-".length);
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
