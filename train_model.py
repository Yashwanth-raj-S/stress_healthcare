import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
import joblib
import os

# -------------------------------------------------
# Generate a simple synthetic dataset for training
# -------------------------------------------------
np.random.seed(42)
n_samples = 500

sleep_hours = np.random.uniform(3, 9, n_samples)
study_hours = np.random.uniform(0, 10, n_samples)
screen_time = np.random.uniform(1, 12, n_samples)
exercise = np.random.randint(0, 2, n_samples)  # 0 = no, 1 = yes
water_intake = np.random.uniform(0.5, 4.0, n_samples)  # liters
mood_level = np.random.randint(1, 11, n_samples)  # 1 to 10

data = pd.DataFrame(
    {
        "sleep_hours": sleep_hours,
        "study_hours": study_hours,
        "screen_time": screen_time,
        "exercise": exercise,
        "water_intake": water_intake,
        "mood_level": mood_level,
    }
)

# Simple rule-based label generation for demonstration:
# Higher stress if very low sleep, very high study, high screen time, low exercise, low water, low mood.
stress_score = (
    (7 - data["sleep_hours"])
    + (data["study_hours"] / 2)
    + (data["screen_time"] / 3)
    + ((1 - data["exercise"]) * 2)
    + (2 - data["water_intake"])
    + ((6 - data["mood_level"]) / 2)
)

labels = []
for s in stress_score:
    if s < 3:
        labels.append("Low")
    elif s < 6:
        labels.append("Medium")
    else:
        labels.append("High")

data["stress_label"] = labels

X = data[
    [
        "sleep_hours",
        "study_hours",
        "screen_time",
        "exercise",
        "water_intake",
        "mood_level",
    ]
]
y = data["stress_label"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

clf = DecisionTreeClassifier(max_depth=5, random_state=42)
clf.fit(X_train, y_train)

acc = clf.score(X_test, y_test)
print(f"Test accuracy: {acc:.2f}")

# Save the model
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "stress_model.pkl")
joblib.dump(clf, MODEL_PATH)
print(f"Model saved to {MODEL_PATH}")
