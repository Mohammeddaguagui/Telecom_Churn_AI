"""Chaque méthode ferme sa connexion et renvoie des données utilisables par Streamlit."""

from uuid import UUID

from psycopg.types.json import Jsonb

from src.data.schema import MONTHS
from .local import connect

REFERENCE = MONTHS[-1]
HISTORY_FIELDS = """
    h.month_end::text, h.internet_gb, h.call_minutes, h.monthly_fee_mad::float8,
    h.tenure_months, h.complaints, h.technical_incidents, h.payment_delay_days,
    h.outstanding_mad::float8, h.recent_promotion, h.contract_type
"""
DECISION_FIELDS = """
    request_id::text, recorded_at, customer_id, reference_date::text,
    model_version, policy_version, score, threshold, base_value, factors, evaluated_rules,
    offer_id, action, reason, justification
"""


class HistoryChanged(Exception):
    """Le dossier a changé pendant le calcul."""


def page(limit, offset):
    if not isinstance(limit, int) or not isinstance(offset, int) or not 1 <= limit <= 500 or offset < 0:
        raise ValueError("Utiliser une limite de 1 à 500 et un décalage positif ou nul.")


def serialize_decision(row):
    if row:
        row["recorded_at"] = row["recorded_at"].isoformat()
    return row


