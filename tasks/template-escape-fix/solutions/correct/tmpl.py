"""Safe tiny template renderer with HTML escaping and dotted lookups."""
import html
import re

_TOKEN = re.compile(r"\{\{\{\s*([a-zA-Z0-9_.]+)\s*\}\}\}|\{\{\s*([a-zA-Z0-9_.]+)\s*\}\}")


def _lookup(context, dotted):
    cur = context
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            raise KeyError(dotted)
        cur = cur[part]
    return cur


def render(template, context):
    def replace(match):
        raw_key, esc_key = match.group(1), match.group(2)
        if raw_key is not None:
            return str(_lookup(context, raw_key))
        return html.escape(str(_lookup(context, esc_key)), quote=True)

    return _TOKEN.sub(replace, template)
