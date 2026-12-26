from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

from wrysk.domain.orders import CATEGORICAL_FEATURES, NUMERIC_FEATURES


def gradient_boosting(seed: int) -> Pipeline:
    encode = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
    classify = HistGradientBoostingClassifier(
        learning_rate=0.08,
        max_iter=160,
        max_leaf_nodes=20,
        l2_regularization=0.1,
        random_state=seed,
    )
    return _pipeline(encode, "passthrough", classify)


def logistic_regression(seed: int) -> Pipeline:
    encode = OneHotEncoder(handle_unknown="ignore")
    classify = LogisticRegression(max_iter=1_000, random_state=seed)
    return _pipeline(encode, StandardScaler(), classify)


def _pipeline(
    encode: OrdinalEncoder | OneHotEncoder,
    scale: StandardScaler | str,
    classify: HistGradientBoostingClassifier | LogisticRegression,
) -> Pipeline:
    prepare = ColumnTransformer(
        [
            ("categorical", encode, list(CATEGORICAL_FEATURES)),
            ("numeric", scale, list(NUMERIC_FEATURES)),
        ]
    )
    return Pipeline([("prepare", prepare), ("classify", classify)])


ESTIMATORS = {
    "hist_gradient_boosting": gradient_boosting,
    "logistic_regression": logistic_regression,
}
