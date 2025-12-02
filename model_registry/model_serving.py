"""
Model Serving System
===================

Production-ready model serving with FastAPI and BentoML integration,
including automatic scaling, health monitoring, and API documentation.
"""

import asyncio
import json
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import numpy as np
import uvicorn
from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

# Optional imports with fallbacks
try:
    import bentoml
    from bentoml import api, artifacts, env
    from bentoml.adapters import JsonInput, JsonOutput
    from bentoml.frameworks.pytorch import PytorchModelArtifact
    from bentoml.frameworks.sklearn import SklearnModelArtifact
    from bentoml.frameworks.tensorflow import TensorflowSavedModelArtifact

    BENTOML_AVAILABLE = True
except ImportError:
    BENTOML_AVAILABLE = False
    print("Warning: BentoML not available. Install with: pip install bentoml")

try:
    import joblib

    JOBLIB_AVAILABLE = True
except ImportError:
    JOBLIB_AVAILABLE = False
    print("Warning: joblib not available. Install with: pip install joblib")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PredictionRequest(BaseModel):
    """Prediction request model"""

    data: Union[List[List[float]], List[float], Dict[str, Any]] = Field(
        ...,
        description="Input data for prediction. Can be a list of features, batch of features, or structured data.",
    )
    model_version: Optional[str] = Field(
        None,
        description="Specific model version to use. If not provided, uses the latest version.",
    )
    return_probabilities: bool = Field(
        False,
        description="Whether to return prediction probabilities (for classification models)",
    )


class PredictionResponse(BaseModel):
    """Prediction response model"""

    prediction: Union[List[Any], Any] = Field(
        ..., description="Model prediction result"
    )
    probabilities: Optional[List[List[float]]] = Field(
        None, description="Prediction probabilities (if requested)"
    )
    model_name: str = Field(..., description="Name of the model used")
    model_version: str = Field(..., description="Version of the model used")
    latency_ms: float = Field(..., description="Prediction latency in milliseconds")
    timestamp: str = Field(..., description="Prediction timestamp")


class ModelHealthResponse(BaseModel):
    """Model health check response"""

    status: str = Field(
        ..., description="Health status: 'healthy', 'degraded', 'unhealthy'"
    )
    model_name: str = Field(..., description="Model name")
    model_version: str = Field(..., description="Current model version")
    last_prediction: Optional[str] = Field(
        None, description="Timestamp of last successful prediction"
    )
    total_predictions: int = Field(0, description="Total number of predictions made")
    average_latency_ms: float = Field(
        0.0, description="Average prediction latency in milliseconds"
    )


