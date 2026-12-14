"use strict";

function propertyFields(properties, basis) {
    return [
        ["reference_correctness", message("qualification.correctness")],
        ["computational_independence", message("qualification.independence")],
        ["estimand_identifiability", message("qualification.identifiability")],
    ].map(([key, label]) => {
        const status = properties[key].replaceAll("_", " ");
        return [label, basis?.[key] ? status + " · " + basis[key] : status];
    });
}

function qualificationLink(panel, link, evaluation, related) {
    const label = related.same_data ? message("prototype.related") : message("prototype.other");
    link(panel, [label, related.id, related.dataset].join(" · "),
        "#benchmark-" + evaluation + "-" + related.id + "-r" + related.revision);
}

function prototypeLabel(row) {
    const study = row.cohort === "FEED" ? message("prototype.randomized") :
        row.cohort === "FEED_OBS" ? message("prototype.observational") :
        row.route ? message("prototype.paired") : message("prototype.single");
    const scope = row.scope === "limited" ? message("corpus.limited") : message("corpus.unsupported");
    return [row.sqi, study, scope].join(" · ");
}

function appendPrototypeLinks(parent, catalog, id) {
    const view = catalog.benchmark?.prototype;
    if (view?.state !== "ready") return;
    for (const row of view.contexts) {
        if (row.sqi !== id && row.sq !== id) continue;
        const a = document.createElement("a");
        a.href = "#benchmark-prototype-" + row.id;
        a.textContent = message("prototype.smoke") + " · " + prototypeLabel(row);
        parent.append(document.createElement("br"), a);
    }
}

// Plot measured series and harvest observations only. Never embed source SVG.
function prototypePlots(parent, plots, element) {
    const grid = element("div", parent);
    grid.className = "prototype-plots";
    const colors = ["#006d64", "#a44819"];
    function plot(title, caption, ticks, labels, profiles) {
        const figure = element("figure", grid);
        element("strong", figure, title);
        const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
        svg.setAttribute("viewBox", "0 0 340 170");
        svg.setAttribute("role", "img");
        svg.setAttribute("aria-label", title + ". " + caption);
        figure.append(svg);
        function draw(tag, attrs, text) {
            const node = document.createElementNS(svg.namespaceURI, tag);
            for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
            if (text != null) node.textContent = text;
            svg.append(node);
        }
        const y = value => 135 - 116 * (value - ticks[0]) / (ticks.at(-1) - ticks[0]);
        const x = hour => 55 + hour * 3.6;
        const text = {"font-size": 12, fill: "#25493f"};
        for (const tick of ticks) {
            draw("line", {x1: 50, x2: 322, y1: y(tick), y2: y(tick), stroke: "#d2dfdc"});
            draw("text", {...text, x: 44, y: y(tick) + 4, "text-anchor": "end"}, tick);
        }
        if (profiles) {
            for (const [, arm, points] of profiles) {
                const color = colors[Number(arm === "late")];
                draw("polyline", {points: points.map(([h, v]) => x(h) + "," + y(v)).join(" "),
                    fill: "none", stroke: color, opacity: 0.52, "stroke-dasharray": arm === "late" ? "5 3" : "none"});
                for (const [h, v] of points) draw("circle", {cx: x(h), cy: y(v), r: 2, fill: color});
            }
            for (const hour of [0, 24, 48, 72]) {
                draw("text", {...text, x: x(hour), y: 156, "text-anchor": "middle"}, hour);
            }
        } else {
            labels.forEach(([group, label], i) => {
                const center = 120 + i * 132;
                const values = plots.titers[group];
                values.forEach((v, j) => draw("circle", {
                    cx: center + 9 * (j - (values.length - 1) / 2), cy: y(v), r: 4, fill: colors[i],
                }));
                draw("text", {...text, x: center, y: 156, "text-anchor": "middle"}, label);
            });
        }
        element("figcaption", figure, caption);
    }
    const range = [0.026, 0.030, 0.034, 0.038, 0.042];
    plot(message("prototype.feed"), message("prototype.arms"), range,
        [["early", message("prototype.early")], ["late", message("prototype.late")]]);
    plot(message("prototype.media"), message("prototype.blocks"), range, [["PB1", "PB1"], ["PB2", "PB2"]]);
    plot(message("prototype.vcd"), message("prototype.lines"), [0.6, 0.8, 1, 1.2, 1.4], null,
        plots.profiles.filter(([assay]) => assay === "vcd_counter"));
    plot(message("prototype.lactate"), message("prototype.lines") + " " + message("prototype.noise"), [-1, 2, 5, 8, 11], null,
        plots.profiles.filter(([assay]) => assay === "lactate_probe"));
}

