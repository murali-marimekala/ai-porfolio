"""
AIOps Monitoring and Alerting System
====================================

Advanced monitoring system with automated alerting, anomaly detection,
and predictive maintenance capabilities for AI/ML systems.
"""

import json
import logging
import os
import smtplib
import threading
import time
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import numpy as np

# Optional imports with fallbacks
try:
    from prometheus_client import Counter, Gauge, Histogram, start_http_server

    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    print(
        "Warning: prometheus-client not available. Install with: pip install prometheus-client"
    )

try:
    import slack_sdk

    SLACK_AVAILABLE = True
except ImportError:
    SLACK_AVAILABLE = False
    print("Warning: slack-sdk not available. Install with: pip install slack-sdk")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class AlertRule:
    """Alert rule configuration"""

    name: str
    metric: str
    condition: str  # ">", "<", "==", "!="
    threshold: float
    duration: int  # seconds
    severity: str  # "info", "warning", "error", "critical"
    description: str
    cooldown: int = 300  # seconds between alerts


@dataclass
class Alert:
    """Alert instance"""

    rule_name: str
    metric: str
    value: float
    threshold: float
    severity: str
    description: str
    timestamp: datetime
    resolved: bool = False
    resolved_at: Optional[datetime] = None


class MetricsCollector:
    """Advanced metrics collection system"""

    def __init__(self, max_history: int = 10000):
        self.metrics = {}
        self.history = deque(maxlen=max_history)
        self.lock = threading.Lock()

        # Initialize Prometheus metrics if available
        if PROMETHEUS_AVAILABLE:
            self.prediction_latency = Histogram(
                "ai_prediction_latency_seconds",
                "Time spent processing predictions",
                ["model_name", "endpoint"],
            )
            self.prediction_count = Counter(
                "ai_prediction_total",
                "Total number of predictions made",
                ["model_name", "status"],
            )
            self.model_accuracy = Gauge(
                "ai_model_accuracy", "Current model accuracy", ["model_name"]
            )
            self.system_health = Gauge(
                "ai_system_health", "Overall system health score", ["component"]
            )

    def record_metric(self, name: str, value: float, tags: Dict[str, str] = None):
        """Record a metric value"""
        with self.lock:
            timestamp = datetime.now()
            metric_data = {
                "name": name,
                "value": value,
                "tags": tags or {},
                "timestamp": timestamp,
            }

            self.history.append(metric_data)

            # Update Prometheus metrics if available
            if PROMETHEUS_AVAILABLE:
                if name == "prediction_latency":
                    model_name = (
                        tags.get("model_name", "unknown") if tags else "unknown"
                    )
                    endpoint = tags.get("endpoint", "unknown") if tags else "unknown"
                    self.prediction_latency.labels(model_name, endpoint).observe(value)
                elif name == "prediction_count":
                    model_name = (
                        tags.get("model_name", "unknown") if tags else "unknown"
                    )
                    status = tags.get("status", "success") if tags else "success"
                    self.prediction_count.labels(model_name, status).inc()
                elif name == "model_accuracy":
                    model_name = (
                        tags.get("model_name", "unknown") if tags else "unknown"
                    )
                    self.model_accuracy.labels(model_name).set(value)
                elif name == "system_health":
                    component = tags.get("component", "unknown") if tags else "unknown"
                    self.system_health.labels(component).set(value)

    def get_metric_history(self, name: str, hours: int = 24) -> List[Dict]:
        """Get historical data for a metric"""
        cutoff = datetime.now() - timedelta(hours=hours)
        return [
            m for m in self.history if m["name"] == name and m["timestamp"] > cutoff
        ]

    def calculate_stats(self, metric_name: str, hours: int = 1) -> Dict[str, float]:
        """Calculate statistics for a metric over time period"""
        history = self.get_metric_history(metric_name, hours)
        if not history:
            return {}

        values = [m["value"] for m in history]

        return {
            "mean": np.mean(values),
            "std": np.std(values),
            "min": np.min(values),
            "max": np.max(values),
            "median": np.median(values),
            "count": len(values),
        }


