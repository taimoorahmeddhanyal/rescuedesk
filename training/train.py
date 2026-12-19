import json
import os
import joblib
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "app", "data", "incidents.csv")
MODELS_DIR = os.path.join(BASE_DIR, "app", "models")

SEV_FEATURES = ["water_level_m", "rainfall_mm_h", "temp_c", "smoke_aqi", "structural_risk", "trapped_count"]
AUTH_FEATURES = SEV_FEATURES + ["has_image", "desc_len"]


def main():
    os.makedirs(MODELS_DIR, exist_ok=True)
    df = pd.read_csv(DATA_PATH)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    # Severity benchmark
    X_s_tr, X_s_te, y_s_tr, y_s_te = train_test_split(
        df[SEV_FEATURES], df["severity"], test_size=0.2, random_state=42, stratify=df["severity"]
    )
    candidates = {
        "random_forest": RandomForestClassifier(n_estimators=200, max_depth=10, min_samples_leaf=3, random_state=42),
        "gradient_boosting": GradientBoostingClassifier(n_estimators=140, max_depth=4, learning_rate=0.07, random_state=42),
        "logistic_regression": Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, random_state=42))]),
    }

    leaderboard = []
    best_sev_model = None
    best_sev_f1 = -1.0
    for key, clf in candidates.items():
        clf.fit(X_s_tr, y_s_tr)
        preds = clf.predict(X_s_te)
        acc = round(accuracy_score(y_s_te, preds) * 100, 2)
        f1 = round(f1_score(y_s_te, preds, average="macro") * 100, 2)
        cv_f1 = round(float(cross_val_score(clf, df[SEV_FEATURES], df["severity"], cv=cv, scoring="f1_macro").mean()) * 100, 2)
        joblib.dump(clf, os.path.join(MODELS_DIR, f"severity_{key}.joblib"))
        leaderboard.append({
            "id": key,
            "name": key.replace("_", " ").title(),
            "accuracy_pct": acc,
            "macro_f1_pct": f1,
            "cv_macro_f1_pct": cv_f1,
            "test_samples": int(len(X_s_te)),
        })
        if f1 > best_sev_f1:
            best_sev_f1 = f1
            best_sev_model = (key, clf, preds)

    leaderboard.sort(key=lambda m: (m["macro_f1_pct"], m["cv_macro_f1_pct"]), reverse=True)
    best_key, best_clf, best_preds = best_sev_model
    joblib.dump(best_clf, os.path.join(MODELS_DIR, "severity_rf.joblib"))

    # Authenticity model
    X_a_tr, X_a_te, y_a_tr, y_a_te = train_test_split(
        df[AUTH_FEATURES], df["is_authentic"], test_size=0.2, random_state=42, stratify=df["is_authentic"]
    )
    auth_clf = RandomForestClassifier(n_estimators=160, max_depth=8, min_samples_leaf=3, random_state=42)
    auth_clf.fit(X_a_tr, y_a_tr)
    auth_preds = auth_clf.predict(X_a_te)
    joblib.dump(auth_clf, os.path.join(MODELS_DIR, "authenticity_rf.joblib"))

    report = {
        "project": "RescueDesk",
        "version": "4.0.0",
        "dataset_rows": int(len(df)),
        "best_severity_model": best_key,
        "leaderboard": leaderboard,
        "severity_model": {
            "accuracy_pct": round(accuracy_score(y_s_te, best_preds) * 100, 2),
            "macro_f1_pct": round(f1_score(y_s_te, best_preds, average="macro") * 100, 2),
            "confusion_matrix": confusion_matrix(y_s_te, best_preds).tolist(),
            "classification_report": classification_report(y_s_te, best_preds, output_dict=True),
        },
        "authenticity_model": {
            "accuracy_pct": round(accuracy_score(y_a_te, auth_preds) * 100, 2),
            "macro_f1_pct": round(f1_score(y_a_te, auth_preds, average="macro") * 100, 2),
            "confusion_matrix": confusion_matrix(y_a_te, auth_preds).tolist(),
        },
    }
    with open(os.path.join(MODELS_DIR, "metadata.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(json.dumps({"best_severity_model": best_key, "leaderboard": leaderboard, "auth": report["authenticity_model"]}, indent=2))


if __name__ == "__main__":
    main()
