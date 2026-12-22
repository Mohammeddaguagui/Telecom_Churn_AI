"""Initialiser le schéma et charger les historiques sans écraser de ligne existante."""

from io import StringIO
from pathlib import Path

import pandas as pd
from psycopg.types.json import Jsonb

from src.business.policy import load_policy
from src.data.schema import HISTORY_COLUMNS, validate_history
from .local import ROOT, connect, start_database


def prepare_database(params, policy, *, import_missing=False):
    with connect(params) as conn:
        # Sérialiser les initialisations concurrentes de la future application.
        conn.execute("SELECT pg_advisory_xact_lock(72451966)")
        conn.execute(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
        for priority, offer in enumerate(policy["offers"]):
            conn.execute("""
                INSERT INTO telecom.offers (policy_version, offer_id, priority, definition)
                VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING
            """, (policy["version"], offer["offer_id"], priority, Jsonb(offer)))
        catalog = conn.execute("""
            SELECT definition FROM telecom.offers WHERE policy_version = %s ORDER BY priority
        """, (policy["version"],)).fetchall()
        if [r["definition"] for r in catalog] != policy["offers"]:
            raise ValueError("Catalogue divergent. Attribuer une nouvelle version aux règles modifiées.")

        inserted = {"customers": 0, "months": 0}
        if import_missing or not conn.execute("SELECT 1 FROM telecom.customers LIMIT 1").fetchone():
            history = pd.read_csv(ROOT / "data" / "raw" / "history.csv")
            validate_history(history)
            stream = StringIO()
            history[HISTORY_COLUMNS].to_csv(stream, index=False, header=False)
            conn.execute("CREATE TEMP TABLE incoming (LIKE telecom.history) ON COMMIT DROP")
            with conn.cursor().copy("COPY incoming FROM STDIN WITH (FORMAT CSV)") as loader:
                loader.write(stream.getvalue())
            inserted["customers"] = conn.execute("""
                INSERT INTO telecom.customers SELECT DISTINCT customer_id FROM incoming
                ON CONFLICT DO NOTHING
            """).rowcount
            inserted["months"] = conn.execute("""
                INSERT INTO telecom.history SELECT * FROM incoming ON CONFLICT DO NOTHING
            """).rowcount
        return inserted


if __name__ == "__main__":
    counts = prepare_database(start_database(), load_policy(), import_missing=True)
    print(f"Ajouts validés en base : {counts['customers']} clients, {counts['months']} relevés.")
