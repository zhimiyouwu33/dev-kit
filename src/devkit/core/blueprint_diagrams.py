"""Translate the Kit's simple Mermaid relationships into rows without rendering executable markup."""

import re

IDENT = r"\w+(?:-\w+)*"
NODE = rf"{IDENT}(?:\[[^\[\]<>;]+\])?"
FLOW = re.compile(rf"({NODE})\s*(-->(?:\|([^|]+)\|)?|-\.(.*?)\.->|-\.->)\s*({NODE})")
MESSAGE = re.compile(rf"({IDENT})\s*(--?>>)\s*({IDENT})\s*:\s*(.+)")
PARTICIPANT = re.compile(rf"(participant|actor)\s+({IDENT})(?:\s+as\s+(.+))?")
FALLBACK = {"status": "source-only"}


def node(expression):
    key, sep, label = expression.partition("[")
    if not sep:
        return key, None
    label = label[:-1].strip()
    if len(label) >= 2 and label[0] == label[-1] == '"':
        return key, label[1:-1]
    # Nested shapes, mixed quoting and directives need a full Mermaid renderer.
    if not label or any(c in label for c in '"(){}') or label.startswith("/") or label.endswith("/"):
        raise ValueError("unsupported node label")
    return key, label


def describe(text):
    lines = [s.strip() for s in text.splitlines() if s.strip()]
    if any(s.startswith("%%{") for s in lines):
        return FALLBACK
    lines = [s for s in lines if not s.startswith("%%")]
    if not lines:
        return FALLBACK
    sequence = lines[0] == "sequenceDiagram"
    if not sequence and not re.fullmatch(r"(?:flowchart|graph) (?:TD|TB|BT|LR|RL)", lines[0]):
        return FALLBACK
    labels, edges = {}, []

    def remember(key, label=None):
        if label and labels.get(key) not in (None, label):
            raise ValueError("conflicting node labels")
        labels[key] = label or labels.get(key)
        return key

    try:
        for line in lines[1:]:
            if ";" in line or "%%" in line:
                return FALLBACK
            if sequence:
                if m := PARTICIPANT.fullmatch(line):
                    remember(m[2], m[3])
                elif m := MESSAGE.fullmatch(line):
                    edges.append(
                        {
                            "step": len(edges) + 1,
                            "source": remember(m[1]),
                            "target": remember(m[3]),
                            "message": m[4],
                            "line_style": "虚线" if m[2].startswith("--") else "实线",
                        }
                    )
                else:
                    return FALLBACK
            elif m := FLOW.fullmatch(line):
                edges.append(
                    {
                        "source": remember(*node(m[1])),
                        "target": remember(*node(m[5])),
                        "relation": (m[3] or m[4] or "").strip(),
                        "line_style": "虚线" if m[2].startswith("-.") else "实线",
                    }
                )
            elif re.fullmatch(NODE, line) and line != "end":
                remember(*node(line))
            else:
                return FALLBACK
    except ValueError:
        return FALLBACK
    if not labels:
        return FALLBACK
    return {
        "status": "tabulated",
        "kind": "sequence" if sequence else "flowchart",
        "nodes": [{"id": k, "title": v or k} for k, v in labels.items()],
        "edges": edges,
    }