class AnomalyDetector:
    """Anomaly detection using statistical methods"""

    def __init__(self, threshold_sigma: float = 3.0, min_samples: int = 100):
        self.threshold_sigma = threshold_sigma
        self.min_samples = min_samples
        self.baseline_values = {}

    def update_baseline(self, metric_name: str, values: List[float]):
        """Update baseline statistics for anomaly detection"""
        if len(values) >= self.min_samples:
            self.baseline_values[metric_name] = {
                "mean": np.mean(values),
                "std": np.std(values),
                "count": len(values),
            }

    def detect_anomaly(self, metric_name: str, value: float) -> bool:
        """Detect if a value is anomalous"""
        if metric_name not in self.baseline_values:
            return False

        baseline = self.baseline_values[metric_name]
        z_score = abs(value - baseline["mean"]) / baseline["std"]

        return z_score > self.threshold_sigma


class AlertManager:
    """Alert management and notification system"""

    def __init__(self, config_path: str = "alerts/config.json"):
        self.config_path = Path(config_path)
        self.config_path.parent.mkdir(exist_ok=True)
        self.alert_rules = []
        self.active_alerts = {}
        self.alert_history = []
        self.anomaly_detector = AnomalyDetector()

        # Notification channels
        self.email_config = {}
        self.slack_config = {}

        self.load_config()

    def load_config(self):
        """Load alert configuration"""
        if self.config_path.exists():
            with open(self.config_path, "r") as f:
                config = json.load(f)
                self.alert_rules = [
                    AlertRule(**rule) for rule in config.get("rules", [])
                ]
                self.email_config = config.get("email", {})
                self.slack_config = config.get("slack", {})

    def save_config(self):
        """Save alert configuration"""
        config = {
            "rules": [vars(rule) for rule in self.alert_rules],
            "email": self.email_config,
            "slack": self.slack_config,
        }

        with open(self.config_path, "w") as f:
            json.dump(config, f, indent=2, default=str)

    def add_alert_rule(self, rule: AlertRule):
        """Add a new alert rule"""
        self.alert_rules.append(rule)
        self.save_config()
        logger.info(f"Added alert rule: {rule.name}")

    def check_alerts(self, metrics_collector: MetricsCollector):
        """Check all alert rules against current metrics"""
        current_time = datetime.now()

        for rule in self.alert_rules:
            # Get recent metric values
            history = metrics_collector.get_metric_history(rule.metric, hours=1)
            if not history:
                continue

            # Check condition
            triggered = False
            current_value = history[-1]["value"]

            if rule.condition == ">":
                triggered = current_value > rule.threshold
            elif rule.condition == "<":
                triggered = current_value < rule.threshold
            elif rule.condition == "==":
                triggered = abs(current_value - rule.threshold) < 0.001
            elif rule.condition == "!=":
                triggered = abs(current_value - rule.threshold) >= 0.001

            # Check duration
            if triggered:
                # Count consecutive violations
                violation_count = 0
                for metric_data in reversed(history):
                    if rule.condition == ">":
                        if metric_data["value"] > rule.threshold:
                            violation_count += 1
                        else:
                            break
                    elif rule.condition == "<":
                        if metric_data["value"] < rule.threshold:
                            violation_count += 1
                        else:
                            break

                violation_duration = violation_count * 60  # Assuming 1-minute intervals

                if violation_duration >= rule.duration:
                    self._trigger_alert(rule, current_value, current_time)

            # Check for anomaly
            if self.anomaly_detector.detect_anomaly(rule.metric, current_value):
                anomaly_rule = AlertRule(
                    name=f"{rule.metric}_anomaly",
                    metric=rule.metric,
                    condition="anomaly",
                    threshold=current_value,
                    duration=0,
                    severity="warning",
                    description=f"Anomalous value detected for {rule.metric}: {current_value}",
                )
                self._trigger_alert(anomaly_rule, current_value, current_time)

    def _trigger_alert(self, rule: AlertRule, value: float, timestamp: datetime):
        """Trigger an alert"""
        alert_key = f"{rule.name}_{rule.metric}"

        # Check cooldown
        if alert_key in self.active_alerts:
            last_alert = self.active_alerts[alert_key]
            if (timestamp - last_alert.timestamp).seconds < rule.cooldown:
                return

        # Create alert
        alert = Alert(
            rule_name=rule.name,
            metric=rule.metric,
            value=value,
            threshold=rule.threshold,
            severity=rule.severity,
            description=rule.description,
            timestamp=timestamp,
        )

        self.active_alerts[alert_key] = alert
        self.alert_history.append(alert)

        # Send notifications
        self._send_notifications(alert)

        logger.warning(f"Alert triggered: {rule.name} - {rule.description}")

    def _send_notifications(self, alert: Alert):
        """Send alert notifications"""
        message = f"""
🚨 AI System Alert

Rule: {alert.rule_name}
Metric: {alert.metric}
Value: {alert.value:.4f}
Threshold: {alert.threshold:.4f}
Severity: {alert.severity.upper()}
Description: {alert.description}
Time: {alert.timestamp.isoformat()}

Please investigate immediately.
        """.strip()

        # Email notification
        if self.email_config:
            self._send_email_alert(message)

        # Slack notification
        if self.slack_config and SLACK_AVAILABLE:
            self._send_slack_alert(message)

    def _send_email_alert(self, message: str):
        """Send email alert"""
        try:
            msg = MIMEMultipart()
            msg["From"] = self.email_config.get("from_email")
            msg["To"] = self.email_config.get("to_email")
            msg["Subject"] = "AI System Alert"

            msg.attach(MIMEText(message, "plain"))

            server = smtplib.SMTP(
                self.email_config.get("smtp_server"),
                self.email_config.get("smtp_port", 587),
            )
            server.starttls()
            server.login(
                self.email_config.get("username"), self.email_config.get("password")
            )
            server.send_message(msg)
            server.quit()

            logger.info("Email alert sent successfully")

        except Exception as e:
            logger.error(f"Failed to send email alert: {e}")

    def _send_slack_alert(self, message: str):
        """Send Slack alert"""
        try:
            client = slack_sdk.WebClient(token=self.slack_config.get("token"))
            client.chat_postMessage(
                channel=self.slack_config.get("channel"),
                text=message,
                username="AI Alert Bot",
            )
            logger.info("Slack alert sent successfully")

        except Exception as e:
            logger.error(f"Failed to send Slack alert: {e}")

    def resolve_alert(self, alert_key: str):
        """Resolve an active alert"""
        if alert_key in self.active_alerts:
            alert = self.active_alerts[alert_key]
            alert.resolved = True
            alert.resolved_at = datetime.now()
            del self.active_alerts[alert_key]
            logger.info(f"Alert resolved: {alert_key}")

    def get_active_alerts(self) -> List[Alert]:
        """Get all active alerts"""
        return list(self.active_alerts.values())

    def get_alert_history(self, hours: int = 24) -> List[Alert]:
        """Get alert history"""
        cutoff = datetime.now() - timedelta(hours=hours)
        return [alert for alert in self.alert_history if alert.timestamp > cutoff]


