"""Courbes calculées à partir des journaux d'apprentissage et des scores sauvegardés."""

from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, PercentFormatter
from sklearn.metrics import precision_recall_curve, roc_curve

INK = "#19334b"
TEAL = "#006d70"
ORANGE = "#b94721"
MUTED = "#526879"


def decimal(value):
    return f"{value:.3f}".replace(".", ",")


def panels(title, subtitle):
    figure = Figure(figsize=(11, 5.3), facecolor="white")
    axes = figure.subplots(1, 2)
    figure.subplots_adjust(left=0.085, right=0.962, wspace=0.32, bottom=0.16, top=0.70)
    figure.text(0.04, 0.90, title, fontsize=17, weight="bold", color=INK)
    figure.text(0.04, 0.825, subtitle, fontsize=10.5, color=MUTED)
    for ax in axes:
        ax.spines[:].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#dce5e9")
        ax.tick_params(length=0, pad=6, colors=MUTED, labelsize=9)
    return figure, axes


def plot_training(history, selection, output):
    size = selection["architecture"]["hidden_size"]
    epoch = selection["epoch"]
    fig, (loss, ap) = panels(
        "Évolution de l’apprentissage du GRU",
        f"3 500 clients d’entraînement et 750 de validation   /   "
        f"Choix sur validation à l’époque {epoch} avec {size} unités",
    )
    chosen = history[history.hidden_size == size]
    loss.set_title(f"Perte binaire du GRU à {size} unités", loc="left", color=INK, weight="bold")
    loss.plot(chosen.epoch, chosen.train_loss, lw=2, color=TEAL, label="Entraînement")
    loss.plot(chosen.epoch, chosen.validation_loss, lw=2, color=ORANGE, label="Validation")
    ap.set_title("Précision moyenne (AP) en validation", loc="left", color=INK, weight="bold")
    for color, (width, rows) in zip((TEAL, ORANGE), history.groupby("hidden_size")):
        ap.plot(rows.epoch, rows.validation_ap, lw=2, color=color, label=f"{width} unités")
    ap.scatter(epoch, selection["validation_ap"], color=INK, s=55, zorder=3)
    for ax in (loss, ap):
        ax.axvline(epoch, ls=":", color=MUTED, lw=1.4)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda n, _: f"{n:.2f}".replace(".", ",")))
        ax.set_xlabel("Époque", labelpad=7, color=INK)
        ax.legend(frameon=False, loc="upper right" if ax is loss else "lower right")
    fig.savefig(output, dpi=145)


def plot_evaluation(frame, metrics, output):
    y = frame["churn"]
    scores = frame["score"]
    fig, (pr, roc) = panels(
        "Classement des risques sur le test réservé",
        f"{len(frame)} clients synthétiques   /   {metrics['departures']} résiliations en juillet   /   "
        f"{metrics['top_departures']} départs parmi les {metrics['top_count']} premiers scores",
    )
    for ax in (pr, roc):
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1.02)
        ax.xaxis.set_major_formatter(PercentFormatter(1))
        ax.yaxis.set_major_formatter(PercentFormatter(1))
    pr.set_xlabel("Rappel", labelpad=7, color=INK)
    pr.set_ylabel("Précision", color=INK)
    roc.set_xlabel("Taux de faux positifs", labelpad=7, color=INK)
    roc.set_ylabel("Taux de vrais positifs", color=INK)
    if metrics["pr_auc_ap"] is not None:
        precision, recall, _ = precision_recall_curve(y, scores)
        pr.set_title("Précision-rappel    AP " + decimal(metrics["pr_auc_ap"]),
                     loc="left", weight="bold", color=INK)
        pr.step(recall[::-1], precision[::-1], where="pre", color=TEAL, lw=1.8)
        pr.axhline(metrics["prevalence"], color=MUTED, ls="--", lw=1.3, label="Prévalence")
        pr.scatter(metrics["recall_at_10"], metrics["precision_at_10"], color=ORANGE,
                   s=55, edgecolors="white", zorder=3, label="Top 10 %")
        pr.legend(frameon=False, loc="upper right")
    else:
        pr.set_title("AP indéfinie, aucun départ")
    if metrics["roc_auc"] is not None:
        fpr, tpr, _ = roc_curve(y, scores)
        roc.set_title("Courbe ROC    AUC " + decimal(metrics["roc_auc"]),
                      loc="left", weight="bold", color=INK)
        roc.plot(fpr, tpr, color=TEAL, lw=2)
        roc.plot([0, 1], [0, 1], color=MUTED, ls="--", lw=1.3, label="Classement aléatoire")
        roc.legend(frameon=False, loc="lower right")
    else:
        roc.set_title("ROC indéfinie, une seule classe")
    fig.savefig(output, dpi=145)
