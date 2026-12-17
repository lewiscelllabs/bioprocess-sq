"use strict";

// Static replay of actual build-time results, never execution in the browser.
// Local rebuild executes a synthetic request through the unchanged Python route.
function mountScientificReuse(model) {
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
        const wrap = node("div",null,p); wrap.className = "capture-table-wrap"; wrap.style.overflowX = "auto"; wrap.style.maxWidth="100%"; wrap.tabIndex=0;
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
    const capture = details(message("reuse.workflow"),host,true);
    node("p",message("reuse.boundary"),capture);
    const picker = label(message("reuse.layout"),capture,"select");
    for (const [id,m] of Object.entries(model.mappings)) {
        const o = node("option",id + " (" + m.dictionary.native_unit + ", " + m.dictionary.time_scale + ")",picker); o.value=id;
    }
    const actions = node("div",null,capture); actions.className="capture-grid";
    const file = label(message("reuse.csv"),capture,"input"); file.type="file"; file.accept=".csv,text/csv";
    const controls = node("div",null,capture);
    const metadataArea = node("div",null,capture);
    const original = node("div",null,capture);
    const status = node("p",null,capture); status.setAttribute("role","status"); status.id="reuse-status";
    const results = node("div",null,capture); results.id="reuse-results";
    let current, raw, metadata, mode, local = model.local;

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
        if (choice.value==="dict") showJSON(message("reuse.mapping"),metadataArea,m);
        if (choice.value==="manual") {
            const grid=node("div",null,metadataArea);grid.className="capture-grid";
            for (const [key,value] of Object.entries(m)) {
                if(key==="id")continue;
                const input=label(key,grid,"input"); input.value=metadata[key]??"";input.placeholder=value;
                input.addEventListener("input",()=>{metadata[key]=input.value;update();});
            }
        }
    }
    function load(payload) {
        current=payload.source.mapping_id; picker.value=current;raw=payload.source.csv;metadata={...payload.source.metadata};
        mode="csv"; metadataFields(); drawOriginal(); update();
    }
    function example() {return model.examples.find(e=>e.input.source.mapping_id===current);}
    function drawOriginal() {
        original.replaceChildren();
        node("h4",message("reuse.source"),original);
        if (mode==="manual") {
            let parsed;
            try {parsed=C.parseCSV(raw);} catch (_) {parsed={headers:model.mappings[current].columns,rows:[]};}
            const body=table(original,parsed.headers,[]);
            parsed.rows.forEach((row,i)=>{
                const tr=node("tr",null,body);
                row.forEach((v,j)=>{
                    const td=node("td",null,tr), input=node("input",null,td);
                    input.setAttribute("aria-label",parsed.headers[j]+" "+(i+1)); input.value=v;
                    input.addEventListener("input",()=>{row[j]=input.value;raw=encode(parsed);update();});
                });
            });
        } else {
            const area=label(message("reuse.source-csv"),original,"textarea");area.rows=5;area.value=raw;
            area.style.width="100%";
            area.addEventListener("input",()=>{raw=area.value;update();});
        }
    }
    function renderResult(e,isLocal) {
        const r=e.result;
        node("h4",isLocal ? message("reuse.local-result") : message("reuse.replay"),results);
        node("p", r.sqi + " · " + r.status + " · " + r.verification.status,results);
        if(r.validation.gaps.length) node("p",r.validation.gaps.map(g=>g.code+" — "+g.classification).join("; "),results);
        const mapping=details(message("reuse.mapping"),results);
        showJSON(message("reuse.provenance"),mapping,{mapping:r.mapping,versions:r.versions,input_sha256:e.sha256??null});
        const validation=details(message("reuse.validation"),results);
        table(validation,[message("reuse.element"),message("reuse.state"),message("reuse.pathway")],
              r.validation.claims.map(c=>[c.claim.proposal_id,c.disposition,c.claim.pathway]));
        table(validation,[message("reuse.gap"),message("reuse.state"),message("reuse.detail")],
              r.validation.gaps.map(g=>[g.code,g.classification,g.detail]));
        showJSON(message("reuse.pathway"),validation,r.validation.pathway_counts);
        const canonical=details(message("reuse.terroir"),results);
        node("p",message("reuse.query"),canonical);
        if(r.canonical?.length) {
            table(canonical,["unit_id","sample_id","assay_id","observation_id","version_id","contract_id","source_lexeme","original_unit",
                "original_time","original_time_scale","normalized_us","canonical_numeric","canonical_unit","release_state","locator"],
                r.canonical.map(c=>["unit_id","sample_id","assay_id","observation_id","version_id","contract_id","source_lexeme","original_unit",
                    "original_time","original_time_scale","normalized_us","canonical_numeric","canonical_unit","release_state","locator"].map(k=>c[k])));
            showJSON(message("reuse.records"),canonical,r.canonical);
        } else node("p",message("reuse.not-reached"),canonical);
        const answer=details(message("reuse.answer"),results,true);
        node("p",message("reuse.estimand"),answer);
        if(r.result) {
            node("strong",Object.values(r.result.values).join(", ")+" "+r.result.unit,answer);
            const values=r.canonical.filter(c=>Number.isFinite(c.canonical_numeric));
            const max=Math.max(...values.map(c=>c.canonical_numeric),1);
            const profile=table(answer,["h","cell/L",message("reuse.profile")],[]);
            values.forEach(c=>{
                const row=node("tr",null,profile);
                node("td",String(c.normalized_us/3600000000),row);
                node("td",String(c.canonical_numeric),row);
                const meter=node("meter",null,node("td",null,row));meter.min=0;meter.max=max;meter.value=c.canonical_numeric;
                meter.setAttribute("aria-label",String(c.canonical_numeric)+" cell/L");
            });
        } else node("p",message("reuse.no-answer"),answer);
        node("p",message("reuse.comparison")+" "+r.verification.status,answer);
        showJSON(message("reuse.comparison"),answer,r.verification);
    }
    function update() {
        results.replaceChildren();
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
            else node("p",message("reuse.pending"),results);
        }
    }
    picker.addEventListener("change",()=>{current=picker.value;load(example().input);});
    button(message("reuse.load"),actions,()=>load(example().input));
    button(message("reuse.manual"),actions,()=>{
        const m=model.mappings[current];mode="manual";
        const rows=m.columns.length===3 ? Array.from({length:6},(_,i)=>["R01",String(i),""]) : [["R01",...m.columns.slice(1).map(()=>"")]];
        raw=encode({headers:m.columns,rows});metadata={};metadataFields();drawOriginal();update();
    });
    button(message("reuse.export"),actions,()=>{
        if(new TextEncoder().encode(raw).length>128000){status.textContent=message("reuse.invalid");return;}
        const href=URL.createObjectURL(new Blob([JSON.stringify(request(),null,2)],{type:"application/json"}));
        const a=document.createElement("a");a.href=href;a.download="miaybe-input.json";a.click();setTimeout(()=>URL.revokeObjectURL(href),0);
    });
    file.addEventListener("change",async()=>{
        if(!file.files.length)return;
        if(file.files[0].size>128000){status.textContent=message("reuse.invalid");return;}
        raw=await file.files[0].text(); mode="csv"; metadata={}; metadataFields();drawOriginal();update();
    });
    node("p",message("reuse.local-help"),capture);
    node("code","python scripts/generate_catalog_explorer.py --lexical-only --miaybe-input /path/to/miaybe-input.json --output /tmp/miaybe-result.html",capture);
    node("p",message("reuse.portfolio-local"),capture);
    node("code","python scripts/run_miaybe_portfolio.py --input /path/to/registered-input.json",capture);
    load(local?.input??model.examples[0].input);

    const cv=model.coverage, coverage=details(message("reuse.coverage"),host);
    node("p",message("reuse.coverage-help"),coverage);
    const s=cv.summary;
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
