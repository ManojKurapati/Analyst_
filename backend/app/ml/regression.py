import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from app.schemas import RegressionResult


def run_regression(df: pd.DataFrame) -> RegressionResult:
    target_col = df.columns[-1]
    feature_cols = list(df.columns[:-1])

    X = df[feature_cols].values
    y = df[target_col].values

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42
    )

    model = LinearRegression()
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)

    return RegressionResult(
        target_column=target_col,
        predictors=feature_cols,
        r2=round(float(r2_score(y_test, y_pred)), 4),
        coefficients={
            col: round(float(coef), 4)
            for col, coef in zip(feature_cols, model.coef_)
        },
        rmse=round(float(np.sqrt(mean_squared_error(y_test, y_pred))), 4),
    )
