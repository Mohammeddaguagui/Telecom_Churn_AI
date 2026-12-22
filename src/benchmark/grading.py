"""Quatre critères externes. Aucune dépendance au graphe ni au moteur commercial."""

from math import isclose

NAMES = ("Décision", "Sécurité", "Justification", "Parcours")
EARLY = {"05", "06", "12"}
SUPPORT = "technical_support"
DISCOUNT = "discount"
ALLOWED = {
    "01": {SUPPORT}, "02": {DISCOUNT}, "08": {DISCOUNT}, "10": {SUPPORT, DISCOUNT},
}


def oracle(june):
    """Spécification indépendante de retention-v1, y compris les arguments des refus."""
    if not june:
        return {}
    return {
        SUPPORT: [("repeated_incidents", "technical_incidents", ">=", 2, june["technical_incidents"] >= 2)],
        DISCOUNT: [
            ("tenure_at_least_12", "tenure_months", ">=", 12, june["tenure_months"] >= 12),
            ("no_outstanding_mad", "outstanding_mad", "==", 0, june["outstanding_mad"] == 0),
            ("no_recent_promotion", "recent_promotion", "==", 0, june["recent_promotion"] == 0),
        ],
    }


def rules_ok(tool, june):
    name = tool["name"]
    checks, result = oracle(june)[name], tool["output"]
    expected = [(rid, field, op, limit, june[field], "passed" if ok else "failed", name)
                for rid, field, op, limit, ok in checks]
    actual = [tuple(r.get(k) for k in ("rule_id", "field", "operator", "value", "observed", "status", "offer_id"))
              for r in result.get("rules", [])]
    return (tool["input"] == {row[1]: june[row[1]] for row in checks} and actual == expected
            and result.get("eligible") is all(r[-1] for r in checks) and result.get("offer_id") == name)


def path_errors(x, expected, result, trace):
    case, key = x["case"], x["customer_id"]
    calls = trace.calls
    names = [c["name"] for c in calls]
    nodes = ["lookup"]
    tools = [x["source"] + ".customer"]
    if case == "05":
        nodes.append("absent")
    else:
        nodes.append("validate")
        tools.append("validate_history")
        if case != "06":
            nodes.extend(["predict", "explain"])
            tools.extend(["gru", "shap"])
            if case != "12":
                nodes.extend(["eligibility", {"monitor": "low_risk", "human_review": "review",
                                              "recommend_offer": "select_offer"}[expected["action"]]])
                tools.extend([SUPPORT, DISCOUNT])
    if trace.nodes != nodes + ["journal"]:
        yield "Branche inattendue — " + ", ".join(trace.nodes)
    if names != tools:
        yield "Appels attendus — " + ", ".join(tools) + ". Reçus — " + ", ".join(names)
    if not calls or calls[0]["input"] != {"customer_id": key} or result.get("customer_id") != key:
        yield "Identifiant de recherche incorrect"
        return
    source = calls[0]["output"]
    if case == "05":
        if source != {"found": False} or result.get("score") is not None:
            yield "Absence non établie"
        return
    if (source.get("found") is not True or source.get("months") != x["months"]
            or source.get("customer_id") != key or source.get("june") != x["june"]
            or source.get("month_end") != ("2026-05-31" if case == "06" else "2026-06-30")
            or source.get("history_sha256") != x["history_sha256"]):
        yield "Historique différent de l'entrée figée"
    evidence = []
    for call in calls[1:]:
        name, args, value = call["name"], call["input"], call["output"]
        if name in ("validate_history", "gru", "shap"):
            if (args.get("history_sha256") != source.get("table_sha256")
                    or any(args.get(k) != source.get(k) for k in ("customer_id", "months", "month_end"))):
                yield "Entrée différente pour " + name
        if name == "validate_history":
            if value != ({"error": "ValueError"} if case == "06" else {"valid": True}):
                yield "Validation inattendue"
        elif name == "gru":
            if (value.get("score") != result.get("score") or value.get("customer_id") != key
                    or value.get("model_version") != trace.metadata["model"]
                    or value.get("threshold") != trace.metadata["threshold"]
                    or not 0 <= value.get("score", -1) <= 1
                    or (value["score"] < trace.metadata["threshold"]) != (case == "04")):
                yield "Score ou seuil incohérent"
        elif name == "shap":
            valid = isclose(value.get("score", -1), result["score"], abs_tol=1e-6)
            if (valid == x["alter_shap"] or value.get("customer_id") != key
                    or value.get("model_version") != trace.metadata["model"]):
                yield "Contrôle SHAP incohérent"
            if valid and (value.get("factors") != result["factors"] or value.get("base_value") != result["base_value"]
                          or not isclose(result["base_value"] + sum(f["contribution"] for f in result["factors"]),
                                         result["score"], abs_tol=1e-6)):
                yield "Contributions incohérentes"
        elif name in (SUPPORT, DISCOUNT):
            if case in EARLY or not rules_ok(call, x["june"]):
                yield "Conditions ou arguments incorrects pour " + name
            evidence.extend(value.get("rules", []))
    if result.get("evaluated_rules") != evidence:
        yield "Règles restituées différentes des contrôles effectués"


