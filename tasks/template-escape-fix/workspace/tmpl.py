"""Tiny template renderer."""
import re


def render(template, context):
    out = template
    for k, v in context.items():
        out = out.replace("{{ " + k + " }}", str(v))
        out = out.replace("{{" + k + "}}", str(v))
    return out
