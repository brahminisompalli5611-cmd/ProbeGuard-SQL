"""Interactive Iris flower classifier based on the accompanying ML task brief."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st
from sklearn.datasets import load_iris
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


FEATURES = ["sepal length (cm)", "sepal width (cm)", "petal length (cm)", "petal width (cm)"]


@st.cache_data
def load_data() -> tuple[pd.DataFrame, list[str]]:
    """Load the canonical Iris dataset with readable target labels."""
    iris = load_iris(as_frame=True)
    frame = iris.frame.copy()
    frame.columns = FEATURES + ["species_id"]
    species = [name.title() for name in iris.target_names]
    frame["species"] = frame["species_id"].map(dict(enumerate(species)))
    return frame.drop(columns="species_id"), species


@st.cache_resource
def train_model() -> tuple[Pipeline, pd.DataFrame, pd.Series, list[str]]:
    """Train a scaled logistic-regression pipeline and retain a held-out test set."""
    data, species = load_data()
    X = data[FEATURES]
    y = data["species"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=2, stratify=y
    )
    model = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(max_iter=1_000, random_state=2)),
        ]
    )
    model.fit(X_train, y_train)
    return model, X_test, y_test, species


def scatter_chart(data: pd.DataFrame, x_feature: str, y_feature: str) -> alt.Chart:
    return (
        alt.Chart(data)
        .mark_circle(size=80, opacity=0.75)
        .encode(
            x=alt.X(f"{x_feature}:Q", title=x_feature.title()),
            y=alt.Y(f"{y_feature}:Q", title=y_feature.title()),
            color=alt.Color("species:N", title="Species"),
            tooltip=[*FEATURES, "species"],
        )
        .interactive()
    )


def main() -> None:
    st.set_page_config(page_title="Iris flower classifier", page_icon=":material/local_florist:", layout="wide")
    data, species = load_data()
    model, X_test, y_test, _ = train_model()
    predictions = model.predict(X_test)
    accuracy = accuracy_score(y_test, predictions)

    st.title("Iris flower classifier")
    st.caption("Explore the Iris dataset, inspect model performance, and predict a flower species.")

    with st.sidebar:
        st.header("Explore")
        selected_species = st.multiselect("Species", species, default=species)
        st.caption("The model uses a stratified 80/20 split and Logistic Regression with standardisation.")

    filtered = data[data["species"].isin(selected_species)]
    if filtered.empty:
        st.warning("Choose at least one species to view the exploration charts.")
        filtered = data.iloc[0:0]

    with st.container(horizontal=True):
        st.metric("Samples", len(data), border=True)
        st.metric("Features", len(FEATURES), border=True)
        st.metric("Species", len(species), border=True)
        st.metric("Test accuracy", f"{accuracy:.1%}", border=True)

    explore_tab, evaluate_tab, predict_tab = st.tabs(["Explore data", "Evaluate model", "Make a prediction"])

    with explore_tab:
        left, right = st.columns((2, 1))
        with left:
            st.subheader("Feature relationships")
            x_feature = st.selectbox("Horizontal feature", FEATURES, index=2)
            y_options = [feature for feature in FEATURES if feature != x_feature]
            y_feature = st.selectbox("Vertical feature", y_options, index=min(2, len(y_options) - 1))
            st.altair_chart(scatter_chart(filtered, x_feature, y_feature))
        with right:
            st.subheader("Species balance")
            counts = filtered["species"].value_counts().reindex(species, fill_value=0).rename_axis("species").reset_index(name="count")
            st.bar_chart(counts, x="species", y="count", color="species")
        st.subheader("Dataset")
        st.dataframe(filtered, hide_index=True, column_config={feature: st.column_config.NumberColumn(feature.title(), format="%.1f") for feature in FEATURES})

    with evaluate_tab:
        left, right = st.columns(2)
        with left:
            st.subheader("Confusion matrix")
            matrix = confusion_matrix(y_test, predictions, labels=species)
            matrix_frame = pd.DataFrame(matrix, index=species, columns=species)
            matrix_frame.index.name = "Actual"
            st.dataframe(matrix_frame, width="stretch")
        with right:
            st.subheader("Classification report")
            report = pd.DataFrame(classification_report(y_test, predictions, output_dict=True)).transpose()
            st.dataframe(report, width="stretch", column_config={column: st.column_config.NumberColumn(column.title(), format="%.2f") for column in report.columns})
        st.info("Scaling is fit only on training data through a Pipeline, preventing test-data leakage.")

    with predict_tab:
        st.subheader("Enter flower measurements")
        defaults = data[FEATURES].median()
        with st.form("prediction_form"):
            inputs: dict[str, float] = {}
            form_columns = st.columns(2)
            for index, feature in enumerate(FEATURES):
                with form_columns[index % 2]:
                    inputs[feature] = st.number_input(
                        feature.title(),
                        min_value=float(data[feature].min()),
                        max_value=float(data[feature].max()),
                        value=float(defaults[feature]),
                        step=0.1,
                    )
            submitted = st.form_submit_button("Predict species", type="primary")
        if submitted:
            sample = pd.DataFrame([inputs], columns=FEATURES)
            predicted_species = model.predict(sample)[0]
            probabilities = model.predict_proba(sample)[0]
            st.success(f"Predicted species: {predicted_species}")
            probability_frame = pd.DataFrame({"species": model.classes_, "probability": probabilities})
            st.bar_chart(probability_frame, x="species", y="probability", color="species")


if __name__ == "__main__":
    main()
