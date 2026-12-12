import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import PolynomialFeatures
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

PAREJAS = [
    ("horas_estudio", "nota_examen"),
    ("anios_experiencia", "salario_mensual"),
    ("inversion_publicidad", "ventas_mensuales"),
    ("temperatura_c", "consumo_helados"),
]

def metricas(y_real, y_pred):
    return {
        "mae": round(float(mean_absolute_error(y_real, y_pred)), 4),
        "mse": round(float(mean_squared_error(y_real, y_pred)), 4),
        "rmse": round(float(np.sqrt(mean_squared_error(y_real, y_pred))), 4),
        "r2": round(float(r2_score(y_real, y_pred)), 4),
    }

def analizar_regresion(ruta):
    df = pd.read_csv(ruta)
    resultados = []
    for xcol, ycol in PAREJAS:
        faltan = [c for c in (xcol, ycol) if c not in df.columns]
        if faltan:
            raise ValueError(f"Faltan columnas en el CSV de regresión: {faltan}")
        datos = df[[xcol, ycol]].apply(pd.to_numeric, errors="coerce").dropna()
        if len(datos) < 5:
            raise ValueError(f"No hay suficientes registros válidos para {xcol} y {ycol}.")
        X, y = datos[[xcol]], datos[ycol]
        x_train, x_test, y_train, y_test = train_test_split(
            X, y, test_size=0.30, random_state=42
        )
        modelo = LinearRegression().fit(x_train, y_train)
        pred_train = modelo.predict(x_train)
        pred_test = modelo.predict(x_test)
        correlacion = float(datos[xcol].corr(datos[ycol]))
        polinomico = Pipeline([
            ("polynomial", PolynomialFeatures(degree=2, include_bias=False)),
            ("linear", LinearRegression())
        ])
        polinomico.fit(x_train, y_train)
        poly_train = polinomico.predict(x_train)
        poly_test = polinomico.predict(x_test)
        grados = []
        for grado in range(1, 11):
            pipe = Pipeline([
                ("polynomial", PolynomialFeatures(degree=grado, include_bias=False)),
                ("linear", LinearRegression())
            ])
            pipe.fit(x_train, y_train)
            grados.append({
                "grado": grado,
                "rmse_train": round(float(np.sqrt(mean_squared_error(y_train, pipe.predict(x_train)))), 4),
                "rmse_test": round(float(np.sqrt(mean_squared_error(y_test, pipe.predict(x_test)))), 4)
            })
        best = min(grados, key=lambda z: z["rmse_test"])
        orden = np.linspace(float(datos[xcol].min()), float(datos[xcol].max()), 100)
        resultados.append({
            "x": xcol, "y": ycol, "correlacion": round(correlacion, 4),
            "n": int(len(datos)), "train_n": int(len(x_train)), "test_n": int(len(x_test)),
            "ecuacion": {
                "pendiente": round(float(modelo.coef_[0]), 4),
                "intercepto": round(float(modelo.intercept_), 4)
            },
            "train": metricas(y_train, pred_train),
            "test": metricas(y_test, pred_test),
            "tabla_train": [
                {"real": round(float(a), 4), "predicho": round(float(b), 4), "diferencia": round(float(a-b), 4)}
                for a, b in zip(y_train.head(12), pred_train[:12])
            ],
            "tabla_test": [
                {"real": round(float(a), 4), "predicho": round(float(b), 4), "diferencia": round(float(a-b), 4)}
                for a, b in zip(y_test.head(12), pred_test[:12])
            ],
            "grafico": {
                "x_train": x_train[xcol].astype(float).tolist(),
                "y_train": y_train.astype(float).tolist(),
                "x_test": x_test[xcol].astype(float).tolist(),
                "y_test": y_test.astype(float).tolist(),
                "line_x": orden.tolist(),
                "line_y": modelo.predict(pd.DataFrame({xcol: orden})).tolist(),
                "poly_y": polinomico.predict(pd.DataFrame({xcol: orden})).tolist()
            },
            "polinomica": {
                "train": metricas(y_train, poly_train),
                "test": metricas(y_test, poly_test)
            },
            "grados": grados,
            "mejor_grado": int(best["grado"]),
            "conclusion": (
                "La relación lineal presenta correlación fuerte."
                if abs(correlacion) >= 0.7 else
                "La relación lineal presenta correlación moderada."
                if abs(correlacion) >= 0.4 else
                "La relación lineal presenta correlación débil; interpreta con cautela."
            )
        })
    return {"columnas": list(df.columns), "regresiones": resultados}