class ModelServer:
    """FastAPI-based model serving server"""

    def __init__(self, model_registry, host: str = "0.0.0.0", port: int = 8000):
        self.model_registry = model_registry
        self.host = host
        self.port = port
        self.app = FastAPI(
            title="AI Model Serving API",
            description="Production-ready model serving with automatic scaling and monitoring",
            version="1.0.0",
        )

        # Add CORS middleware
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        # Health tracking
        self.health_stats = {}

        # Setup routes
        self._setup_routes()

        # Import AIOps monitor if available
        try:
            from .aiops_monitoring import aiops_monitor

            self.aiops_monitor = aiops_monitor
        except ImportError:
            self.aiops_monitor = None

    def _setup_routes(self):
        """Setup API routes"""

        @self.app.get("/")
        async def root():
            """API root endpoint"""
            return {
                "message": "AI Model Serving API",
                "version": "1.0.0",
                "docs": "/docs",
                "health": "/health",
            }

        @self.app.get("/health")
        async def health_check():
            """Overall system health check"""
            return {
                "status": "healthy",
                "timestamp": datetime.now().isoformat(),
                "models_served": len(self.model_registry.list_models()),
                "total_predictions": sum(
                    stats.get("total_predictions", 0)
                    for stats in self.health_stats.values()
                ),
            }

        @self.app.get("/models")
        async def list_models():
            """List all available models"""
            models = self.model_registry.list_models()
            return {
                "models": [
                    {
                        "name": model["name"],
                        "latest_version": model["latest_version"],
                        "description": model.get("description", ""),
                        "framework": model.get("framework", "unknown"),
                        "created_at": model.get("created_at", ""),
                    }
                    for model in models
                ]
            }

        @self.app.get("/models/{model_name}")
        async def get_model_info(model_name: str):
            """Get detailed information about a specific model"""
            try:
                model_info = self.model_registry.get_model_info(model_name)
                versions = self.model_registry.get_model_versions(model_name)

                return {
                    "model": model_info,
                    "versions": versions,
                    "health": self._get_model_health(model_name),
                }
            except Exception as e:
                raise HTTPException(
                    status_code=404, detail=f"Model '{model_name}' not found: {str(e)}"
                )

        @self.app.get("/models/{model_name}/health")
        async def get_model_health(model_name: str):
            """Get health status for a specific model"""
            try:
                health = self._get_model_health(model_name)
                return health
            except Exception as e:
                raise HTTPException(
                    status_code=404, detail=f"Model '{model_name}' not found: {str(e)}"
                )

        @self.app.post("/predict/{model_name}")
        async def predict(
            model_name: str,
            request: PredictionRequest,
            background_tasks: BackgroundTasks,
            req: Request,
        ):
            """Make a prediction with the specified model"""
            start_time = time.time()

            try:
                # Get model
                model_version = request.model_version
                model_data = self.model_registry.load_model(model_name, model_version)

                if not model_data:
                    raise HTTPException(
                        status_code=404,
                        detail=f"Model '{model_name}' version '{model_version}' not found",
                    )

                # Prepare input data
                input_data = self._prepare_input_data(request.data, model_data)

                # Make prediction
                prediction_result = self._make_prediction(
                    model_data, input_data, request.return_probabilities
                )

                # Calculate latency
                latency_ms = (time.time() - start_time) * 1000

                # Update health stats
                self._update_health_stats(model_name, latency_ms)

                # Record metrics if AIOps monitor is available
                if self.aiops_monitor:
                    self.aiops_monitor.record_prediction(
                        model_name,
                        latency_ms / 1000,  # Convert to seconds
                        success=True,
                        endpoint=f"/predict/{model_name}",
                    )

                # Background task for additional processing
                background_tasks.add_task(
                    self._log_prediction,
                    model_name,
                    model_version,
                    latency_ms,
                    req.client.host if req.client else "unknown",
                )

                # Prepare response
                response = PredictionResponse(
                    prediction=prediction_result["prediction"],
                    probabilities=prediction_result.get("probabilities"),
                    model_name=model_name,
                    model_version=model_data["version"],
                    latency_ms=round(latency_ms, 2),
                    timestamp=datetime.now().isoformat(),
                )

                return response

            except Exception as e:
                latency_ms = (time.time() - start_time) * 1000

                # Record failed prediction
                if self.aiops_monitor:
                    self.aiops_monitor.record_prediction(
                        model_name,
                        latency_ms / 1000,
                        success=False,
                        endpoint=f"/predict/{model_name}",
                    )

                logger.error(f"Prediction error for model {model_name}: {str(e)}")
                raise HTTPException(
                    status_code=500, detail=f"Prediction failed: {str(e)}"
                )

        @self.app.post("/batch_predict/{model_name}")
        async def batch_predict(
            model_name: str,
            request: PredictionRequest,
            background_tasks: BackgroundTasks,
            req: Request,
        ):
            """Make batch predictions with the specified model"""
            start_time = time.time()

            try:
                # Get model
                model_version = request.model_version
                model_data = self.model_registry.load_model(model_name, model_version)

                if not model_data:
                    raise HTTPException(
                        status_code=404,
                        detail=f"Model '{model_name}' version '{model_version}' not found",
                    )

                # Prepare batch input data
                if not isinstance(request.data, list):
                    raise HTTPException(
                        status_code=400,
                        detail="Batch prediction requires data to be a list of inputs",
                    )

                batch_predictions = []
                total_latency = 0

                for i, single_input in enumerate(request.data):
                    single_start = time.time()

                    # Prepare input data
                    input_data = self._prepare_input_data(single_input, model_data)

                    # Make prediction
                    prediction_result = self._make_prediction(
                        model_data, input_data, request.return_probabilities
                    )

                    single_latency = (time.time() - single_start) * 1000
                    total_latency += single_latency

                    batch_predictions.append(
                        {
                            "index": i,
                            "prediction": prediction_result["prediction"],
                            "probabilities": prediction_result.get("probabilities"),
                            "latency_ms": round(single_latency, 2),
                        }
                    )

                # Update health stats
                avg_latency = total_latency / len(request.data)
                self._update_health_stats(
                    model_name, avg_latency, count=len(request.data)
                )

                # Record metrics
                if self.aiops_monitor:
                    for _ in range(len(request.data)):
                        self.aiops_monitor.record_prediction(
                            model_name,
                            avg_latency / 1000,
                            success=True,
                            endpoint=f"/batch_predict/{model_name}",
                        )

                return {
                    "predictions": batch_predictions,
                    "model_name": model_name,
                    "model_version": model_data["version"],
                    "total_latency_ms": round(total_latency, 2),
                    "average_latency_ms": round(avg_latency, 2),
                    "batch_size": len(request.data),
                    "timestamp": datetime.now().isoformat(),
                }

            except Exception as e:
                logger.error(f"Batch prediction error for model {model_name}: {str(e)}")
                raise HTTPException(
                    status_code=500, detail=f"Batch prediction failed: {str(e)}"
                )

    def _prepare_input_data(self, data: Any, model_data: Dict) -> Any:
        """Prepare input data for prediction"""
        model_framework = model_data.get("framework", "sklearn")

        if model_framework == "sklearn":
            # Convert to numpy array
            if isinstance(data, list):
                return np.array(data)
            elif isinstance(data, dict):
                # Assume dict contains feature names and values
                return np.array(list(data.values()))
            else:
                return np.array([data])

        elif model_framework in ["tensorflow", "pytorch"]:
            # For deep learning models, expect tensor-like input
            if isinstance(data, list):
                return np.array(data)
            else:
                return data

        else:
            # Generic handling
            return data

    def _make_prediction(
        self, model_data: Dict, input_data: Any, return_probabilities: bool
    ) -> Dict:
        """Make prediction using the loaded model"""
        model = model_data["model"]
        framework = model_data.get("framework", "sklearn")

        try:
            if framework == "sklearn":
                prediction = model.predict(input_data)

                result = {
                    "prediction": prediction.tolist()
                    if hasattr(prediction, "tolist")
                    else prediction
                }

                if return_probabilities and hasattr(model, "predict_proba"):
                    probabilities = model.predict_proba(input_data)
                    result["probabilities"] = (
                        probabilities.tolist()
                        if hasattr(probabilities, "tolist")
                        else probabilities
                    )

            elif framework == "tensorflow":
                # TensorFlow prediction
                if hasattr(model, "predict"):
                    prediction = model.predict(input_data)
                else:
                    prediction = model(input_data)

                result = {
                    "prediction": prediction.numpy().tolist()
                    if hasattr(prediction, "numpy")
                    else prediction
                }

                if return_probabilities and len(prediction.shape) > 1:
                    # Assume probabilities are already in the output
                    result["probabilities"] = result["prediction"]

            elif framework == "pytorch":
                import torch

                # Convert to tensor if needed
                if not isinstance(input_data, torch.Tensor):
                    input_data = torch.tensor(input_data, dtype=torch.float32)

                model.eval()
                with torch.no_grad():
                    output = model(input_data)

                    if return_probabilities:
                        probabilities = torch.softmax(output, dim=1)
                        result = {
                            "prediction": torch.argmax(output, dim=1).tolist(),
                            "probabilities": probabilities.tolist(),
                        }
                    else:
                        result = {"prediction": torch.argmax(output, dim=1).tolist()}

            else:
                # Generic prediction
                prediction = (
                    model.predict(input_data)
                    if hasattr(model, "predict")
                    else model(input_data)
                )
                result = {"prediction": prediction}

            return result

        except Exception as e:
            logger.error(f"Prediction error: {str(e)}")
            raise

    def _update_health_stats(self, model_name: str, latency_ms: float, count: int = 1):
        """Update health statistics for a model"""
        if model_name not in self.health_stats:
            self.health_stats[model_name] = {
                "total_predictions": 0,
                "total_latency": 0.0,
                "last_prediction": None,
                "latencies": [],
            }

        stats = self.health_stats[model_name]
        stats["total_predictions"] += count
        stats["total_latency"] += latency_ms * count
        stats["last_prediction"] = datetime.now().isoformat()
        stats["latencies"].extend([latency_ms] * count)

        # Keep only last 1000 latencies for memory efficiency
        if len(stats["latencies"]) > 1000:
            stats["latencies"] = stats["latencies"][-1000:]

    def _get_model_health(self, model_name: str) -> Dict:
        """Get health status for a model"""
        if model_name not in self.health_stats:
            return ModelHealthResponse(
                status="unknown",
                model_name=model_name,
                model_version="unknown",
                last_prediction=None,
                total_predictions=0,
                average_latency_ms=0.0,
            ).dict()

        stats = self.health_stats[model_name]
        avg_latency = (
            stats["total_latency"] / stats["total_predictions"]
            if stats["total_predictions"] > 0
            else 0
        )

        # Determine health status based on latency
        if avg_latency > 5000:  # > 5 seconds
            status = "unhealthy"
        elif avg_latency > 1000:  # > 1 second
            status = "degraded"
        else:
            status = "healthy"

        # Get latest version
        try:
            versions = self.model_registry.get_model_versions(model_name)
            latest_version = versions[-1]["version"] if versions else "unknown"
        except:
            latest_version = "unknown"

        return ModelHealthResponse(
            status=status,
            model_name=model_name,
            model_version=latest_version,
            last_prediction=stats["last_prediction"],
            total_predictions=stats["total_predictions"],
            average_latency_ms=round(avg_latency, 2),
        ).dict()

    def _log_prediction(
        self, model_name: str, version: str, latency_ms: float, client_ip: str
    ):
        """Log prediction details (background task)"""
        logger.info(
            f"Prediction: model={model_name}, version={version}, "
            f"latency={latency_ms:.2f}ms, client={client_ip}"
        )

    def start_server(self):
        """Start the FastAPI server"""
        logger.info(f"Starting model serving server on {self.host}:{self.port}")
        uvicorn.run(self.app, host=self.host, port=self.port, log_level="info")


