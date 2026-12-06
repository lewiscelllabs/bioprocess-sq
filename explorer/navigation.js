"use strict";

function mountExplorerNavigation() {
    const index = JSON.parse(document.getElementById("catalog-data").textContent);
    const revealQuestion = mount(index);
    const revealBenchmark = mountBenchmarks(index);
    const tabs = [...document.querySelectorAll(".explorer-tabs [role=tab]")];
    const panels = tabs.map(tab => document.getElementById(tab.getAttribute("aria-controls")));
    const skip = document.querySelector(".skip");

    function route(focusDestination = false) {
        const fragment = location.hash.slice(1);
        const benchmark = fragment === "benchmark" || fragment.startsWith("benchmark-");
        const active = Number(benchmark);
        const focusWasInOtherPanel = panels[1 - active].contains(document.activeElement);
        const focusWasOnOtherTab = tabs[1 - active] === document.activeElement;
        tabs.forEach((tab, index) => {
            const selected = index === active;
            tab.setAttribute("aria-selected", String(selected));
            tab.tabIndex = selected ? 0 : -1;
            panels[index].hidden = !selected;
        });
        skip.href = benchmark ? "#benchmark" : "#browser";
        skip.textContent = benchmark ? message("shared.skip-benchmark") : message("shared.skip-questions");

        const record = benchmark ? revealBenchmark?.(fragment) : revealQuestion(fragment.toUpperCase());
        const target = record ?? document.getElementById(fragment);
        if (!fragment) window.scrollTo(0, 0);
        else target?.scrollIntoView();

        if (record) {
            record.querySelector("summary").focus({preventScroll: true});
        } else if (focusDestination || focusWasInOtherPanel) {
            const destination = target ?? panels[active];
            if (!destination.hasAttribute("tabindex")) destination.tabIndex = -1;
            destination.focus({preventScroll: true});
        } else if (focusWasOnOtherTab) {
            tabs[active].focus({preventScroll: true});
        }
    }

    function navigate(href, focusDestination = false) {
        if (location.hash !== href) history.pushState(null, "", href);
        route(focusDestination);
    }

    for (const [index, tab] of tabs.entries()) {
        tab.addEventListener("click", () => navigate("#" + panels[index].id));
        tab.addEventListener("keydown", event => {
            const destinations = {
                ArrowLeft: (index + tabs.length - 1) % tabs.length,
                ArrowRight: (index + 1) % tabs.length,
                Home: 0,
                End: tabs.length - 1,
            };
            if (!Object.hasOwn(destinations, event.key)) return;
            event.preventDefault();
            const next = tabs[destinations[event.key]];
            next.focus({preventScroll: true});
            next.click();
        });
    }

    document.addEventListener("click", event => {
        if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey ||
            event.shiftKey || event.altKey) return;
        const href = event.target.closest("a")?.getAttribute("href");
        if (!href?.startsWith("#")) return;
        event.preventDefault();
        navigate(href, true);
    });

    history.scrollRestoration = "manual";
    window.addEventListener("hashchange", () => route());
    route();
}

mountExplorerNavigation();
