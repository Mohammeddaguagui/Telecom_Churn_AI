"""Analyse descriptive réservée à l'ensemble d'entraînement."""

from matplotlib.figure import Figure

MONTH_LABELS = ["Janv.", "Févr.", "Mars", "Avr.", "Mai", "Juin"]
USAGE = {"internet_gb": "Internet (Go)", "call_minutes": "Appels (min)"}


def decimal(value, digits=2):
    return f"{value:.{digits}f}".replace(".", ",")


def plot_usage(means, counts, output):
    fig = Figure(figsize=(10, 4.7), facecolor="white")
    axes = fig.subplots(1, 2)
    fig.subplots_adjust(left=0.07, right=0.96, wspace=0.25, bottom=0.16, top=0.70)
    fig.text(0.05, 0.90, "Usage moyen par client avant juillet 2026",
             fontsize=17, weight="bold", color="#18324b")
    fig.text(0.05, 0.83, "Données synthétiques  /  Entraînement uniquement",
             fontsize=10, color="#485f72")
    for ax, (column, title) in zip(axes, USAGE.items()):
        for churn, color, marker, label in [
            (0, "#006b71", "o", "Sans résiliation"),
            (1, "#b24720", "s", "Résiliation en juillet"),
        ]:
            values = means.loc[churn, column].to_numpy()
            ax.plot(MONTH_LABELS, values, color=color, marker=marker, lw=2.5, ms=6,
                    label=f"{label} ({counts[churn]})")
            ax.annotate(decimal(values[-1], 1), (5, values[-1]), xytext=(9, 0),
                        textcoords="offset points", va="center", color=color, weight="bold")
        ax.set_title(title, loc="left", color="#18324b", weight="bold", pad=12)
        ax.set_xlim(-0.15, 5.85)
        ax.margins(y=0.17)
        ax.spines[:].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#dce5e9")
        ax.tick_params(length=0, pad=6, colors="#435466")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper right",
               bbox_to_anchor=(0.97, 0.99), frameon=False, fontsize=10)
    fig.savefig(output, dpi=150)


def write_report(train, train_targets, reports):
    counts = train_targets["churn"].value_counts()
    n = len(train_targets)
    joined = train.merge(train_targets, on="customer_id", validate="many_to_one")
    means = joined.groupby(["churn", "month_end"])[list(USAGE)].mean()
    plot_usage(means, counts, reports / "figures" / "usages.png")
    sample_id = train["customer_id"].min()
    sample = train[train["customer_id"] == sample_id].sort_values("month_end")

    lines = [
        "# Usages avant la résiliation de juillet 2026",
        "",
        f"Analyse limitée aux {n} clients synthétiques de l'entraînement "
        f"({len(train)} relevés de janvier à juin). Chaque client compte une seule fois "
        "dans la répartition des classes.",
        "",
        "## Déséquilibre des classes",
        "",
        "| Situation en juillet | Clients | Part |",
        "| --- | ---: | ---: |",
        f"| Résiliation | {counts[1]} | {decimal(100 * counts[1] / n)} % |",
        f"| Maintien | {counts[0]} | {decimal(100 * counts[0] / n)} % |",
        "",
        f"On compte environ {decimal(counts[0] / counts[1], 1)} maintiens pour un départ. "
        "Prédire systématiquement le maintien manquerait tous les départs.",
        "",
        "## Évolution des moyennes mensuelles",
        "",
        "![Usages moyens par groupe de janvier à juin](figures/usages.png)",
        "",
        "| Groupe défini en juillet | Mesure | Janvier | Juin | Variation relative |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for churn, label in [(1, "Résiliation"), (0, "Maintien")]:
        for column, title in USAGE.items():
            values = means.loc[churn, column]
            start, end = values.iloc[0], values.iloc[-1]
            change = 100 * (end / start - 1)
            lines.append(f"| {label} | {title} | {decimal(start)} | {decimal(end)} "
                         f"| {decimal(change, 1)} % |")

    lines.extend([
        "",
        "Les groupes sont définis après observation de la cible, uniquement pour cette analyse. "
        "Le simulateur augmente la probabilité de résiliation lorsque l'usage Internet baisse. "
        "Cette association est donc en partie construite et ne prouve aucune causalité.",
        "",
        f"## Les six relevés du client fictif {sample_id}",
        "",
        "Exemple choisi par ordre d'identifiant dans l'entraînement. "
        "La dernière colonne indique une promotion dans les trois derniers mois.",
        "",
        "| Fin du mois | Go | Appels (min) | Tarif (MAD) | Ancienneté (mois) | "
        "Contrat | Réclamations | Incidents | Retard (j) | Impayé (MAD) | Promo |",
        "| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |",
    ])
    for row in sample.itertuples():
        lines.append(
            f"| {row.month_end} | {decimal(row.internet_gb)} | {row.call_minutes} | "
            f"{row.monthly_fee_mad} | {row.tenure_months} | {row.contract_type} | "
            f"{row.complaints} | {row.technical_incidents} | {row.payment_delay_days} | "
            f"{decimal(row.outstanding_mad)} | {row.recent_promotion} |"
        )
    (reports / "analyse_entrainement.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Sur {n} clients d'entraînement, {counts[1]} résiliations "
          f"({decimal(100 * counts[1] / n)} %).")