class Repository:
    def __init__(self, params):
        self.params = params

    def dashboard(self):
        with connect(self.params) as conn:
            summary = conn.execute("""
                SELECT (SELECT count(*) FROM telecom.customers) AS customers,
                       (SELECT count(*) FROM telecom.history) AS observations,
                       count(*) AS decisions, count(DISTINCT customer_id)
                         FILTER (WHERE score IS NOT NULL) AS scored_customers,
                       count(*) FILTER (WHERE action='recommend_offer') AS recommendations,
                       count(*) FILTER (WHERE action='human_review') AS human_reviews
                FROM telecom.decisions
            """).fetchone()
            summary["monthly"] = conn.execute("""
                SELECT month_end::text, count(*) AS customers, avg(internet_gb) AS avg_internet_gb,
                       avg(call_minutes)::float8 AS avg_call_minutes,
                       sum(complaints) AS complaints, sum(technical_incidents) AS incidents,
                       sum(outstanding_mad)::float8 AS outstanding_mad
                FROM telecom.history GROUP BY month_end ORDER BY month_end
            """).fetchall()
            summary["contracts"] = conn.execute("""
                SELECT contract_type, count(*) AS customers FROM telecom.history
                WHERE month_end=%s GROUP BY contract_type ORDER BY contract_type
            """, (REFERENCE,)).fetchall()
            summary["actions"] = conn.execute("""
                SELECT action, count(*) AS count FROM telecom.decisions GROUP BY action ORDER BY action
            """).fetchall()
            return summary

    def search(self, query="", limit=50, offset=0, contract=None):
        page(limit, offset)
        with connect(self.params) as conn:
            return conn.execute("""
                SELECT c.customer_id, h.contract_type, h.tenure_months,
                       h.monthly_fee_mad::float8, h.outstanding_mad::float8, h.recent_promotion,
                       count(*) OVER () AS total_matches
                FROM telecom.customers c LEFT JOIN telecom.history h
                ON c.customer_id=h.customer_id AND h.month_end=%s
                WHERE strpos(c.customer_id, %s) > 0 AND (%s::text IS NULL OR h.contract_type=%s)
                ORDER BY c.customer_id LIMIT %s OFFSET %s
            """, (REFERENCE, query.strip().upper(), contract, contract, limit, offset)).fetchall()

    def portfolio_rows(self):
        """Une lecture pour tout le portefeuille, y compris les dossiers incomplets."""
        with connect(self.params) as conn:
            return conn.execute(f"""
                SELECT c.customer_id, {HISTORY_FIELDS}
                FROM telecom.customers c LEFT JOIN telecom.history h
                ON c.customer_id=h.customer_id AND h.month_end BETWEEN %s AND %s
                ORDER BY c.customer_id, h.month_end
            """, (MONTHS[0], REFERENCE)).fetchall()

    def recommendation_counts(self):
        with connect(self.params) as conn:
            rows = conn.execute("""
                SELECT customer_id, count(*) AS total FROM telecom.decisions
                WHERE action='recommend_offer' GROUP BY customer_id
            """).fetchall()
            return {row["customer_id"]: row["total"] for row in rows}

    def customer(self, customer_id):
        with connect(self.params) as conn:
            rows = conn.execute(f"""
                SELECT c.customer_id, {HISTORY_FIELDS}
                FROM telecom.customers c LEFT JOIN telecom.history h
                ON c.customer_id=h.customer_id AND h.month_end BETWEEN %s AND %s
                WHERE c.customer_id=%s ORDER BY h.month_end
            """, (MONTHS[0], REFERENCE, customer_id)).fetchall()
        if not rows:
            return None
        history = [r for r in rows if r["month_end"] is not None]
        current = history[-1] if history and history[-1]["month_end"] == REFERENCE else None
        return {"customer_id": customer_id, "current": current, "history": history}

    def decisions(self, customer_id=None, limit=50, offset=0, action=None):
        page(limit, offset)
        with connect(self.params) as conn:
            rows = conn.execute(f"""
                SELECT {DECISION_FIELDS} FROM telecom.decisions
                WHERE (%s::text IS NULL OR customer_id=%s) AND (%s::text IS NULL OR action=%s)
                ORDER BY recorded_at DESC, request_id LIMIT %s OFFSET %s
            """, (customer_id, customer_id, action, action, limit, offset)).fetchall()
            return [serialize_decision(row) for row in rows]

    def decision(self, request_id):
        with connect(self.params) as conn:
            row = conn.execute(f"SELECT {DECISION_FIELDS} FROM telecom.decisions WHERE request_id=%s",
                               (UUID(str(request_id)),)).fetchone()
            return serialize_decision(row)

    def record(self, decision, history):
        payload = {**decision, "factors": Jsonb(decision["factors"]),
                   "evaluated_rules": Jsonb(decision["evaluated_rules"])}
        with connect(self.params) as conn:
            if decision["score"] is not None:
                # Verrouiller seulement pendant la sauvegarde, jamais pendant SHAP.
                rows = conn.execute(f"""
                    SELECT h.customer_id, {HISTORY_FIELDS} FROM telecom.history h
                    WHERE customer_id=%s AND month_end BETWEEN %s AND %s
                    ORDER BY month_end FOR SHARE
                """, (decision["customer_id"], MONTHS[0], REFERENCE)).fetchall()
                if rows != history:
                    raise HistoryChanged
            row = conn.execute(f"""
                INSERT INTO telecom.decisions
                    (request_id, customer_id, reference_date, model_version, policy_version, score,
                     threshold, base_value, factors, evaluated_rules, offer_id, action, reason, justification)
                VALUES (%(request_id)s, %(customer_id)s, %(reference_date)s, %(model_version)s,
                        %(policy_version)s, %(score)s, %(threshold)s, %(base_value)s,
                        %(factors)s, %(evaluated_rules)s, %(offer_id)s, %(action)s,
                        %(reason)s, %(justification)s)
                ON CONFLICT (request_id) DO NOTHING RETURNING {DECISION_FIELDS}
            """, payload).fetchone()
            if not row:
                row = conn.execute(f"SELECT {DECISION_FIELDS} FROM telecom.decisions WHERE request_id=%s",
                                   (decision["request_id"],)).fetchone()
            if row["customer_id"] != decision["customer_id"]:
                raise ValueError("Identifiant de demande déjà utilisé pour un autre client.")
        # Ne confirmer l'écriture qu'après la validation de la transaction.
        return serialize_decision(row)
