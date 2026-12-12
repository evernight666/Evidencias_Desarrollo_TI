import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

FEATURES = ["ingreso_anual_miles", "puntaje_gasto", "visitas_mes"]

def analizar_clustering(ruta):
    df = pd.read_csv(ruta)
    faltan = [c for c in FEATURES if c not in df.columns]
    if faltan:
        raise ValueError(f"Faltan columnas en el CSV de clustering: {faltan}")
    columnas = (["id_cliente"] if "id_cliente" in df.columns else []) + FEATURES
    data = df[columnas].copy()
    for c in FEATURES:
        data[c] = pd.to_numeric(data[c], errors="coerce")
    data = data.dropna(subset=FEATURES).reset_index(drop=True)
    if len(data) < 8:
        raise ValueError("Se necesitan al menos 8 registros válidos para clustering.")
    X = data[FEATURES]
    X_train, X_test = train_test_split(X, test_size=0.30, random_state=42)
    scaler = StandardScaler()
    train_scaled = scaler.fit_transform(X_train)
    test_scaled = scaler.transform(X_test)
    # Elegimos k entre 2 y 6 mediante el mejor silhouette en entrenamiento.
    candidatos = []
    for k in range(2, min(7, len(X_train))):
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(train_scaled)
        if len(set(labels)) > 1:
            candidatos.append((silhouette_score(train_scaled, labels), k))
    score, mejor_k = max(candidatos)
    modelo = KMeans(n_clusters=mejor_k, random_state=42, n_init=10)
    train_labels = modelo.fit_predict(train_scaled)
    test_labels = modelo.predict(test_scaled)
    # Etiquetar los registros en el mismo orden que train_test_split.
    train_df = data.loc[X_train.index].copy()
    test_df = data.loc[X_test.index].copy()
    train_df["grupo"] = train_labels
    test_df["grupo"] = test_labels
    agrupados = pd.concat([train_df, test_df]).sort_index()
    perfiles = []
    for grupo, sub in agrupados.groupby("grupo"):
        perfiles.append({
            "grupo": int(grupo),
            "clientes": int(len(sub)),
            "ingreso_promedio": round(float(sub[FEATURES[0]].mean()), 2),
            "puntaje_promedio": round(float(sub[FEATURES[1]].mean()), 2),
            "visitas_promedio": round(float(sub[FEATURES[2]].mean()), 2)
        })
    sil_test = None
    if len(set(test_labels)) > 1 and len(test_labels) > len(set(test_labels)):
        sil_test = round(float(silhouette_score(test_scaled, test_labels)), 4)
    return {
        "features": FEATURES, "registros": int(len(data)),
        "train_n": int(len(X_train)), "test_n": int(len(X_test)),
        "k": int(mejor_k), "silhouette_train": round(float(score), 4),
        "silhouette_test": sil_test, "perfiles": perfiles,
        "puntos": [
            {"id": str(row.get("id_cliente", idx)), "ingreso": float(row[FEATURES[0]]),
             "puntaje": float(row[FEATURES[1]]), "visitas": float(row[FEATURES[2]]),
             "grupo": int(row["grupo"]), "conjunto": "Entrenamiento" if idx in X_train.index else "Prueba"}
            for idx, row in agrupados.iterrows()
        ],
        "conclusion": "K-Means aprende los grupos con el conjunto de entrenamiento y asigna los clientes de prueba a los centroides aprendidos. El silhouette se acerca a 1 cuando los grupos están bien separados."
    }
