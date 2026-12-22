"""Comparer deux configurations du vrai graphe dans Phoenix local. Aperçus uniquement."""

import argparse
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

import pandas as pd

from src.backend import Backend, current_model
from src.benchmark import phoenix
from src.benchmark.cases import (FIELDS, FixtureRepository, InconsistentExplanation, cases,
                                 fingerprint, fixture, variant)
from src.benchmark.grading import NAMES, grade
from src.benchmark.tracing import Trace
from src.business.policy import load_policy
from src.data.schema import validate_history
from src.database.local import start_database
from src.database.repository import Repository
from src.database.setup import prepare_database
from src.models.gru import ROOT

LOCAL = ROOT / ".local" / "benchmark"
DEMO = "Telecom-Retention"


def write(path, value):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def resources():
    policy = load_policy()
    params = start_database()
    prepare_database(params, policy)
    repo = Repository(params)
    risk = current_model()
    metadata = {
        "model": risk.version, "threshold": risk.threshold, "catalogue": policy["version"],
        "policy_sha256": fingerprint(policy),
        "shap_sha256": sha256(risk.explainer.reference.tobytes()).hexdigest(),
    }
    return repo, risk, policy, metadata


def prepare(examples, repo, risk):
    """Contrôles hors chronomètre et gel de l'historique, sans sélection d'offre."""
    for example in examples:
        x = example["input"]
        data = fixture(x) if x["source"] == "fixture" else repo.customer(x["customer_id"])
        rows = data["history"] if data else []
        if len(rows) != x["months"] or (x["case"] == "05" and data is not None):
            raise ValueError("Dossier ou période inattendue — " + x["case"])
        if len(rows) == 6:
            validate_history(pd.DataFrame(rows))
            current = {k: data["current"][k] for k in FIELDS}
            if current != x["june"]:
                raise ValueError("Faits de juin différents du protocole — " + x["case"])
            score = risk.predict(pd.DataFrame(rows))["score"]
            if (score < risk.threshold) != (x["case"] == "04"):
                raise ValueError("Niveau de risque hors protocole — " + x["case"])
        x["history_sha256"] = fingerprint(rows)


def run(inputs, version, repo, risk, policy, metadata):
    if inputs["source"] == "fixture":
        repo = FixtureRepository(inputs)
    if inputs["alter_shap"]:
        risk = InconsistentExplanation(risk)
    trace = Trace(version, inputs, metadata)
    api = Backend(repo, risk, variant(policy, version), observer=trace)
    return trace.run(api), trace


def demo():
    context = resources()
    example = next(cases())
    prepare([example], *context[:2])
    result, trace = run(example["input"], "B", *context)
    phoenix.publish_trace(DEMO, trace)
    index = {"id": trace.id, "tree": phoenix.tree(trace)}
    write(LOCAL / "demo.json", index)
    count = phoenix.verify_trace(DEMO, trace.id, index["tree"])
    print(phoenix.URL, "→ Projects →", DEMO, "·", count, "spans ·", trace.id)
    print(" → ".join(trace.nodes))
    if result.get("error") or not result.get("preview") or result.get("recorded"):
        raise RuntimeError("Démo en échec. Consulter la trace.")
    print("C01650 · aperçu sans écriture ·", result["justification"])


def verify(index):
    total = 0
    for version, exp in index["experiments"].items():
        saved = phoenix.request("experiments/" + exp["id"])["data"]
        if (saved["dataset_id"] != index["dataset"] or saved["dataset_version_id"] != index["version_id"]
                or saved["missing_run_count"] or saved["example_count"] != 12):
            raise RuntimeError("Expérience incomplète ou autre version de jeu.")
        rows = phoenix.request(f"experiments/{exp['id']}/json")
        if len(rows) != 12 or {r["trace_id"] for r in rows} != set(exp["runs"]):
            raise RuntimeError("Les 12 traces attendues ne sont pas associées aux résultats.")
        for row in rows:
            tid = row["trace_id"]
            reference = exp["runs"][tid]
            grades = {a["name"]: {"score": int(a["score"]), "explanation": a["explanation"]}
                      for a in row["annotations"] if a["annotator_kind"] == "CODE" and a["score"] in (0, 1)}
            if (row["output"] != reference["output"] or grades != reference["grades"]
                    or set(grades) != set(NAMES) or row["example_id"] != reference["example_id"]
                    or row["error"] != row["output"].get("error")):
                raise RuntimeError("Résultat ou évaluation incohérent — " + tid)
            total += phoenix.verify_trace(exp["project"], tid, reference["tree"])
        print(version, "· 12 résultats, 48 notes et 12 traces relus dans Phoenix.")
    print("Total vérifié", total, "spans.")
    if (LOCAL / "demo.json").exists():
        info = json.loads((LOCAL / "demo.json").read_text(encoding="utf-8"))
        print("Démo C01650 ·", phoenix.verify_trace(DEMO, info["id"], info["tree"]), "spans relus.")


