"""Observer un seul aperçu synchrone. Aucun exporteur global ni callback chronométré."""

from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from functools import wraps
from secrets import token_hex
from time import perf_counter_ns

import pandas as pd

from .cases import FIELDS, canonical, fingerprint

DECISION = ("customer_id", "action", "offer_id", "score", "threshold", "model_version",
            "policy_version", "reason", "justification", "preview", "recorded", "base_value",
            "factors", "evaluated_rules")


def pick(record, fields):
    return {name: record[name] for name in fields if name in record}


def profile(rows):
    return {"months": len(rows), "history_sha256": fingerprint(rows),
            "customer_id": rows[0]["customer_id"] if rows else None,
            "month_end": rows[-1]["month_end"] if rows else None}


def compact(name, value):
    if name == "customer":
        if value is None:
            return {"found": False}
        # Les colonnes numériques homogènes de pandas peuvent convertir 0 en 0.0.
        # Garder l'empreinte brute du jeu et celle du tableau transmis aux outils.
        table = pd.DataFrame(value["history"]).to_dict("records")
        return {"found": True, **profile(value["history"]), "table_sha256": fingerprint(table),
                "june": pick(value["current"] or {}, FIELDS)}
    if name in ("gru", "shap"):
        return pick(value, ("customer_id", "model_version", "score", "threshold", "base_value", "factors"))
    if name in ("discount", "technical_support"):
        return pick(value, ("offer_id", "eligible", "rules"))
    if name == "record":
        return {"recorded": True}
    return {"valid": True}


class Trace:
    def __init__(self, version, inputs, metadata):
        self.id, self.inputs = token_hex(16), inputs
        self.metadata = {**metadata, "version": version, "case": inputs["case"],
                         "source": inputs["source"], "alter_shap": inputs["alter_shap"]}
        self.spans, self.stack, self.nodes, self.calls = [], [], [], []
        self.origin = datetime.now(UTC)
        self.clock = perf_counter_ns()

    def stamp(self):
        return (self.origin + timedelta(microseconds=(perf_counter_ns() - self.clock) / 1000)).isoformat()

    @contextmanager
    def span(self, name, kind, inputs):
        attrs = {"input.value": canonical(inputs), "input.mime_type": "application/json",
                 "metadata": canonical(self.metadata)}
        row = dict(name=name, span_kind=kind, parent_id=self.stack[-1] if self.stack else None,
                   context={"trace_id": self.id, "span_id": token_hex(8)}, attributes=attrs,
                   status_code="OK", start_time=self.stamp())
        self.spans.append(row)
        self.stack.append(row["context"]["span_id"])
        output = {}
        try:
            yield output
        except Exception as exc:
            # Ne jamais inclure le message d'une exception qui pourrait contenir un DSN.
            output["error"] = type(exc).__name__
            raise
        finally:
            row["end_time"] = self.stamp()
            self.stack.pop()
            if output.get("error"):
                row.update(status_code="ERROR", status_message=output["error"])
            attrs.update({"output.value": canonical(output), "output.mime_type": "application/json"})

    def wrap(self, node):
        name = node.__name__

        @wraps(node)
        def measured(state):
            self.nodes.append(name)
            before = {"customer_id": state["customer_id"],
                      **pick(state.get("decision", {}), ("score", "threshold", "evaluated_rules"))}
            with self.span(name, "CHAIN", before) as output:
                change = node(state)
                result = change.get("result", change.get("decision", {}))
                output.update(pick(result, DECISION))
                if result.get("error"):
                    output["error"] = "Décision non confirmée"
                if name == "lookup":
                    output["route"] = "absent" if change["customer"] is None else "validate"
                elif name != "journal":
                    output["route"] = change.get("route", "explain" if name == "predict" else "journal")
                return change
        return measured

    def tool(self, name, function, *args):
        if name == "customer":
            inputs = {"customer_id": args[0]}
            name = self.inputs["source"] + ".customer"
        elif name in ("gru", "shap", "validate_history"):
            inputs = profile(args[0].to_dict("records"))
        elif name == "record":
            inputs = pick(args[0], ("customer_id", "action", "offer_id"))
        else:
            inputs = pick(args[1], [r["field"] for r in args[0]["rules"]])
        with self.span(name, "TOOL", inputs) as output:
            self.calls.append({"name": name, "input": inputs, "output": output})
            result = function(*args)
            output.update(compact(name.split(".")[-1], result))
            return result

    def run(self, api):
        result = {}
        with self.span("Rétention " + self.metadata["version"] + " · " + self.inputs["customer_id"],
                       "AGENT", self.inputs) as output:
            try:
                decision = api.recommend(self.inputs["customer_id"])
                result = pick(decision, DECISION)
                if decision.get("error"):
                    result["error"] = "Accès PostgreSQL impossible"
            except Exception as exc:
                result = {"error": type(exc).__name__}
            output.update(result, nodes=self.nodes, tools=[c["name"] for c in self.calls])
        return result