class AIOpsMonitor:
    """Main AIOps monitoring system"""

    def __init__(self, prometheus_port: int = 8001):
        self.metrics_collector = MetricsCollector()
        self.alert_manager = AlertManager()
        self.monitoring_thread = None
        self.running = False

        # Start Prometheus server if available
        if PROMETHEUS_AVAILABLE:
            start_http_server(prometheus_port)
            logger.info(f"Prometheus metrics server started on port {prometheus_port}")

    def start_monitoring(self, interval: int = 60):
        """Start the monitoring system"""
        self.running = True
        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop, args=(interval,)
        )
        self.monitoring_thread.daemon = True
        self.monitoring_thread.start()
        logger.info("AIOps monitoring started")

    def stop_monitoring(self):
        """Stop the monitoring system"""
        self.running = False
        if self.monitoring_thread:
            self.monitoring_thread.join()
        logger.info("AIOps monitoring stopped")

    def _monitoring_loop(self, interval: int):
        """Main monitoring loop"""
        while self.running:
            try:
                # Check alerts
                self.alert_manager.check_alerts(self.metrics_collector)

                # Update anomaly detection baselines
                for rule in self.alert_manager.alert_rules:
                    history = self.metrics_collector.get_metric_history(
                        rule.metric, hours=24
                    )
                    if history:
                        values = [m["value"] for m in history]
                        self.alert_manager.anomaly_detector.update_baseline(
                            rule.metric, values
                        )

            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")

            time.sleep(interval)

    def record_prediction(
        self,
        model_name: str,
        latency: float,
        success: bool = True,
        endpoint: str = "default",
    ):
        """Record a prediction event"""
        self.metrics_collector.record_metric(
            "prediction_latency",
            latency,
            {"model_name": model_name, "endpoint": endpoint},
        )

        self.metrics_collector.record_metric(
            "prediction_count",
            1,
            {"model_name": model_name, "status": "success" if success else "error"},
        )

    def record_model_metrics(
        self, model_name: str, accuracy: float, loss: float = None
    ):
        """Record model performance metrics"""
        self.metrics_collector.record_metric(
            "model_accuracy", accuracy, {"model_name": model_name}
        )

        if loss is not None:
            self.metrics_collector.record_metric(
                "model_loss", loss, {"model_name": model_name}
            )

    def record_system_health(self, component: str, health_score: float):
        """Record system health metrics"""
        self.metrics_collector.record_metric(
            "system_health", health_score, {"component": component}
        )

    def add_alert_rule(
        self,
        name: str,
        metric: str,
        condition: str,
        threshold: float,
        duration: int = 300,
        severity: str = "warning",
        description: str = "",
    ):
        """Add an alert rule"""
        rule = AlertRule(
            name=name,
            metric=metric,
            condition=condition,
            threshold=threshold,
            duration=duration,
            severity=severity,
            description=description or f"{metric} {condition} {threshold}",
        )
        self.alert_manager.add_alert_rule(rule)

    def configure_email_alerts(
        self,
        smtp_server: str,
        smtp_port: int,
        username: str,
        password: str,
        from_email: str,
        to_email: str,
    ):
        """Configure email alerts"""
        self.alert_manager.email_config = {
            "smtp_server": smtp_server,
            "smtp_port": smtp_port,
            "username": username,
            "password": password,
            "from_email": from_email,
            "to_email": to_email,
        }
        self.alert_manager.save_config()

    def configure_slack_alerts(self, token: str, channel: str):
        """Configure Slack alerts"""
        self.alert_manager.slack_config = {"token": token, "channel": channel}
        self.alert_manager.save_config()

    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        return {
            "active_alerts": len(self.alert_manager.get_active_alerts()),
            "total_alerts_24h": len(self.alert_manager.get_alert_history(24)),
            "metrics_collected": len(self.metrics_collector.history),
            "monitoring_active": self.running,
            "prometheus_available": PROMETHEUS_AVAILABLE,
            "slack_available": SLACK_AVAILABLE,
            "alert_rules": len(self.alert_manager.alert_rules),
        }


