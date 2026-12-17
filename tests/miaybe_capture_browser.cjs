"use strict";
const assert = require("node:assert/strict");
const {chromium} = require("playwright");
const {pathToFileURL} = require("node:url");

(async () => {
    const browser = await chromium.launch(process.env.CHROMIUM_EXECUTABLE_PATH ?
        {executablePath: process.env.CHROMIUM_EXECUTABLE_PATH} : {});
    try {
        const page = await browser.newPage({viewport: {width: 1280, height: 850}});
        const errors = [];
        page.on("pageerror", error => errors.push(error.message));
        await page.goto(pathToFileURL(process.argv[3]).href);
        assert.equal(await page.getByRole("tab", {name:"MIAYBE capture"}).count(), 0);
        await page.goto(pathToFileURL(process.argv[2]).href);
        const tab = page.getByRole("tab", {name: "MIAYBE capture"});
        await page.getByRole("tab", {name:"Scientific Review", exact: false}).focus();
        await page.keyboard.press("ArrowRight");
        assert.equal(await tab.getAttribute("aria-selected"), "true");
        assert(await tab.evaluate(n => document.activeElement === n));
        const panel = page.locator("#miaybe-capture");
        const form=panel.locator("#general-reporting");
        await form.locator(":scope > summary").click();
        const click = async label => form.getByRole("button",{name:label,exact:true}).click();
        await panel.getByRole("button",{name:"Load illustrative SQI-0001 CSV"}).focus();
        await page.keyboard.press("Enter");
        await click("Preview mapping and capture");
        assert(await page.locator("#capture-harmonize").getByText("Unresolved evidence / semantics",{exact:true}).first().isVisible());
        await click("Validate");
        assert(await panel.getByText("6 measurement rows; 0 missing numeric values; 0 rows with invalid identity, time or measurement.").isVisible());
        const download = page.waitForEvent("download");
        await click("Export local capture draft (JSON)");
        const file = await download;
        assert.equal(file.suggestedFilename(), "miaybe-capture-draft.json");
        await click("TERROIR inspection");
        assert(await panel.getByText(/contract descriptions, not loaded records/).isVisible());
        await click("Scientific answer");
        assert(await page.locator("#capture-answer").getByText(/Not executed — live TERROIR/).isVisible());
        await click("Harmonize");
        await click("Review another role occurrence");
        const editor = panel.getByRole("group",{name:"Review information occurrence"});
        await editor.getByLabel("Specification element").selectOption("MIAYBE-P011");
        await editor.getByLabel("Applicable to this use?").selectOption("false");
        assert(await editor.getByLabel("Reporting disposition").isDisabled());
        assert.equal(await editor.getByLabel("Reporting disposition").inputValue(), "not-applicable");
        assert.equal(await editor.getByLabel("mode",{exact:true}).count(), 0);
        await editor.getByLabel("Applicable to this use?").selectOption("true");
        await editor.getByLabel("Reporting disposition").selectOption("provided");
        assert.equal(await editor.getByLabel("mode",{exact:true}).count(), 0, "Manual fallback cannot request value first");
        await editor.getByLabel("Acquisition pathway").selectOption("existing");
        assert.deepEqual(await editor.getByLabel("mode",{exact:true}).locator("option").allTextContents(),
            ["Choose or leave unknown", "batch","fed-batch","perfusion","continuous","other"]);
        await click("Capture");
        await panel.getByLabel("Native measurement unit",{exact:true}).selectOption("custom");
        await panel.getByLabel("Original custom term — Native measurement unit").fill("unqualified custom");
        await click("Preview mapping and capture");
        assert(await page.locator("#capture-harmonize").getByText("Unresolved evidence / semantics",{exact:true}).first().isVisible());
        await click("Capture");
        await panel.getByLabel("Import local synthetic CSV").setInputFiles({
            name:"different.csv", mimeType:"text/csv",
            buffer:Buffer.from("id,tank,sample,assay,day,vcd\no1,v1,s1,a1,0,\no2,v1,s2,a2,1,wrong")});
        await panel.getByLabel("Source artifact").waitFor();
        await panel.getByLabel("observation",{exact:true}).selectOption("id");
        await panel.getByLabel("vessel",{exact:true}).selectOption("tank");
        await panel.getByLabel("sample",{exact:true}).selectOption("sample");
        await panel.getByLabel("assay",{exact:true}).selectOption("assay");
        await panel.getByLabel("elapsed",{exact:true}).selectOption("day");
        await panel.getByLabel("value",{exact:true}).selectOption("vcd");
        await panel.getByLabel("Source revision").fill("2");
        await click("Preview mapping and capture");
        await click("Validate");
        assert(await panel.getByText("2 measurement rows; 1 missing numeric values; 1 rows with invalid identity, time or measurement.").isVisible());
        await click("Capture");
        await click("Start manual grid");
        await panel.getByLabel("observation 1").fill("obs-manual");
        await panel.getByLabel("vessel 1").fill("v1");
        await panel.getByLabel("sample 1").fill("s1");
        await panel.getByLabel("assay 1").fill("a1");
        await panel.getByLabel("elapsed 1").fill("0");
        await panel.getByLabel("value 1").fill("0");
        await panel.getByLabel("Source artifact").fill("manual-local");
        await click("Preview mapping and capture");
        await click("Validate");
        assert(await panel.getByText("1 measurement rows; 0 missing numeric values; 0 rows with invalid identity, time or measurement.").isVisible());
        const compositions = panel.locator("#compositions");
        await compositions.locator(":scope > summary").focus();
        await page.keyboard.press("Enter");
        const choice = compositions.getByLabel("Choose a use case");
        assert.equal(await choice.locator("option").count(), 6);
        for (const value of ["R1","R2","R3","C1","C2","C3"]) {
            await choice.selectOption(value);
            assert(await compositions.getByText("Composite answer not established.", {exact:false}).isVisible());
            assert(await compositions.locator(".composition-constituent").count() > 0);
        }
        await choice.selectOption("C3");
        const forecast = compositions.locator(".composition-constituent").filter({hasText:"SQ-0129"});
        await forecast.locator(":scope > summary").click();
        assert(await forecast.getByText("Verified synthetic fixture pass", {exact:false}).first().isVisible());
        assert(await forecast.getByText(/execution \/ answered/).isVisible());
        assert(await forecast.getByText("Reporting and satisfaction unknown", {exact:false}).first().isVisible());
        await page.setViewportSize({width:320,height:850});
        assert(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth));
        assert.deepEqual(errors, []);
        console.log("Offline capture browser smoke passed: keyboard, 5 stages, sample, custom vocabulary, conditional/manual gating, CSV, manual grid, download, mobile.");
    } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
