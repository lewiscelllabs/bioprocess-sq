"use strict";

// Static replay of actual build-time results, never execution in the browser.
// Local rebuild executes a synthetic request through the unchanged Python route.
function mountScientificReuse(model, instance, elements) {
    const host = document.getElementById("scientific-reuse");
    const C = MiaybeCapture;
    const node = (tag, text, parent) => {
        const e = document.createElement(tag);
        if (text !== null) e.textContent = text;
        parent.append(e);
        return e;
    };
    const button = (text, p, action) => {
        const e = node("button", text, p); e.type = "button"; e.addEventListener("click", action); return e;
    };
    const label = (text,p,tag) => {
        const l = node("label",text,p); const e = node(tag,null,l); e.setAttribute("aria-label",text); return e;
    };
    const details = (title,p,open=false) => {
        const d = node("details",null,p); node("summary",title,d); d.open = open; return d;
    };
    const table = (p, heads, rows) => {
        const wrap = node("div",null,p); wrap.className = "capture-table-wrap"; wrap.tabIndex=0;
        wrap.setAttribute("role","region"); wrap.setAttribute("aria-label",message("capture.scroll-table"));
        const t = node("table",null,wrap), h = node("tr",null,node("thead",null,t));
        heads.forEach(x => node("th",x,h).scope = "col");
        const b = node("tbody",null,t);
        rows.forEach(values => {
            const tr = node("tr",null,b);
            values.forEach(v => node("td",v === null || v === undefined ? "—" : String(v),tr));
        });
        return b;
    };
    const showJSON = (title, p, value) => {
        const d = details(title,p); const pre = node("pre",JSON.stringify(value,null,2),d);
        pre.style.whiteSpace = "pre-wrap"; pre.style.overflowWrap = "anywhere";
    };
    const guide = node("section",null,host); guide.className="reuse-guide";
    node("h3",message("reuse.workflow"),guide);
    const question = node("p",null,guide); question.className="reuse-question";
    const questionLink=node("a",instance.id,question); questionLink.href="#"+instance.id;
    node("strong"," — "+instance.question,question);
    node("p",message("reuse.estimand"),guide);
    node("p",message("reuse.boundary"),guide);
    const stages = [
        [message("capture.capture"),message("reuse.capture-help")],
        [message("capture.harmonize"),message("reuse.harmonize-help")],
        [message("capture.validate"),message("reuse.validate-help")],
        [message("reuse.terroir-short"),message("reuse.terroir-help")],
        [message("reuse.answer-short"),message("reuse.answer-help")],
    ];
    const nav=node("nav",null,guide); nav.className="reuse-steps"; nav.setAttribute("aria-label",message("reuse.workflow"));
    const stepButtons=stages.map(([title],i)=>button((i+1)+". "+title,nav,()=>go(i)));
    const replayStatus=node("p",null,guide); replayStatus.id="reuse-evidence-status"; replayStatus.setAttribute("role","status");
    const sections=stages.map(([title,help])=>{
        const el=node("section",null,guide); el.className="reuse-stage";
        const heading=node("h4",title,el); heading.tabIndex=-1;
        node("p",help,el);
        return el;
    });
    const capture=sections[0];
    const picker = label(message("reuse.layout"),capture,"select");
    const layoutNames={"sqi-0001-long":message("reuse.long-layout"),"sqi-0001-wide":message("reuse.wide-layout")};
    for (const id of Object.keys(model.mappings)) {
        const o = node("option",layoutNames[id],picker); o.value=id;
    }
    const actions = node("div",null,capture); actions.className="reuse-actions";
    const file = label(message("reuse.csv"),capture,"input"); file.type="file"; file.accept=".csv,text/csv";
    const metadataArea = node("div",null,capture);
    const original = node("div",null,capture);
    const status = node("p",null,guide); status.setAttribute("role","status"); status.id="reuse-status";
    guide.insertBefore(status,sections[0]);
    const results = sections.slice(1).map(section=>node("div",null,section));
    results[3].id="reuse-results";
    const footer=node("div",null,guide); footer.className="reuse-actions reuse-footer";
    let active=0;
    const back=button(message("reuse.back"),footer,()=>go(active-1));
    const next=button(message("reuse.next"),footer,()=>go(active+1));
    button(message("reuse.reset"),footer,()=>{load(model.examples[0].input);go(0);});
    const advanced=details(message("reuse.advanced"),guide);
    let current, raw, metadata, local = model.local, importRevision=0;
    function go(i, focus=true) {
        active=i;
        sections.forEach((section,j)=>{section.hidden=j!==i;});
        stepButtons.forEach((b,j)=>{if(i===j)b.setAttribute("aria-current","step");else b.removeAttribute("aria-current");});
        back.disabled=i===0; next.disabled=i===sections.length-1;
        if(focus)sections[i].querySelector("h4").focus();
    }
    const fieldNames={
        study_id:message("capture.study"), unit_kind:message("reuse.unit-kind"),
        linkage:message("reuse.linkage"), quantity_kind:message("reuse.quantity-kind"),
        basis:message("capture.basis"), native_unit:message("capture.unit"),
        time_scale:message("capture.time-unit"), time_kind:message("reuse.time-kind"),
        clock_origin:message("capture.origin"),
    };
    const columnName=(key)=>{
        const m=model.mappings[current].dictionary;
        if(key==="vessel")return message("reuse.vessel");
        if(key==="day")return message("reuse.elapsed-days");
        if(key==="vcd")return message("reuse.vcd")+" ("+m.native_unit+")";
        return key.slice(1)+" h ("+m.native_unit+")";
    };
    const elementNames=Object.fromEntries(elements.map(e=>[e.id,e.label]));
    const stateNames={"applicable":message("reuse.applicable"),"not-applicable":message("capture.not-applicable"),
        "candidate-satisfied":message("reuse.satisfied"),"unresolved-value":message("capture.unresolved-value"),
        "unresolved-applicability":message("capture.unresolved-applicability")};
    const pathways={existing:message("reuse.existing"),automatic:message("reuse.automatic"),
        derived:message("reuse.derived"),external:message("reuse.external"),manual:message("reuse.manual-path")};
    const encode = t => [t.headers,...t.rows].map(row => row.map(v => '"' + String(v).replaceAll('"','""') + '"').join(",")).join("\n") + "\n";
    function request() {
        return {contract_version:"0.1.0",sqi:"SQI-0001",source:{mapping_id:current,csv:raw,metadata:{...metadata}}};
    }
    // Exact source bytes and declarations only. A manual edit is never verified
    // by a browser formula or by a result from a different submission.
    function same(a,b) {
        if (a.source.mapping_id !== b.source.mapping_id || a.source.csv !== b.source.csv) return false;
        const x=a.source.metadata,y=b.source.metadata;
        return Object.keys(x).length===Object.keys(y).length && Object.keys(x).every(k=>x[k]===y[k]);
    }
    function metadataFields() {
        metadataArea.replaceChildren();
        const m = model.mappings[current].dictionary;
        const choice = label(message("reuse.declaration"),metadataArea,"select");
        for (const [k,v] of [["dict",message("reuse.dictionary")],["manual",message("reuse.manual-context")],["unknown",message("reuse.unknown")]]) {
            const o=node("option",v,choice);o.value=k;
        }
        choice.value = metadata.dictionary_id ? "dict" : Object.keys(metadata).length ? "manual" : "unknown";
        choice.addEventListener("change",()=>{
            metadata = choice.value==="dict" ? {dictionary_id:m.id} : choice.value==="manual" ?
                Object.fromEntries(Object.keys(m).filter(k=>k!=="id").map(k=>[k,""])) : {};
            metadataFields(); update();
        });
        if (choice.value==="dict") {
            node("p",message("reuse.dictionary-help"),metadataArea);
            const d=details(message("reuse.mapping"),metadataArea);
            table(d,[message("reuse.element"),message("reuse.detail")],Object.entries(m).filter(([k])=>k!=="id").map(([k,v])=>[fieldNames[k],v]));
            showJSON(message("reuse.provenance"),d,m);
        }
        if (choice.value==="unknown")node("p",message("reuse.metadata-gap"),metadataArea);
        if (choice.value==="manual") {
            const grid=node("div",null,metadataArea);grid.className="capture-grid";
            for (const [key,value] of Object.entries(m)) {
                if(key==="id")continue;
                const input=label(fieldNames[key],grid,"input"); input.value=metadata[key]??"";input.placeholder=value;
                input.addEventListener("input",()=>{metadata[key]=input.value;update();});
            }
        }
    }
    function load(payload) {
        importRevision++;
        current=payload.source.mapping_id; picker.value=current;raw=payload.source.csv;metadata={...payload.source.metadata};
        file.value=""; metadataFields(); drawOriginal(); update();
    }
    function example() {return model.examples.find(e=>e.input.source.mapping_id===current);}
    function drawOriginal() {
        original.replaceChildren();
        node("h4",message("reuse.source"),original);
        node("p",message("reuse.measurements-help"),original);
        const grid=node("div",null,original);
        const csv=details(message("reuse.source-csv"),original);
        const area=label(message("reuse.source-csv"),csv,"textarea");area.rows=5;area.value=raw;
        function drawGrid() {
            grid.replaceChildren();
            let parsed;
            try {
                parsed=C.parseCSV(raw);
                if(JSON.stringify(parsed.headers)!==JSON.stringify(model.mappings[current].columns))throw Error("headers");
            } catch (_) {node("p",message("reuse.invalid"),grid);csv.open=true;return;}
            const body=table(grid,parsed.headers.map(columnName),[]);
            parsed.rows.forEach((row,i)=>{
                const tr=node("tr",null,body);
                row.forEach((v,j)=>{
                    const td=node("td",null,tr), input=node("input",null,td);
                    input.setAttribute("aria-label",columnName(parsed.headers[j])+" "+(i+1)); input.value=v;
                    input.addEventListener("input",()=>{row[j]=input.value;raw=encode(parsed);area.value=raw;update();});
                });
            });
        }
        area.addEventListener("input",()=>{raw=area.value;drawGrid();update();});
        drawGrid();
    }
    function renderResult(e,isLocal) {
        const r=e.result;
        const [harmonized,validation,canonical,answer]=results;
        replayStatus.textContent=isLocal ? message("reuse.local-result") : message("reuse.replay");
        node("p", r.sqi + " · " + r.status + " · " + r.verification.status,validation);
        const mapping=details(message("reuse.mapping"),harmonized);
        showJSON(message("reuse.provenance"),mapping,{mapping:r.mapping,versions:r.versions,input_sha256:e.sha256??null});
        if(r.canonical?.length) {
            table(harmonized,[message("reuse.original-time"),message("reuse.original-value"),message("reuse.elapsed-hours"),message("reuse.canonical-value")],
                r.canonical.map(c=>[c.original_time+" "+c.original_time_scale,c.source_lexeme == null ? null : c.source_lexeme+" "+c.original_unit,
                    c.normalized_us/3600000000,c.canonical_numeric]));
        } else node("p",message("reuse.not-reached"),harmonized);
        node("h5",message("reuse.validation"),validation);
        table(validation,[message("reuse.pathway"),message("reuse.count")],
            Object.entries(r.validation.pathway_counts).map(([k,v])=>[pathways[k],v]));
        node("p",message("reuse.pathway-help"),validation);
        if(r.validation.gaps.length) {
            node("h5",message("reuse.gap"),validation);
            table(validation,[message("reuse.gap"),message("reuse.state"),message("reuse.detail")],
              r.validation.gaps.map(g=>[g.code,g.classification,g.detail]));
        } else node("p",message("reuse.no-gaps"),validation);
        node("p",formatMessage("reuse.applicability-summary",{
            applicable:r.validation.applicability.filter(a=>a.disposition==="applicable").length,
            notApplicable:r.validation.applicability.filter(a=>a.disposition==="not-applicable").length,
            unknown:r.validation.applicability.filter(a=>!["applicable","not-applicable"].includes(a.disposition)).length,
        }),validation);
        const claims=details(message("reuse.claims"),validation);
        table(claims,[message("reuse.element"),message("reuse.applicability"),message("reuse.state")],
            r.validation.applicability.map(a=>[elementNames[a.proposal_id],a.flag?message("reuse.conditional"):message("reuse.required"),stateNames[a.disposition]??a.disposition]));
        table(claims,[message("reuse.element"),message("reuse.state"),message("reuse.pathway")],
              r.validation.claims.map(c=>[elementNames[c.claim.proposal_id],stateNames[c.disposition]??c.disposition,pathways[c.claim.pathway]]));
        showJSON(message("reuse.provenance"),claims,r.validation);
        node("p",message("reuse.query"),canonical);
        if(r.canonical?.length) {
            table(canonical,[message("reuse.vessel"),message("reuse.sample"),message("reuse.assay"),message("reuse.observation"),message("reuse.version")],
                r.canonical.map(c=>[c.unit_id,c.sample_id,c.assay_id,c.observation_id,c.version_id]));
            showJSON(message("reuse.records"),canonical,r.canonical);
        } else node("p",message("reuse.not-reached"),canonical);
        const queryDetails=details(message("reuse.sql"),canonical);
        node("a",message("reuse.sql-source"),queryDetails).href="https://github.com/lewiscelllabs/bioprocess-sq/blob/3623186714e459ae81c46e3ea2068ff9c6080ab9/scripts/run_miaybe_demo.py#L368-L383";
        node("h5",message("reuse.answer"),answer);
        if(r.result) {
            const output=node("strong",Object.values(r.result.values).join(", ")+" "+r.result.unit,answer);output.className="reuse-answer";
            const values=r.canonical.filter(c=>Number.isFinite(c.canonical_numeric));
            const max=Math.max(...values.map(c=>c.canonical_numeric),1);
            const profile=table(answer,[message("reuse.elapsed-hours"),message("reuse.canonical-value"),message("reuse.profile")],[]);
            values.forEach(c=>{
                const row=node("tr",null,profile);
                node("td",String(c.normalized_us/3600000000),row);
                node("td",String(c.canonical_numeric),row);
                const meter=node("meter",null,node("td",null,row));meter.min=0;meter.max=max;meter.value=c.canonical_numeric;
                meter.setAttribute("aria-label",String(c.canonical_numeric)+" cell/L");
            });
        } else node("p",message("reuse.no-answer"),answer);
        node("p",message("reuse.comparison")+" "+r.verification.status,answer);
        if(r.verification.status==="matched")node("p",message("reuse.matched-help"),answer);
        showJSON(message("reuse.comparison"),answer,r.verification);
    }
    function update() {
        results.forEach(el=>el.replaceChildren());
        replayStatus.textContent=message("reuse.preview-only");
        const payload=request();
        let parsed;
        try {
            if(new TextEncoder().encode(raw).length>128000)throw Error("size");
            parsed=C.parseCSV(raw);
            if(JSON.stringify(parsed.headers)!==JSON.stringify(model.mappings[current].columns))throw Error("headers");
            const long = model.mappings[current].columns.length===3;
            const cells=parsed.rows.flatMap(row=>long?[row[2]]:row.slice(1));
            const missing=cells.filter(x=>!x.trim()).length;
            const invalid=cells.filter(x=>x.trim() && (!Number.isFinite(Number(x)) || Number(x)<0)).length;
            const keys=parsed.rows.map(row=>long?row[0]+"/"+row[1]:row[0]);
            const gridOK=long?parsed.rows.length===6 && parsed.rows.every(row=>row[0]==="R01" && /^[0-5]$/.test(row[1])) &&
                new Set(keys).size===6:parsed.rows.length===1 && parsed.rows[0][0]==="R01";
            status.textContent=formatMessage("reuse.preview",{rows:parsed.rows.length,missing,invalid})+" "+
                (gridOK?message("reuse.grid-ok"):message("reuse.grid-missing"));
        } catch(_) {status.textContent=message("reuse.invalid");}
        if(local && same(payload,local.input))renderResult(local,true);
        else {
            const e=model.examples.find(x=>same(payload,x.input));
            if(e)renderResult(e,false);
            else {
                results.forEach(el=>node("p",message("reuse.pending"),el));
                const missing=Object.keys(model.mappings[current].dictionary).filter(k=>k!=="id"&&!metadata[k]?.trim());
                if(!metadata.dictionary_id && missing.length)node("p",message("reuse.metadata-gap")+" "+missing.map(k=>fieldNames[k]).join(", "),results[1]);
            }
        }
    }
    picker.addEventListener("change",()=>{current=picker.value;load(example().input);});
    button(message("reuse.load"),actions,()=>load(example().input));
    button(message("reuse.manual"),actions,()=>{
        const m=model.mappings[current];file.value="";importRevision++;
        const rows=m.columns.length===3 ? Array.from({length:6},(_,i)=>["R01",String(i),""]) : [["R01",...m.columns.slice(1).map(()=>"")]];
        raw=encode({headers:m.columns,rows});metadata={};metadataFields();drawOriginal();update();
    });
    button(message("reuse.export"),advanced,()=>{
        if(new TextEncoder().encode(raw).length>128000){status.textContent=message("reuse.invalid");return;}
        const href=URL.createObjectURL(new Blob([JSON.stringify(request(),null,2)],{type:"application/json"}));
        const a=document.createElement("a");a.href=href;a.download="miaybe-input.json";a.click();setTimeout(()=>URL.revokeObjectURL(href),0);
    });
    file.addEventListener("change",async()=>{
        if(!file.files.length)return;
        const selected=file.files[0], revision=++importRevision;
        raw="";metadata={};metadataFields();drawOriginal();update();
        if(selected.size>128000)return;
        let content;
        try {content=await selected.text();} catch (_) {return;}
        if(revision!==importRevision)return;
        raw=content;metadata={};metadataFields();drawOriginal();update();
    });
    node("p",message("reuse.local-help"),advanced);
    node("code","python scripts/generate_catalog_explorer.py --lexical-only --miaybe-input /path/to/miaybe-input.json --output /tmp/miaybe-result.html",advanced);
    node("p",message("reuse.portfolio-local"),advanced);
    node("code","python scripts/run_miaybe_portfolio.py --input /path/to/registered-input.json",advanced);
    load(local?.input??model.examples[0].input);
    go(0,false);

    const cv=model.coverage, s=cv.summary;
    const overview=node("section",null,host); overview.className="reuse-overview";
    node("h3",message("reuse.coverage-summary"),overview);
    node("p",message("reuse.coverage-summary-help"),overview);
    const cards=node("div",null,overview); cards.className="cards reuse-cards";
    const elbow=cv.portfolios.find(p=>p.role_count===7);
    const metric=(title,count,total,desc)=>{
        const card=node("div",null,cards); node("h4",title,card);
        node("strong",fraction(count,total),card);
        const bar=node("progress",null,card);bar.max=total;bar.value=count;bar.setAttribute("aria-label",title);
        node("p",desc,card);
    };
    metric(message("reuse.projected-summary"),elbow.projection.any_sq,s.sq,message("reuse.projected-note"));
    metric(message("reuse.recovered-summary"),s.matched,s.attempted,message("reuse.recovered-note"));
    metric(message("reuse.abstained-summary"),s.abstained,s.attempted,message("reuse.abstained-note"));
    metric(message("reuse.untested-summary"),s.untested,s.sqi,message("reuse.untested-note"));
    const coverage=details(message("reuse.coverage"),overview);
    node("p",message("reuse.coverage-help"),coverage);
    node("a",message("reuse.handoff"),coverage).href="https://github.com/lewiscelllabs/bioprocess-sq/blob/3623186714e459ae81c46e3ea2068ff9c6080ab9/docs/scientific-reuse-handoff.md";
    table(coverage,[message("reuse.metric"),message("reuse.count")],Object.entries(s));
    node("p",message("reuse.elbow"),coverage);
    table(coverage,[message("reuse.portfolio"),message("reuse.role-count"),message("reuse.burden"),message("reuse.projected-any"),
        message("reuse.projected-all"),message("reuse.projected-sqi"),message("reuse.overlap"),message("reuse.contained")],
        cv.portfolios.map(p=>[p.portfolio,p.role_count,p.burden,p.projection.any_sq,p.projection.all_catalog_sq,p.projection.sqis,
            p.projected_and_matched,p.matched_with_observed_used_roles_contained]));
    const observed=details(message("reuse.observed"),coverage);
    node("p",message("reuse.observed-help"),observed);
    table(observed,[message("reuse.pathway"),message("reuse.count")],Object.entries(cv.pathway_occurrences));
    showJSON(message("reuse.roles"),observed,cv.per_role);
    showJSON(message("reuse.gap"),observed,cv.gap_sqi_counts);
    showJSON(message("reuse.controls"),observed,cv.controls);
    showJSON(message("reuse.structural"),observed,cv.structural_roles);
    showJSON(message("reuse.views"),observed,cv.biological);
    showJSON(message("reuse.provenance"),coverage,{commit:cv.accepted_commit,pins:cv.pins});
    const filter=label(message("reuse.search"),coverage,"input");
    const list=node("div",null,coverage);
    const render=()=>{
        list.replaceChildren();
        const term=filter.value.trim().toUpperCase();
        for (const q of cv.questions) {
            const qt=q.id.includes(term);
            const children=q.instances.filter(i=>qt || i.id.includes(term) || i.recovery.toUpperCase().includes(term));
            if(!children.length)continue;
            const qd=details(q.id+" · "+q.instances.filter(i=>i.recovery==="matched").length+"/"+q.instances.length, list);
            const a=node("a",q.id,qd);a.href="#"+q.id;
            const body=table(qd,["SQI","EVAL",message("reuse.projected-7"),message("reuse.projected-11"),
                message("reuse.structural"),message("reuse.dataset"),message("reuse.eligibility"),message("reuse.terroir"),message("reuse.recovery")],[]);
            for(const i of children) {
                const tr=node("tr",null,body);
                for(const [id,link] of [[i.id,"#"+i.id],[i.evaluation,"#benchmark-"+i.evaluation]]) {
                    const a=node("a",id,node("td",null,tr));a.href=link;
                }
                [i.projected[3],i.projected[7],i.design,i.public_dataset,i.submitted,i.terroir,i.recovery].forEach(v=>node("td",String(v),tr));
                if(i.evidence){const row=node("tr",null,body),cell=node("td",null,row);cell.colSpan=9;
                    showJSON(message("reuse.evidence")+" "+i.id,cell,i.evidence);}
            }
        }
    };
    filter.addEventListener("input",render);render();
}
