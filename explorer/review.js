"use strict";

function mountScientificReview() {
    const get = id => document.getElementById("review-" + id);
    const labels = {
        objective: message("review.objective"), domain: message("review.domain"),
        status: message("review.status"), finding: message("review.finding"),
        reviewer: message("review.reviewer"), date: message("review.date"),
        decision: message("review.decision"), rationale: message("review.rationale"),
        evidence: message("review.evidence"), objections: message("review.objections"),
        exclusions: message("review.exclusions"), relation: message("review.relation"),
        pairRationale: message("review.pair-rationale"),
    };
    const maxBytes = 5 * 1024 * 1024;
    const recordId = /^SQI?-\d{4,}$/;
    const sha = /^[0-9a-f]{40}$/;
    const statuses = {SQ: ["pending", "reviewed", "approved"], SQI: ["pending", "approved", "rejected"]};
    const relations = ["equivalent", "narrower", "broader", "partial_overlap", "distinct", "deferred", "disputed"];
    const drafts = new Map();
    const filters = {};
    let packet, rows, active, dirty = false, loadRequest = 0;
    let showValidation = false;

    function element(tag, value) {
        const node = document.createElement(tag);
        if (value !== undefined) node.textContent = value;
        return node;
    }

    function assert(condition) {
        if (!condition) throw new Error(message("review.invalid"));
    }

    function bounded(value, depth = 0, budget = {nodes: 0}) {
        assert(depth <= 24 && ++budget.nodes <= 150000);
        if (typeof value === "string") assert(value.length <= 20000);
        if (value && typeof value === "object") {
            for (const child of Object.values(value)) bounded(child, depth + 1, budget);
        }
    }

    async function read(file) {
        assert(file && file.size <= maxBytes);
        const data = JSON.parse(await file.text());
        bounded(data);
        return data;
    }

    function nonempty(value) {
        return typeof value === "string" && Boolean(value.trim());
    }

    function validatePacket(data) {
        const session = data?.session;
        assert(data?.version === 1 && session?.schema_version === 1 && sha.test(session.source_sha) &&
            nonempty(session.name) && nonempty(session.catalog_version) &&
            Array.isArray(session.reviewers) && session.reviewers.length &&
            session.reviewers.every(nonempty) &&
            ["current", "different-commit-same-evidence", "evidence-drift"].includes(data.revision?.status));
        const scopeIds = items => {
            assert(Array.isArray(items) && items.every(item => recordId.test(item.id)));
            const ids = new Set(items.map(item => item.id));
            assert(ids.size === items.length);
            return ids;
        };
        const included = scopeIds(session.scope.include);
        const excluded = scopeIds(session.scope.exclude);
        assert([...excluded].every(id => !included.has(id)));
        const validated = new Map();
        assert(Array.isArray(data.queue) && data.queue.length > 0 && data.queue.length <= 1000);
        for (const row of data.queue) {
            const records = data.packets?.[row.id]?.catalog_records;
            const allowed = Object.hasOwn(statuses, row.kind) && statuses[row.kind].includes(row.review_status);
            assert(recordId.test(row.id) && row.id.startsWith(row.kind + "-") && allowed &&
                included.has(row.id) && !excluded.has(row.id) && !validated.has(row.id) &&
                recordId.test(row.question_id) && nonempty(row.objective_id) &&
                Array.isArray(row.domain_ids) && row.domain_ids.every(nonempty) &&
                Array.isArray(records?.instances) && Array.isArray(records.related_questions));
            validated.set(row.id, row);
        }
        assert(Object.keys(data.packets).length === validated.size);
        assert(Array.isArray(data.advisory_findings));
        for (const finding of data.advisory_findings) {
            assert(nonempty(finding.code) && (validated.has(finding.id) ||
                (finding.id === undefined && finding.code === "evidence-drift")));
        }
        if (data.preflight) {
            assert(data.preflight.version === 1 && data.preflight.source_sha === session.source_sha &&
                data.preflight.revision_status === data.revision.status && Array.isArray(data.preflight.findings));
            for (const finding of data.preflight.findings) assert(validated.has(finding.id) && nonempty(finding.rule));
        }
        return validated;
    }

    function findings(id) {
        return [...packet.advisory_findings, ...(packet.preflight?.findings ?? [])].filter(item => item.id === id);
    }

    function candidates(row) {
        if (row.kind !== "SQ") return [];
        const related = packet.packets[row.id].catalog_records.related_questions;
        return [...new Set(related.map(item => item.question?.id).filter(id => /^SQ-\d{4,}$/.test(id) && id !== row.id))];
    }

    function options(select, values, blank) {
        select.replaceChildren();
        if (blank) select.add(new Option(blank, ""));
        for (const value of values) select.add(new Option(value, value));
    }

    function setFilters() {
        const choices = {
            objective: [...rows.values()].map(row => row.objective_id),
            domain: [...rows.values()].flatMap(row => row.domain_ids),
            status: [...rows.values()].map(row => row.review_status),
            finding: [...rows.keys()].flatMap(id => findings(id).map(item => item.rule ?? item.code)),
        };
        for (const [key, values] of Object.entries(choices)) {
            options(filters[key], [...new Set(values)].sort(), message("review.all"));
            if (key === "finding") filters[key].add(new Option(message("review.no-findings"), "@none"));
        }
    }

    function link(label, href) {
        const anchor = element("a", label);
        anchor.href = href;
        return anchor;
    }

    function catalogLink(id) {
        return link(formatMessage("review.catalog-link", {id}), "#" + id);
    }

    function updateQueue() {
        const [objective, domain, status, finding] = Object.values(filters).map(input => input.value);
        const list = get("queue");
        list.replaceChildren();
        for (const row of rows.values()) {
            const rules = findings(row.id).map(item => item.rule ?? item.code);
            if ((objective && row.objective_id !== objective) || (domain && !row.domain_ids.includes(domain)) ||
                (status && row.review_status !== status) ||
                (finding && (finding === "@none" ? rules.length : !rules.includes(finding)))) continue;
            const item = element("li");
            const anchor = link(row.id, "#review-" + row.id);
            if (active === row.id) anchor.setAttribute("aria-current", "true");
            item.append(anchor, " · " + row.review_status);
            list.append(item);
        }
        if (!list.childElementCount) list.append(element("li", message("review.no-matches")));
    }

    function updateProgress() {
        const decisions = [...drafts.values()];
        const deferred = decisions.filter(item => item.decision === "deferred").length;
        const pending = [...rows.values()].filter(row => row.review_status === "pending").length;
        get("progress").textContent = formatMessage("review.progress", {
            total: rows.size, drafts: decisions.length, deferred, pending,
        });
        get("unsaved").textContent = dirty ? message("review.unsaved") :
            decisions.length ? message("review.in-memory") : "";
        get("export").disabled = get("save").disabled = decisions.length === 0;
    }

    function values(value) {
        if (value === null || value === undefined) return element("span", message("review.missing"));
        if (Array.isArray(value)) {
            const list = element("ul");
            for (const child of value) {
                const item = element("li");
                item.append(values(child));
                list.append(item);
            }
            return list.childElementCount ? list : values(null);
        }
        if (typeof value === "object") {
            const list = element("dl");
            for (const [key, child] of Object.entries(value)) {
                const definition = element("dd");
                definition.append(values(child));
                list.append(element("dt", key.replaceAll("_", " ")), definition);
            }
            return list.childElementCount ? list : values(null);
        }
        return element("span", String(value));
    }

    function section(title, value, open = false) {
        const details = element("details");
        details.open = open;
        details.append(element("summary", title), values(value));
        return details;
    }

    function sourceLinks(sources) {
        const list = element("ul");
        for (const [label, url] of Object.entries(sources ?? {})) {
            if (url && typeof url === "object") {
                list.append(...sourceLinks(url).children);
                continue;
            }
            const base = "https://github.com/lewiscelllabs/bioprocess-sq/blob/" + packet.session.source_sha + "/";
            if (typeof url !== "string" || !url.startsWith(base) ||
                !/^[\w./-]+$/.test(url.slice(base.length)) || url.slice(base.length).split("/").includes("..")) continue;
            const item = element("li");
            item.append(link(label, url));
            list.append(item);
        }
        return list;
    }

    function normalizeDraft(draft) {
        const row = rows.get(draft.record_id);
        assert(row && canDraft(row) && draft.record_type === row.kind && packet.session.reviewers.includes(draft.reviewer) &&
            typeof draft.date === "string" && (/^\d{4}-\d\d-\d\d$/.test(draft.date) || !draft.date) &&
            [...statuses[row.kind], "deferred", ""].includes(draft.decision) &&
            ["rationale", "evidence", "exclusions", "objections"].every(key =>
                typeof draft[key] === "string" && draft[key].length <= 4000) &&
            Array.isArray(draft.equivalence));
        const seen = new Set();
        for (const pair of draft.equivalence) {
            assert(candidates(row).includes(pair.candidate_id) && !seen.has(pair.candidate_id) &&
                typeof pair.rationale === "string" && pair.rationale.length <= 4000 &&
                [...relations, ""].includes(pair.relation));
            seen.add(pair.candidate_id);
        }
        return {
            record_id: row.id, record_type: row.kind, reviewer: draft.reviewer, date: draft.date,
            decision: draft.decision, rationale: draft.rationale, evidence: draft.evidence,
            exclusions: draft.exclusions, objections: draft.objections,
            equivalence: draft.equivalence.map(({candidate_id, relation, rationale}) => ({candidate_id, relation, rationale})),
        };
    }

    // Complete-decision rules from schemas/review-decisions.schema.json.
    // Progress imports use normalizeDraft so incomplete work can be resumed.
    function decisionErrors(draft) {
        const errors = new Map();
        const requireText = (key, value) => {
            if (!nonempty(value)) errors.set(key, message("review.required-error"));
        };
        for (const key of ["reviewer", "decision", "rationale", "evidence"]) requireText(key, draft[key]);
        const date = new Date(draft.date + "T00:00:00Z");
        if (!Number.isFinite(date.getTime()) || draft.date.startsWith("0000") ||
            date.toISOString().slice(0, 10) !== draft.date) {
            errors.set("date", message("review.date-error"));
        }
        for (const pair of draft.equivalence) {
            requireText(pair.candidate_id + ":relation", pair.relation);
            requireText(pair.candidate_id + ":pairRationale", pair.rationale);
        }
        return errors;
    }

    function validationSummary(decisions) {
        const list = get("validation-list");
        list.replaceChildren();
        for (const draft of decisions) {
            const errors = decisionErrors(draft);
            if (!errors.size) continue;
            const fields = [...errors.keys()].map(key => {
                const [id, field] = key.split(":");
                return field ? labels[field] + " (" + id + ")" : labels[id];
            });
            const item = element("li");
            item.append(link(draft.record_id, "#review-" + draft.record_id), " · " + fields.join(", "));
            list.append(item);
        }
        get("validation-summary").hidden = !list.childElementCount;
        return !list.childElementCount;
    }

    function decisionForm(row) {
        const initial = drafts.get(row.id);
        const form = element("div");
        form.className = "review-form";
        const fields = {};
        const requiredFields = new Map();
        function field(container, key, control, value, validationKey) {
            const label = element("label");
            const title = element("span", labels[key]);
            control.setAttribute("aria-label", labels[key]);
            label.append(title);
            if (validationKey) {
                const marker = element("span", " *");
                marker.className = "review-validation";
                marker.setAttribute("aria-hidden", "true");
                title.append(marker);
                const error = element("span");
                error.id = "review-error-" + validationKey.replace(":", "-");
                error.className = "review-validation";
                requiredFields.set(validationKey, {control, marker, error});
            }
            control.value = value ?? "";
            label.append(control);
            container.append(label);
            if (validationKey) container.append(requiredFields.get(validationKey).error);
            return control;
        }
        function select(container, key, list, value, validationKey, blank = true) {
            const control = element("select");
            options(control, list, blank ? message("review.choose") : null);
            return field(container, key, control, value, validationKey);
        }
        function area(container, key, value, validationKey) {
            const control = element("textarea");
            control.maxLength = 4000;
            return field(container, key, control, value, validationKey);
        }
        form.append(element("h3", message("review.draft")), element("p", message("review.draft-help")));
        fields.reviewer = select(form, "reviewer", packet.session.reviewers, initial?.reviewer ?? packet.session.reviewers[0], "reviewer", false);
        const date = element("input");
        date.type = "date";
        fields.date = field(form, "date", date, initial?.date ?? new Date().toISOString().slice(0, 10), "date");
        fields.decision = select(form, "decision", [...statuses[row.kind], "deferred"], initial?.decision, "decision");
        for (const key of ["rationale", "evidence", "objections", "exclusions"]) {
            const required = ["rationale", "evidence"].includes(key);
            fields[key] = area(form, key, initial?.[key], required ? key : undefined);
            if (required) {
                const help = element("p", key === "rationale" ? message("review.rationale-help") : message("review.evidence-help"));
                help.id = "review-help-" + key;
                form.append(help);
            }
        }
        const pairs = candidates(row).map(id => {
            const previous = initial?.equivalence.find(pair => pair.candidate_id === id);
            const details = element("details");
            details.append(element("summary", formatMessage("review.pair", {id})),
                element("p", message("review.pair-help")));
            details.open = Boolean(previous);
            const relation = select(details, "relation", relations, previous?.relation, id + ":relation");
            const rationale = area(details, "pairRationale", previous?.rationale, id + ":pairRationale");
            form.append(details);
            return {id, relation, rationale, details};
        });
        function renderErrors(draft, reveal = false) {
            const errors = showValidation && draft ? decisionErrors(draft) : new Map();
            const activePairs = new Set(draft?.equivalence.map(pair => pair.candidate_id));
            for (const [key, {control, marker, error}] of requiredFields) {
                const [id, pairField] = key.split(":");
                control.required = !pairField || activePairs.has(id);
                marker.hidden = !control.required;
                error.textContent = errors.get(key) ?? "";
                error.hidden = !errors.has(key);
                const helpId = ["rationale", "evidence"].includes(key) ? "review-help-" + key : "";
                const description = [helpId, errors.has(key) ? error.id : ""].filter(Boolean).join(" ");
                if (description) control.setAttribute("aria-describedby", description);
                else control.removeAttribute("aria-describedby");
                if (errors.has(key)) control.setAttribute("aria-invalid", "true");
                else control.removeAttribute("aria-invalid");
            }
            if (reveal) {
                for (const {id, details} of pairs) {
                    if (errors.has(id + ":relation") || errors.has(id + ":pairRationale")) details.open = true;
                }
            }
        }
        form.addEventListener("input", () => {
            const draft = Object.fromEntries(Object.entries(fields).map(([key, control]) => [key, control.value]));
            draft.record_id = row.id;
            draft.record_type = row.kind;
            draft.equivalence = pairs.map(({id, relation, rationale}) => ({
                candidate_id: id, relation: relation.value, rationale: rationale.value,
            })).filter(pair => pair.relation || pair.rationale);
            drafts.set(row.id, draft);
            dirty = true;
            updateProgress();
            renderErrors(draft);
            if (showValidation) validationSummary([...drafts.values()]);
        });
        renderErrors(initial, true);
        return form;
    }

    function canDraft(row) {
        return packet.revision.status !== "evidence-drift" &&
            (row.kind === "SQ" || packet.packets[row.id].catalog_records.instances
                .some(entry => entry.instance?.id === row.id && entry.execution?.status !== "withheld"));
    }

    function show(id) {
        const detail = get("detail");
        detail.replaceChildren();
        const row = rows.get(id);
        if (!row) {
            detail.append(element("p", message("review.select-record")));
            return;
        }
        const {catalog_records: records, prior_decision: prior, sources} = packet.packets[id];
        const instance = records.instances.find(item => item.instance?.id === id);
        const title = row.kind === "SQI" ? instance?.instance?.question : records.question?.question;
        detail.append(element("h3", id), element("p", title ?? message("review.missing")), catalogLink(id));
        if (row.kind === "SQI") {
            detail.append(document.createTextNode(" · "), catalogLink(row.question_id));
        }
        detail.append(element("p", formatMessage("review.classification", {
            objective: row.objective_id, domains: row.domain_ids.join(", "), status: row.review_status,
        })));
        const scope = packet.session.scope.include.find(item => item.id === id);
        const note = row.kind === "SQI" ? instance?.instance?.binding_notes : records.question?.review_note;
        detail.append(section(message("review.context"), {
            [message("review.rationale")]: scope?.rationale,
            [message("review.limitations")]: note,
            [message("review.prior")]: prior,
        }, true));
        detail.append(section(message("review.vocabulary"), {
            [labels.objective]: records.objective, [labels.domain]: records.domains,
            [message("review.patterns")]: records.patterns,
        }));
        detail.append(section(message("review.signature"), records.question?.signature, row.kind === "SQ"));
        for (const related of records.related_questions) {
            const relatedId = related.question?.id;
            const panel = section(formatMessage("review.related", {id: relatedId ?? ""}), related);
            if (/^SQ-\d+$/.test(relatedId)) panel.append(catalogLink(relatedId));
            detail.append(panel);
        }
        for (const entry of records.instances) {
            const instanceId = entry.instance?.id ?? entry.id ?? id;
            const panel = section(formatMessage("review.instance", {
                id: instanceId, status: entry.execution?.status ?? message("review.missing"),
            }), {instance: entry.instance, evaluation: entry.evaluation, execution: entry.execution}, instanceId === id);
            if (instanceId !== id && /^SQI-\d+$/.test(instanceId)) {
                panel.append(catalogLink(instanceId));
                if (rows.has(instanceId)) {
                    panel.append(" · ", link(message("review.open-instance"), "#review-" + instanceId));
                }
            }
            panel.append(sourceLinks({...entry.sources, runner: entry.execution?.runner_source}));
            detail.append(panel);
        }
        detail.append(section(message("review.findings"), findings(id)), sourceLinks(sources));
        if (canDraft(row)) detail.append(decisionForm(row));
        else if (packet.revision.status !== "evidence-drift") {
            detail.append(element("p", message("review.withheld")));
        }
    }

    function route(fragment) {
        const id = fragment.startsWith("review-") ? fragment.slice("review-".length) : "";
        if (!packet) return undefined;
        if (active !== id) {
            active = id;
            updateQueue();
            show(id);
        }
        return rows.has(id) ? get("detail") : undefined;
    }

    function identity() {
        const {name, catalog_version, source_sha} = packet.session;
        return {schema_version: 1, review_name: name, catalog_version, source_sha, scope_ids: [...rows.keys()].sort()};
    }

    function feedback(key) {
        get("feedback").textContent = key;
    }

    for (const name of ["objective", "domain", "status", "finding"]) {
        const label = element("label", labels[name]);
        filters[name] = element("select");
        filters[name].setAttribute("aria-label", labels[name]);
        filters[name].addEventListener("change", updateQueue);
        label.append(filters[name]);
        get("filters").append(label);
    }

    get("packet").addEventListener("change", async event => {
        const input = event.target;
        const request = ++loadRequest;
        try {
            assert(!dirty || window.confirm(message("review.replace")));
            const data = await read(input.files[0]);
            const nextRows = validatePacket(data);
            if (request !== loadRequest) return;
            packet = data;
            rows = nextRows;
            drafts.clear();
            showValidation = false;
            validationSummary([]);
            dirty = false;
            active = undefined;
            setFilters();
            updateProgress();
            const {name, catalog_version, source_sha} = packet.session;
            get("session").textContent = name;
            get("source").textContent = formatMessage("review.source", {version: catalog_version, sha: source_sha});
            const drift = packet.revision.status === "evidence-drift";
            get("revision").textContent = drift ? message("review.drift") :
                formatMessage("review.revision", {status: packet.revision.status});
            get("import").disabled = drift;
            get("workspace").hidden = false;
            feedback(message("review.loaded"));
            route(location.hash.slice(1));
        } catch {
            if (request === loadRequest) feedback(message("review.packet-error"));
        } finally {
            if (request === loadRequest) input.value = "";
        }
    });

    get("import").addEventListener("change", async event => {
        const input = event.target;
        const currentPacket = packet;
        try {
            const file = await read(input.files[0]);
            const data = file?.progress ?? file;
            assert(packet === currentPacket && packet.revision.status !== "evidence-drift");
            const expected = identity();
            if (Object.entries(expected).some(([key, value]) => JSON.stringify(data?.[key]) !== JSON.stringify(value))) {
                feedback(message("review.mismatch"));
                return;
            }
            assert(Array.isArray(data.decisions) && data.decisions.length <= rows.size);
            const imported = new Map();
            for (const dataRow of data.decisions) {
                const draft = normalizeDraft(dataRow);
                assert(!imported.has(draft.record_id) && (!drafts.has(draft.record_id) ||
                    JSON.stringify(normalizeDraft(drafts.get(draft.record_id))) === JSON.stringify(draft)));
                imported.set(draft.record_id, draft);
            }
            for (const [id, draft] of imported) drafts.set(id, draft);
            if (imported.size) dirty = true;
            updateProgress();
            show(active);
            if (showValidation) validationSummary([...drafts.values()]);
            feedback(message("review.imported"));
        } catch {
            feedback(message("review.import-error"));
        } finally {
            input.value = "";
        }
    });

    function download(progressOnly) {
        try {
            const decisions = [...drafts.keys()].sort().map(id => normalizeDraft(drafts.get(id)));
            if (!progressOnly) {
                showValidation = true;
                if (!validationSummary(decisions)) {
                    show(active);
                    feedback("");
                    get("validation-summary").focus();
                    return;
                }
            }
            const data = {...identity(), decisions};
            const file = new Blob([JSON.stringify(progressOnly ? {progress: data} : data, null, 2) + "\n"], {type: "application/json"});
            assert(file.size <= maxBytes);
            const url = URL.createObjectURL(file);
            const anchor = link("", url);
            anchor.download = progressOnly ? "scientific-review-progress.json" : "scientific-review-draft.json";
            // The explorer router handles fragment links only.
            anchor.click();
            setTimeout(() => URL.revokeObjectURL(url), 1000);
            dirty = false;
            updateProgress();
            feedback(progressOnly ? message("review.saved") : message("review.exported"));
        } catch {
            feedback(message("review.export-error"));
        }
    }

    get("export").addEventListener("click", () => download(false));
    get("save").addEventListener("click", () => download(true));

    window.addEventListener("beforeunload", event => {
        if (!dirty) return;
        event.preventDefault();
        event.returnValue = true;
    });
    return route;
}
