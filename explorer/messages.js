"use strict";

const explorerMessages = JSON.parse(document.getElementById("explorer-messages").textContent);

function message(key) {
    const text = explorerMessages[key];
    if (typeof text !== "string") throw new Error(`Invalid plain message: ${key}`);
    return text;
}

function formatMessage(key, values) {
    const entry = explorerMessages[key];
    if (!entry?.parameters || Object.keys(values).length !== Object.keys(entry.parameters).length) {
        throw new Error(`Invalid formatted message: ${key}`);
    }
    for (const [name, type] of Object.entries(entry.parameters)) {
        const value = values[name];
        const valid = type === "number" ? Number.isFinite(value) : typeof value === "string";
        if (!Object.hasOwn(values, name) || !valid) {
            throw new Error(`Invalid parameter ${name} for explorer message ${key}`);
        }
    }
    return entry.text.replace(/\{([a-z][a-zA-Z0-9]*)\}/g, (_, name) => String(values[name]));
}

function fraction(count, total) {
    return formatMessage("shared.fraction", {count, total});
}

function helpName(label) {
    return formatMessage("shared.help-name", {label});
}

function countLabel(label, count) {
    return formatMessage("shared.count-label", {label, count});
}

function sqCountLabel(count) {
    return count === 1 ? formatMessage("shared.sq-count-one", {count})
        : formatMessage("shared.sq-count-many", {count});
}

function sqiCountLabel(count) {
    return count === 1 ? formatMessage("shared.sqi-count-one", {count})
        : formatMessage("shared.sqi-count-many", {count});
}

function reviewLabel(status) {
    return formatMessage("shared.review-label", {status});
}