function mountPrototype(catalog, {element, link, fields, disclosure}) {
    const view = catalog.benchmark.prototype;
    const panel = document.getElementById("benchmark-prototype");
    const routes = new Map([[panel.id, panel]]);
    const notice = element("div", panel);
    notice.setAttribute("role", "status");
    function reveal(fragment) {
        if (fragment !== panel.id && !fragment.startsWith(panel.id + "-")) return;
        const target = routes.get(fragment);
        notice.textContent = target ? "" : message("corpus.unknown-context");
        panel.open = true;
        if (target) target.open = true;
        return target ?? panel;
    }
    if (view?.state !== "ready") {
        element("p", panel, view?.state === "stale" ? message("execution.stale") : message("execution.missing"));
        return reveal;
    }
    const {pin, contexts, counts, plots} = view;
    const distinct = key => new Set(contexts.map(row => row[key])).size;
    element("p", panel, formatMessage("prototype.summary", {
        runs: counts.runs, observations: counts.measurements, contexts: contexts.length,
        sq: distinct("sq"), sqi: distinct("sqi"), questions: pin.questions, instances: pin.instances,
    }));
    element("p", panel, message("prototype.limits")).className = "corpus-warning";
    const links = element("p", panel);
    const base = "https://github.com/lewiscelllabs/bioprocess-sq/";
    link(links, formatMessage("corpus.frozen", {sha: pin.commit.slice(0, 7)}),
        base + "blob/" + pin.commit + "/catalog/instances.yaml");
    if (catalog.build_provenance?.sha) {
        links.append(" · ");
        link(links, message("prototype.audit"), base + "blob/" + catalog.build_provenance.sha +
            "/docs/explorer-prototype.md");
    }
    links.append(" · ");
    link(links, message("prototype.critique"), base + "issues/226");
    for (const row of contexts) {
        const outcome = row.status === "matched" ? message("prototype.matched") : message("execution.failed");
        const title = [prototypeLabel(row), row.abstained && message("execution.declined"), outcome];
        const item = disclosure(panel, panel.id + "-" + row.id, title.filter(Boolean).join(" · "));
        routes.set(item.id, item);
        element("p", item, row.cohort === "FEED" ? message("prototype.feed-limit") :
            row.cohort === "FEED_OBS" ? message("prototype.obs-limit") : message("prototype.rca-limit"));
        const nav = element("p", item);
        for (const target of [row.sq, row.sqi, row.evaluation]) {
            link(nav, target, "#" + (target === row.evaluation ? "benchmark-" : "") + target);
            nav.append(" · ");
        }
        link(nav, message("corpus.permalink"), "#" + item.id);
        if (row.related) {
            nav.append(" · ");
            qualificationLink(nav, link, row.evaluation, row.related);
        }
        const details = [
            [message("corpus.template"), row.template],
            [message("benchmark.qualification"), message("prototype.pending")],
        ];
        if (row.interval) details.push([message("prototype.contrast"),
            row.estimate.toPrecision(4) + " (" + row.interval.map(x => x.toPrecision(4)).join(" – ") + ")"]);
        if (row.reference) {
            const {kind, split, properties, numerical} = row.reference;
            const values = field => Object.fromEntries(Object.entries(properties).map(([k, p]) => [k, p[field]]));
            details.push([message("execution.reference"), kind.replaceAll("_", " ")],
                [message("execution.split"), split.replaceAll("_", " ")],
                ...propertyFields(values("status"), values("basis")));
            if (numerical) details.push([message("prototype.uncertainty"), numerical.magnitude + " " + numerical.units]);
        } else {
            details.push([message("execution.reference"), message("prototype.withheld")]);
        }
        details.push([message("prototype.dataset"), row.dataset], [message("execution.fingerprint"), view.revision]);
        fields(item, details);
    }
    // Keep the older example visible even when no property citation exists.
    // It has its own dataset and no authority over these executions.
    const stub = catalog.benchmark.qualification?.by_instance["SQI-0099"]?.filter(
        q => q.dataset.id === "stub-FEED" && q.evidence_status === "current");
    if (stub?.length) {
        const aside = element("p", panel, message("prototype.comparison"));
        for (const q of stub) {
            aside.append(" · ");
            link(aside, q.id, "#benchmark-" + q.evaluation.id + "-" + q.id + "-r" + q.revision);
        }
    }
    element("p", panel, formatMessage("prototype.timing", {sample: plots.timing[0], result: plots.timing[1]}));
    prototypePlots(panel, plots, element);
    return reveal;
}

