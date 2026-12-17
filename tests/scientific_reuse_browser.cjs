"use strict";
const assert=require("node:assert/strict");
const {chromium}=require("playwright");
const {pathToFileURL}=require("node:url");
const {mkdtempSync,readFileSync,writeFileSync,rmSync,mkdirSync}=require("node:fs");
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
        assert(await p.getByRole("heading",{name:"Try MIAYBE — five-minute walkthrough"}).isVisible());
        assert(await p.getByText("Find peak observed VCD in synthetic CHO run R01.",{exact:false}).isVisible());
        assert(await p.getByText("Verified synthetic example replay (not live)").isVisible());
        const step=async (name)=>p.getByRole("button",{name,exact:true}).click();
        const advanced=p.getByText("Advanced — export and execute locally",{exact:true});
        const screenshotDir=process.argv[3];
        if(screenshotDir)mkdirSync(screenshotDir,{recursive:true});
        const snapshot=async name=>{
            if(screenshotDir)await page.locator(".reuse-guide").screenshot({path:join(screenshotDir,name+".png")});
        };
        assert(await p.getByRole("button",{name:"Back",exact:true}).isDisabled());
        await snapshot("capture");
        for(const name of ["Harmonize","Validate","TERROIR","Answer"]){
            await step("Next");
            assert(await p.getByRole("heading",{name,exact:true}).isVisible());
            await snapshot(name.toLowerCase());
        }
        assert(await p.getByRole("button",{name:"Next",exact:true}).isDisabled());
        for(const [title,number] of [["Projected SQ coverage","173 / 221"],["Recovered answers","14 / 25"],["Justified abstentions","11 / 25"],["Untested catalog SQIs","261 / 286"]]){
            const card=p.locator(".reuse-cards > div").filter({hasText:title});
            assert(await card.getByText(number,{exact:true}).isVisible());
        }
        if(screenshotDir)await p.locator(".reuse-overview").screenshot({path:join(screenshotDir,"coverage.png")});
        assert(!(await page.locator("#general-reporting").evaluate(e=>e.open)));
        assert(await p.locator("#reuse-results").getByText("8 10^6 cells/mL",{exact:true}).isVisible());
        await step("Back");
        assert(await p.getByRole("heading",{name:"TERROIR",exact:true}).isVisible());
        await step("Reset walkthrough");
        assert(await p.getByRole("heading",{name:"Capture",exact:true}).isVisible());
        await p.getByLabel("Viable-cell density (10^6 cells/mL) 4",{exact:true}).fill("");
        assert.match(await p.locator("#reuse-status").innerText(),/1 missing measurement values/);
        await step("5. Answer");
        assert(await p.locator("#reuse-results").getByText("This submission has not been executed.",{exact:false}).isVisible());
        assert.equal(await p.locator("#reuse-results").getByText("8 10^6 cells/mL",{exact:true}).count(),0);
        await step("Reset walkthrough");
        await step("5. Answer");
        assert(await p.locator("#reuse-results").getByText("8 10^6 cells/mL",{exact:true}).isVisible());
        await step("1. Capture");
        await p.getByLabel("Source layout").selectOption("sqi-0001-wide");
        await step("5. Answer");
        assert(await p.locator("#reuse-results").getByText("8 10^6 cells/mL",{exact:true}).isVisible());
        const wide=JSON.parse(readFileSync("synthetic/miaybe-demo/wide.json","utf8"));
        await step("1. Capture");
        await p.getByLabel("Import registered synthetic CSV").setInputFiles({name:"wide.csv",mimeType:"text/csv",buffer:Buffer.from(wide.source.csv)});
        await p.getByText("Client preview only — no verified result for this input",{exact:true}).waitFor();
        await p.getByText(/1 CSV rows, 0 missing measurement values/).waitFor();
        assert.equal(await p.locator("#reuse-results").getByText("8 10^6 cells/mL",{exact:true}).count(),0);
        await p.getByLabel("How is the measurement context documented?").selectOption("dict");
        await step("5. Answer");
        assert(await p.locator("#reuse-results").getByText("8 10^6 cells/mL",{exact:true}).isVisible());

        await step("1. Capture");
        await p.getByLabel("Source layout").selectOption("sqi-0001-long");
        await p.getByRole("button",{name:"Enter registered measurements manually"}).click();
        await p.getByLabel("How is the measurement context documented?").selectOption("dict");
        for(const [i,v] of [0.5,2,5,8,7,6].entries())await p.getByLabel("Viable-cell density (10^6 cells/mL) "+(i+1),{exact:true}).fill(String(v));
        assert(await p.getByText("Client preview only — no verified result for this input",{exact:true}).isVisible());
        await advanced.click();
        const saved=page.waitForEvent("download");
        await p.getByRole("button",{name:"Export executable synthetic request"}).click();
        const download=await saved, input=join(tmp,"input.json"), output=join(tmp,"result.html");
        await download.saveAs(input);
        const run=()=>execFileSync(process.env.PYTHON||"python",["scripts/generate_catalog_explorer.py","--lexical-only","--miaybe-input",input,"--output",output],{stdio:"pipe"});
        run();
        await page.goto(pathToFileURL(output).href+"#miaybe-capture");
        assert(await p.getByText("Result executed by the local Python build").isVisible());
        await step("5. Answer");
        assert(await p.locator("#reuse-results").getByText("8 10^6 cells/mL",{exact:true}).isVisible());
        const payload=JSON.parse(readFileSync(input,"utf8"));payload.source.metadata={};writeFileSync(input,JSON.stringify(payload));
        run();await page.reload();
        await step("3. Validate");
        assert(await p.getByText("SQI-0001 · abstained · not-run").isVisible());
        await step("5. Answer");
        assert(await p.getByText("No eligible scientific answer returned.").isVisible());

        await page.goto(pathToFileURL(process.argv[2]).href+"#miaybe-capture");
        await p.getByText("Projected versus demonstrated scientific coverage",{exact:true}).click();
        await p.getByLabel("Search SQ, SQI or recovery status").fill("SQI-0004");
        await p.getByText(/^SQ-0085 ·/).click();
        assert(await p.getByRole("link",{name:"SQI-0004",exact:true}).isVisible());
        const blockedRow=p.getByRole("link",{name:"SQI-0004",exact:true}).locator("xpath=ancestor::tr");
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
        await step("Reset walkthrough");
        await snapshot("mobile-capture");
        assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
        assert.deepEqual(errors,[]);assert.deepEqual(network,[]);
        console.log("Scientific reuse browser: two formats, manual export/local execution, abstention, full coverage and composition, no network.");
    } finally {await browser.close();rmSync(tmp,{recursive:true,force:true});}
})().catch(e=>{console.error(e);process.exitCode=1;});
