"""Wrong renderer: escapes HTML but re-expands values iteratively."""
import html


def render(template, context):
    out = template
    for k, v in context.items():
        if isinstance(v, dict):
            for sk, sv in v.items():
                out = out.replace("{{ " + f"{k}.{sk}" + " }}", html.escape(str(sv)))
        else:
            out = out.replace("{{ " + k + " }}", html.escape(str(v)))
            out = out.replace("{{{ " + k + " }}}", str(v))
    return out
