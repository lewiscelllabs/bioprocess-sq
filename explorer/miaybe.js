"use strict";

// The capture draft is an analyst-side handoff, not an execution result.
// No network, persistence, reference answers or scientific evaluator.
const MiaybeCapture = (() => {
    const columns = ["observation", "vessel", "sample", "assay", "elapsed", "value"];
    const nonmanual = ["existing", "automatic", "derived", "external"];
    const limit = 200;

    // Small ordinary CSVs: UTF-8 BOM, CRLF, quoted commas/newlines and doubled quotes.
    // Reject malformed input rather than silently realigning cells.
    function parseCSV(input) {
        if (input.length > 128000) throw new Error("size");
        const rows = [];
        let row = [], field = "", quoted = false, closed = false;
        input = input.replace(/^\uFEFF/, "").replace(/\r\n/g, "\n").replace(/\r/g, "\n");
        function endField() { row.push(field); field = ""; closed = false; }
        function endRow() { endField(); rows.push(row); row = []; }
        for (let i = 0; i < input.length; i++) {
            const c = input[i];
            if (quoted) {
                if (c !== '"') field += c;
                else if (input[i + 1] === '"') { field += '"'; i++; }
                else { quoted = false; closed = true; }
            } else if (c === ",") endField();
            else if (c === "\n") endRow();
            else if (closed) throw new Error("quote");
            else if (c === '"') {
                if (field !== "") throw new Error("quote");
                quoted = true;
            } else field += c;
        }
        if (quoted) throw new Error("quote");
        if (field || row.length || closed) endRow();
        const headers = rows.shift();
        if (!headers?.length || headers.some(h => !h.trim()) ||
            new Set(headers).size !== headers.length || headers.length > 60) throw new Error("header");
        if (!rows.length || rows.length > limit || rows.some(r => r.length !== headers.length)) throw new Error("rows");
        return {headers, rows};
    }

    function numeric(value) {
        const source = String(value ?? "").trim();
        if (!source) return null;
        if (!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i.test(source)) return NaN;
        return Number.isFinite(Number(source)) ? Number(source) : NaN;
    }

    // Only the JSON Schema subset actually present in the pinned value schemas.
    // Unsupported schemas fail closed; backend JSON Schema validation remains required.
    function validValue(schema, value) {
        if (schema.enum) return schema.enum.includes(value);
        if (schema.oneOf) return schema.oneOf.filter(s => validValue(s, value)).length === 1;
        if (schema.type === "number") return Number.isFinite(value);
        if (schema.type === "string") {
            return typeof value === "string" && value.trim().length >= (schema.minLength ?? 0) &&
                (!schema.format || (schema.format === "date-time" &&
                    /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)$/i.test(value) &&
                    Number.isFinite(Date.parse(value))));
        }
        if (schema.type === "array") return Array.isArray(value) && value.length >= (schema.minItems ?? 0) &&
            value.every(item => validValue(schema.items, item));
        if (schema.type === "object") return !!value && typeof value === "object" && !Array.isArray(value) &&
            (schema.required ?? []).every(k => Object.hasOwn(value, k)) &&
            Object.entries(value).every(([k, v]) => Object.hasOwn(schema.properties, k) && validValue(schema.properties[k], v));
        return false;
    }

    function checkDefinitions(data, element, mode) {
        return {...data.checks, ...element.acceptance_checks, ...data.pathways[mode].checks};
    }

    function assess(data, claim) {
        const e = data.elements.find(e => e.id === claim.proposal_id);
        const flag = e?.required_when.flag;
        if (!e || claim.target.entity !== e.entity ||
            Object.keys(claim.context).join(",") !== (flag ?? "") ||
            (flag && ![true, false, null].includes(claim.context[flag])) ||
            ["study", "record", "record_version"].some(k => !String(claim.target[k] ?? "").trim())) return "invalid";
        if (claim.status === "provided") {
            if (!Object.hasOwn(data.pathways, claim.pathway)) return "invalid";
            if (!validValue(e.value_schema, claim.value) ||
                Object.keys(checkDefinitions(data, e, claim.pathway)).sort().join() !== Object.keys(claim.checks).sort().join() ||
                Object.values(claim.checks).some(c => c.state === "unresolved" ? !c.reason?.trim() :
                    !["supported", "contradicted"].includes(c.state) || !c.evidence_ref?.trim()) ||
                ["artifact", "revision", "record"].some(k => !claim.source[k]?.trim())) return "invalid";
            if (["automatic", "derived"].includes(claim.pathway) &&
                (!claim.transform?.id?.trim() || !claim.transform?.revision?.trim() || !claim.transform?.inputs?.length ||
                    claim.transform.inputs.some(r => ["artifact", "revision", "record"].some(k => !r[k]?.trim())))) return "invalid";
            if (claim.pathway === "manual" && (Object.keys(claim.alternatives ?? {}).sort().join() !== [...nonmanual].sort().join() ||
                Object.values(claim.alternatives).some(a => !a.reason?.trim() ||
                    (a.state !== "unresolved" && !a.evidence_ref?.trim())))) return "invalid";
        }
        if (flag && claim.context[flag] === null) return "unresolved-applicability";
        if (flag && claim.context[flag] === false) return "not-applicable";
        if (claim.status !== "provided") return "unresolved-value";
        const states = Object.values(claim.checks).map(c => c.state);
        if (states.includes("contradicted")) return "rejected-evidence";
        if (states.includes("unresolved")) return "unresolved-evidence";
        if (claim.pathway === "manual") {
            const states = Object.values(claim.alternatives).map(a => a.state);
            if (states.includes("available-qualified")) return "manual-fallback-unjustified";
            if (states.includes("unresolved")) return "unresolved-alternatives";
        }
        return "candidate-satisfied";
    }

    function preview(table, mapping) {
        const mapped = columns.map(k => mapping[k] ?? "");
        if (mapped.some(x => !x || !table.headers.includes(x)) || new Set(mapped).size !== columns.length)
            return {records: [], invalid: 0, missing: 0, mappingReady: false};
        const seen = new Set(), duplicates = new Set();
        const sampleParents = new Map(), assayParents = new Map();
        function bind(map, child, parent) {
            if (!map.has(child)) map.set(child, new Set());
            map.get(child).add(parent);
        }
        for (const row of table.rows) {
            const id = row[table.headers.indexOf(mapping.observation)];
            if (seen.has(id)) duplicates.add(id);
            seen.add(id);
            bind(sampleParents, row[table.headers.indexOf(mapping.sample)], row[table.headers.indexOf(mapping.vessel)]);
            bind(assayParents, row[table.headers.indexOf(mapping.assay)], row[table.headers.indexOf(mapping.sample)]);
        }
        const records = table.rows.map((row, i) => {
            const raw = Object.fromEntries(columns.map(k => [k, row[table.headers.indexOf(mapping[k])]]));
            const value = numeric(raw.value), elapsed = numeric(raw.elapsed);
            const issues = [];
            if (columns.slice(0, 4).some(k => !raw[k]?.trim()) || duplicates.has(raw.observation) ||
                sampleParents.get(raw.sample).size !== 1 || assayParents.get(raw.assay).size !== 1) issues.push("identity");
            if (value === null) issues.push("missing-measurement");
            else if (!Number.isFinite(value) || value < 0) issues.push("invalid-measurement");
            if (elapsed === null || !Number.isFinite(elapsed)) issues.push("time");
            return {row: i + 2, raw, value: Number.isFinite(value) ? value : null,
                elapsed: Number.isFinite(elapsed) ? elapsed : null, issues};
        });
        return {records, mappingReady: true,
            invalid: records.filter(r => r.issues.some(i => i !== "missing-measurement")).length,
            missing: records.filter(r => r.issues.includes("missing-measurement")).length};
    }

    function autoClaims(data, records, context, unresolvedReason, notApplicableReason = unresolvedReason) {
        const result = new Map();
        const byRole = role => data.elements.find(e => e.role === role);
        function add(role, record, value, row, applies = true) {
            if (!record || !context.study.trim() || !context.revision.trim()) return; // Never create an invented identity.
            const e = byRole(role), flag = e.required_when.flag;
            const id = e.id + ":" + record;
            const claim = {id, proposal_id: e.id,
                target: {study: context.study, entity: e.entity, record, record_version: context.revision},
                context: flag ? {[flag]: applies} : {}};
            if (value === null || !validValue(e.value_schema, value) ||
                !context.artifact.trim() || !context.revision.trim()) {
                Object.assign(claim, {status: applies === false ? "not-applicable" : "unknown",
                    reason: applies === false ? notApplicableReason : unresolvedReason});
            } else {
                const source = {artifact: context.artifact, revision: context.revision, record: "row:" + row + ";shared-context"};
                Object.assign(claim, {status: "provided", pathway: "automatic", value, source,
                    transform: {id: "explicit-column-capture", revision: "1", inputs: [source]},
                    checks: Object.fromEntries(Object.keys(checkDefinitions(data, e, "automatic"))
                        .map(k => [k, {state: "unresolved", reason: unresolvedReason}]))});
            }
            claim.expected = assess(data, claim);
            if (!result.has(id)) result.set(id, claim);
            else {
                const old = result.get(id);
                if (JSON.stringify(old.value) !== JSON.stringify(claim.value)) {
                    // Conflicting shared context remains unresolved, not last-writer-wins.
                    delete old.value; delete old.pathway; delete old.source; delete old.checks; delete old.transform;
                    Object.assign(old, {status: "unknown", reason: unresolvedReason, expected: "unresolved-value"});
                }
            }
        }
        for (const r of records) {
            if (r.issues.includes("identity")) continue;
            const {vessel, observation} = r.raw;
            add("unit-id", vessel, {namespace: context.study, id: vessel}, r.row);
            add("measurement-unit", observation, context.unit && context.quantity && context.basis ?
                {system: "local", code: context.unit, quantity_kind: context.quantity, basis: context.basis} : null, r.row);
            add("sample-time", observation, r.elapsed !== null && context.clock && context.timeUnit ?
                {elapsed: r.elapsed, unit: context.timeUnit, clock_id: context.clock} : null, r.row);
            add("release-time", observation, null, r.row, false); // SQI-0001 is retrospective.
            if (context.clock) {
                const clock = context.origin && context.scope ?
                    {clock_id: context.clock, event: context.origin, scope: context.scope,
                        ...(context.scope === "experimental-unit" ? {unit_ref: vessel} : {})} : null;
                add("time-origin", context.clock, clock, r.row);
            }
        }
        return [...result.values()];
    }

    return {columns, nonmanual, limit, parseCSV, validValue, preview, autoClaims, assess, checkDefinitions};
})();