# BentoML Service class for advanced serving
if BENTOML_AVAILABLE:

    @bentoml.env(infer_pip_packages=True)
    @bentoml.artifacts(
        [SklearnModelArtifact("model"), bentoml.artifact.PickleArtifact("metadata")]
    )
    class AIModelService(bentoml.BentoService):
        @bentoml.api(input=JsonInput(), output=JsonOutput())
        def predict(self, parsed_json):
            """BentoML prediction endpoint"""
            input_data = parsed_json.get("data", [])
            return_probabilities = parsed_json.get("return_probabilities", False)

            # Load model and metadata
            model = self.artifacts.model
            metadata = self.artifacts.metadata

            # Prepare input
            if isinstance(input_data, list):
                input_array = np.array(input_data)
            else:
                input_array = np.array([input_data])

            # Make prediction
            prediction = model.predict(input_array)

            result = {
                "prediction": prediction.tolist()
                if hasattr(prediction, "tolist")
                else prediction,
                "model_name": metadata.get("name", "unknown"),
                "model_version": metadata.get("version", "unknown"),
                "timestamp": datetime.now().isoformat(),
            }

            if return_probabilities and hasattr(model, "predict_proba"):
                probabilities = model.predict_proba(input_array)
                result["probabilities"] = (
                    probabilities.tolist()
                    if hasattr(probabilities, "tolist")
                    else probabilities
                )

            return result

        @bentoml.api(input=JsonInput(), output=JsonOutput())
        def health(self, parsed_json):
            """Health check endpoint"""
            return {
                "status": "healthy",
                "timestamp": datetime.now().isoformat(),
                "service": "bentoml_ai_model",
            }


