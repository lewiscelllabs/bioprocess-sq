"use strict";
const assert=require("node:assert/strict");
const {chromium}=require("playwright");
const {pathToFileURL}=require("node:url");
const {mkdtempSync,readFileSync,writeFileSync,rmSync}=require("node:fs");
const {tmpdir}=require("node:os");
const {join}=require("node:path");
const {execFileSync}=require("node:child_process");

(async()=>{
    const tmp=mkdtempSync(join(tmpdir(),"miaybe-reuse-"));
    const browser=await chromium.launch({executablePath:process.env.CHROMIUM_EXECUTABLE_PATH});
    try {
        const page=await browser.newPage({viewport:{width:1280,height:850}});
        const errors=[],network=[];
        page.on("pageerror",e=>errors.push(e.message));
        page.on("request",r=>{if(/^https?:/.test(r.url()))network.push(r.url());});
        await page.goto(pathToFileURL(process.argv[2]).href);
        await page.getByRole("tab",{name:"MIAYBE capture"}).click();
        const p=page.locator("#scientific-reuse");
        assert(await p.getByText("Verified synthetic example replay (not live)").isVisible());
        assert(await p.getByText("8 10^6 cells/mL",{exact:true}).isVisible());
        await p.getByLabel("Registered source mapping").selectOption("sqi-0001-wide");
        assert(await p.getByText("8 10^6 cells/mL",{exact:true}).isVisible());
        const wide=JSON.parse(readFileSync("synthetic/miaybe-demo/wide.json","utf8"));
        await p.getByLabel("Import registered synthetic CSV").setInputFiles({name:"wide.csv",mimeType:"text/csv",buffer:Buffer.from(wide.source.csv)});
        await p.getByText("This submission has not been executed.",{exact:false}).waitFor();
        assert.equal(await p.getByText("8 10^6 cells/mL",{exact:true}).count(),0);
        await p.getByLabel("Source qualification").selectOption("dict");
        assert(await p.getByText("8 10^6 cells/mL",{exact:true}).isVisible());

        await p.getByLabel("Registered source mapping").selectOption("sqi-0001-long");
        await p.getByRole("button",{name:"Enter registered measurements manually"}).click();
        await p.getByLabel("Source qualification").selectOption("dict");
        for(const [i,v] of [0.5,2,5,8,7,6].entries())await p.getByLabel("vcd "+(i+1),{exact:true}).fill(String(v));
        assert(await p.getByText("This submission has not been executed.",{exact:false}).isVisible());
        const saved=page.waitForEvent("download");
        await p.getByRole("button",{name:"Export executable synthetic request"}).click();
        const download=await saved, input=join(tmp,"input.json"), output=join(tmp,"result.html");
        await download.saveAs(input);
        const run=()=>execFileSync(process.env.PYTHON||"python",["scripts/generate_catalog_explorer.py","--lexical-only","--miaybe-input",input,"--output",output],{stdio:"pipe"});
        run();
        await page.goto(pathToFileURL(output).href+"#miaybe-capture");
        assert(await p.getByText("Result executed by the local Python build").isVisible());
        assert(await p.getByText("8 10^6 cells/mL",{exact:true}).isVisible());
        const payload=JSON.parse(readFileSync(input,"utf8"));payload.source.metadata={};writeFileSync(input,JSON.stringify(payload));
        run();await page.reload();
        assert(await p.getByText("SQI-0001 · abstained · not-run").isVisible());
        assert(await p.getByText("No eligible scientific answer returned.").isVisible());

        await page.goto(pathToFileURL(process.argv[2]).href+"#miaybe-capture");
        await p.getByText("Projected versus demonstrated scientific coverage",{exact:true}).click();
        await p.getByLabel("Search SQ, SQI or recovery status").fill("SQI-0004");
        await p.getByText(/^SQ-0085 ·/).click();
        assert(await p.getByRole("link",{name:"SQI-0004",exact:true}).isVisible());
        const blockedRow=p.getByRole("row").filter({has:p.getByRole("link",{name:"SQI-0004",exact:true})});
        assert(await blockedRow.getByRole("cell",{name:"abstained",exact:true}).isVisible());
        await p.getByLabel("Search SQ, SQI or recovery status").fill("SQI-0286");
        assert.equal(await p.locator('a[href="#SQI-0286"]').count(),1);
        const comp=page.locator("#compositions");await comp.locator(":scope > summary").click();
        const select=comp.getByLabel("Choose a use case");
        for(const id of ["R1","R2","R3","C1","C2","C3"]){
            await select.selectOption(id);
            assert(await comp.getByText("Composite answer not established.",{exact:false}).isVisible());
        }
        await page.setViewportSize({width:320,height:850});
        assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
        assert.deepEqual(errors,[]);assert.deepEqual(network,[]);
        console.log("Scientific reuse browser: two formats, manual export/local execution, abstention, full coverage and composition, no network.");
    } finally {await browser.close();rmSync(tmp,{recursive:true,force:true});}
})().catch(e=>{console.error(e);process.exitCode=1;});
