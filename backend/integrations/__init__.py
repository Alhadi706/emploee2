"""
Integrations Module - وحدة التكاملات
=====================================

Integration helpers for connecting system components.

Available:
    - Alert Engine ↔ Communication Gateway
    - AI Orchestrator ↔ Communication Gateway
    - Spatial AI ↔ Communication Gateway
"""

from .alert_gateway_integration import (
    connect_alert_gateway,
    connect_orchestrator_gateway,
    send_test_alert,
    simulate_critical_alert
)

__all__ = [
    'connect_alert_gateway',
    'connect_orchestrator_gateway',
    'send_test_alert',
    'simulate_critical_alert',
]