if (typeof module !== "undefined") module.exports = MiaybeCapture;

function mountMiaybeCapture(data) {
    const panel = document.getElementById("miaybe-capture");
    if (!panel) return;
    const $ = id => document.getElementById(id);
    const sections = ["capture-input", "capture-harmonize", "capture-validation", "capture-terroir", "capture-answer"].map($);
    const buttons = [...$("capture-stages").querySelectorAll("button")];
    const C = MiaybeCapture;
    const def = data.claim_schema.$defs;
    const gapLabels = {
        "identity": message("capture.gap-identity"),
        "missing-measurement": message("capture.gap-missing"),
        "invalid-measurement": message("capture.gap-invalid"),
        "time": message("capture.gap-time"),
    };
    const statusLabels = {
        "candidate-satisfied": message("capture.candidate-satisfied"),
        "unresolved-applicability": message("capture.unresolved-applicability"),
        "unresolved-value": message("capture.unresolved-value"),
        "not-applicable": message("capture.not-applicable"),
        "unresolved-evidence": message("capture.unresolved-evidence"),
        "rejected-evidence": message("capture.rejected-evidence"),
        "manual-fallback-unjustified": message("capture.manual-fallback-unjustified"),
        "unresolved-alternatives": message("capture.unresolved-alternatives"),
        "invalid": message("capture.invalid"),
    };
    const roleLabel = e => e.id + " — " + e.label;
    let table = {headers: [...C.columns], rows: [C.columns.map(() => "")]};
    let mapping = Object.fromEntries(C.columns.map(k => [k, k]));
    let imported = false, claims = [], captured = null;
    const context = {study: "", artifact: "", revision: "", quantity: "", basis: "", unit: "",
        clock: "", origin: "", scope: "", timeUnit: ""};
    const native = data.context;
    function node(tag, text, parent) {
        const el = document.createElement(tag);
        if (text !== undefined) el.textContent = text;
        if (parent) parent.append(el);
        return el;
    }
    function labelControl(parent, label, tag, value, change, options, type) {
        const wrap = node("label", undefined, parent);
        node("span", label, wrap);
        const el = node(tag, undefined, wrap);
        // Preserve an exact accessible label even when option text is nested in the label.
        el.setAttribute("aria-label", label);
        if (tag === "select") {
            for (const option of options) {
                const o = node("option", Array.isArray(option) ? option[1] : option, el);
                o.value = Array.isArray(option) ? option[0] : option;
            }
        }
        if (type) { el.type = type; if (type === "number") el.step = "any"; }
        el.value = value ?? "";
        el.addEventListener(tag === "select" ? "change" : "input", () => change(el.value));
        return el;
    }
    function input(parent, label, value, change, type = "text") {
        return labelControl(parent, label, "input", value, change, null, type);
    }
    function select(parent, label, value, options, change) {
        return labelControl(parent, label, "select", value, change, options);
    }
    function button(parent, text, action) {
        const b = node("button", text, parent); b.type = "button"; b.addEventListener("click", action); return b;
    }
    function notice(text) { $("capture-notice").textContent = text; }
    function resetContext() {
        for (const key of Object.keys(context)) context[key] = "";
    }
    function dirty() {
        if (captured !== null) notice(message("capture.changed"));
        captured = null; claims = [];
    }
    function json(parent, value) {
        node("pre", JSON.stringify(value, null, 2), parent);
    }
    function tableView(parent, headers, rows) {
        const wrap = node("div", undefined, parent); wrap.className = "benchmark-table";
        wrap.tabIndex = 0; wrap.setAttribute("role", "region"); wrap.setAttribute("aria-label", message("capture.scroll-table"));
        const t = node("table", undefined, wrap), tr = node("tr", undefined, node("thead", undefined, t));
        headers.forEach(h => { const th = node("th", h, tr); th.scope = "col"; });
        const body = node("tbody", undefined, t);
        for (const row of rows) {
            const tr = node("tr", undefined, body);
            row.forEach(v => node("td", v, tr));
        }
        return body;
    }
    function knownTerm(parent, key, label, term) {
        // A known local term is a choice, not verified equivalence. Preserve any custom text.
        const values = [["", message("capture.choose")], [term, term], ["custom", message("capture.custom")]];
        const choice = context[key] === term ? term : context[key] ? "custom" : "";
        const box = node("div", undefined, parent);
        const x = select(box, label, choice, values, v => {
            context[key] = v === "custom" ? "" : v;
            extra.parentElement.hidden = v !== "custom";
            extra.value = "";
            dirty();
        });
        const extra = input(box, message("capture.custom-term") + " — " + label,
            choice === "custom" ? context[key] : "", v => {context[key] = v; dirty();});
        extra.parentElement.hidden = x.value !== "custom";
    }
    function loadSample() {
        // Illustrative UI-only dataset, independent of #284's eventual execution fixtures.
        table = {headers: ["record", "tank", "specimen", "assay_key", "hours", "density"],
            rows: native.grid_hours.map((h, i) => ["o" + i, "vessel-A", "s" + i, "a" + i,
                String(h), String([1, 2, 4, 6, 5, 3][i] * 1e9)])};
        mapping = Object.fromEntries(C.columns.map((k, i) => [k, table.headers[i]]));
        Object.assign(context, {study: "illustrative-SQI-0001", artifact: "ui-sample.csv", revision: "1",
            quantity: native.quantity, basis: native.measurement_basis, unit: native.source_unit,
            clock: "vessel-A-inoculation", origin: native.clock_origin, scope: "experimental-unit", timeUnit: "h"});
        imported = true; dirty(); drawInput(); notice(message("capture.sample-loaded"));
    }
    function drawInput() {
        const p = sections[0]; p.replaceChildren();
        node("h3", message("capture.source-title"), p);
        node("p", message("capture.source-help"), p);
        button(p, message("capture.load-sample"), loadSample);
        button(p, message("capture.manual-grid"), () => {
            table = {headers: [...C.columns], rows: [C.columns.map(() => "")]};
            mapping = Object.fromEntries(C.columns.map(k => [k, k]));
            imported = false; resetContext(); dirty(); drawInput();
        });
        const file = input(p, message("capture.csv"), "", () => {}, "file");
        file.accept = ".csv,text/csv";
        file.addEventListener("change", async () => {
            if (!file.files.length) return;
            try {
                if (file.files[0].size > 128000) throw new Error("size");
                const parsed = C.parseCSV(await file.files[0].text());
                table = parsed; imported = true; mapping = Object.fromEntries(C.columns.map(k => [k, ""]));
                resetContext(); context.artifact = file.files[0].name; dirty(); drawInput(); notice(message("capture.imported"));
            } catch (_) { notice(message("capture.bad-csv")); }
        });
        const fields = node("div", undefined, p); fields.className = "capture-grid";
        for (const [key, label] of [
            ["study", message("capture.study")], ["artifact", message("capture.artifact")], ["revision", message("capture.revision")],
            ["clock", message("capture.clock")], ["origin", message("capture.origin")]]) {
            input(fields, label, context[key], v => {context[key] = v; dirty();});
        }
        knownTerm(fields, "quantity", message("capture.quantity"), native.quantity);
        knownTerm(fields, "unit", message("capture.unit"), native.source_unit);
        knownTerm(fields, "basis", message("capture.basis"), native.measurement_basis);
        const clockRole = data.elements.find(e => e.role === "time-origin");
        const timeRole = data.elements.find(e => e.role === "sample-time");
        select(fields, message("capture.scope"), context.scope, [["", message("capture.choose")],
            ...clockRole.value_schema.properties.scope.enum], v => {context.scope = v; dirty();});
        select(fields, message("capture.time-unit"), context.timeUnit, [["", message("capture.choose")],
            ...timeRole.value_schema.oneOf.find(v => v.properties.unit).properties.unit.enum], v => {context.timeUnit = v; dirty();});
        node("p", message("capture.shared-context"), p);
        if (imported) {
            node("h3", message("capture.mapping"), p);
            const group = node("div", undefined, p); group.className = "capture-grid";
            for (const k of C.columns) select(group, k, mapping[k] ?? "", [["", message("capture.choose")], ...table.headers],
                v => {mapping[k] = v; dirty();});
            tableView(p, table.headers, table.rows);
        } else {
            node("h3", message("capture.measurements"), p);
            const body = tableView(p, [...C.columns, message("capture.row-action")], []);
            table.rows.forEach((row, i) => {
                const tr = node("tr", undefined, body);
                row.forEach((v, j) => input(node("td", undefined, tr), C.columns[j] + " " + (i + 1), v,
                    next => {row[j] = next; dirty();}, j >= 4 ? "number" : "text"));
                button(node("td", undefined, tr), message("capture.remove"), () => {table.rows.splice(i, 1); dirty(); drawInput();});
            });
            button(p, message("capture.add-row"), () => {
                if (table.rows.length >= C.limit) notice(message("capture.row-limit"));
                else {table.rows.push(C.columns.map(() => "")); dirty(); drawInput();}
            });
        }
        button(p, message("capture.preview"), () => {
            captured = C.preview(table, mapping);
            claims = C.autoClaims(data, captured.records, context, message("capture.pending-evidence"), message("capture.retrospective"));
            stage(1);
        });
    }

    // Schema-driven controls: objects, arrays, union alternatives, enum, number,
    // offset-bearing date-time and ordinary strings. Optional blank values omitted.
    function valueEditor(parent, schema, initial, name = "") {
        if (schema.oneOf) {
            let branch = Math.max(0, schema.oneOf.findIndex(s => C.validValue(s, initial)));
            let read;
            const box = node("div", undefined, parent);
            select(parent, message("capture.value-format"), String(branch),
                schema.oneOf.map((s, i) => [String(i), Object.keys(s.properties).join(" / ")]), v => {
                    branch = Number(v); mount(undefined);
                });
            function mount(v) { box.replaceChildren(); read = valueEditor(box, schema.oneOf[branch], v); }
            mount(initial);
            return () => read();
        }
        if (schema.type === "object") {
            const children = Object.entries(schema.properties).map(([k, v]) =>
                [k, valueEditor(parent, v, initial?.[k], k)]);
            return () => Object.fromEntries(children.map(([k, read]) => [k, read()])
                .filter(([k, v]) => v !== undefined || (schema.required ?? []).includes(k)));
        }
        if (schema.type === "array") {
            const box = node("div", undefined, parent), rows = [];
            function add(value) {
                const section = node("fieldset", undefined, box);
                const read = valueEditor(section, schema.items, value);
                rows.push({section, read});
                button(section, message("capture.remove"), () => {rows.splice(rows.findIndex(r => r.section === section), 1); section.remove();});
            }
            (initial ?? [{}]).forEach(add);
            button(parent, message("capture.add-item"), () => add({}));
            return () => rows.map(r => r.read());
        }
        let current = initial ?? "";
        if (schema.enum) select(parent, name, current, [["", message("capture.choose")], ...schema.enum], v => {current = v;});
        else {
            input(parent, name, current, v => {current = v;}, schema.type === "number" ? "number" : "text");
            if (schema.format === "date-time") node("small", message("capture.timestamp-help"), parent);
        }
        return () => current === "" ? undefined : schema.type === "number" ? Number(current) : current;
    }
    function editClaim(parent, existing) {
        const box = node("fieldset", undefined, parent);
        node("legend", message("capture.role-editor"), box);
        const previous = existing ?? {};
        let e = data.elements.find(r => r.id === previous.proposal_id) ?? data.elements[0];
        const form = node("div", undefined, box);
        // Move the role selector ahead of dynamic controls.
        const picker = select(box, message("capture.role"), e.id, data.elements.map(r => [r.id, roleLabel(r)]), v => {
            e = data.elements.find(r => r.id === v); draw({});
        });
        box.insertBefore(picker.parentElement, form);
        function draw(prior) {
            form.replaceChildren();
            node("p", e.definition, form); node("p", e.units_or_vocabulary, form);
            let record = prior.target?.record ?? "", version = prior.target?.record_version ?? context.revision;
            input(form, message("capture.target") + " (" + e.entity + ")", record, v => {record = v;});
            input(form, message("capture.record-version"), version, v => {version = v;});
            const flag = e.required_when.flag;
            let applies = flag ? prior.context?.[flag] ?? null : true;
            if (flag) select(form, message("capture.applies") + " — " + flag, String(applies),
                [["null", message("capture.unknown")], ["true", message("capture.yes")], ["false", message("capture.no")]], v => {
                    applies = v === "null" ? null : v === "true";
                    if (applies === false) status = "not-applicable";
                    else if (status === "not-applicable") status = "unknown";
                    statusControl.value = status; statusControl.disabled = applies === false; detail();
                });
            let status = prior.status ?? "unknown";
            let mode = prior.pathway ?? "manual", readValue, readSource, readChecks, readAlternatives, readTransform;
            let reason = prior.reason ?? "";
            const statusControl = select(form, message("capture.status"), status, def.claim.properties.status.enum, v => {status = v; detail();});
            statusControl.disabled = applies === false;
            const detailBox = node("div", undefined, form);
            function detail() {
                detailBox.replaceChildren();
                readValue = undefined;
                if (status !== "provided") {
                    input(detailBox, message("capture.reason"), reason, v => {reason = v;}); return;
                }
                select(detailBox, message("capture.pathway"), mode, def.claim.properties.pathway.enum, v => {mode = v; detail();});
                const evidenceBox = node("div", undefined, detailBox);
                function evidence() {
                    evidenceBox.replaceChildren();
                    readValue = valueEditor(evidenceBox, e.value_schema, prior.value);
                    const source = {...(prior.source ?? {artifact: context.artifact, revision: context.revision, record: ""})};
                    for (const key of Object.keys(def.source.properties)) input(evidenceBox, key, source[key], v => {source[key] = v;});
                    readSource = () => source;
                    if (["automatic", "derived"].includes(mode)) {
                        node("p", message("capture.transform-help"), evidenceBox);
                        const transform = def.claim.properties.transform;
                        const schema = {...transform, properties: {...transform.properties,
                            inputs: {...transform.properties.inputs, items: def.source}}};
                        readTransform = valueEditor(evidenceBox, schema, prior.transform);
                    }
                    const checks = {};
                    for (const [key, help] of Object.entries(C.checkDefinitions(data, e, mode))) {
                        const item = node("fieldset", undefined, evidenceBox); node("legend", key, item); node("small", help, item);
                        const before = prior.checks?.[key] ?? {state: "unresolved", reason: ""};
                        let state = before.state, ref = before.evidence_ref ?? before.reason ?? "";
                        select(item, message("capture.check-state"), state, ["unresolved", "supported", "contradicted"], v => {state = v;});
                        input(item, message("capture.check-ref"), ref, v => {ref = v;});
                        checks[key] = () => state === "unresolved" ? {state, reason: ref} : {state, evidence_ref: ref};
                    }
                    readChecks = () => Object.fromEntries(Object.entries(checks).map(([k, read]) => [k, read()]));
                }
                if (mode !== "manual") { evidence(); return; }
                const gate = node("fieldset", undefined, detailBox);
                detailBox.insertBefore(gate, evidenceBox);
                node("legend", message("capture.manual-help"), gate);
                const alternatives = {};
                function invalidate() { evidenceBox.replaceChildren(); readValue = undefined; }
                for (const key of C.nonmanual) {
                    const before = prior.alternatives?.[key] ?? {state: "unresolved", reason: ""};
                    let state = before.state, why = before.reason, ref = before.evidence_ref ?? "";
                    select(gate, key, state, def.alternative.properties.state.enum, v => {state = v; invalidate();});
                    input(gate, message("capture.reason") + " — " + key, why, v => {why = v; invalidate();});
                    input(gate, message("capture.check-ref") + " — " + key, ref, v => {ref = v; invalidate();});
                    alternatives[key] = () => ({state, reason: why, ...(state === "unresolved" ? {} : {evidence_ref: ref})});
                }
                readAlternatives = () => Object.fromEntries(Object.entries(alternatives).map(([k, read]) => [k, read()]));
                function justified() {
                    return Object.values(readAlternatives()).every(a =>
                        ["unavailable", "unqualified", "not-applicable"].includes(a.state) &&
                        a.reason.trim() && a.evidence_ref.trim());
                }
                button(gate, message("capture.review-alternatives"), () => {
                    if (justified()) evidence();
                    else notice(message("capture.fallback-blocked"));
                });
                if (justified()) evidence();
            }
            detail();
            button(form, message("capture.save-claim"), () => {
                const claim = {id: e.id + ":" + record, proposal_id: e.id,
                    target: {study: context.study, entity: e.entity, record, record_version: version},
                    context: flag ? {[flag]: applies} : {}, status};
                if (status !== "provided") Object.assign(claim, {reason});
                else {
                    if (!readValue) { notice(message("capture.fallback-blocked")); return; }
                    Object.assign(claim, {pathway: mode, value: readValue(), source: readSource(), checks: readChecks()});
                    if (["automatic", "derived"].includes(mode)) {
                        claim.transform = readTransform();
                    }
                    if (mode === "manual") claim.alternatives = readAlternatives();
                }
                const disposition = C.assess(data, claim);
                if (disposition === "invalid" || (status !== "provided" && !reason.trim()) ||
                    (status === "not-applicable" && applies !== false)) {
                    notice(message("capture.invalid-claim")); return;
                }
                // The schema uses expected for illustrative dispositions; export the preview,
                // never represent asserted evidence as independently checked.
                claim.expected = disposition;
                const i = claims.findIndex(c => c.id === claim.id);
                if (i >= 0) claims[i] = claim; else claims.push(claim);
                drawHarmonize(); notice(message("capture.saved"));
            });
        }
        draw(previous);
    }
    function drawHarmonize() {
        const p = sections[1]; p.replaceChildren(); node("h3", message("capture.mapping-preview"), p);
        if (!captured?.mappingReady) { node("p", message("capture.mapping-required"), p); return; }
        tableView(p, [...C.columns, message("capture.gaps")], captured.records.map(r =>
            [...C.columns.map(k => r.raw[k]), r.issues.map(i => gapLabels[i]).join(", ")]));
        node("h3", message("capture.roles"), p);
        const missing = Object.entries(context).filter(([, value]) => !value.trim()).map(([key]) => key);
        if (missing.length) node("p", message("capture.context-gaps") + " " + missing.join(", "), p);
        node("p", message("capture.role-help"), p);
        const rows = tableView(p, [message("capture.role"), message("capture.target"), message("capture.pathway"), message("capture.status"),
            message("capture.row-action")], claims.map(c => [roleLabel(data.elements.find(e => e.id === c.proposal_id)), c.target.record,
                c.pathway ?? "—", statusLabels[C.assess(data, c)]]));
        const editor = node("div", undefined, p);
        for (const [i, tr] of [...rows.rows].entries()) button(node("td", undefined, tr), message("capture.edit"), () => {
            editor.replaceChildren(); editClaim(editor, claims[i]); editor.querySelector("select").focus();
        });
        button(p, message("capture.add-claim"), () => {editor.replaceChildren(); editClaim(editor); editor.querySelector("select").focus();});
        const absent = data.elements.filter(e => !claims.some(c => c.proposal_id === e.id));
        node("p", message("capture.unreviewed") + " " + absent.map(roleLabel).join("; "), p);
    }
    function draft() {
        return {version: "0.1.0-capture-draft", sqi_id: data.route.sqi, specification_version: data.version,
            interface_version: data.interface_version, pins: data.pins, source: {kind: imported ? "csv" : "manual",
                headers: table.headers, rows: table.rows, mapping, context}, claims,
            reporting_preview: {mapping_ready: captured?.mappingReady ?? false,
                records: captured?.records ?? [], dispositions: claims.map(c => ({id: c.id, status: C.assess(data, c)}))},
            execution: null};
    }
    function drawValidation() {
        const p = sections[2]; p.replaceChildren(); node("h3", message("capture.validation-title"), p);
        node("p", message("capture.validation-help"), p);
        if (!captured?.mappingReady) { node("p", message("capture.mapping-required"), p); return; }
        const counts = {};
        for (const mode of Object.keys(data.pathways)) counts[mode] = claims.filter(c => c.pathway === mode).length;
        tableView(p, [message("capture.pathway"), message("capture.occurrences")], Object.entries(counts));
        node("p", formatMessage("capture.measurement-counts", {total: captured.records.length,
            missing: captured.missing, invalid: captured.invalid}), p);
        tableView(p, [message("capture.role"), message("capture.target"), message("capture.status")],
            claims.map(c => [c.proposal_id, c.target.record, statusLabels[C.assess(data, c)]]));
        node("p", message("capture.no-answer"), p);
        button(p, message("capture.export"), () => {
            const blob = new Blob([JSON.stringify(draft(), null, 2)], {type: "application/json"});
            const href = URL.createObjectURL(blob), link = node("a"); link.href = href; link.download = "miaybe-capture-draft.json";
            link.click(); setTimeout(() => URL.revokeObjectURL(href), 0);
        });
        const details = node("details", undefined, p); node("summary", message("capture.draft"), details); json(details, draft());
    }
    function drawTerroir() {
        const p = sections[3]; p.replaceChildren(); node("h3", message("capture.terroir"), p);
        node("p", message("capture.terroir-help") + " " + data.cdm_version, p);
        tableView(p, [message("capture.mapping-source"), message("capture.mapping-target"), message("capture.mapping-condition")],
            data.targets.map(r => [r.source, r.target, r.condition]));
        node("p", message("capture.not-executed"), p);
    }
    function drawAnswer() {
        const p = sections[4]; p.replaceChildren(); node("h3", data.route.sqi + " · " + data.route.evaluation, p);
        node("p", data.route.estimand, p);
        node("p", message("capture.not-executed"), p);
        node("p", message("capture.no-answer"), p);
    }
    function stage(i, focus = true) {
        [drawInput, drawHarmonize, drawValidation, drawTerroir, drawAnswer][i]();
        sections.forEach((s, j) => {s.hidden = i !== j; buttons[j].setAttribute("aria-current", i === j ? "step" : "false");});
        if (focus) {sections[i].tabIndex = -1; sections[i].focus();}
    }
    $("capture-version").textContent = data.version + " · " + data.interface_version + " · " + data.route.sqi;
    buttons.forEach((b, i) => b.addEventListener("click", () => stage(i)));
    stage(0, false);
}
