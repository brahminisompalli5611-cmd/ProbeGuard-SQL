# Iris flower classification

An interactive machine-learning project based on the supplied Iris classification brief. It includes data exploration, descriptive statistics, species visualisations, a Logistic Regression classifier, evaluation metrics, and a prediction form.

## What is improved from the brief

- Uses scikit-learn's built-in canonical Iris dataset, so no Kaggle download is required.
- Uses a stratified 80/20 split for balanced evaluation.
- Places `StandardScaler` and `LogisticRegression` in one pipeline. The scaler is fitted only on training data, avoiding test-data leakage.
- Reports accuracy, a confusion matrix, and precision/recall/F1 scores.

## Run locally

```powershell
cd iris-flower-classification
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Open the local address shown by Streamlit (normally `http://localhost:8501`).
