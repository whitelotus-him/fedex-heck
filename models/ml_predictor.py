"""
FedEx DCA Platform - Simple ML Predictor

Purpose:
- Provide a reusable function to add a `default_probability` column
  to a pandas DataFrame of cases using a basic RandomForest model.

This is a simplified stand-in for a real FedEx-scale model.
"""

from typing import List

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split


FEATURE_COLUMNS: List[str] = ["days_overdue", "risk_score"]


def add_default_probability(df: pd.DataFrame) -> pd.DataFrame:
    """
    Given a DataFrame with at least `days_overdue` and `risk_score`,
    train a simple RandomForest on a synthetic target and add
    `default_probability` column.

    Notes:
    - In this prototype we don't have real labels, so we synthesize a
      pseudo-target: higher risk_score => more likely default.
    - In production, this would be replaced with a model trained on
      historical default outcomes.
    """
    if df.empty:
        df["default_probability"] = 0.0
        return df

    missing_cols = [c for c in FEATURE_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"DataFrame missing required columns: {missing_cols}")

    X = df[FEATURE_COLUMNS].copy()

    # Synthetic target: treat risk_score >= 75 as default=1, others 0
    y = df["risk_score"].apply(lambda x: 1 if x >= 75 else 0)

    # Check if we have both classes
    unique_classes = y.unique()
    
    if len(unique_classes) == 1:
        # Only one class present, assign uniform probability
        default_prob = 0.8 if unique_classes[0] == 1 else 0.2
        df = df.copy()
        df["default_probability"] = default_prob
        return df

    # Train/test split (mostly for demonstration)
    if len(df) < 4:
        # Too few samples, just assign based on risk_score
        df = df.copy()
        df["default_probability"] = df["risk_score"] / 100.0
        return df

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = RandomForestClassifier(n_estimators=50, random_state=42)
    model.fit(X_train, y_train)

    # Predict probabilities for all rows
    probs = model.predict_proba(X)
    
    # Handle case where model might return only 1 column
    if probs.shape[1] == 1:
        # Only one class predicted
        df = df.copy()
        df["default_probability"] = probs[:, 0] if y_train.iloc[0] == 1 else 1 - probs[:, 0]
    else:
        # Normal case: [:, 1] is probability of class 1 (default)
        df = df.copy()
        df["default_probability"] = probs[:, 1]

    return df


if __name__ == "__main__":
    # Simple self-test
    sample = pd.DataFrame(
        {
            "days_overdue": [10, 40, 70, 110],
            "risk_score": [10, 25, 50, 100],
        }
    )
    result = add_default_probability(sample)
    print(result)
