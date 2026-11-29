// SPDX-FileCopyrightText: Copyright (c) 2026 Yukihiko Shinoda
// SPDX-License-Identifier: MIT
// Describes the receipt form's surroundings without any value: the form controls by tag, name with digits hidden, and
// type, flagging empty values and record IDs; an outline of the elements by tag, class, and attribute names, flagging
// elements with text; the code of inline scripts with every string and number masked; and the JSON embedded in
// attributes or scripts, which the caller reduces to its structure.
([parentId, childIds]) => {
    const anchor = document.querySelector('[name="receipt[receipt_id]"]');
    const root = anchor?.closest(".modal, [role=dialog]") ?? anchor?.form?.parentElement ?? document.body;
    const mask = (text) => text.replace(/\d+/g, "{n}");
    const children = childIds.map(String);
    const count = (html) => children.filter((id) => new RegExp(`(^|\\D)${id}(\\D|$)`).test(html)).length;
    const total = children.length;
    const lines = [
        `root: ${root.tagName.toLowerCase()}${anchor ? "" : " (no receipt form, so the whole body)"}`,
        `child IDs: page ${count(document.documentElement.outerHTML)} / ${total}, root ${count(root.outerHTML)} / ${total}`,
    ];
    const controls = new Map();
    for (const element of root.querySelectorAll("input, select, textarea")) {
        const value = element.value ?? "";
        const flags = [value === "" ? "empty" : "filled"];
        if (value === String(parentId)) flags.push("parent ID");
        if (children.includes(value)) flags.push("child ID");
        const name = mask(element.name || "-");
        const key = `control ${element.tagName.toLowerCase()} name=${name} type=${element.type || "-"} (${flags.join(", ")})`;
        controls.set(key, (controls.get(key) || 0) + 1);
    }
    lines.push(...[...controls].map(([key, n]) => `${key} x${n}`));
    const jsons = [];
    const scripts = [];
    const parseInto = (label, text) => {
        try {
            jsons.push([label, JSON.parse(text)]);
            return true;
        } catch (error) {
            return false;
        }
    };
    const literals = /"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`/g;
    // Returns the end of the balanced braces or brackets opened at `start`, in a text whose strings are blanked.
    const closing = (blanked, start) => {
        let depth = 0;
        for (let index = start; index < blanked.length; index++) {
            const character = blanked[index];
            if (character === "{" || character === "[") depth++;
            else if ((character === "}" || character === "]") && --depth === 0) return index;
        }
        return -1;
    };
    // Collects JSON written in a script, either as a literal or inside a string literal, such as JSON.parse("...").
    const collectJson = (label, text) => {
        for (const literal of text.match(/"(?:\\.|[^"\\])*"/g) ?? []) {
            try {
                const value = JSON.parse(literal);
                if (/^\s*[[{]/.test(value)) parseInto(`${label} (string)`, value);
            } catch (error) {
                // Not a JSON string literal.
            }
        }
        // Blanks the inside of every string, keeping the positions, so that braces in strings are not counted.
        const blanked = text.replace(literals, (literal) => `"${" ".repeat(literal.length - 2)}"`);
        for (let start = blanked.search(/[[{]/); start !== -1 && jsons.length < 20; ) {
            const end = closing(blanked, start);
            if (end === -1) break;
            parseInto(`${label} (literal)`, text.slice(start, end + 1));
            const next = blanked.slice(end + 1).search(/[[{]/);
            start = next === -1 ? -1 : end + 1 + next;
        }
    };
    const describeScript = (label, text) => {
        const code = text
            .replace(literals, '"S"')
            .replace(/\b\d+(?:\.\d+)?\b/g, "N")
            .replace(/\s+/g, " ")
            .trim();
        scripts.push(`${label} (child IDs: ${count(text)} / ${total}) ${code.slice(0, 2000)}`);
        collectJson(label, text);
    };
    let elements = 0;
    const walk = (element, depth) => {
        if (elements++ >= 200) return;
        const tag = element.tagName.toLowerCase();
        const classes = [...element.classList].map((name) => `.${mask(name)}`).join("");
        const label = `${tag}${classes}${element.id ? `#${mask(element.id)}` : ""}`;
        const names = [...element.attributes].map((attribute) => attribute.name).filter((name) => !["class", "id"].includes(name));
        const hasText = [...element.childNodes].some((node) => node.nodeType === Node.TEXT_NODE && node.textContent.trim());
        const size = tag === "ul" ? ` (${element.children.length} items, not shown)` : "";
        lines.push(`outline ${"  ".repeat(depth)}${label}${names.length ? ` [${names.join(" ")}]` : ""}${hasText ? " (text)" : ""}${size}`);
        for (const attribute of element.attributes) {
            if (/^\s*[[{]/.test(attribute.value)) parseInto(`${label} [${attribute.name}]`, attribute.value);
        }
        if (tag === "script" && element.type.includes("json")) parseInto(`${label} (content)`, element.textContent);
        else if (tag === "script" && !element.src) describeScript(label, element.textContent);
        // Menus such as the category choices hold the master data, not the record, and use up the outline.
        if (["script", "style", "svg", "ul"].includes(tag)) return;
        for (const child of element.children) walk(child, depth + 1);
    };
    walk(root, 0);
    return {lines, scripts, jsons};
}
