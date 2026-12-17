from typing import Any, Dict, List


def format_value(value: Any) -> str:
    """Serialize scalar, array or inline dictionary to TOML."""
    if isinstance(value, dict):
        return format_inline_table(value)
    if isinstance(value, list):
        items = ", ".join(
            format_value(item) for item in value
        )
        return f"[{items}]"
    return str(value)


def format_inline_table(table: Dict[str, Any]) -> str:
    """Serialize dictionary as inline TOML table."""
    pairs = [
        f"{key} = {format_value(val)}"
        for key, val in table.items()
    ]
    return "{ " + ", ".join(pairs) + " }"


def write_table(
    data: Dict[str, Any],
    prefix: str = "",
    indent: str = "",
) -> List[str]:
    """Serialize table into sections and key-value pairs."""
    lines: List[str] = []
    scalars = []
    subsections = []
    for key, val in data.items():
        if isinstance(val, dict):
            subsections.append((key, val))
        else:
            scalars.append((key, val))
    for key, val in scalars:
        lines.append(f"{indent}{key} = {format_value(val)}")
    for key, val in subsections:
        full = f"{prefix}.{key}" if prefix else key
        if lines:
            lines.append("")
        lines.append(f"{indent}[{full}]")
        lines.extend(write_table(val, full, indent))
    return lines


def dumps(data: Dict[str, Any]) -> str:
    """Convert dictionary into complete TOML document."""
    lines = write_table(data)
    return "\n".join(lines) + "\n"