"""Inter-annotator agreement on expected_behavior labels."""

from itertools import combinations
from pathlib import Path

import pandas as pd
from sklearn.metrics import cohen_kappa_score
from statsmodels.stats.inter_rater import aggregate_raters, fleiss_kappa

LABELS = Path("data/eval/labels")


def cohen_by_hand(a: pd.Series, b: pd.Series) -> float:
    """kappa = (p_o - p_e) / (1 - p_e)."""
    p_o = (a == b).mean()
    pa, pb = a.value_counts(normalize=True), b.value_counts(normalize=True)
    p_e = sum(pa.get(k, 0) * pb.get(k, 0) for k in set(pa.index) | set(pb.index))
    return (p_o - p_e) / (1 - p_e)


def main() -> None:
    frames = {
        p.stem.removeprefix("annotator_"): pd.read_csv(p, index_col="id")["behavior"]
        for p in sorted(LABELS.glob("annotator_*.csv"))
    }
    labels = pd.DataFrame(frames)
    print(labels.apply(pd.Series.value_counts).fillna(0).astype(int), "\n")

    for x, y in combinations(labels.columns, 2):
        agree = (labels[x] == labels[y]).mean()
        k_sk = cohen_kappa_score(labels[x], labels[y])
        k_hand = cohen_by_hand(labels[x], labels[y])
        print(
            f"{x} vs {y}: agreement {agree:.3f}  kappa {k_sk:.3f} "
            f"(by hand {k_hand:.3f})"
        )

    table, _ = aggregate_raters(labels.to_numpy())  # items x categories counts
    print(f"\nFleiss kappa, 3 raters: {fleiss_kappa(table):.3f}")


    disputed = labels[labels.nunique(axis=1) > 1]
    print(f"\n{len(disputed)} cases go to adjudication:")
    print(disputed.to_string())


if __name__ == "__main__":
    main()
