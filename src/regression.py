from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score
from sklearn.metrics import mean_squared_error

import numpy as np


def linear_regression(df):

    X = df.iloc[:,1:-1]

    y = df["Reference"]

    model = LinearRegression()

    model.fit(X,y)

    prediction = model.predict(X)

    r2 = r2_score(y,prediction)

    rmse = np.sqrt(mean_squared_error(y,prediction))

    print()

    print("R² =",round(r2,4))
    print("RMSE =",round(rmse,4))

    return model