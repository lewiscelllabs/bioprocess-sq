"use strict";

// Read-only composition view. Uses the same catalog/benchmark navigation and
// specification definitions as capture. No execution, inference or workflow.
function mountCompositions(data) {
    const container = document.getElementById("compositions");
    const select = document.getElementById("composition-choice");
    const body = document.getElementById("composition-body");
    const model = data.compositions;
    const roles = new Map(data.elements.map(e => [e.id, e]));
    const node = (tag, value, parent) => {
        const item = document.createElement(tag);
        if (value !== null) item.textContent = value;
        parent.append(item);
        return item;
    };
    function link(value, href, parent) {
        const item = node("a", value, parent);
        item.href = href;
        return item;
    }
    function line(label, value, parent) {
        const p = node("p", null, parent);
        node("strong", label + ": ", p);
        p.append(value);
    }
    const labels = {
        "core": message("composition.core"),
        "conditional": message("composition.conditional"),
        "unknown-applicability": message("composition.unknown-applicability"),
        "verified-pass": message("composition.fixture-pass"),
        "verified-fail": message("composition.fixture-fail"),
        "unverified": message("composition.unverified"),
        "planned": message("composition.planned"),
        "partial": message("composition.partial"),
        "unsupported": message("composition.unsupported"),
    };
    const label = key => labels[key] ?? key;
    function show(caseData) {
        body.replaceChildren();
        node("h3", caseData.question, body);
        node("p", message("composition.not-answered"), body);
        node("h4", message("composition.dependencies"), body);
        const edges = node("ul", null, body);
        for (const edge of caseData.dependencies) {
            const li = node("li", null, edges);
            link(edge.from, "#" + edge.from, li);
            li.append(" → ");
            link(edge.to, "#" + edge.to, li);
            li.append(" — " + edge.reason);
        }
        node("h4", message("composition.gaps"), body);
        const gaps = node("ul", null, body);
        for (const gap of caseData.proposals) {
            const li = node("li", null, gaps);
            link("#" + gap.issue, "https://github.com/lewiscelllabs/bioprocess-sq/issues/" + gap.issue, li);
            li.append(" (" + gap.pattern + ", " + gap.kind + ") — " + gap.gap);
        }
        for (const edge of caseData.proposal_dependencies) {
            const li = node("li", null, gaps);
            link("#" + edge.from, "https://github.com/lewiscelllabs/bioprocess-sq/issues/" + edge.from, li);
            li.append(" → ");
            link("#" + edge.to, "https://github.com/lewiscelllabs/bioprocess-sq/issues/" + edge.to, li);
            li.append(" — " + edge.reason);
        }
        line(message("composition.required-evidence"), caseData.required_evidence, body);
        node("h4", message("composition.constituents"), body);
        node("p", message("composition.requirements-note"), body);
        for (const item of caseData.constituents) {
            const details = node("details", null, body);
            details.className = "composition-constituent";
            node("summary", item.sq + " — " + item.question, details);
            const refs = node("p", null, details);
            link(item.sq, "#" + item.sq, refs);
            refs.append(" · " + item.patterns.join(", ") + " · ");
            link(item.sqi, "#" + item.sqi, refs);
            refs.append(" · ");
            link(item.evaluation, "#benchmark-" + item.evaluation, refs);
            line(message("composition.instance"), item.instance, details);
            line(message("composition.scope"), item.scope, details);
            const evidence = item.evidence;
            line(message("composition.data"), evidence.dataset_available ?
                message("composition.available") : message("composition.data-unknown"), details);
            line(message("composition.structural"), evidence.design_status ?
                label(evidence.design_status) : message("composition.unknown"), details);
            if (evidence.design_gap) line(message("composition.design-gap"), evidence.design_gap, details);
            line(message("composition.legacy"), evidence.historical_status ?
                label(evidence.historical_status) : message("composition.no-fixture-result"), details);
            if (evidence.pilot_statuses.length) line(message("composition.pilot"),
                evidence.pilot_statuses.map(label).join("; "), details);
            const results = evidence.miaybe_results;
            if (!results.length) node("p", message("composition.no-miaybe-result"), details);
            for (const result of results) {
                line(message("composition.pipeline"), result.stage + " / " + result.status + " — " +
                    (result.independent_recovery ? message("composition.recovered") :
                        message("composition.not-recovered")), details);
                if (result.gap_classes.length) line(message("composition.gap-classes"), result.gap_classes.join(", "), details);
            }
            node("h4", message("composition.information"), details);
            const list = node("ul", null, details);
            for (const req of item.requirements) {
                const role = roles.get(req.miaybe);
                const li = node("li", null, list);
                node("strong", role ? role.id + " — " + role.label : req.role, li);
                li.append(" · " + req.grain + " · " + label(req.kind));
                li.append(" · " + (role ? message("composition.retained") : message("composition.registry-only")));
                const observed = results.flatMap(r => Object.entries(r.role_dispositions[req.miaybe] ?? {}));
                li.append(" · " + (observed.length ?
                    observed.map(([key, count]) => key + " (" + count + ")").join("; ") :
                    message("composition.report-unknown")));
                const reported = results.flatMap(r => Object.entries(r.reported_states[req.miaybe] ?? {}));
                if (reported.length) line(message("composition.reported"), reported.map(([key, count]) =>
                    key + " (" + count + ")").join("; "), li);
                if (role) {
                    const paths = node("details", null, li);
                    paths.className = "explorer-help";
                    node("summary", message("composition.acquisition"), paths);
                    node("p", role.definition, paths);
                    const items = node("ul", null, paths);
                    for (const [path, explanation] of Object.entries(role.acquisition_paths)) {
                        node("li", path + ": " + explanation, items);
                    }
                }
            }
            if (item.alternatives) {
                node("h4", message("composition.alternatives"), details);
                node("p", item.alternatives.rationale, details);
                const alternatives = node("ul", null, details);
                for (const route of item.alternatives.routes) {
                    const li = node("li", route.id + ": " + route.requires.join(" + ") + " — " + route.when, alternatives);
                    for (const [role, deps] of Object.entries(route.dependencies ?? {}))
                        node("p", role + ": " + deps.join(" + "), li);
                }
            }
            for (const gap of item.registry_gaps) node("p", gap, details);
        }
    }
    for (const c of model.use_cases) {
        const option = node("option", c.id + " — " + c.question, select);
        option.value = c.id;
    }
    select.addEventListener("change", () => show(model.use_cases.find(c => c.id === select.value)));
    show(model.use_cases[0]);
    container.hidden = false;
}
