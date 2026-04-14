import pickle
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

# -------------------------------
# 🔹 Sample Training Data
# -------------------------------

texts = [
    "python machine learning data science",
    "deep learning neural networks ai",
    "java spring backend development",
    "react frontend javascript ui ux",
    "communication teamwork leadership",
    "problem solving critical thinking",
]

labels = [
    "technical",
    "technical",
    "technical",
    "technical",
    "soft_skill",
    "soft_skill",
]

# -------------------------------
# 🔹 Train Vectorizer
# -------------------------------

vectorizer = TfidfVectorizer()
X = vectorizer.fit_transform(texts)

# -------------------------------
# 🔹 Train Model
# -------------------------------

model = LogisticRegression()
model.fit(X, labels)

# -------------------------------
# 🔹 Save files
# -------------------------------

with open("models/skill_classifier.pkl", "wb") as f:
    pickle.dump(model, f)

with open("models/job_match_vectorizer.pkl", "wb") as f:
    pickle.dump(vectorizer, f)

print("✅ Models trained & saved successfully!")