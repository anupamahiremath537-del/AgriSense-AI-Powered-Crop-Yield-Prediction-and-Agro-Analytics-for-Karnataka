"""Train the yield model.   Run: python -m src.train_model"""
import joblib
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from .config import MODEL_PATH
from .db import crop_with_weather

FEATURES = ["district", "crop", "season", "start_year", "area_ha", "annual_rain_mm", "avg_temp_c"]


def main():
    df = crop_with_weather().dropna(subset=FEATURES + ["yield_t_per_ha"])
    if len(df) < 100:
        raise SystemExit("Not enough data yet (need 100+ rows).")
    Xtr, Xte, ytr, yte = train_test_split(df[FEATURES], df["yield_t_per_ha"], test_size=0.2, random_state=42)
    pre = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), ["district", "crop", "season"])], remainder="passthrough")
    model = Pipeline([("pre", pre), ("rf", RandomForestRegressor(n_estimators=150, random_state=42, n_jobs=-1))]).fit(Xtr, ytr)
    p = model.predict(Xte)
    metrics = {"r2": float(r2_score(yte, p)), "mae": float(mean_absolute_error(yte, p)), "rows": len(df)}
    joblib.dump({"model": model, "metrics": metrics,
                 "weather": df.groupby("district")[["annual_rain_mm", "avg_temp_c"]].mean().to_dict("index")}, MODEL_PATH)
    print("Saved model.", metrics)


if __name__ == "__main__":
    main()
