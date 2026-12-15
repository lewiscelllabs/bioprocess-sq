"use strict";

function mountScientificReview(explorer) {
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
    const fieldHelp = {
        rationale: message("review.rationale-help"), evidence: message("review.evidence-help"),
        exclusions: message("review.exclusions-help"),
    };
    const dispositionHelp = {
        pending: message("review.pending-help"), deferred: message("review.deferred-help"),
        reviewed: message("review.reviewed-help"), approved: message("review.approved-help"),
        rejected: message("review.rejected-help"),
    };
    class OversizedReview extends Error {}
    const maxBytes = 5 * 1024 * 1024;
    const recordId = /^SQI?-\d{4,}$/;
    const sha = /^[0-9a-f]{40}$/;
    const statuses = ["pending", "reviewed", "deferred", "approved", "rejected"];
    const kinds = ["SQ", "SQI"];
    const statusLabels = {
        pending: message("review.status-pending"), reviewed: message("review.status-reviewed"),
        deferred: message("review.status-deferred"), approved: message("review.status-approved"),
        rejected: message("review.status-rejected"),
    };
    const relations = ["equivalent", "narrower", "broader", "partial_overlap", "distinct", "deferred", "disputed"];
    const drafts = new Map();
    const filters = {};
    let packet, rows, active, dirty = false, loadRequest = 0;
    let showValidation = false;
    let queueType = "SQ";
    const queueTypes = {};
    const githubHandle = /^@[a-z\d](?:[a-z\d-]{0,37}[a-z\d])?$/i;
    const today = () => new Date().toISOString().slice(0, 10);
    const typeLabel = (kind, count) => kind === "SQ" ?
        formatMessage("review.sq-count", {count}) : formatMessage("review.sqi-count", {count});

    function validDate(value) {
        const date = new Date(value + "T00:00:00Z");
        return Number.isFinite(date.getTime()) && !value.startsWith("0000") && date.toISOString().slice(0, 10) === value;
    }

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
        assert(file);
        if (file.size > maxBytes) throw new OversizedReview();
        return parse(await file.text());
    }

    function parse(text) {
        const data = JSON.parse(text);
        bounded(data);
        return data;
    }

    async function fetchReview(filename, digest) {
        const url = new URL("review/" + filename, location.href);
        // The index changes on deploy. Evidence chunks are already content-addressed.
        if (!digest) url.searchParams.set("revision", explorer.build_provenance.sha);
        const response = await fetch(url, {
            redirect: "error", credentials: "same-origin",
            cache: digest ? "default" : "no-cache",
        });
        assert(response.ok && response.body);
        const reader = response.body.getReader();
        const segments = [];
        let size = 0;
        while (true) {
            const {done, value} = await reader.read();
            if (done) break;
            size += value.byteLength;
            if (size > maxBytes) {
                await reader.cancel();
                throw new OversizedReview();
            }
            segments.push(value);
        }
        const content = new Blob(segments);
        if (digest) {
            const hash = await crypto.subtle.digest("SHA-256", await content.arrayBuffer());
            assert(Array.from(new Uint8Array(hash), byte => byte.toString(16).padStart(2, "0")).join("") === digest);
        }
        return parse(await content.text());
    }

    function validateEvidence(evidence) {
        const records = evidence?.catalog_records;
        assert(Array.isArray(records?.instances) && Array.isArray(records.related_questions));
    }

    async function loadEvidence(current, id) {
        if (Object.hasOwn(current.packets, id)) return;
        const digest = current.chunks[id];
        const chunk = await fetchReview(digest + ".json", digest);
        assert(chunk.id === id && chunk.source_sha === current.session.source_sha);
        validateEvidence(chunk.packet);
        current.packets[id] = chunk.packet;
    }

    function nonempty(value) {
        return typeof value === "string" && Boolean(value.trim());
    }

    function validatePacket(data, hosted) {
        const session = data?.session;
        assert(data?.version === (hosted ? 2 : 1) && session?.schema_version === 1 && sha.test(session.source_sha) &&
            nonempty(session.name) && nonempty(session.catalog_version) &&
            Array.isArray(session.reviewers) && session.reviewers.length &&
            session.reviewers.every(nonempty) &&
            ["current", "different-commit-same-evidence", "evidence-drift"].includes(data.revision?.status));
        assert(sha.test(data.revision.comparison_sha) &&
            (data.revision.status !== "current" || data.revision.comparison_sha === session.source_sha));
        if (hosted) {
            assert(session.source_sha === explorer.build_provenance?.sha &&
                session.catalog_version === explorer.catalog_version && data.revision.status === "current" &&
                data.revision.comparison_sha === session.source_sha);
        }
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
            const allowed = kinds.includes(row.kind) && statuses.includes(row.review_status);
            assert(recordId.test(row.id) && row.id.startsWith(row.kind + "-") && allowed &&
                included.has(row.id) && !excluded.has(row.id) && !validated.has(row.id) &&
                recordId.test(row.question_id) && nonempty(row.objective_id) &&
                Array.isArray(row.domain_ids) && row.domain_ids.every(nonempty));
            if (hosted) assert(/^[0-9a-f]{64}$/.test(data.chunks?.[row.id]));
            else validateEvidence(data.packets?.[row.id]);
            validated.set(row.id, row);
        }
        assert(Object.keys(hosted ? data.chunks : data.packets).length === validated.size);
        if (hosted) {
            assert(included.size === validated.size);
            data.packets = Object.create(null);
        }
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
        for (const value of values) select.add(new Option(
            select === filters.status ? statusLabels[value] : value, value));
    }

    function setFilters() {
        const choices = {
            objective: [...rows.values()].map(row => row.objective_id),
            domain: [...rows.values()].flatMap(row => row.domain_ids),
            status: statuses,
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

    function questionText(row, records) {
        return row.kind === "SQ" ? records?.question?.question :
            records?.instances.find(item => item.instance?.id === row.id)?.instance?.question;
    }

    function updateQueue() {
        const [objective, domain, status, finding] = Object.values(filters).map(input => input.value);
        const list = get("queue");
        list.replaceChildren();
        const matching = [...rows.values()].filter(row => {
            const rules = findings(row.id).map(item => item.rule ?? item.code);
            return row.kind === queueType && (!objective || row.objective_id === objective)
                && (!domain || row.domain_ids.includes(domain)) && (!status || row.review_status === status)
                && (!finding || (finding === "@none" ? !rules.length : rules.includes(finding)));
        });
        for (const row of matching) {
            const item = element("li");
            const anchor = link(row.id, "#review-" + row.id);
            if (active === row.id) anchor.setAttribute("aria-current", "true");
            item.append(anchor, " · " + statusLabels[row.review_status]);
            const question = row.question_preview ?? questionText(row, packet.packets[row.id]?.catalog_records);
            if (nonempty(question)) {
                const preview = element("span", question.length >= 160 ? question.slice(0, 157) + "…" : question);
                preview.className = "review-preview";
                item.append(preview);
            }
            list.append(item);
        }
        if (!list.childElementCount) list.append(element("li", message("review.no-matches")));
        const navigation = get("record-navigation");
        navigation.replaceChildren();
        if (!rows.has(active)) return;
        const back = element("button", message("review.return-to-list"));
        back.type = "button";
        back.addEventListener("click", () => {
            const target = list.querySelector('[aria-current="true"]') || list.querySelector("a") || list;
            target.focus();
        });
        navigation.append(back);
        const index = matching.findIndex(row => row.id === active);
        if (index < 0) return;
        for (const [offset, label] of [[-1, message("review.previous-record")], [1, message("review.next-record")]]) {
            const adjacent = matching[index + offset];
            if (adjacent) navigation.append(" ", link(label, "#review-" + adjacent.id));
        }
    }

    function updateProgress() {
        const decisions = [...drafts.values()];
        const progress = get("progress");
        progress.replaceChildren();
        for (const kind of kinds) {
            const records = [...rows.values()].filter(row => row.kind === kind);
            const summary = element("div");
            summary.append(element("strong", typeLabel(kind, records.length)));
            const report = element("div", message("review.saved-statuses"));
            for (const disposition of statuses) {
                const count = records.filter(row => row.review_status === disposition).length;
                const button = element("button", formatMessage("review.disposition-count", {
                    disposition: statusLabels[disposition], count,
                }));
                button.type = "button";
                button.addEventListener("click", () => {
                    queueType = kind;
                    queueTypes[kind].input.checked = true;
                    for (const filter of Object.values(filters)) filter.value = "";
                    filters.status.value = disposition;
                    updateQueue();
                    get("queue").focus();
                });
                report.append(" ", button);
            }
            const counts = new Map();
            for (const decision of decisions.filter(row => row.record_type === kind)) {
                if (decision.decision) counts.set(decision.decision, (counts.get(decision.decision) ?? 0) + 1);
            }
            const draftSummary = element("div", message("review.draft-statuses"));
            const totals = [...counts].map(([disposition, count]) =>
                formatMessage("review.disposition-count", {disposition, count}));
            draftSummary.append(element("small", totals.join(" · ") || message("review.no-dispositions")));
            summary.append(report, draftSummary);
            progress.append(summary);
        }
        get("unsaved").textContent = dirty ? message("review.unsaved") :
            decisions.length ? message("review.in-memory") : "";
        get("submit").disabled = !decisions.length;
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
        assert(row && canDraft(row) && draft.record_type === row.kind && (packet.session.reviewers.includes(draft.reviewer) ||
                (packet.chunks && typeof draft.reviewer === "string" && githubHandle.test(draft.reviewer))) &&
            typeof draft.date === "string" && (/^\d{4}-\d\d-\d\d$/.test(draft.date) || !draft.date) &&
            [...statuses, ""].includes(draft.decision) &&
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
            record_id: row.id, record_type: row.kind, reviewer: draft.reviewer,
            date: packet.chunks && !validDate(draft.date) ? today() : draft.date,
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
        if (rows.get(draft.record_id).review_status === "approved" && draft.decision !== "approved") {
            errors.set("decision", message("review.approval-protected"));
        }
        if (!validDate(draft.date)) {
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
        const more = element("details");
        more.className = "review-more-fields";
        more.append(element("summary", message("review.more-fields")));
        const additional = element("div");
        more.append(additional);
        const metadata = {
            reviewer: initial?.reviewer ?? packet.session.reviewers[0],
            date: initial?.date ?? today(),
        };
        if (!packet.chunks) {
            fields.reviewer = select(additional, "reviewer", packet.session.reviewers, metadata.reviewer, "reviewer", false);
            const date = element("input");
            date.type = "date";
            fields.date = field(additional, "date", date, metadata.date, "date");
        }
        form.append(element("h4", message("review.draft")), element("p", message("review.draft-help")));
        fields.decision = select(form, "decision", statuses, initial?.decision, "decision");
        for (const option of fields.decision.options) {
            if (!option.value) continue;
            option.textContent = statusLabels[option.value];
            option.disabled = row.review_status === "approved" && option.value !== "approved";
        }
        const descriptions = element("ul");
        descriptions.id = "review-help-decision";
        for (const disposition of statuses) {
            descriptions.append(element("li", dispositionHelp[disposition]));
        }

        for (const key of ["rationale", "evidence", "objections", "exclusions"]) {
            const required = ["rationale", "evidence"].includes(key);
            const container = required ? form : additional;
            fields[key] = area(container, key, initial?.[key], required ? key : undefined);
            if (fieldHelp[key]) {
                const help = element("p", fieldHelp[key]);
                help.id = "review-help-" + key;
                fields[key].setAttribute("aria-describedby", help.id);
                container.append(help);
            }
        }
        const guidance = element("details");
        guidance.append(element("summary", message("review.disposition-guide")), descriptions);
        if (row.review_status === "approved") {
            descriptions.append(element("li", message("review.approval-protected")));
        }
        form.append(guidance, more);
        const pairs = candidates(row).map(id => {
            const previous = initial?.equivalence.find(pair => pair.candidate_id === id);
            const details = element("details");
            details.append(element("summary", formatMessage("review.pair", {id})),
                element("p", message("review.pair-help")));
            details.open = Boolean(previous);
            const relation = select(details, "relation", relations, previous?.relation, id + ":relation");
            const rationale = area(details, "pairRationale", previous?.rationale, id + ":pairRationale");
            additional.append(details);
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
                const helpId = (fieldHelp[key] || key === "decision") ? "review-help-" + key : "";
                const description = [helpId, errors.has(key) ? error.id : ""].filter(Boolean).join(" ");
                if (description) control.setAttribute("aria-describedby", description);
                else control.removeAttribute("aria-describedby");
                if (errors.has(key)) control.setAttribute("aria-invalid", "true");
                else control.removeAttribute("aria-invalid");
            }
            if (reveal) {
                if ([...requiredFields].some(([key, field]) => errors.has(key) && more.contains(field.control))) more.open = true;
                for (const {id, details} of pairs) {
                    if (errors.has(id + ":relation") || errors.has(id + ":pairRationale")) details.open = true;
                }
            }
        }
        form.addEventListener("input", () => {
            const draft = {...metadata, ...Object.fromEntries(Object.entries(fields).map(([key, control]) => [key, control.value]))};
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

    function readOnly() {
        return packet.revision.status === "evidence-drift" ||
            (explorer.hosted_review && packet.revision.comparison_sha !== explorer.build_provenance?.sha);
    }

    function canDraft(row) {
        return !readOnly() &&
            (row.kind === "SQ" || packet.packets[row.id].catalog_records.instances
                .some(entry => entry.instance?.id === row.id && entry.execution?.status !== "withheld"));
    }

    function show(id) {
        const detail = get("detail");
        detail.replaceChildren();
        get("raw-sources").replaceChildren();
        const row = rows.get(id);
        if (!row) {
            detail.append(element("p", message("review.select-record")));
            return;
        }
        if (!Object.hasOwn(packet.packets, id)) {
            const current = packet;
            detail.append(element("p", message("review.loading-evidence")));
            loadEvidence(current, id).then(() => {
                if (packet === current && active === id) show(id);
            }).catch(error => {
                if (packet !== current || active !== id) return;
                const retry = element("button", message("review.retry-evidence"));
                retry.type = "button";
                retry.addEventListener("click", () => {
                    show(id);
                    detail.focus();
                });
                const status = element("p", error instanceof OversizedReview ?
                    message("review.packet-too-large") : message("review.chunk-error"));
                status.setAttribute("role", "status");
                detail.replaceChildren(status, retry);
            });
            return;
        }
        const {catalog_records: records, prior_decision: prior, sources} = packet.packets[id];
        const title = questionText(row, records);
        const heading = element("h3", title ?? message("review.missing"));
        heading.className = "review-question";
        const record = element("div");
        record.append(element("span", id), " · ", catalogLink(id));
        if (row.kind === "SQI") record.append(" · ", catalogLink(row.question_id));
        detail.append(heading, record, element("p", formatMessage("review.classification", {
            objective: row.objective_id, domains: row.domain_ids.join(", "), status: statusLabels[row.review_status],
        })));
        const body = element("div");
        body.className = "review-record-body";
        const evidence = element("div");
        evidence.className = "review-evidence";
        if (canDraft(row)) body.append(decisionForm(row));
        else if (!readOnly()) body.append(element("p", message("review.withheld")));
        body.append(evidence);
        detail.append(body);
        const rawSources = element("div");
        rawSources.append(element("h4", message("review.raw-sources")));
        const scope = packet.session.scope.include.find(item => item.id === id);
        const note = row.kind === "SQI" ? records.instances.find(item => item.instance?.id === id)?.instance?.binding_notes : records.question?.review_note;
        evidence.append(section(message("review.context"), {
            [message("review.rationale")]: scope?.rationale,
            [message("review.limitations")]: note,
            [message("review.prior")]: prior,
        }, true));
        evidence.append(section(message("review.vocabulary"), {
            [labels.objective]: records.objective, [labels.domain]: records.domains,
            [message("review.patterns")]: records.patterns,
        }));
        evidence.append(section(message("review.signature"), records.question?.signature, row.kind === "SQ"));
        for (const related of records.related_questions) {
            const relatedId = related.question?.id;
            const panel = section(formatMessage("review.related", {id: relatedId ?? ""}), related);
            if (/^SQ-\d+$/.test(relatedId)) panel.append(catalogLink(relatedId));
            evidence.append(panel);
        }
        for (const entry of records.instances) {
            const instanceId = entry.instance?.id ?? entry.id ?? id;
            const panel = section(formatMessage("review.instance", {
                id: instanceId, status: entry.execution?.status ?? message("review.missing"),
            }), {instance: entry.instance, evaluation: entry.evaluation, execution: entry.execution}, instanceId === id);
            if (packet.chunks && !readOnly() && packet.session.source_sha === explorer.build_provenance?.sha &&
                entry.execution?.status !== "withheld") appendCorpusLinks(panel, explorer, instanceId);
            if (instanceId !== id && /^SQI-\d+$/.test(instanceId)) {
                panel.append(catalogLink(instanceId));
                if (rows.has(instanceId)) {
                    panel.append(" · ", link(message("review.open-instance"), "#review-" + instanceId));
                }
            }
            renderQualifications(panel, entry.qualification);
            renderFrozenQualification(panel, entry.frozen_qualification);
            panel.append(sourceLinks({runner: entry.execution?.runner_source}));
            const links = sourceLinks(entry.sources);
            if (links.childElementCount) {
                if (packet.chunks) rawSources.append(element("p", instanceId), links);
                else panel.append(links);
            }
            evidence.append(panel);
        }
        evidence.append(section(message("review.findings"), findings(id)));
        (packet.chunks ? rawSources : evidence).append(sourceLinks(sources));
        if (packet.chunks) get("raw-sources").append(rawSources);
    }

    function route(fragment) {
        const id = fragment.startsWith("review-") ? fragment.slice("review-".length) : "";
        if (!packet) return undefined;
        const kind = rows.get(id)?.kind;
        const changed = active !== id;
        const switchType = kind && queueType !== kind;
        if (switchType) {
            queueType = kind;
            queueTypes[kind].input.checked = true;
        }
        active = id;
        if (changed || switchType) updateQueue();
        if (changed) show(id);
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

    for (const kind of kinds) {
        const label = element("label");
        const input = element("input");
        input.type = "radio";
        input.name = "review-queue-type";
        input.value = kind;
        const caption = element("span");
        label.append(input, caption);
        get("queue-types").append(label);
        queueTypes[kind] = {input, caption};
        input.addEventListener("change", () => {
            queueType = kind;
            updateQueue();
        });
    }

    async function openPacket(load, hosted) {
        const request = ++loadRequest;
        try {
            if (hosted) feedback(message("review.loading-index"));
            const data = await load();
            const nextRows = validatePacket(data, hosted);
            if (request !== loadRequest) return;
            if (dirty && !window.confirm(message("review.replace"))) {
                feedback(message("review.replace-canceled"));
                return;
            }
            packet = data;
            get("submit").hidden = !hosted || !privateIntake;
            rows = nextRows;
            const counts = {SQ: 0, SQI: 0};
            for (const row of rows.values()) counts[row.kind]++;
            queueType = counts.SQ ? "SQ" : "SQI";
            for (const [kind, {input, caption}] of Object.entries(queueTypes)) {
                input.checked = kind === queueType;
                caption.textContent = typeLabel(kind, counts[kind]);
            }
            drafts.clear();
            showValidation = false;
            validationSummary([]);
            dirty = false;
            active = undefined;
            setFilters();
            updateProgress();
            const {name, catalog_version, source_sha} = packet.session;
            get("session").textContent = name;
            get("source").replaceChildren(
                commitDisclosure(formatMessage("review.source", {version: catalog_version}), source_sha)
            );
            const drift = readOnly();
            get("revision").textContent = packet.revision.status === "evidence-drift" ? message("review.drift") :
                drift ? message("review.other-build") :
                formatMessage("review.revision", {status: packet.revision.status});
            get("import").disabled = drift;
            get("workspace").hidden = false;
            feedback(message("review.loaded"));
            route(location.hash.slice(1));
        } catch (error) {
            if (request !== loadRequest) return;
            feedback(error instanceof OversizedReview ? (get("hosted").hidden ?
                message("review.packet-too-large") : message("review.packet-too-large-hosted")) :
                hosted ? message("review.index-error") : message("review.packet-error"));
        }
    }

    get("packet").addEventListener("change", event => {
        const input = event.target;
        const file = input.files[0];
        input.value = "";
        if (file) void openPacket(() => read(file), false);
    });

    const hosted = get("hosted");
    hosted.hidden = !explorer.hosted_review || !window.isSecureContext || location.protocol === "file:";
    get("hosted-help").hidden = hosted.hidden;
    get("local-help").hidden = !hosted.hidden;
    if (!hosted.hidden) {
        const debug = get("debug");
        debug.hidden = false;
        debug.append(get("manual-controls"), get("raw-sources"));
    }
    hosted.addEventListener("click", () => openPacket(() => fetchReview("index.json"), true));

    const privateIntake = explorer.review_intake_repo;
    get("submit-selection").textContent = message("review.submit-selection-private");
    const dialog = get("submit-dialog");
    const confirmSubmission = get("submit-confirm");
    const submissionStatus = get("submit-feedback");

    get("submit").addEventListener("click", () => {
        const list = get("submit-records");
        list.replaceChildren();
        for (const id of [...drafts.keys()].sort()) {
            const label = element("label");
            const input = element("input");
            input.type = "checkbox";
            input.value = id;
            input.checked = true;
            label.append(input, " " + id + " · " + (drafts.get(id).decision || message("review.missing")));
            const item = element("li");
            item.append(label);
            list.append(item);
        }
        submissionStatus.replaceChildren();
        dialog.showModal();
    });

    confirmSubmission.addEventListener("click", () => {
        const ids = [...get("submit-records").querySelectorAll("input:checked")].map(input => input.value);
        if (!ids.length) {
            submissionStatus.textContent = message("review.submit-select");
            return;
        }
        const decisions = ids.map(id => normalizeDraft(drafts.get(id)));
        showValidation = true;
        if (!validationSummary(decisions)) {
            dialog.close();
            show(active);
            feedback(message("review.submit-fields"));
            get("validation-summary").focus();
            return;
        }
        const {source_sha, catalog_version} = identity();
        const payload = JSON.stringify({source_sha, catalog_version, scope_ids: ids, decisions});
        const url = new URL("https://github.com/" + privateIntake + "/issues/new");
        url.searchParams.set("template", "moderator-review.yml");
        url.searchParams.set("title", "[Scientific review] " + ids.slice(0, 3).join(", ") +
            (ids.length > 3 ? " and more" : ""));
        url.searchParams.set("review-decisions", payload);
        // Bound the encoded URL to leave room for GitHub's sign-in redirect.
        if (url.href.length > 6000) {
            submissionStatus.textContent = message("review.submit-too-large");
            return;
        }
        const issueLink = link(message("review.submit-issue"), url.href);
        issueLink.target = "_blank";
        issueLink.rel = "noopener noreferrer";
        const next = message("review.submit-next-private");
        submissionStatus.replaceChildren(document.createTextNode(next + " "), issueLink);
        issueLink.click();
    });

    get("import").addEventListener("change", async event => {
        const input = event.target;
        const currentPacket = packet;
        try {
            const file = await read(input.files[0]);
            const data = file?.progress ?? file;
            assert(packet === currentPacket && !readOnly());
            const expected = identity();
            if (Object.entries(expected).some(([key, value]) => JSON.stringify(data?.[key]) !== JSON.stringify(value))) {
                feedback(message("review.mismatch"));
                return;
            }
            assert(Array.isArray(data.decisions) && data.decisions.length <= rows.size);
            const imported = new Map();
            for (const dataRow of data.decisions) {
                assert(rows.has(dataRow.record_id) && !imported.has(dataRow.record_id));
                if (currentPacket.chunks) await loadEvidence(currentPacket, dataRow.record_id);
                assert(packet === currentPacket);
                const draft = normalizeDraft(dataRow);
                imported.set(draft.record_id, draft);
            }
            for (const [id, draft] of imported) {
                assert(!drafts.has(id) ||
                    JSON.stringify(normalizeDraft(drafts.get(id))) === JSON.stringify(draft));
            }
            for (const [id, draft] of imported) drafts.set(id, draft);
            if (imported.size) dirty = true;
            updateProgress();
            show(active);
            if (showValidation) validationSummary([...drafts.values()]);
            feedback(message("review.imported"));
        } catch (error) {
            if (packet === currentPacket) feedback(error instanceof OversizedReview ?
                message("review.draft-too-large") : message("review.import-error"));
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
            if (file.size > maxBytes) throw new OversizedReview();
            bounded(progressOnly ? {progress: data} : data);
            const url = URL.createObjectURL(file);
            const anchor = link("", url);
            anchor.download = progressOnly ? "scientific-review-progress.json" : "scientific-review-draft.json";
            // The explorer router handles fragment links only.
            anchor.click();
            setTimeout(() => URL.revokeObjectURL(url), 1000);
            dirty = false;
            updateProgress();
            feedback(progressOnly ? message("review.saved") : message("review.exported"));
        } catch (error) {
            feedback(error instanceof OversizedReview ? message("review.draft-too-large") : message("review.export-error"));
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
