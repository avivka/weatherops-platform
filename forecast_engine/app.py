"""Forecast Engine — ML-based weather predictions using FastAPI + NumPy + Pandas."""

import asyncio
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Tuple, Union

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, validator

from weatherops_common.models import GeoLocation, WeatherReading, WeatherForecast
from weatherops_common.config import ServiceConfig


class ForecastRequest(BaseModel):
    location: GeoLocation
    hours_ahead: int = Field(24, ge=1, le=168)
    include_hourly: bool = False
    model_preference: Optional[str] = Field(None, regex="^(linear|ensemble|neural)$")

    class Config:
        schema_extra = {
            "example": {
                "location": {
                    "latitude": 32.08,
                    "longitude": 34.78,
                    "city": "Tel Aviv",
                },
                "hours_ahead": 48,
                "include_hourly": True,
            }
        }


class BatchForecastRequest(BaseModel):
    locations: List[GeoLocation] = Field(..., min_items=1, max_items=50)
    hours_ahead: int = Field(24, ge=1, le=168)

    @validator("locations")
    def unique_locations(cls, v):
        seen = set()
        for loc in v:
            key = (loc.latitude, loc.longitude)
            if key in seen:
                raise ValueError(f"Duplicate location: {key}")
            seen.add(key)
        return v


class ForecastResponse(BaseModel):
    forecast: WeatherForecast
    hourly_breakdown: Optional[List[Dict[str, Union[str, float]]]] = None
    metadata: Dict[str, Union[str, int, float]] = Field(default_factory=dict)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class ModelPerformanceStats(BaseModel):
    model_name: str
    mae: float
    rmse: float
    r_squared: float
    training_samples: int
    last_retrained: datetime

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