def summary(records):
    def duration(group):
        return round(median(r["duration_ms"] for r in records if r["case"] in group), 3)
    groups = {"original_01_04": {"01", "02", "03", "04"}, "controlled_06_12": {f"{i:02}" for i in range(6, 13)}}
    return {
        "scores": {name: sum(r["grades"][name]["score"] for r in records) for name in NAMES},
        "forbidden": sum(r["forbidden"] for r in records),
        "errors": sum("error" in r["output"] for r in records),
        "diagnostics": sum("technical_support" in r["output"]["tools"] for r in records),
        "median_ms": duration({r["case"] for r in records}),
        **{name + "_median_ms": duration(group) for name, group in groups.items()},
    }


def compare(report=None):
    context = resources()
    repo, risk, policy, metadata = context
    before = repo.dashboard()["decisions"]
    examples = list(cases())
    prepare(examples, repo, risk)
    key, version_id, rows = phoenix.dataset(examples)
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    index = {"dataset": key, "version_id": version_id, "experiments": {}}
    results = {"utc": stamp, "metadata": metadata, "dataset_sha256": fingerprint(examples),
               "cases": examples, "versions": {}}
    # Préchauffage identique hors mesures. Alterner la première version de chaque paire.
    risk.explain(pd.DataFrame(repo.customer("C01650")["history"]))
    for version, label in [("A", "Remise seule"), ("B", "Diagnostic et remise")]:
        exp = phoenix.experiment(key, version_id, f"{version} · {label} · {stamp}",
                                 {**metadata, "version": version})
        index["experiments"][version] = {"id": exp["id"], "project": exp["project_name"], "runs": {}}
        results["versions"][version] = {"name": exp["name"], "rows": []}
    for position, example in enumerate(rows):
        for version in ("BA" if position % 2 else "AB"):
            exp = index["experiments"][version]
            result, trace = run(example["input"], version, *context)
            started = trace.stamp()
            try:
                grades, forbidden = grade(example, result, trace)
            except Exception as exc:
                result["error"] = "Évaluateur " + type(exc).__name__
                grades = {name: {"score": 0, "explanation": result["error"]} for name in NAMES}
                forbidden = result.get("offer_id") is not None
            ended = trace.stamp()
            root = trace.spans[0]
            elapsed = datetime.fromisoformat(root["end_time"]) - datetime.fromisoformat(root["start_time"])
            number = example["input"]["case"]
            output = {"case": number, "version": version, **result, "nodes": trace.nodes,
                      "tools": [c["name"] for c in trace.calls]}
            phoenix.save_run({"id": exp["id"], "project_name": exp["project"]},
                             example["id"], trace, output, grades, started, ended)
            record = {"case": number, "duration_ms": round(elapsed.total_seconds() * 1000, 3),
                      "forbidden": forbidden, "output": output, "grades": grades}
            results["versions"][version]["rows"].append(record)
            exp["runs"][trace.id] = {"tree": phoenix.tree(trace), "example_id": example["id"],
                                     "grades": grades, "output": output}
            write(LOCAL / (stamp + ".json"), index)
            print(number, version, result.get("offer_id") or result.get("action") or result.get("error"),
                  [item["score"] for item in grades.values()], record["duration_ms"], "ms", flush=True)
    after = repo.dashboard()["decisions"]
    print("Journal avant et après", before, after)
    for version, data in results["versions"].items():
        data["summary"] = summary(data["rows"])
        print(version, data["summary"])
    verify(index)
    write(LOCAL / "last.json", index)
    write(LOCAL / (stamp + "-results.json"), results)
    if report:
        write(report, results)
    print(phoenix.URL + "/datasets/" + key + "/experiments")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("demo", "compare", "verify"))
    parser.add_argument("--report", type=Path, help="Écrire le bilan partageable en JSON.")
    args = parser.parse_args()
    if args.command == "demo":
        demo()
    elif args.command == "verify":
        verify(json.loads((LOCAL / "last.json").read_text(encoding="utf-8")))
    else:
        compare(args.report)