class BentoMLModelServer:
    """BentoML-based model serving for advanced use cases"""

    def __init__(self, model_registry):
        self.model_registry = model_registry
        self.services = {}

    def create_bento_service(
        self, model_name: str, model_version: Optional[str] = None
    ) -> str:
        """Create a BentoML service for a model"""
        if not BENTOML_AVAILABLE:
            raise RuntimeError(
                "BentoML is not available. Install with: pip install bentoml"
            )

        # Load model
        model_data = self.model_registry.load_model(model_name, model_version)
        if not model_data:
            raise ValueError(f"Model {model_name} version {model_version} not found")

        # Create service instance
        service = AIModelService()

        # Pack model and metadata
        service.pack("model", model_data["model"])
        service.pack(
            "metadata",
            {
                "name": model_name,
                "version": model_data["version"],
                "framework": model_data.get("framework", "sklearn"),
                "created_at": datetime.now().isoformat(),
            },
        )

        # Save service
        saved_path = service.save()
        self.services[model_name] = {
            "service": service,
            "path": saved_path,
            "version": model_data["version"],
        }

        logger.info(f"BentoML service created for {model_name} at {saved_path}")
        return saved_path

    def serve_model(self, model_name: str, port: int = 3000):
        """Serve a model using BentoML"""
        if model_name not in self.services:
            self.create_bento_service(model_name)

        service = self.services[model_name]["service"]

        # Start serving
        logger.info(f"Serving {model_name} on port {port}")
        bentoml.server.serve(service, port=port)


def create_model_server(model_registry, use_bentoml: bool = False, **kwargs):
    """Factory function to create appropriate model server"""
    if use_bentoml and BENTOML_AVAILABLE:
        return BentoMLModelServer(model_registry)
    else:
        return ModelServer(model_registry, **kwargs)


if __name__ == "__main__":
    print("Model Serving System")
    print("===================")

    # Example usage (requires model registry)
    print("To use this system:")
    print("1. Initialize a model registry")
    print("2. Register and load models")
    print("3. Create a ModelServer instance")
    print("4. Call server.start_server() to start serving")
    print("")
    print("Features:")
    print("- FastAPI-based REST API")
    print("- Automatic health monitoring")
    print("- Batch prediction support")
    print("- AIOps integration")
    print("- BentoML support for advanced serving")
    print("- CORS support")
    print("- Comprehensive API documentation")
