"""
train_skill_models.py — Train K-Means clustering and skill classifier.

Usage:
  python ml/training/train_skill_models.py

Outputs:
  /models/skill_classifier.pkl
  /models/skill_kmeans.pkl
"""

import numpy as np
import pandas as pd
import joblib
from pathlib import Path
from sklearn.cluster import KMeans
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report, silhouette_score

OUTPUT_DIR = Path("models")
OUTPUT_DIR.mkdir(exist_ok=True)

# ── 1. Generate synthetic training data ──────────────────────────────
np.random.seed(42)
N = 500

print("Generating synthetic student performance data...")

def gen_student(profile_type):
    """Generate plausible performance vectors for different student archetypes."""
    if profile_type == "high":
        return {
            "avg_attention":     np.clip(np.random.normal(80, 10), 50, 100),
            "avg_emotion":       np.clip(np.random.normal(75, 12), 40, 100),
            "avg_quiz_score":    np.clip(np.random.normal(82, 8), 55, 100),
            "avg_participation": np.clip(np.random.normal(78, 10), 50, 100),
            "avg_nlp_clarity":   np.clip(np.random.normal(76, 12), 45, 100),
            "attendance_rate":   np.clip(np.random.normal(92, 5), 70, 100),
            "session_count_norm":np.clip(np.random.normal(90, 8), 60, 100),
            "label": "Advanced"
        }
    elif profile_type == "mid":
        return {
            "avg_attention":     np.clip(np.random.normal(60, 12), 30, 85),
            "avg_emotion":       np.clip(np.random.normal(58, 14), 25, 85),
            "avg_quiz_score":    np.clip(np.random.normal(62, 12), 35, 85),
            "avg_participation": np.clip(np.random.normal(58, 13), 30, 85),
            "avg_nlp_clarity":   np.clip(np.random.normal(57, 14), 28, 82),
            "attendance_rate":   np.clip(np.random.normal(78, 10), 55, 98),
            "session_count_norm":np.clip(np.random.normal(70, 12), 40, 95),
            "label": "Intermediate"
        }
    else:  # low
        return {
            "avg_attention":     np.clip(np.random.normal(35, 12), 5, 60),
            "avg_emotion":       np.clip(np.random.normal(38, 14), 5, 65),
            "avg_quiz_score":    np.clip(np.random.normal(32, 12), 5, 58),
            "avg_participation": np.clip(np.random.normal(30, 13), 5, 55),
            "avg_nlp_clarity":   np.clip(np.random.normal(33, 14), 5, 60),
            "attendance_rate":   np.clip(np.random.normal(58, 14), 20, 82),
            "session_count_norm":np.clip(np.random.normal(45, 15), 10, 75),
            "label": "Beginner"
        }

records = (
    [gen_student("high") for _ in range(N // 3)] +
    [gen_student("mid")  for _ in range(N // 3)] +
    [gen_student("low")  for _ in range(N // 3)]
)

df = pd.DataFrame(records)
feature_cols = [c for c in df.columns if c != "label"]

X = df[feature_cols].values
y = df["label"].values

print(f"Dataset: {len(df)} samples, {len(feature_cols)} features")
print(f"Label distribution:\n{df['label'].value_counts()}")

# ── 2. Train K-Means clustering ───────────────────────────────────
print("\n─── Training K-Means (k=3) ───")
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

kmeans = KMeans(n_clusters=3, random_state=42, n_init=20, max_iter=300)
kmeans.fit(X_scaled)

sil = silhouette_score(X_scaled, kmeans.labels_)
print(f"K-Means inertia: {kmeans.inertia_:.2f}")
print(f"Silhouette score: {sil:.3f}")

# Save K-Means + scaler together
joblib.dump({"kmeans": kmeans, "scaler": scaler}, OUTPUT_DIR / "skill_kmeans.pkl")
print(f"Saved K-Means to {OUTPUT_DIR / 'skill_kmeans.pkl'}")

# ── 3. Train Skill Level Classifier ───────────────────────────────
print("\n─── Training Skill Level Classifier ───")
le = LabelEncoder()
y_enc = le.fit_transform(y)

X_train, X_test, y_train, y_test = train_test_split(X, y_enc, test_size=0.2, random_state=42, stratify=y_enc)

pipeline = Pipeline([
    ("scaler", StandardScaler()),
    ("clf", GradientBoostingClassifier(
        n_estimators=150,
        max_depth=4,
        learning_rate=0.08,
        subsample=0.8,
        random_state=42,
    ))
])

pipeline.fit(X_train, y_train)

# Evaluate
y_pred = pipeline.predict(X_test)
print("\nClassification Report:")
print(classification_report(y_test, y_pred, target_names=le.classes_))

cv_scores = cross_val_score(pipeline, X, y_enc, cv=5, scoring="accuracy")
print(f"5-fold CV accuracy: {cv_scores.mean():.3f} ± {cv_scores.std():.3f}")

# Save classifier + label encoder
joblib.dump({"pipeline": pipeline, "label_encoder": le, "feature_cols": feature_cols},
            OUTPUT_DIR / "skill_classifier.pkl")
print(f"Saved classifier to {OUTPUT_DIR / 'skill_classifier.pkl'}")

# ── 4. Train Job TF-IDF Vectorizer ────────────────────────────────
print("\n─── Fitting Job TF-IDF Vectorizer ───")
from sklearn.feature_extraction.text import TfidfVectorizer

sample_job_descriptions = [
    "python machine learning tensorflow scikit-learn pandas numpy deep learning neural networks",
    "javascript react nodejs typescript html css frontend web development",
    "sql database postgresql mysql data analysis excel tableau reporting",
    "docker kubernetes aws devops ci/cd terraform linux cloud infrastructure",
    "python fastapi rest api microservices postgresql redis backend development",
    "pytorch deep learning computer vision nlp transformers bert gpt research",
    "data scientist machine learning statistics hypothesis testing a/b testing",
    "java spring boot microservices kafka rabbitmq distributed systems",
    "communication leadership agile scrum product management roadmap stakeholder",
    "aws azure gcp cloud architect serverless lambda security networking",
]

tfidf = TfidfVectorizer(max_features=5000, stop_words="english", ngram_range=(1, 2))
job_matrix = tfidf.fit_transform(sample_job_descriptions)

joblib.dump({"vectorizer": tfidf, "matrix": job_matrix.toarray()},
            OUTPUT_DIR / "job_match_vectorizer.pkl")
print(f"Saved TF-IDF vectorizer to {OUTPUT_DIR / 'job_match_vectorizer.pkl'}")
print(f"Vocabulary size: {len(tfidf.vocabulary_)}")

print("\n✅ All models trained and saved successfully!")
