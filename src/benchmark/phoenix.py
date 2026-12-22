"""API REST de Phoenix 23.2.0. HTTP direct sur la boucle locale, sans redirection."""

from http.client import HTTPConnection
import json
from time import sleep
from urllib.parse import quote

from .cases import canonical, fingerprint

URL = "http://127.0.0.1:6006"


def request(path, body=None):
    client = HTTPConnection("127.0.0.1", 6006, timeout=45)
    try:
        data = canonical(body).encode() if body is not None else None
        client.request("POST" if data else "GET", "/v1/" + path, body=data,
                       headers={"Content-Type": "application/json"})
        response = client.getresponse()
        raw = response.read()
        if response.status not in (200, 201, 202):
            raise RuntimeError(f"Phoenix HTTP {response.status} — {path}")
        return json.loads(raw)
    finally:
        client.close()


def dataset(examples):
    name = "Rétention · 12 cas · " + fingerprint(examples)[:10]
    matches = [r for r in request("datasets?name=" + quote(name))["data"] if r["name"] == name]
    if not matches:
        created = request("datasets/upload?sync=true", {
            "name": name, "action": "create", "description": "Catalogue complet retention-v1. Cas 06–11 en mémoire, 12 avec score SHAP altéré.",
            "inputs": [e["input"] for e in examples], "outputs": [e["output"] for e in examples],
        })["data"]
        key = created["dataset_id"]
    else:
        key = matches[0]["id"]
    saved = request(f"datasets/{key}/examples")["data"]
    rows = sorted(saved["examples"], key=lambda e: e["input"]["case"])
    if [{"input": r["input"], "output": r["output"]} for r in rows] != examples:
        raise ValueError("Les références de Phoenix diffèrent du protocole figé.")
    return key, saved["version_id"], rows


def experiment(key, version_id, name, metadata):
    return request(f"datasets/{key}/experiments", {
        "version_id": version_id, "name": name, "metadata": metadata, "repetitions": 1,
    })["data"]


def publish_trace(project, trace):
    path = "projects/" + quote(project, safe="") + "/spans"
    response = request(path, {"data": trace.spans})
    if response["total_queued"] != len(trace.spans):
        raise RuntimeError("Envoi de trace incomplet.")


def save_run(exp, example_id, trace, output, grades, started, ended):
    root = trace.spans[0]
    publish_trace(exp["project_name"], trace)
    run = request(f"experiments/{exp['id']}/runs", {
        "dataset_example_id": example_id, "repetition_number": 1,
        "trace_id": trace.id, "output": output, "error": output.get("error"),
        "start_time": root["start_time"], "end_time": root["end_time"],
    })["data"]
    for name, result in grades.items():
        request("experiment_evaluations", {
            "experiment_run_id": run["id"], "name": name, "annotator_kind": "CODE",
            "result": {**result, "label": "Oui" if result["score"] else "Non"},
            "start_time": started, "end_time": ended,
        })


def verify_trace(project, trace_id, expected):
    path = "projects/" + quote(project, safe="") + "/spans?trace_id=" + trace_id
    for _ in range(30):
        try:
            spans = request(path)["data"]
        except RuntimeError as exc:
            if "HTTP 404" not in str(exc):
                raise
            spans = []
        if len(spans) >= len(expected):
            break
        sleep(0.35)
    actual = {s["context"]["span_id"]: [s["parent_id"], s["name"]] for s in spans}
    if not expected or actual != expected or any(s["context"]["trace_id"] != trace_id for s in spans):
        raise RuntimeError("Arbre incomplet dans Phoenix — " + trace_id)
    return len(spans)


def tree(trace):
    return {s["context"]["span_id"]: [s["parent_id"], s["name"]] for s in trace.spans}
