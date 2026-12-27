"""Flag tomorrow as Unhealthy-or-worse with logistic regression."""

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score, classification_report, confusion_matrix,
    precision_score, recall_score, roc_auc_score,
)  # fmt: skip
from sklearn.pipeline import Pipeline

from pulse.ml import (
    FEATURES, TARGET, UNHEALTHY_PM25, build_daily_frame, make_preprocessor,
    split_by_date,
)  # fmt: skip

hourly = pd.read_csv("data/multiyear/pulse_hourly_2022_2025.csv", parse_dates=["time"])
labeled = build_daily_frame(hourly).dropna(subset=[TARGET])
labeled["unhealthy_next"] = labeled[TARGET] >= UNHEALTHY_PM25
train, test = split_by_date(labeled, "2025-01-01")
y_train, y_test = train["unhealthy_next"], test["unhealthy_next"]
print(f"positive rate: train {y_train.mean():.1%}, test {y_test.mean():.1%}")

today_flag = test["pm25_mean"].fillna(test["pm25_roll7"]) >= UNHEALTHY_PM25
print(f"persistence: precision {precision_score(y_test, today_flag):.3f}, "
      f"recall {recall_score(y_test, today_flag):.3f}")

clf = Pipeline([
    ("prep", make_preprocessor()),
    ("model", LogisticRegression(C=1.0, class_weight="balanced", max_iter=1000)),
])  # fmt: skip
clf.fit(train[FEATURES], y_train)
proba = clf.predict_proba(test[FEATURES])[:, 1]
pred = proba >= 0.5
print(classification_report(y_test, pred, target_names=["ok", "unhealthy"],
                            digits=3))  # fmt: skip
print("confusion matrix [[TN FP] [FN TP]]:\n", confusion_matrix(y_test, pred))
print(f"ROC-AUC {roc_auc_score(y_test, proba):.4f}, "
      f"average precision {average_precision_score(y_test, proba):.4f}")

for threshold in (0.2, 0.5, 0.8):
    flagged = proba >= threshold
    print(f"threshold {threshold:.1f}: flagged {flagged.sum():3d} days, "
          f"precision {precision_score(y_test, flagged):.3f}, "
          f"recall {recall_score(y_test, flagged):.3f}")
