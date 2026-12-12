import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report
)

FEATURES = ["edad", "ingreso_mensual", "ratio_deuda",
            "anios_antiguedad_laboral", "score_crediticio"]
TARGET = "credito_aprobado"

def resumen(y, pred):
    return {
        "accuracy": round(float(accuracy_score(y, pred)), 4),
        "error": round(float(1 - accuracy_score(y, pred)), 4),
        "precision": round(float(precision_score(y, pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y, pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y, pred, zero_division=0)), 4)
    }

def analizar_clasificacion(ruta):
    df = pd.read_csv(ruta)
    faltan = [c for c in FEATURES + [TARGET] if c not in df.columns]
    if faltan:
        raise ValueError(f"Faltan columnas en el CSV de clasificación: {faltan}")
    data = df[FEATURES + [TARGET]].apply(pd.to_numeric, errors="coerce").dropna()
    if data[TARGET].nunique() != 2:
        raise ValueError("credito_aprobado debe contener exactamente dos clases, por ejemplo 0 y 1.")
    X, y = data[FEATURES], data[TARGET].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.30, random_state=42, stratify=y
    )
    modelo = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", LogisticRegression(max_iter=2000, random_state=42))
    ])
    modelo.fit(X_train, y_train)
    pred_train = modelo.predict(X_train)
    pred_test = modelo.predict(X_test)
    cm = confusion_matrix(y_test, pred_test, labels=sorted(y.unique()))
    return {
        "features": FEATURES, "objetivo": TARGET, "registros": int(len(data)),
        "train_n": int(len(X_train)), "test_n": int(len(X_test)),
        "clases": [{"clase": str(k), "cantidad": int(v)} for k, v in y.value_counts().sort_index().items()],
        "train": resumen(y_train, pred_train),
        "test": resumen(y_test, pred_test),
        "matriz_confusion": cm.tolist(),
        "etiquetas": [int(v) for v in sorted(y.unique())],
        "tabla_train": [
            {"real": int(a), "predicho": int(b), "correcto": bool(a == b)}
            for a, b in zip(y_train.iloc[:15], pred_train[:15])
        ],
        "tabla_test": [
            {"real": int(a), "predicho": int(b), "correcto": bool(a == b)}
            for a, b in zip(y_test.iloc[:20], pred_test[:20])
        ],
        "conclusion": "El modelo se evalúa con datos que no participaron en el entrenamiento. Compara accuracy, precision, recall y F1 para valorar su desempeño."
    }
