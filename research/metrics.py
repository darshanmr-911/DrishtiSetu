import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import softmax, log_softmax
from sklearn.metrics import (
    classification_report,
    cohen_kappa_score,
    confusion_matrix,
    roc_auc_score,
)


def fit_temperature(logits, labels):
    def loss(t):
        return -log_softmax(logits / t, axis=1)[np.arange(len(labels)), labels].mean()

    result = minimize_scalar(loss, bounds=(0.05, 20), method="bounded")
    if not result.success:
        raise ValueError("Temperature fitting failed")
    return float(result.x)


def evaluate(labels, probs, groups, seed):
    pred = probs.argmax(1)
    confidence = probs.max(1)
    correct = pred == labels
    cm = confusion_matrix(labels, pred, labels=range(5))
    report = classification_report(labels, pred, output_dict=True, zero_division=0)
    for i in range(5):
        negatives = len(labels) - cm[i].sum()
        report[str(i)]["specificity"] = float(
            1 - (cm[:, i].sum() - cm[i, i]) / negatives
        )
        report[str(i)]["sensitivity"] = report[str(i)]["recall"]
    bins = np.minimum((confidence * 10).astype(int), 9)
    ece = sum(
        abs((confidence[bins == i] - correct[bins == i]).sum()) for i in range(10)
    )
    rng = np.random.default_rng(seed)
    _, ids = np.unique(groups, return_inverse=True)
    hits, counts = np.bincount(ids, weights=correct), np.bincount(ids)
    scores = []
    for _ in range(1000):
        idx = rng.integers(len(counts), size=len(counts))
        scores.append(hits[idx].sum() / counts[idx].sum())
    return dict(
        report=report,
        confusion=cm.tolist(),
        ece=float(ece / len(labels)),
        auc_ovr_macro=float(roc_auc_score(labels, probs, multi_class="ovr")),
        kappa=float(cohen_kappa_score(labels, pred, weights="quadratic")),
        accuracy_ci95=np.quantile(scores, [0.025, 0.975]).tolist(),
    )