// Development aggregates for a standalone tranche preview.
function mountMediaFeeding(view, element) {
    if (!view) return;
    const panel = document.getElementById("benchmark-media-feeding");
    panel.hidden = false;
    element("p", panel, message("media-feeding.scope"));
    const grid = element("div", panel);
    grid.className = "prototype-plots";
    const colors = ["#006d64", "#a44819"];
    const plots = [
        ["factorial", message("media-feeding.factorial"), message("media-feeding.factorial-axis")],
        ["dose", message("media-feeding.dose"), message("media-feeding.dose-axis")],
        ["mixture", message("media-feeding.mixture"), message("media-feeding.mixture-axis")],
        ["schedule", message("media-feeding.schedule"), message("media-feeding.schedule-axis")],
    ];
    for (const [key, title, caption] of plots) {
        const figure = element("figure", grid);
        element("strong", figure, title);
        const series = key === "schedule" ? view[key] : [view[key]];
        const points = series.flat();
        const xMax = Math.max(...points.map(([x]) => x));
        const yMax = Math.max(...points.map(([, y]) => y)) * 1.08 || 1;
        const xPos = x => 56 + x * 252 / (xMax || 1);
        const yPos = y => 134 - y * 117 / yMax;
        const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
        svg.setAttribute("viewBox", "0 0 340 164");
        svg.setAttribute("role", "img");
        svg.setAttribute("aria-label", title + ". " + caption);
        figure.append(svg);
        function draw(tag, attributes, value) {
            const node = document.createElementNS(svg.namespaceURI, tag);
            for (const [k, v] of Object.entries(attributes)) node.setAttribute(k, v);
            if (value !== undefined) node.textContent = value;
            svg.append(node);
        }
        for (let i = 0; i < 5; i++) {
            const y = i * yMax / 4;
            draw("line", {x1: 54, x2: 316, y1: yPos(y), y2: yPos(y), stroke: "#d2dfdc"});
            draw("text", {x: 48, y: yPos(y) + 4, "text-anchor": "end", "font-size": 10},
                 Number(y.toPrecision(3)));
        }
        const labels = key === "factorial" ? ["A×X", "A×Y", "B×X", "B×Y"] : [];
        const ticks = key === "schedule" ? [0, 24, 48, 72] :
            [...new Set(points.map(([x]) => x))].sort((a, b) => a - b);
        for (const x of ticks.filter((_, index) => key !== "mixture" || index % 2 === 0)) {
            draw("text", {x: xPos(x), y: 151, "text-anchor": "middle", "font-size": 10}, labels[x] ?? x);
        }
        series.forEach((group, index) => {
            if (key === "dose" || key === "schedule") {
                draw("polyline", {
                    points: group.map(([x, y]) => xPos(x) + "," + yPos(y)).join(" "),
                    fill: "none", stroke: colors[index], "stroke-width": 2,
                    "stroke-dasharray": index ? "5 3" : "none",
                });
            }
            group.forEach(([x, y]) => draw("circle", {cx: xPos(x), cy: yPos(y), r: 3, fill: colors[index]}));
        });
        element("figcaption", figure, caption);
    }
}