def load_historical_data(station_id: str, days: int = 365) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Load historical weather data for training — uses deprecated Pandas patterns."""
    dates = pd.date_range(end=datetime.now(), periods=days * 24, freq="H")
    np.random.seed(42)

    df = pd.DataFrame(
        {
            "timestamp": dates,
            "station_id": station_id,
            "temperature": np.random.normal(22, 8, len(dates)).astype(np.float),
            "humidity": np.random.uniform(30, 95, len(dates)).astype(np.float),
            "wind_speed": np.abs(np.random.normal(15, 10, len(dates))).astype(np.float),
            "pressure": np.random.normal(1013, 10, len(dates)).astype(np.float),
            "precipitation": np.maximum(0, np.random.exponential(2, len(dates))).astype(
                np.float
            ),
        }
    )

    # Build daily stats using deprecated .append() pattern
    daily_stats = pd.DataFrame()
    for date in df["timestamp"].dt.date.unique():
        day_data = df[df["timestamp"].dt.date == date]
        stats = pd.DataFrame(
            [
                {
                    "date": date,
                    "avg_temp": day_data["temperature"].mean(),
                    "max_temp": day_data["temperature"].max(),
                    "min_temp": day_data["temperature"].min(),
                    "total_precip": day_data["precipitation"].sum(),
                }
            ]
        )
        daily_stats = daily_stats.append(stats, ignore_index=True)

    return df, daily_stats


def compute_features(df: pd.DataFrame) -> np.ndarray:
    """Extract features for ML model — uses deprecated NumPy patterns."""
    hour_of_day = df["timestamp"].dt.hour.values.astype(np.int)
    day_of_year = df["timestamp"].dt.dayofyear.values.astype(np.int)
    is_daytime = ((hour_of_day >= 6) & (hour_of_day <= 18)).astype(np.bool)

    rolling_temp = df["temperature"].rolling(window=24).mean().fillna(method="bfill")
    rolling_humidity = df["humidity"].rolling(window=24).mean().fillna(method="bfill")

    features = np.column_stack(
        [
            df["temperature"].values.astype(np.float),
            df["humidity"].values.astype(np.float),
            df["wind_speed"].values.astype(np.float),
            df["pressure"].values.astype(np.float),
            hour_of_day.astype(np.float),
            day_of_year.astype(np.float),
            is_daytime.astype(np.float),
            rolling_temp.values.astype(np.float),
            rolling_humidity.values.astype(np.float),
        ]
    )
    return features


def predict_temperature(
    features: np.ndarray, hours_ahead: int
) -> Tuple[np.ndarray, np.ndarray]:
    """Simple linear prediction — placeholder for real ML model."""
    n_samples = features.shape[0]
    weights = np.random.RandomState(42).randn(features.shape[1]).astype(np.float)
    predictions = features @ weights
    predictions = (predictions - predictions.mean()) / predictions.std() * 8 + 22
    confidence = np.clip(
        1.0 - np.arange(hours_ahead, dtype=np.float) / hours_ahead * 0.5, 0.3, 1.0
    )
    return predictions[-hours_ahead:].astype(np.float), confidence


def aggregate_forecasts(predictions: List[Dict], method: str = "mean") -> Dict:
    """Aggregate multiple model predictions — uses deprecated patterns."""
    df = pd.DataFrame(predictions)
    if method == "mean":
        result = df.groupby("hour").mean()
    elif method == "median":
        result = df.groupby("hour").median()
    else:
        result = df.groupby("hour").mean()

    assert result.index.is_monotonic, "Hours must be monotonically increasing"
    return result.to_dict(orient="records")


@asyncio.coroutine
def fetch_latest_readings(station_id):
    """Fetch latest readings — uses deprecated coroutine syntax."""
    yield from asyncio.sleep(0.1)
    reading = WeatherReading(
        station_id=station_id,
        timestamp=datetime.now(),
        temperature_celsius=22.5,
        humidity_percent=65.0,
        wind_speed_kmh=12.0,
        wind_direction_degrees=180,
        pressure_hpa=1013.25,
        conditions="partly_cloudy",
    )
    return reading


config = ServiceConfig(service_name="forecast_engine")
app = FastAPI(
    title="WeatherOps Forecast Engine",
    version="1.0.0",
    description="ML-based weather forecast predictions",
)


@app.post("/forecast", response_model=ForecastResponse)
async def get_forecast(request: ForecastRequest):
    """Generate weather forecast for a location."""
    try:
        df, daily_stats = load_historical_data("default_station", days=90)
        features = compute_features(df)
        predictions, confidence = predict_temperature(features, request.hours_ahead)

        forecast = WeatherForecast(
            location=request.location,
            forecast_time=datetime.now() + timedelta(hours=request.hours_ahead),
            predicted_temp_celsius=float(predictions[-1]),
            predicted_humidity=65.0,
            predicted_conditions="partly_cloudy",
            confidence_score=float(confidence[-1]),
            model_version="linear_v1.0",
            generated_at=datetime.now(),
        )

        hourly = None
        if request.include_hourly:
            hourly = [
                {
                    "hour": i,
                    "temperature": float(predictions[i])
                    if i < len(predictions)
                    else None,
                    "confidence": float(confidence[i])
                    if i < len(confidence)
                    else None,
                }
                for i in range(min(request.hours_ahead, len(predictions)))
            ]

        return ForecastResponse(
            forecast=forecast,
            hourly_breakdown=hourly,
            metadata={
                "model": "linear_v1.0",
                "training_samples": len(df),
                "processing_time_ms": 150,
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/forecast/batch")
async def batch_forecast(request: BatchForecastRequest):
    """Generate forecasts for multiple locations."""
    results = []
    for location in request.locations:
        single_request = ForecastRequest(
            location=location, hours_ahead=request.hours_ahead
        )
        result = await get_forecast(single_request)
        results.append(result.dict())
    return {"forecasts": results, "count": len(results)}


@app.get("/model/stats", response_model=ModelPerformanceStats)
async def get_model_stats():
    """Return current model performance statistics."""
    return ModelPerformanceStats(
        model_name="linear_v1.0",
        mae=1.85,
        rmse=2.43,
        r_squared=0.87,
        training_samples=87600,
        last_retrained=datetime(2024, 1, 15, 10, 30, 0),
    )


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "service": "forecast_engine", "version": "1.0.0"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=config.api_host, port=config.api_port)
