"""Load and validate plain-text explorer messages at build time."""
import re

import yaml


KEY = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"
NAME = r"[a-z][a-zA-Z0-9]*"
REFERENCE = re.compile(r"@@MSG:([^@]+)@@")
CALL = re.compile(r'(?<!function )\b(message|formatMessage)\s*\(\s*(?:"([^"]+)")?')


class UniqueKeyLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str):
                raise ValueError(f"messages.yaml:{key_node.start_mark.line + 1}: expected a string key")
            if key in seen:
                raise ValueError(f"messages.yaml:{key_node.start_mark.line + 1}: duplicate key {key!r}")
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


def load_messages(path):
    groups = yaml.load(path.read_text(encoding="utf-8"), Loader=UniqueKeyLoader)
    if not isinstance(groups, dict) or not groups:
        raise ValueError("messages.yaml: expected message groups")
    messages = {}
    for group, entries in groups.items():
        if not re.fullmatch(KEY, group) or not isinstance(entries, dict) or not entries:
            raise ValueError(f"messages.yaml: invalid group {group!r}")
        for name, entry in entries.items():
            key = f"{group}.{name}"
            if not re.fullmatch(KEY, name):
                raise ValueError(f"messages.yaml: invalid key {key!r}")
            if isinstance(entry, str):
                text, parameters = entry, {}
            elif isinstance(entry, dict) and entry.keys() == {"text", "parameters"}:
                text, parameters = entry["text"], entry["parameters"]
                if not isinstance(parameters, dict) or not parameters or not all(
                    re.fullmatch(NAME, name) and kind in ("text", "number")
                    for name, kind in parameters.items()
                ):
                    raise ValueError(f"messages.yaml: {key}: invalid parameter names or types")
            else:
                raise ValueError(f"messages.yaml: {key}: expected text or text with parameters")
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"messages.yaml: {key}: expected nonempty text")
            slots = set(re.findall(r"\{(" + NAME + r")\}", text))
            remainder = re.sub(r"\{" + NAME + r"\}", "", text)
            if "{" in remainder or "}" in remainder or slots != parameters.keys():
                raise ValueError(f"messages.yaml: {key}: placeholders must match declared parameters")
            messages[key] = entry
    return messages


def validate_references(messages, template, scripts, build_keys=()):
    """Require literal keys at static and JS call sites so builds catch typos."""
    references = set()

    def check(key, formatted, source):
        if key not in messages:
            raise ValueError(f"{source}: missing explorer message {key!r}")
        if isinstance(messages[key], dict) != formatted:
            raise ValueError(f"{source}: incorrect message lookup for {key!r}")
        references.add(key)

    for key in REFERENCE.findall(template):
        check(key, False, "template.html")
    for filename, script in scripts.items():
        for match in CALL.finditer(script):
            function, key = match.groups()
            if key is None:
                raise ValueError(f"{filename}: explorer message calls require literal keys")
            check(key, function == "formatMessage", filename)
    for key in build_keys:
        check(key, False, "explorer builder")
    unused = messages.keys() - references
    if unused:
        raise ValueError(f"messages.yaml: unused messages: {', '.join(sorted(unused))}")
