from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app import FEATURES, load_data, train_model


def test_iris_data_has_expected_shape_and_classes() -> None:
    data, species = load_data()

    assert data.shape == (150, 5)
    assert list(data.columns) == [*FEATURES, "species"]
    assert species == ["Setosa", "Versicolor", "Virginica"]


def test_model_predicts_all_test_rows() -> None:
    model, X_test, y_test, species = train_model()

    predictions = model.predict(X_test)
    assert len(predictions) == len(y_test) == 30
    assert set(predictions).issubset(set(species))
