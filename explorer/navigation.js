"use strict";

function mountExplorerNavigation() {
    const index = JSON.parse(document.getElementById("catalog-data").textContent);
    const revealQuestion = mount(index);
    const revealBenchmark = mountBenchmarks(index);
    const revealReview = mountScientificReview(index);
    if (index.miaybe_capture) {
        mountMiaybeCapture(index.miaybe_capture);
        if (index.miaybe_capture.reuse) mountScientificReuse(index.miaybe_capture.reuse, index.questions.flatMap(q => q.instances).find(i => i.id === "SQI-0001"), index.miaybe_capture.elements);
        if (index.miaybe_capture.compositions) mountCompositions(index.miaybe_capture);
    }
    const tabs = [...document.querySelectorAll(".explorer-tabs [role=tab]")];
    const panels = tabs.map(tab => document.getElementById(tab.getAttribute("aria-controls")));
    const skip = document.querySelector(".skip");

    function route(focusDestination = false) {
        const fragment = location.hash.slice(1);
        const benchmark = fragment === "benchmark" || fragment.startsWith("benchmark-");
        const review = fragment === "scientific-review" || fragment.startsWith("review-");
        const capture = index.miaybe_capture && fragment === "miaybe-capture";
        const active = capture ? 3 : review ? 2 : Number(benchmark);
        const focusWasInOtherPanel = panels.some((panel, index) => index !== active && panel.contains(document.activeElement));
        const focusWasOnOtherTab = tabs.some((tab, index) => index !== active && tab === document.activeElement);
        tabs.forEach((tab, index) => {
            const selected = index === active;
            tab.setAttribute("aria-selected", String(selected));
            tab.tabIndex = selected ? 0 : -1;
            panels[index].hidden = !selected;
        });
        skip.href = capture ? "#miaybe-capture" : review ? "#scientific-review" : benchmark ? "#benchmark" : "#browser";
        skip.textContent = capture ? message("capture.skip") : review ? message("review.skip") : benchmark ? message("shared.skip-benchmark") : message("shared.skip-questions");

        const record = capture ? null : review ? revealReview(fragment) : benchmark ? revealBenchmark?.(fragment) : revealQuestion(fragment.toUpperCase());
        const target = record ?? document.getElementById(fragment);
        if (!fragment) window.scrollTo(0, 0);
        else target?.scrollIntoView();

        if (record) {
            (review ? record : record.querySelector("summary")).focus({preventScroll: true});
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