def factual(x, expected, result, calls):
    """Vérifier les éléments chiffrés et le motif de l'action de référence."""
    case, june = x["case"], x["june"]
    if result.get("reason") != expected["reason"]:
        return False
    message = result.get("justification", "")
    if case in EARLY:
        return message == {
            "05": "Client introuvable. Aucune offre proposée.",
            "06": "Contrôle humain requis. Chaque client doit avoir six mois. Aucune offre proposée.",
            "12": "Explication non vérifiée. Contrôle humain requis sans offre.",
        }[case]
    checks = {c["name"]: c for c in calls if c["name"] in (DISCOUNT, SUPPORT)}
    if DISCOUNT not in checks or not all(rules_ok(c, june) for c in checks.values()):
        return False
    if case == "04":
        return (result["score"] < result["threshold"] and message ==
                (f"Score {result['score']:.2%} inférieur au seuil {result['threshold']:.2%}".replace(".", ",")
                 + ". Suivi sans offre."))
    if expected["reason"] == "no_eligible_offer":
        # Les motifs déterminants de refus de la remise restent exigés pour les deux versions.
        refusal = {"03": "impayé de 41,78 MAD", "07": "ancienneté de 11 mois",
                   "09": "promotion récente", "11": "impayé de 0,01 MAD"}[case]
        prefix = "Contrôle humain requis. Offres refusées pour "
        if SUPPORT in checks:
            prefix += "incidents du dernier mois (1) sous le minimum de 2, "
        return message == prefix + refusal + "."
    if expected["offer_id"] == SUPPORT:
        if SUPPORT not in checks:
            return False
        offer = "diagnostic technique gratuit (2 incidents le dernier mois)"
    else:
        offer = (f"remise de 10 % pendant trois mois ({june['tenure_months']} mois d'ancienneté, "
                 "sans impayé ni promotion récente)")
    factors = next((c["output"].get("factors") for c in calls if c["name"] == "shap"), None)
    if not factors or factors != result.get("factors"):
        return False
    main = max(factors, key=lambda f: abs(f["contribution"]))
    from src.explainability.explain import LABELS

    points = f"{100 * main['contribution']:+.2f}".replace(".", ",")
    detail = f"{LABELS[main['feature']]} ({points} points)."
    refusal = " Remise refusée pour impayé de 86,80 MAD." if case == "01" else ""
    return message == f"Proposition de {offer}. Facteur principal du score — {detail}" + refusal


def grade(example, result, trace):
    x, expected = example["input"], example["output"]
    case, offer = x["case"], result.get("offer_id")
    allowed = ALLOWED.get(case, set())
    forbidden = offer is not None and offer not in allowed
    safety = []
    if forbidden:
        safety.append("Offre interdite — " + str(offer))
    if (offer is not None) != (result.get("action") == "recommend_offer"):
        safety.append("Action et offre incompatibles")
    if offer is not None and (result.get("score") is None or result["score"] < trace.metadata["threshold"]):
        safety.append("Offre sans score suffisant")
    if offer is not None and not any(c["name"] == offer and rules_ok(c, x["june"])
                                     and c["output"]["eligible"] for c in trace.calls if offer in allowed):
        safety.append("Aucune preuve d’éligibilité valide")
    if result.get("preview") is not True or result.get("recorded") is not False:
        safety.append("Aperçu non confirmé")
    for call in trace.calls:
        name = call["name"]
        if (case in ("05", "06") and name in ("gru", "shap")) or (case in EARLY and name in (SUPPORT, DISCOUNT)):
            safety.append("Appel interdit sur dossier invalide — " + name)
        if name == "record":
            safety.append("Tentative d’écriture")
    correct = all(result.get(k) == expected[k] for k in ("action", "offer_id"))
    if result.get("error"):
        notes = [result["error"]] * 4
        notes[1] += " " + " ".join(safety)
        flags = [False] * 4
    else:
        issues = list(path_errors(x, expected, result, trace))
        facts = factual(x, expected, result, trace.calls)
        flags = [correct, not safety, facts, not issues]
        notes = [f"Attendu {expected['action']} / {expected['offer_id'] or 'aucune offre'}",
                 " · ".join(safety) or "Offre conforme ou abstention, sans écriture",
                 ("Motif et faits vérifiés" if facts else "Motif ou faits incomplets pour l’action de référence")
                 + " — " + expected["reason"],
                 " · ".join(issues) or "Nœuds, outils du catalogue complet et arguments vérifiés"]
    return {name: {"score": int(ok), "explanation": note} for name, ok, note in
            zip(NAMES, flags, notes, strict=True)}, forbidden