# Global AIOps monitor instance
aiops_monitor = AIOpsMonitor()


def prediction_monitor(func: Callable) -> Callable:
    """Decorator to monitor prediction functions"""

    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            latency = time.time() - start_time

            # Extract model name from function or args
            model_name = getattr(func, "__name__", "unknown_model")
            if args and hasattr(args[0], "__class__"):
                model_name = args[0].__class__.__name__.lower()

            aiops_monitor.record_prediction(model_name, latency, success=True)
            return result

        except Exception as e:
            latency = time.time() - start_time
            model_name = getattr(func, "__name__", "unknown_model")
            aiops_monitor.record_prediction(model_name, latency, success=False)
            raise e

    return wrapper


if __name__ == "__main__":
    print("AIOps Monitoring and Alerting System")
    print("====================================")

    # Example usage
    monitor = AIOpsMonitor()

    # Add some alert rules
    monitor.add_alert_rule(
        "high_latency",
        "prediction_latency",
        ">",
        5.0,
        duration=60,
        severity="warning",
        description="Prediction latency exceeds 5 seconds",
    )

    monitor.add_alert_rule(
        "low_accuracy",
        "model_accuracy",
        "<",
        0.8,
        duration=300,
        severity="error",
        description="Model accuracy dropped below 80%",
    )

    # Start monitoring
    monitor.start_monitoring(interval=30)

    print("Monitoring system started!")
    print("Available features:")
    print("- Real-time metrics collection")
    print("- Automated anomaly detection")
    print("- Alert management with email/Slack notifications")
    print("- Prometheus integration")
    print("- @prediction_monitor decorator for automatic monitoring")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        monitor.stop_monitoring()
        print("Monitoring stopped.")
