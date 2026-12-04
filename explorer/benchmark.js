"use strict";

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
        element("summary", item, title);
        return item;
    }
    function status(entry) {
        if (entry.result) return entry.result.status;
        if (entry.evaluation.execution_status === "planned") return "Planned";
        if (entry.evaluation.execution_status === "executed-synthetic") return "Synthetic execution listed · evidence unavailable";
        return entry.evaluation.execution_status;
    }
    function evaluation(parent, entry) {
        const id = entry.evaluation.id;
        const item = disclosure(parent, "benchmark-" + id, id + " · " + entry.instance_id + " · " + status(entry));
        element("p", item, show(entry.question));
        link(item, "Open " + entry.instance_id + " in SQ Explorer", "#" + entry.instance_id);
        fields(item, {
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
    function plot(parent, dataset) {
        const variables = Object.keys(dataset.columns).filter(key => dataset.columns[key].quantitative);
        if (!variables.length || dataset.preview.length < 3) return;
        const label = element("label", parent, "Plot variable");
        const select = element("select", label);
        variables.forEach(key => { element("option", select, key).value = key; });
        const chart = element("div", parent);
        function draw() {
            chart.replaceChildren();
            const key = select.value;
            const values = dataset.preview.map(row => numeric(row[dataset.headers.indexOf(key)]));
            const time = dataset.headers.indexOf(dataset.time_key);
            const unit = dataset.headers.indexOf(dataset.unit_key);
            const series = new Map();
            if (time >= 0) dataset.preview.forEach((row, i) => {
                const x = numeric(row[time]);
                const run = unit >= 0 ? row[unit] : "Unlabeled series";
                if (!run || !Number.isFinite(x) || !Number.isFinite(values[i])) return;
                if (!series.has(run)) series.set(run, []);
                series.get(run).push([x, values[i]]);
            });
            const trajectoriesAvailable = unit >= 0 || (dataset.group_keys ?? []).length === 0;
            const coherent = [...series.values()].every(points =>
                new Set(points.map(([x]) => x)).size === points.length);
            if (trajectoriesAvailable && coherent && [...series.values()].some(points => points.length > 1)) {
                trajectories(chart, key, dataset.time_key, series);
            } else {
                histogram(chart, key, values.filter(Number.isFinite));
            }
        }
        select.addEventListener("change", draw);
        draw();
    }
    function histogram(parent, key, values) {
        if (!values.length) return;
        const low = Math.min(...values), high = Math.max(...values);
        const count = high === low ? 1 : Math.min(8, Math.ceil(Math.sqrt(values.length)));
        const bins = Array(count).fill(0);
        const width = high - low;
        for (const value of values) {
            const offset = Number.isFinite(width) ? (value - low) / width :
                (value / 2 - low / 2) / (high / 2 - low / 2);
            bins[count === 1 ? 0 : Math.min(count - 1, Math.floor(offset * count))]++;
        }
        const group = element("div", parent);
        group.className = "benchmark-histogram";
        element("h4", group, key + " distribution (preview rows)");
        bins.forEach((n, i) => {
            const boundary = fraction => (low * (1 - fraction) + high * fraction).toPrecision(4);
            const range = "[" + boundary(i / count) + ", " + boundary((i + 1) / count) +
                (i === count - 1 ? "]" : ")");
            const row = element("div", group, range + " · " + n + " rows ");
            const bar = element("progress", row);
            bar.max = Math.max(...bins);
            bar.value = n;
            bar.setAttribute("aria-hidden", "true");
        });
    }
    function trajectories(parent, key, timeKey, series) {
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
            " (" + xmin + " to " + xmax + ") · preview rows");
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
            dataset.id + " · " + dataset.source_type + " · " + linked.length + " linked evaluations");
        let built = false;
        function populate() {
            if (built) return;
            built = true;
            fields(item, {
                "Dataset path": dataset.path,
                "Source or revision reference": dataset.source_ref,
                "Dataset SHA-256": dataset.sha256,
                "Distribution": dataset.distribution,
                "Access conditions": dataset.access_conditions,
                "Generation method": dataset.generation_method,
                "Seed": dataset.seed,
                "Experimental design": dataset.design,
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
            table(item, "Variable ranges and missingness", ["Variable", "Description", "Unit", "Missing rows", "Minimum", "Maximum"],
                Object.entries(dataset.columns).map(([key, stats]) => [
                    key, dataset.variables?.[key]?.description, dataset.variables?.[key]?.unit, stats.missing,
                    stats.quantitative ? stats.min : null, stats.quantitative ? stats.max : null,
                ]));
            plot(item, dataset);
            table(item, "Data preview · " + dataset.preview.length + " of " + dataset.row_count + " rows",
                dataset.headers, dataset.preview);
        }
        item.addEventListener("toggle", () => { if (item.open) populate(); });
        return {item, populate};
    }

    const query = byId("benchmark-query");
    const filter = byId("benchmark-status");
    const source = byId("benchmark-source");
    const output = byId("benchmark-results");
    const more = byId("benchmark-more");
    for (const [name, count] of Object.entries(index.counts)) {
        const card = element("div", byId("benchmark-cards"));
        element("dt", card, name);
        element("dd", card, count);
    }
    [...new Set(index.evaluations.map(status))].sort().forEach(name => { element("option", filter, name).value = name; });
    const datasets = Object.values(index.datasets);
    [...new Set(datasets.map(dataset => dataset.source_type))].sort().forEach(name => {
        element("option", source, name).value = name;
    });
    const linked = new Map();
    for (const entry of index.evaluations) {
        if (!linked.has(entry.dataset_id)) linked.set(entry.dataset_id, []);
        linked.get(entry.dataset_id).push(entry);
    }
    function matches(entry, terms) {
        if (filter.value && filter.value !== status(entry)) return false;
        const searchable = [entry.question_id, entry.instance_id, entry.evaluation.id, entry.question,
            entry.dataset_id, status(entry), catalog.objectives[entry.objective_id]?.label,
            ...entry.domain_ids.map(key => catalog.domains[key]?.label)].join(" ").toLowerCase();
        return terms.every(term => searchable.includes(term));
    }
    let limit = 20;
    function update(target) {
        output.replaceChildren();
        const terms = query.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
        const rows = datasets.flatMap(dataset => {
            if (source.value && source.value !== dataset.source_type) return [];
            const entries = (linked.get(dataset.id) ?? []).filter(entry => matches(entry, terms));
            const datasetMatch = !terms.length || terms.every(term => dataset.id.toLowerCase().includes(term));
            return entries.length || (!filter.value && datasetMatch) ? [{dataset, entries}] : [];
        });
        if (!source.value) {
            rows.push(...(linked.get(null) ?? []).filter(entry => matches(entry, terms))
                .map(entry => ({entries: [entry]})));
        }
        byId("benchmark-count").textContent = rows.length + " matching records";
        const targetIndex = rows.findIndex(({dataset, entries}) => dataset?.id === target ||
            entries.some(entry => entry.evaluation.id === target));
        limit = Math.max(limit, targetIndex + 1);
        rows.slice(0, limit).forEach(({dataset, entries}, i) => {
            if (!dataset) {
                evaluation(output, entries[0]);
                return;
            }
            const {item, populate} = datasetDetail(output, dataset, entries);
            if (i === targetIndex) {
                item.open = true;
                populate();
            }
        });
        more.hidden = rows.length <= limit;
    }
    function reveal() {
        const fragment = location.hash.slice(1);
        if (!fragment.startsWith("benchmark-")) return;
        const target = fragment.slice("benchmark-".length);
        byId("benchmark-filters").reset();
        update(target);
        const item = byId(fragment);
        if (item) {
            item.open = true;
            item.scrollIntoView();
            item.querySelector("summary").focus({preventScroll: true});
        }
    }
    byId("benchmark-filters").addEventListener("submit", event => event.preventDefault());
    const reset = () => { limit = 20; update(); };
    query.addEventListener("input", reset);
    filter.addEventListener("change", reset);
    source.addEventListener("change", reset);
    more.addEventListener("click", () => { limit += 20; update(); });
    window.addEventListener("hashchange", reveal);
    document.addEventListener("click", event => {
        const href = event.target.closest("a")?.getAttribute("href");
        if (href && href === location.hash) reveal();
    });
    update();
    reveal();
}

mountBenchmarks(JSON.parse(document.getElementById("catalog-data").textContent));
