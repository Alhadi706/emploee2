"""
Advanced Digital Twin Simulation Engine
Phase 35: Enterprise Platform - Digital Employees System

High-fidelity infrastructure simulation and real-time city behavior modeling
for predictive analysis and scenario testing.

Created: March 7, 2026
"""

import asyncio
import asyncpg
import json
import logging
import math
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum
from collections import defaultdict

logger = logging.getLogger(__name__)


# ============================================================================
# ENUMERATIONS
# ============================================================================

class EntityType(Enum):
    """Digital twin entity types"""
    ROAD = "road"
    BRIDGE = "bridge"
    BUILDING = "building"
    WATER_PIPE = "water_pipe"
    POWER_LINE = "power_line"
    SEWER = "sewer"
    TRAFFIC_LIGHT = "traffic_light"
    PUMP_STATION = "pump_station"
    SUBSTATION = "substation"
    PARK = "park"
    FACILITY = "facility"


class SimulationType(Enum):
    """Types of simulations"""
    INFRASTRUCTURE_FAILURE = "infrastructure_failure"
    TRAFFIC_FLOW = "traffic_flow"
    WATER_NETWORK = "water_network"
    POWER_GRID = "power_grid"
    URBAN_GROWTH = "urban_growth"
    EMERGENCY_RESPONSE = "emergency_response"
    ENVIRONMENTAL_IMPACT = "environmental_impact"
    ECONOMIC_IMPACT = "economic_impact"


class SimulationStatus(Enum):
    """Simulation run status"""
    QUEUED = "queued"
    INITIALIZING = "initializing"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class InfrastructureCondition(Enum):
    """Infrastructure condition states"""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    CRITICAL = "critical"
    FAILED = "failed"


class AlertLevel(Enum):
    """Prediction alert levels"""
    INFO = "info"
    WARNING = "warning"
    CAUTION = "caution"
    URGENT = "urgent"
    CRITICAL = "critical"


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class TwinEntity:
    """Digital twin entity representation"""
    entity_id: int
    tenant_id: int
    entity_type: EntityType
    name: str
    properties: Dict[str, Any]
    geometry: Dict[str, Any]
    current_state: Dict[str, Any]
    last_updated: datetime
    connected_entities: List[int] = field(default_factory=list)
    sensors_attached: List[int] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SimulationState:
    """Snapshot of simulation state"""
    state_id: int
    simulation_run_id: int
    timestamp: datetime
    entities_state: Dict[int, Dict[str, Any]]
    environmental_conditions: Dict[str, Any]
    metrics: Dict[str, float]
    events: List[Dict[str, Any]]


@dataclass
class EnvironmentalModel:
    """Environmental conditions model"""
    model_id: int
    tenant_id: int
    model_name: str
    weather_conditions: Dict[str, Any]  # temperature, precipitation, wind
    time_of_day: str  # morning, afternoon, evening, night
    season: str  # spring, summer, fall, winter
    special_conditions: List[str]  # flood, drought, heatwave, etc.
    validity_period: Tuple[datetime, datetime]


@dataclass
class SimulationRun:
    """Simulation execution run"""
    run_id: int
    tenant_id: int
    simulation_type: SimulationType
    name: str
    description: str
    status: SimulationStatus
    start_time: datetime
    end_time: Optional[datetime]
    duration_seconds: Optional[float]
    parameters: Dict[str, Any]
    initial_conditions: Dict[str, Any]
    environmental_model_id: Optional[int]
    created_by: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SimulationResult:
    """Simulation execution results"""
    result_id: int
    run_id: int
    tenant_id: int
    entity_id: Optional[int]
    metric_name: str
    metric_value: float
    time_offset: float
    severity: str
    details: Dict[str, Any]


@dataclass
class PredictionModel:
    """Predictive model for infrastructure"""
    model_id: int
    tenant_id: int
    model_type: str
    entity_type: EntityType
    prediction_horizon_hours: int
    accuracy_score: float
    model_parameters: Dict[str, Any]
    training_data_count: int
    last_trained: datetime
    is_active: bool


@dataclass
class InfrastructureFailurePrediction:
    """Infrastructure failure prediction"""
    entity_id: int
    entity_type: EntityType
    entity_name: str
    failure_probability: float
    estimated_time_to_failure: timedelta
    failure_mode: str
    impact_severity: str
    affected_entities: List[int]
    recommended_actions: List[str]
    confidence: float


@dataclass
class SystemWeakness:
    """Identified system weakness"""
    weakness_id: str
    category: str
    description: str
    affected_entities: List[int]
    risk_score: float
    potential_impact: str
    likelihood: str
    detection_method: str
    mitigation_recommendations: List[str]


# ============================================================================
# SIMULATION MODELS
# ============================================================================

class InfrastructureFailureSimulator:
    """Simulates infrastructure failure scenarios"""
    
    def __init__(self):
        self.failure_propagation_rate = 0.15
        self.cascade_threshold = 0.70
        
    async def simulate_failure(
        self,
        entity: TwinEntity,
        failure_mode: str,
        environmental_conditions: Dict[str, Any],
        network_entities: List[TwinEntity]
    ) -> Dict[str, Any]:
        """
        Simulate infrastructure failure and propagation
        
        Returns:
            - failure_timeline: List of failure events
            - affected_entities: Entities impacted by failure
            - cascade_risk: Probability of cascading failures
            - recovery_time: Estimated time to recover
            - impact_metrics: Various impact measurements
        """
        
        failure_timeline = []
        affected_entities = {entity.entity_id}
        current_time = 0.0
        
        # Initial failure event
        initial_impact = self._calculate_initial_impact(entity, failure_mode)
        failure_timeline.append({
            "time": 0.0,
            "entity_id": entity.entity_id,
            "event": "initial_failure",
            "severity": initial_impact['severity'],
            "details": initial_impact
        })
        
        # Simulate propagation through connected entities
        propagation_queue = [(entity.entity_id, 0.0, 1.0)]  # (entity_id, time, impact_factor)
        
        while propagation_queue:
            current_entity_id, fail_time, impact_factor = propagation_queue.pop(0)
            current_entity = next((e for e in network_entities if e.entity_id == current_entity_id), None)
            
            if not current_entity:
                continue
            
            # Check connected entities for propagation
            for connected_id in current_entity.connected_entities:
                if connected_id in affected_entities:
                    continue
                
                connected_entity = next((e for e in network_entities if e.entity_id == connected_id), None)
                if not connected_entity:
                    continue
                
                # Calculate propagation probability
                propagation_prob = self._calculate_propagation_probability(
                    current_entity, connected_entity, impact_factor, environmental_conditions
                )
                
                if propagation_prob > self.failure_propagation_rate:
                    # Failure propagates
                    propagation_time = fail_time + self._calculate_propagation_delay(
                        current_entity, connected_entity
                    )
                    
                    affected_entities.add(connected_id)
                    propagation_queue.append((connected_id, propagation_time, impact_factor * 0.8))
                    
                    failure_timeline.append({
                        "time": propagation_time,
                        "entity_id": connected_id,
                        "event": "propagated_failure",
                        "severity": self._calculate_propagated_severity(impact_factor),
                        "source": current_entity_id,
                        "probability": propagation_prob
                    })
        
        # Calculate cascade risk
        cascade_risk = len(affected_entities) / len(network_entities) if network_entities else 0
        
        # Estimate recovery time
        recovery_time = self._estimate_recovery_time(
            entity, failure_mode, len(affected_entities), environmental_conditions
        )
        
        # Calculate impact metrics
        impact_metrics = self._calculate_impact_metrics(
            entity, affected_entities, network_entities, failure_timeline
        )
        
        return {
            "failure_timeline": sorted(failure_timeline, key=lambda x: x['time']),
            "affected_entities": list(affected_entities),
            "total_affected": len(affected_entities),
            "cascade_risk": round(cascade_risk, 3),
            "recovery_time_hours": recovery_time,
            "impact_metrics": impact_metrics,
            "critical_points": self._identify_critical_points(failure_timeline)
        }
    
    def _calculate_initial_impact(self, entity: TwinEntity, failure_mode: str) -> Dict[str, Any]:
        """Calculate initial failure impact"""
        
        severity_scores = {
            "complete_failure": 1.0,
            "partial_failure": 0.6,
            "performance_degradation": 0.3,
            "capacity_reduction": 0.4
        }
        
        severity = severity_scores.get(failure_mode, 0.5)
        
        # Factor in entity importance
        if entity.metadata.get('criticality') == 'high':
            severity *= 1.3
        
        return {
            "severity": round(min(severity, 1.0), 2),
            "failure_mode": failure_mode,
            "entity_type": entity.entity_type.value,
            "immediate_impact_radius": self._calculate_impact_radius(entity)
        }
    
    def _calculate_propagation_probability(
        self,
        source: TwinEntity,
        target: TwinEntity,
        impact_factor: float,
        env_conditions: Dict[str, Any]
    ) -> float:
        """Calculate probability of failure propagating to connected entity"""
        
        base_prob = 0.20
        
        # Increase if target is in poor condition
        condition = target.current_state.get('condition', 'good')
        condition_multipliers = {
            'excellent': 0.5,
            'good': 1.0,
            'fair': 1.5,
            'poor': 2.0,
            'critical': 3.0
        }
        base_prob *= condition_multipliers.get(condition, 1.0)
        
        # Environmental factors
        if env_conditions.get('extreme_weather'):
            base_prob *= 1.5
        
        # Network load
        load = target.current_state.get('load_factor', 0.5)
        if load > 0.8:
            base_prob *= 1.4
        
        # Impact factor from source
        base_prob *= impact_factor
        
        return min(base_prob, 0.95)
    
    def _calculate_propagation_delay(self, source: TwinEntity, target: TwinEntity) -> float:
        """Calculate time delay for failure propagation (in minutes)"""
        
        # Base delay varies by entity type
        base_delays = {
            EntityType.POWER_LINE: 0.5,  # Fast propagation
            EntityType.WATER_PIPE: 5.0,   # Moderate
            EntityType.ROAD: 10.0,        # Slower
            EntityType.BUILDING: 30.0     # Slowest
        }
        
        return base_delays.get(target.entity_type, 5.0)
    
    def _calculate_propagated_severity(self, impact_factor: float) -> str:
        """Determine severity of propagated failure"""
        if impact_factor > 0.8:
            return "critical"
        elif impact_factor > 0.6:
            return "high"
        elif impact_factor > 0.4:
            return "medium"
        else:
            return "low"
    
    def _estimate_recovery_time(
        self,
        entity: TwinEntity,
        failure_mode: str,
        affected_count: int,
        env_conditions: Dict[str, Any]
    ) -> float:
        """Estimate recovery time in hours"""
        
        # Base recovery times by entity type
        base_times = {
            EntityType.ROAD: 8.0,
            EntityType.BRIDGE: 24.0,
            EntityType.WATER_PIPE: 6.0,
            EntityType.POWER_LINE: 4.0,
            EntityType.BUILDING: 48.0
        }
        
        base_time = base_times.get(entity.entity_type, 12.0)
        
        # Adjust for failure mode
        if failure_mode == "complete_failure":
            base_time *= 2.0
        elif failure_mode == "partial_failure":
            base_time *= 1.3
        
        # Adjust for cascade size
        base_time += (affected_count - 1) * 2.0
        
        # Environmental factors
        if env_conditions.get('severe_weather'):
            base_time *= 1.5
        
        return round(base_time, 1)
    
    def _calculate_impact_metrics(
        self,
        entity: TwinEntity,
        affected: set,
        all_entities: List[TwinEntity],
        timeline: List[Dict]
    ) -> Dict[str, Any]:
        """Calculate comprehensive impact metrics"""
        
        # Count by entity type
        type_counts = defaultdict(int)
        for entity_id in affected:
            ent = next((e for e in all_entities if e.entity_id == entity_id), None)
            if ent:
                type_counts[ent.entity_type.value] += 1
        
        # Estimate affected population
        affected_population = 0
        for entity_id in affected:
            ent = next((e for e in all_entities if e.entity_id == entity_id), None)
            if ent and 'service_population' in ent.metadata:
                affected_population += ent.metadata['service_population']
        
        # Economic impact (simplified)
        economic_impact = len(affected) * 50000  # $50k per entity
        
        return {
            "entities_by_type": dict(type_counts),
            "affected_population": affected_population,
            "estimated_economic_impact_usd": economic_impact,
            "network_disruption_pct": (len(affected) / len(all_entities) * 100) if all_entities else 0,
            "cascade_depth": max((e['time'] for e in timeline), default=0)
        }
    
    def _calculate_impact_radius(self, entity: TwinEntity) -> float:
        """Calculate immediate impact radius in meters"""
        
        radii = {
            EntityType.POWER_LINE: 500,
            EntityType.WATER_PIPE: 300,
            EntityType.ROAD: 200,
            EntityType.BRIDGE: 1000,
            EntityType.SUBSTATION: 2000
        }
        
        return radii.get(entity.entity_type, 500)
    
    def _identify_critical_points(self, timeline: List[Dict]) -> List[Dict]:
        """Identify critical decision points in failure timeline"""
        
        critical_points = []
        
        # Find rapid cascade events (multiple failures in short time)
        for i, event in enumerate(timeline):
            if i == 0:
                continue
            
            time_diff = event['time'] - timeline[i-1]['time']
            if time_diff < 5 and event['severity'] in ['critical', 'high']:
                critical_points.append({
                    "time": event['time'],
                    "type": "rapid_cascade",
                    "description": "Multiple critical failures in short succession",
                    "action": "Immediate intervention required"
                })
        
        return critical_points


class TrafficFlowSimulator:
    """Simulates traffic flow and congestion"""
    
    def __init__(self):
        self.congestion_threshold = 0.85
        
    async def simulate_traffic(
        self,
        road_network: List[TwinEntity],
        current_conditions: Dict[str, Any],
        simulation_duration_hours: float
    ) -> Dict[str, Any]:
        """
        Simulate traffic flow across road network
        
        Returns flow patterns, congestion points, and travel times
        """
        
        timesteps = int(simulation_duration_hours * 60 / 5)  # 5-minute intervals
        results_by_timestep = []
        
        # Initialize vehicle distribution
        vehicles_on_roads = self._initialize_traffic(road_network, current_conditions)
        
        for step in range(timesteps):
            current_time = step * 5  # minutes
            
            # Update traffic flow
            flow_state = self._update_traffic_flow(
                road_network, vehicles_on_roads, current_conditions
            )
            
            # Detect congestion
            congestion_points = self._detect_congestion(road_network, flow_state)
            
            # Calculate metrics
            metrics = self._calculate_traffic_metrics(road_network, flow_state)
            
            results_by_timestep.append({
                "time_minutes": current_time,
                "flow_state": flow_state,
                "congestion_points": congestion_points,
                "metrics": metrics
            })
            
            # Update vehicle positions
            vehicles_on_roads = self._move_vehicles(
                vehicles_on_roads, road_network, flow_state
            )
        
        # Aggregate results
        return {
            "timesteps": results_by_timestep,
            "summary": self._summarize_traffic_simulation(results_by_timestep),
            "congestion_hotspots": self._identify_hotspots(results_by_timestep),
            "travel_time_predictions": self._predict_travel_times(results_by_timestep, road_network)
        }
    
    def _initialize_traffic(
        self,
        road_network: List[TwinEntity],
        conditions: Dict[str, Any]
    ) -> Dict[int, int]:
        """Initialize vehicle distribution across network"""
        
        vehicles_per_road = {}
        time_of_day = conditions.get('time_of_day', 'afternoon')
        
        # Traffic multipliers by time of day
        multipliers = {
            'morning': 1.3,    # Rush hour
            'afternoon': 1.0,
            'evening': 1.4,    # Evening rush
            'night': 0.3       # Low traffic
        }
        
        base_multiplier = multipliers.get(time_of_day, 1.0)
        
        for road in road_network:
            if road.entity_type != EntityType.ROAD:
                continue
            
            capacity = road.properties.get('capacity', 1000)
            base_traffic = capacity * 0.6 * base_multiplier
            
            # Add randomness
            vehicles = int(base_traffic * np.random.uniform(0.8, 1.2))
            vehicles_per_road[road.entity_id] = min(vehicles, capacity)
        
        return vehicles_per_road
    
    def _update_traffic_flow(
        self,
        road_network: List[TwinEntity],
        vehicles: Dict[int, int],
        conditions: Dict[str, Any]
    ) -> Dict[int, Dict[str, Any]]:
        """Update traffic flow state"""
        
        flow_state = {}
        
        for road in road_network:
            if road.entity_type != EntityType.ROAD:
                continue
            
            vehicle_count = vehicles.get(road.entity_id, 0)
            capacity = road.properties.get('capacity', 1000)
            max_speed = road.properties.get('speed_limit_kmh', 50)
            
            # Calculate flow metrics
            density = vehicle_count / capacity
            actual_speed = self._calculate_actual_speed(density, max_speed, conditions)
            flow_rate = vehicle_count * actual_speed
            
            flow_state[road.entity_id] = {
                "vehicle_count": vehicle_count,
                "density": round(density, 3),
                "speed_kmh": round(actual_speed, 1),
                "flow_rate": round(flow_rate, 0),
                "level_of_service": self._calculate_los(density)
            }
        
        return flow_state
    
    def _calculate_actual_speed(
        self,
        density: float,
        max_speed: float,
        conditions: Dict[str, Any]
    ) -> float:
        """Calculate actual speed based on density and conditions"""
        
        # Speed-density relationship (Greenshields model)
        base_speed = max_speed * (1 - density)
        
        # Weather impact
        if conditions.get('weather') == 'rain':
            base_speed *= 0.8
        elif conditions.get('weather') == 'snow':
            base_speed *= 0.6
        
        # Incident impact
        if conditions.get('incident_nearby'):
            base_speed *= 0.5
        
        return max(base_speed, max_speed * 0.2)  # Minimum 20% of max speed
    
    def _calculate_los(self, density: float) -> str:
        """Calculate Level of Service (A-F)"""
        if density < 0.15:
            return "A"  # Free flow
        elif density < 0.35:
            return "B"  # Reasonably free flow
        elif density < 0.55:
            return "C"  # Stable flow
        elif density < 0.75:
            return "D"  # Approaching unstable
        elif density < 0.90:
            return "E"  # Unstable flow
        else:
            return "F"  # Forced/breakdown flow
    
    def _detect_congestion(
        self,
        road_network: List[TwinEntity],
        flow_state: Dict[int, Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Detect congested road segments"""
        
        congestion_points = []
        
        for road in road_network:
            if road.entity_type != EntityType.ROAD:
                continue
            
            state = flow_state.get(road.entity_id, {})
            density = state.get('density', 0)
            
            if density > self.congestion_threshold:
                congestion_points.append({
                    "entity_id": road.entity_id,
                    "road_name": road.name,
                    "density": density,
                    "severity": "severe" if density > 0.95 else "moderate",
                    "speed_kmh": state.get('speed_kmh', 0)
                })
        
        return congestion_points
    
    def _calculate_traffic_metrics(
        self,
        road_network: List[TwinEntity],
        flow_state: Dict[int, Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Calculate aggregate traffic metrics"""
        
        total_vehicles = sum(s.get('vehicle_count', 0) for s in flow_state.values())
        avg_speed = np.mean([s.get('speed_kmh', 0) for s in flow_state.values()]) if flow_state else 0
        avg_density = np.mean([s.get('density', 0) for s in flow_state.values()]) if flow_state else 0
        
        congested_roads = sum(1 for s in flow_state.values() if s.get('density', 0) > self.congestion_threshold)
        
        return {
            "total_vehicles": total_vehicles,
            "average_speed_kmh": round(avg_speed, 1),
            "average_density": round(avg_density, 3),
            "congested_roads": congested_roads,
            "network_efficiency": round(avg_speed / 50 * 100, 1) if avg_speed else 0  # % of optimal
        }
    
    def _move_vehicles(
        self,
        vehicles: Dict[int, int],
        road_network: List[TwinEntity],
        flow_state: Dict[int, Dict[str, Any]]
    ) -> Dict[int, int]:
        """Simulate vehicle movement (simplified)"""
        
        # Simple movement: some vehicles exit, new vehicles enter
        new_distribution = {}
        
        for road_id, count in vehicles.items():
            # Exit rate based on speed
            state = flow_state.get(road_id, {})
            speed_factor = state.get('speed_kmh', 30) / 50
            exit_rate = 0.1 * speed_factor
            
            exiting = int(count * exit_rate)
            entering = int(np.random.poisson(count * 0.08))
            
            road = next((r for r in road_network if r.entity_id == road_id), None)
            capacity = road.properties.get('capacity', 1000) if road else 1000
            
            new_count = min(count - exiting + entering, capacity)
            new_distribution[road_id] = max(new_count, 0)
        
        return new_distribution
    
    def _summarize_traffic_simulation(self, timesteps: List[Dict]) -> Dict[str, Any]:
        """Summarize simulation results"""
        
        avg_vehicles = np.mean([ts['metrics']['total_vehicles'] for ts in timesteps])
        avg_speed = np.mean([ts['metrics']['average_speed_kmh'] for ts in timesteps])
        peak_congestion = max(len(ts['congestion_points']) for ts in timesteps)
        
        return {
            "average_vehicles_in_network": int(avg_vehicles),
            "average_network_speed_kmh": round(avg_speed, 1),
            "peak_congestion_points": peak_congestion,
            "total_congestion_events": sum(len(ts['congestion_points']) for ts in timesteps)
        }
    
    def _identify_hotspots(self, timesteps: List[Dict]) -> List[Dict]:
        """Identify persistent congestion hotspots"""
        
        # Count congestion frequency per road
        congestion_frequency = defaultdict(int)
        
        for ts in timesteps:
            for point in ts['congestion_points']:
                congestion_frequency[point['entity_id']] += 1
        
        # Return roads congested >30% of time
        threshold = len(timesteps) * 0.3
        hotspots = [
            {"entity_id": road_id, "congestion_frequency_pct": round(count / len(timesteps) * 100, 1)}
            for road_id, count in congestion_frequency.items()
            if count > threshold
        ]
        
        return sorted(hotspots, key=lambda x: x['congestion_frequency_pct'], reverse=True)
    
    def _predict_travel_times(
        self,
        timesteps: List[Dict],
        road_network: List[TwinEntity]
    ) -> Dict[str, Any]:
        """Predict travel times based on simulation"""
        
        # Calculate average speed per road
        avg_speeds = {}
        
        for road in road_network:
            if road.entity_type != EntityType.ROAD:
                continue
            
            speeds = [
                ts['flow_state'].get(road.entity_id, {}).get('speed_kmh', 0)
                for ts in timesteps
            ]
            
            avg_speeds[road.entity_id] = np.mean(speeds) if speeds else 0
        
        return {
            "average_speeds_by_road": avg_speeds,
            "prediction_accuracy": 0.85  # Placeholder
        }


class WaterNetworkSimulator:
    """Simulates water distribution network"""
    
    def __init__(self):
        self.min_pressure_bar = 2.0
        self.max_pressure_bar = 8.0
        
    async def simulate_water_network(
        self,
        pipes: List[TwinEntity],
        pumps: List[TwinEntity],
        demand_profile: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Simulate water network hydraulics
        
        Returns pressure distribution, flow rates, and system adequacy
        """
        
        # Build network graph
        network_graph = self._build_network_graph(pipes, pumps)
        
        # Calculate demands
        node_demands = self._calculate_node_demands(pipes, demand_profile)
        
        # Simulate hydraulics (simplified)
        pressures = self._calculate_pressures(network_graph, pumps, node_demands)
        flow_rates = self._calculate_flow_rates(pipes, pressures)
        
        # Detect issues
        low_pressure_nodes = self._detect_low_pressure(pressures)
        high_velocity_pipes = self._detect_high_velocity(pipes, flow_rates)
        
        # System metrics
        metrics = {
            "average_pressure_bar": round(np.mean(list(pressures.values())), 2),
            "min_pressure_bar": round(min(pressures.values()), 2),
            "max_pressure_bar": round(max(pressures.values()), 2),
            "nodes_below_min_pressure": len(low_pressure_nodes),
            "system_adequacy_pct": self._calculate_adequacy(pressures, node_demands)
        }
        
        return {
            "pressures": pressures,
            "flow_rates": flow_rates,
            "low_pressure_nodes": low_pressure_nodes,
            "high_velocity_pipes": high_velocity_pipes,
            "metrics": metrics,
            "recommendations": self._generate_water_recommendations(
                low_pressure_nodes, high_velocity_pipes, pumps
            )
        }
    
    def _build_network_graph(
        self,
        pipes: List[TwinEntity],
        pumps: List[TwinEntity]
    ) -> Dict[int, List[int]]:
        """Build network connectivity graph"""
        
        graph = defaultdict(list)
        
        for pipe in pipes:
            connections = pipe.connected_entities
            for conn in connections:
                graph[pipe.entity_id].append(conn)
        
        return dict(graph)
    
    def _calculate_node_demands(
        self,
        pipes: List[TwinEntity],
        demand_profile: Dict[str, Any]
    ) -> Dict[int, float]:
        """Calculate water demand at each node (L/s)"""
        
        time_of_day = demand_profile.get('time_of_day', 'afternoon')
        
        # Demand multipliers
        multipliers = {
            'morning': 1.4,    # Morning peak
            'afternoon': 1.0,
            'evening': 1.3,    # Evening peak
            'night': 0.4       # Low demand
        }
        
        base_multiplier = multipliers.get(time_of_day, 1.0)
        
        demands = {}
        for pipe in pipes:
            service_pop = pipe.metadata.get('service_population', 100)
            # Assume 150 L per person per day, convert to L/s
            base_demand = (service_pop * 150) / (24 * 3600)
            demands[pipe.entity_id] = base_demand * base_multiplier
        
        return demands
    
    def _calculate_pressures(
        self,
        network: Dict[int, List[int]],
        pumps: List[TwinEntity],
        demands: Dict[int, float]
    ) -> Dict[int, float]:
        """Calculate pressure at each node (simplified)"""
        
        # Start with pump pressures
        pressures = {}
        
        # Initialize pump nodes with high pressure
        for pump in pumps:
            output_pressure = pump.properties.get('output_pressure_bar', 6.0)
            pressures[pump.entity_id] = output_pressure
        
        # Propagate through network (simplified BFS)
        visited = set(pressures.keys())
        queue = list(pressures.keys())
        
        while queue:
            current = queue.pop(0)
            current_pressure = pressures[current]
            
            for neighbor in network.get(current, []):
                if neighbor in visited:
                    continue
                
                # Pressure drop based on distance and demand
                pressure_drop = 0.5  # Simplified
                new_pressure = max(current_pressure - pressure_drop, 0)
                
                pressures[neighbor] = new_pressure
                visited.add(neighbor)
                queue.append(neighbor)
        
        return pressures
    
    def _calculate_flow_rates(
        self,
        pipes: List[TwinEntity],
        pressures: Dict[int, float]
    ) -> Dict[int, float]:
        """Calculate flow rate in each pipe (L/s)"""
        
        flow_rates = {}
        
        for pipe in pipes:
            diameter_mm = pipe.properties.get('diameter_mm', 200)
            length_m = pipe.properties.get('length_m', 100)
            
            # Get pressure differential
            connections = pipe.connected_entities
            if len(connections) >= 2:
                p1 = pressures.get(connections[0], 4.0)
                p2 = pressures.get(connections[1], 4.0)
                pressure_diff = abs(p1 - p2)
            else:
                pressure_diff = 2.0
            
            # Simplified flow calculation (Darcy-Weisbach inspired)
            flow = (diameter_mm / 100) ** 2 * pressure_diff * 10
            flow_rates[pipe.entity_id] = round(flow, 2)
        
        return flow_rates
    
    def _detect_low_pressure(self, pressures: Dict[int, float]) -> List[Dict]:
        """Detect nodes with inadequate pressure"""
        
        low_pressure = []
        
        for node_id, pressure in pressures.items():
            if pressure < self.min_pressure_bar:
                low_pressure.append({
                    "node_id": node_id,
                    "pressure_bar": pressure,
                    "deficit_bar": round(self.min_pressure_bar - pressure, 2)
                })
        
        return low_pressure
    
    def _detect_high_velocity(
        self,
        pipes: List[TwinEntity],
        flow_rates: Dict[int, float]
    ) -> List[Dict]:
        """Detect pipes with excessive flow velocity"""
        
        max_velocity_ms = 2.0  # Maximum recommended velocity
        high_velocity = []
        
        for pipe in pipes:
            flow = flow_rates.get(pipe.entity_id, 0)
            diameter_m = pipe.properties.get('diameter_mm', 200) / 1000
            area = math.pi * (diameter_m / 2) ** 2
            
            velocity = (flow / 1000) / area if area > 0 else 0  # m/s
            
            if velocity > max_velocity_ms:
                high_velocity.append({
                    "pipe_id": pipe.entity_id,
                    "velocity_ms": round(velocity, 2),
                    "excess_ms": round(velocity - max_velocity_ms, 2)
                })
        
        return high_velocity
    
    def _calculate_adequacy(
        self,
        pressures: Dict[int, float],
        demands: Dict[int, float]
    ) -> float:
        """Calculate system adequacy percentage"""
        
        adequate_nodes = sum(1 for p in pressures.values() if p >= self.min_pressure_bar)
        total_nodes = len(pressures)
        
        return round(adequate_nodes / total_nodes * 100, 1) if total_nodes > 0 else 0
    
    def _generate_water_recommendations(
        self,
        low_pressure: List[Dict],
        high_velocity: List[Dict],
        pumps: List[TwinEntity]
    ) -> List[str]:
        """Generate recommendations for water network"""
        
        recommendations = []
        
        if low_pressure:
            recommendations.append(f"Address {len(low_pressure)} low-pressure zones: increase pump capacity or reduce network losses")
        
        if high_velocity:
            recommendations.append(f"Reduce velocity in {len(high_velocity)} pipes: upgrade pipe diameter or balance network flow")
        
        if len(low_pressure) > len(pumps) * 5:
            recommendations.append("Consider adding additional pump stations to improve network coverage")
        
        return recommendations


class PowerGridSimulator:
    """Simulates electrical power grid"""
    
    def __init__(self):
        self.voltage_tolerance = 0.05  # ±5%
        
    async def simulate_power_grid(
        self,
        power_lines: List[TwinEntity],
        substations: List[TwinEntity],
        load_profile: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Simulate power grid load flow and stability
        """
        
        # Calculate load distribution
        loads = self._calculate_loads(power_lines, load_profile)
        
        # Simulate power flow
        voltages = self._calculate_voltages(power_lines, substations, loads)
        currents = self._calculate_currents(power_lines, voltages, loads)
        
        # Detect issues
        voltage_violations = self._detect_voltage_violations(voltages)
        overloaded_lines = self._detect_overloads(power_lines, currents)
        
        # System metrics
        metrics = {
            "total_load_mw": sum(loads.values()),
            "average_voltage_kv": round(np.mean(list(voltages.values())), 2),
            "grid_stability_index": self._calculate_stability_index(voltages, currents),
            "lines_at_capacity_pct": round(len(overloaded_lines) / len(power_lines) * 100, 1)
        }
        
        return {
            "voltages": voltages,
            "currents": currents,
            "loads": loads,
            "voltage_violations": voltage_violations,
            "overloaded_lines": overloaded_lines,
            "metrics": metrics,
            "blackout_risk": self._assess_blackout_risk(overloaded_lines, voltage_violations)
        }
    
    def _calculate_loads(
        self,
        power_lines: List[TwinEntity],
        load_profile: Dict[str, Any]
    ) -> Dict[int, float]:
        """Calculate electrical load at each node (MW)"""
        
        time_of_day = load_profile.get('time_of_day', 'afternoon')
        
        multipliers = {
            'morning': 1.2,
            'afternoon': 1.0,
            'evening': 1.5,   # Peak demand
            'night': 0.6
        }
        
        base_multiplier = multipliers.get(time_of_day, 1.0)
        
        loads = {}
        for line in power_lines:
            service_buildings = line.metadata.get('service_buildings', 50)
            base_load = service_buildings * 0.005  # 5 kW per building
            loads[line.entity_id] = base_load * base_multiplier
        
        return loads
    
    def _calculate_voltages(
        self,
        power_lines: List[TwinEntity],
        substations: List[TwinEntity],
        loads: Dict[int, float]
    ) -> Dict[int, float]:
        """Calculate voltage at each node (kV)"""
        
        voltages = {}
        
        # Initialize substations
        for substation in substations:
            voltages[substation.entity_id] = substation.properties.get('output_voltage_kv', 11.0)
        
        # Propagate through network (simplified)
        for line in power_lines:
            if line.entity_id in voltages:
                continue
            
            # Find closest substation
            base_voltage = 11.0
            for sub in substations:
                if sub.entity_id in line.connected_entities:
                    base_voltage = voltages[sub.entity_id]
                    break
            
            # Voltage drop based on load and distance
            load = loads.get(line.entity_id, 0)
            length_km = line.properties.get('length_km', 1.0)
            voltage_drop = load * length_km * 0.01
            
            voltages[line.entity_id] = max(base_voltage - voltage_drop, 0)
        
        return voltages
    
    def _calculate_currents(
        self,
        power_lines: List[TwinEntity],
        voltages: Dict[int, float],
        loads: Dict[int, float]
    ) -> Dict[int, float]:
        """Calculate current in each line (Amperes)"""
        
        currents = {}
        
        for line in power_lines:
            voltage = voltages.get(line.entity_id, 11.0)
            load_mw = loads.get(line.entity_id, 0)
            
            if voltage > 0:
                # I = P / V (simplified single-phase)
                current = (load_mw * 1000) / voltage
                currents[line.entity_id] = round(current, 2)
            else:
                currents[line.entity_id] = 0
        
        return currents
    
    def _detect_voltage_violations(self, voltages: Dict[int, float]) -> List[Dict]:
        """Detect voltage regulation violations"""
        
        violations = []
        
        for node_id, voltage in voltages.items():
            nominal = 11.0
            deviation = abs(voltage - nominal) / nominal
            
            if deviation > self.voltage_tolerance:
                violations.append({
                    "node_id": node_id,
                    "voltage_kv": voltage,
                    "deviation_pct": round(deviation * 100, 1),
                    "type": "overvoltage" if voltage > nominal else "undervoltage"
                })
        
        return violations
    
    def _detect_overloads(
        self,
        power_lines: List[TwinEntity],
        currents: Dict[int, float]
    ) -> List[Dict]:
        """Detect overloaded power lines"""
        
        overloaded = []
        
        for line in power_lines:
            current = currents.get(line.entity_id, 0)
            capacity_a = line.properties.get('capacity_a', 200)
            
            if current > capacity_a * 0.9:  # >90% capacity
                overloaded.append({
                    "line_id": line.entity_id,
                    "current_a": current,
                    "capacity_a": capacity_a,
                    "utilization_pct": round(current / capacity_a * 100, 1)
                })
        
        return overloaded
    
    def _calculate_stability_index(
        self,
        voltages: Dict[int, float],
        currents: Dict[int, float]
    ) -> float:
        """Calculate grid stability index (0-1)"""
        
        # Based on voltage variance and current distribution
        voltage_variance = np.var(list(voltages.values()))
        current_variance = np.var(list(currents.values()))
        
        # Lower variance = higher stability
        stability = 1 / (1 + voltage_variance + current_variance * 0.01)
        
        return round(min(stability, 1.0), 3)
    
    def _assess_blackout_risk(
        self,
        overloaded: List[Dict],
        voltage_violations: List[Dict]
    ) -> Dict[str, Any]:
        """Assess risk of blackout"""
        
        risk_score = (len(overloaded) * 0.3 + len(voltage_violations) * 0.2) / 10
        risk_score = min(risk_score, 1.0)
        
        if risk_score > 0.7:
            risk_level = "critical"
        elif risk_score > 0.5:
            risk_level = "high"
        elif risk_score > 0.3:
            risk_level = "moderate"
        else:
            risk_level = "low"
        
        return {
            "risk_score": round(risk_score, 2),
            "risk_level": risk_level,
            "contributing_factors": {
                "overloaded_lines": len(overloaded),
                "voltage_violations": len(voltage_violations)
            }
        }


class UrbanGrowthSimulator:
    """Simulates urban development and growth patterns"""
    
    def __init__(self):
        self.growth_rate_annual = 0.02  # 2% annual growth
        
    async def simulate_urban_growth(
        self,
        current_state: Dict[str, Any],
        years_ahead: int,
        growth_scenarios: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Simulate urban growth and development over time
        """
        
        yearly_projections = []
        
        current_population = current_state.get('population', 100000)
        current_buildings = current_state.get('building_count', 5000)
        current_area_km2 = current_state.get('urban_area_km2', 50)
        
        for year in range(1, years_ahead + 1):
            # Growth calculations
            growth_rate = self._calculate_growth_rate(year, growth_scenarios)
            
            new_population = current_population * (1 + growth_rate)
            new_buildings = current_buildings + int(current_population * growth_rate / 3)
            new_area = current_area_km2 + (current_area_km2 * growth_rate * 0.5)
            
            # Infrastructure demands
            infrastructure_needs = self._calculate_infrastructure_needs(
                new_population, new_buildings, new_area
            )
            
            yearly_projections.append({
                "year": year,
                "population": int(new_population),
                "building_count": new_buildings,
                "urban_area_km2": round(new_area, 2),
                "growth_rate_pct": round(growth_rate * 100, 2),
                "infrastructure_needs": infrastructure_needs
            })
            
            # Update for next iteration
            current_population = new_population
            current_buildings = new_buildings
            current_area_km2 = new_area
        
        return {
            "projections": yearly_projections,
            "summary": {
                "total_population_growth": int(new_population - current_state['population']),
                "total_new_buildings": new_buildings - current_state['building_count'],
                "urban_expansion_km2": round(new_area - current_state['urban_area_km2'], 2)
            }
        }
    
    def _calculate_growth_rate(self, year: int, scenarios: Dict[str, Any]) -> float:
        """Calculate growth rate for specific year"""
        
        base_rate = self.growth_rate_annual
        
        # Apply scenario adjustments
        if scenarios.get('aggressive_investment'):
            base_rate *= 1.5
        elif scenarios.get('conservative'):
            base_rate *= 0.7
        
        # Decay factor (growth typically slows over time)
        decay = 1 / (1 + year * 0.05)
        
        return base_rate * decay
    
    def _calculate_infrastructure_needs(
        self,
        population: float,
        buildings: int,
        area_km2: float
    ) -> Dict[str, Any]:
        """Calculate infrastructure requirements"""
        
        return {
            "roads_km": round(area_km2 * 15, 1),  # 15 km of roads per km²
            "water_pipes_km": round(area_km2 * 20, 1),
            "power_lines_km": round(area_km2 * 18, 1),
            "schools_needed": int(population / 5000),
            "hospitals_needed": int(population / 50000),
            "parks_needed": int(area_km2 * 2)
        }


# ============================================================================
# PREDICTIVE ANALYTICS
# ============================================================================

class PredictiveAnalyzer:
    """Analyzes patterns and generates predictions"""
    
    def __init__(self):
        self.confidence_threshold = 0.70
        
    async def detect_system_weaknesses(
        self,
        entities: List[TwinEntity],
        simulation_results: List[Dict[str, Any]]
    ) -> List[SystemWeakness]:
        """
        Identify systemic weaknesses from simulation data
        """
        
        weaknesses = []
        
        # Analyze entity conditions
        poor_condition_entities = [
            e for e in entities
            if e.current_state.get('condition') in ['poor', 'critical']
        ]
        
        if poor_condition_entities:
            weaknesses.append(SystemWeakness(
                weakness_id="WEAK-001",
                category="infrastructure_degradation",
                description=f"{len(poor_condition_entities)} infrastructure elements in poor/critical condition",
                affected_entities=[e.entity_id for e in poor_condition_entities],
                risk_score=len(poor_condition_entities) / len(entities),
                potential_impact="Service disruption, cascading failures",
                likelihood="high" if len(poor_condition_entities) > len(entities) * 0.1 else "moderate",
                detection_method="condition_analysis",
                mitigation_recommendations=[
                    "Prioritize maintenance for critical condition entities",
                    "Implement predictive maintenance program",
                    "Increase inspection frequency"
                ]
            ))
        
        # Analyze network connectivity
        isolated_entities = [e for e in entities if not e.connected_entities]
        if isolated_entities:
            weaknesses.append(SystemWeakness(
                weakness_id="WEAK-002",
                category="network_fragmentation",
                description=f"{len(isolated_entities)} isolated entities with no redundancy",
                affected_entities=[e.entity_id for e in isolated_entities],
                risk_score=len(isolated_entities) / len(entities),
                potential_impact="Single point of failure, limited resilience",
                likelihood="moderate",
                detection_method="connectivity_analysis",
                mitigation_recommendations=[
                    "Establish redundant connections",
                    "Create backup pathways",
                    "Improve network resilience"
                ]
            ))
        
        # Analyze simulation cascade risks
        if simulation_results:
            high_cascade_sims = [
                s for s in simulation_results
                if s.get('cascade_risk', 0) > 0.50
            ]
            
            if high_cascade_sims:
                weaknesses.append(SystemWeakness(
                    weakness_id="WEAK-003",
                    category="cascade_vulnerability",
                    description="High potential for cascading failures detected in simulations",
                    affected_entities=[],
                    risk_score=np.mean([s['cascade_risk'] for s in high_cascade_sims]),
                    potential_impact="Widespread system failure",
                    likelihood="moderate",
                    detection_method="simulation_analysis",
                    mitigation_recommendations=[
                        "Install automatic isolation mechanisms",
                        "Enhance system segmentation",
                        "Improve emergency response protocols"
                    ]
                ))
        
        return weaknesses
    
    async def predict_infrastructure_stress(
        self,
        entity: TwinEntity,
        historical_data: List[Dict[str, Any]]
    ) -> InfrastructureFailurePrediction:
        """
        Predict when infrastructure will experience stress or failure
        """
        
        # Analyze trends
        condition_trend = self._analyze_condition_trend(historical_data)
        load_trend = self._analyze_load_trend(historical_data)
        
        # Calculate failure probability
        failure_prob = self._calculate_failure_probability(
            entity, condition_trend, load_trend
        )
        
        # Estimate time to failure
        time_to_failure = self._estimate_time_to_failure(
            entity, condition_trend, failure_prob
        )
        
        # Determine failure mode
        failure_mode = self._determine_failure_mode(entity, load_trend)
        
        # Assess impact
        impact_severity = self._assess_impact_severity(entity, failure_prob)
        
        # Generate recommendations
        recommendations = self._generate_maintenance_recommendations(
            entity, failure_prob, time_to_failure
        )
        
        return InfrastructureFailurePrediction(
            entity_id=entity.entity_id,
            entity_type=entity.entity_type,
            entity_name=entity.name,
            failure_probability=failure_prob,
            estimated_time_to_failure=time_to_failure,
            failure_mode=failure_mode,
            impact_severity=impact_severity,
            affected_entities=entity.connected_entities,
            recommended_actions=recommendations,
            confidence=self._calculate_prediction_confidence(historical_data)
        )
    
    def _analyze_condition_trend(self, historical_data: List[Dict]) -> str:
        """Analyze condition deterioration trend"""
        if not historical_data:
            return "stable"
        
        condition_scores = {
            'excellent': 5,
            'good': 4,
            'fair': 3,
            'poor': 2,
            'critical': 1
        }
        
        scores = [condition_scores.get(d.get('condition', 'good'), 3) for d in historical_data]
        
        if len(scores) < 2:
            return "stable"
        
        # Check trend
        recent_avg = np.mean(scores[-5:])
        older_avg = np.mean(scores[:5]) if len(scores) >= 10 else np.mean(scores[:-5])
        
        if recent_avg < older_avg * 0.8:
            return "rapid_deterioration"
        elif recent_avg < older_avg:
            return "deteriorating"
        else:
            return "stable"
    
    def _analyze_load_trend(self, historical_data: List[Dict]) -> str:
        """Analyze load/stress trend"""
        if not historical_data:
            return "stable"
        
        loads = [d.get('load_factor', 0.5) for d in historical_data]
        
        if len(loads) < 2:
            return "stable"
        
        recent_avg = np.mean(loads[-5:])
        
        if recent_avg > 0.85:
            return "high_stress"
        elif recent_avg > 0.70:
            return "moderate_stress"
        else:
            return "normal"
    
    def _calculate_failure_probability(
        self,
        entity: TwinEntity,
        condition_trend: str,
        load_trend: str
    ) -> float:
        """Calculate failure probability"""
        
        base_prob = 0.05
        
        # Condition factor
        condition = entity.current_state.get('condition', 'good')
        condition_multipliers = {
            'excellent': 0.2,
            'good': 0.5,
            'fair': 1.0,
            'poor': 2.0,
            'critical': 4.0
        }
        base_prob *= condition_multipliers.get(condition, 1.0)
        
        # Trend factors
        if condition_trend == "rapid_deterioration":
            base_prob *= 2.0
        elif condition_trend == "deteriorating":
            base_prob *= 1.5
        
        if load_trend == "high_stress":
            base_prob *= 1.8
        elif load_trend == "moderate_stress":
            base_prob *= 1.3
        
        # Age factor
        age_years = entity.metadata.get('age_years', 5)
        expected_life = entity.metadata.get('expected_life_years', 50)
        
        if age_years > expected_life * 0.8:
            base_prob *= 2.0
        
        return min(base_prob, 0.99)
    
    def _estimate_time_to_failure(
        self,
        entity: TwinEntity,
        condition_trend: str,
        failure_prob: float
    ) -> timedelta:
        """Estimate time until failure"""
        
        # Base times by condition
        condition = entity.current_state.get('condition', 'good')
        base_days = {
            'excellent': 3650,  # 10 years
            'good': 1825,       # 5 years
            'fair': 730,        # 2 years
            'poor': 180,        # 6 months
            'critical': 30      # 1 month
        }
        
        days = base_days.get(condition, 730)
        
        # Adjust for trend
        if condition_trend == "rapid_deterioration":
            days *= 0.5
        elif condition_trend == "deteriorating":
            days *= 0.7
        
        # Adjust for failure probability
        days *= (1 - failure_prob)
        
        return timedelta(days=max(days, 1))
    
    def _determine_failure_mode(self, entity: TwinEntity, load_trend: str) -> str:
        """Determine most likely failure mode"""
        
        if load_trend == "high_stress":
            return "overload_failure"
        elif entity.current_state.get('condition') == 'critical':
            return "structural_failure"
        else:
            return"gradual_degradation"
    
    def _assess_impact_severity(self, entity: TwinEntity, failure_prob: float) -> str:
        """Assess impact severity of failure"""
        
        criticality = entity.metadata.get('criticality', 'medium')
        connected_count = len(entity.connected_entities)
        
        if criticality == 'high' and failure_prob > 0.60:
            return "critical"
        elif connected_count > 5 and failure_prob > 0.50:
            return "high"
        elif failure_prob > 0.40:
            return "medium"
        else:
            return "low"
    
    def _generate_maintenance_recommendations(
        self,
        entity: TwinEntity,
        failure_prob: float,
        time_to_failure: timedelta
    ) -> List[str]:
        """Generate maintenance recommendations"""
        
        recommendations = []
        
        if failure_prob > 0.70:
            recommendations.append("URGENT: Immediate inspection required")
            recommendations.append("Schedule emergency maintenance")
            recommendations.append("Prepare contingency plans")
        elif failure_prob > 0.50:
            recommendations.append("Schedule comprehensive assessment within 2 weeks")
            recommendations.append("Monitor condition closely")
        elif failure_prob > 0.30:
            recommendations.append("Plan maintenance within next quarter")
            recommendations.append("Increase inspection frequency")
        
        if time_to_failure.days < 90:
            recommendations.append(f"Estimated failure in {time_to_failure.days} days - prioritize action")
        
        return recommendations
    
    def _calculate_prediction_confidence(self, historical_data: List[Dict]) -> float:
        """Calculate confidence in prediction"""
        
        # More data = higher confidence
        data_count = len(historical_data)
        
        if data_count >= 50:
            return 0.90
        elif data_count >= 20:
            return 0.80
        elif data_count >= 10:
            return 0.70
        else:
            return 0.60


# ============================================================================
# MAIN ENGINE CLASS
# ============================================================================

class AdvancedDigitalTwinEngine:
    """Main Advanced Digital Twin Simulation Engine"""
    
    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        
        # Initialize simulators
        self.infrastructure_simulator = InfrastructureFailureSimulator()
        self.traffic_simulator = TrafficFlowSimulator()
        self.water_simulator = WaterNetworkSimulator()
        self.power_simulator = PowerGridSimulator()
        self.urban_growth_simulator = UrbanGrowthSimulator()
        
        # Predictive analyzer
        self.predictor = PredictiveAnalyzer()
        
        logger.info("Advanced Digital Twin Engine initialized")
    
    async def run_simulation(
        self,
        tenant_id: int,
        simulation_type: SimulationType,
        parameters: Dict[str, Any],
        name: str = "Unnamed Simulation"
    ) -> SimulationRun:
        """
        Execute a simulation run
        """
        
        # Create simulation run record
        run = await self._create_simulation_run(
            tenant_id, simulation_type, name, parameters
        )
        
        try:
            # Update status to running
            await self._update_run_status(run.run_id, SimulationStatus.RUNNING)
            
            # Execute appropriate simulation
            if simulation_type == SimulationType.INFRASTRUCTURE_FAILURE:
                results = await self._run_infrastructure_failure_simulation(tenant_id, parameters)
            elif simulation_type == SimulationType.TRAFFIC_FLOW:
                results = await self._run_traffic_simulation(tenant_id, parameters)
            elif simulation_type == SimulationType.WATER_NETWORK:
                results = await self._run_water_simulation(tenant_id, parameters)
            elif simulation_type == SimulationType.POWER_GRID:
                results = await self._run_power_simulation(tenant_id, parameters)
            elif simulation_type == SimulationType.URBAN_GROWTH:
                results = await self._run_urban_growth_simulation(tenant_id, parameters)
            else:
                raise ValueError(f"Unsupported simulation type: {simulation_type}")
            
            # Store results
            await self._store_simulation_results(run.run_id, results)
            
            # Update status to completed
            await self._update_run_status(run.run_id, SimulationStatus.COMPLETED)
            
            # Update run with end time
            run.status = SimulationStatus.COMPLETED
            run.end_time = datetime.utcnow()
            run.duration_seconds = (run.end_time - run.start_time).total_seconds()
            
            return run
            
        except Exception as e:
            logger.error(f"Simulation failed: {str(e)}")
            await self._update_run_status(run.run_id, SimulationStatus.FAILED)
            raise
    
    async def _run_infrastructure_failure_simulation(
        self,
        tenant_id: int,
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run infrastructure failure simulation"""
        
        entity_id = parameters.get('entity_id')
        failure_mode = parameters.get('failure_mode', 'complete_failure')
        
        # Fetch entity and network
        entity = await self._fetch_entity(entity_id)
        network_entities = await self._fetch_connected_network(entity)
        
        # Environmental conditions
        env_conditions = parameters.get('environmental_conditions', {})
        
        # Run simulation
        results = await self.infrastructure_simulator.simulate_failure(
            entity, failure_mode, env_conditions, network_entities
        )
        
        return results
    
    async def _run_traffic_simulation(
        self,
        tenant_id: int,
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run traffic flow simulation"""
        
        # Fetch road network
        road_network = await self._fetch_road_network(tenant_id)
        
        # Current conditions
        conditions = parameters.get('conditions', {})
        duration_hours = parameters.get('duration_hours', 4.0)
        
        # Run simulation
        results = await self.traffic_simulator.simulate_traffic(
            road_network, conditions, duration_hours
        )
        
        return results
    
    async def _run_water_simulation(
        self,
        tenant_id: int,
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run water network simulation"""
        
        pipes = await self._fetch_water_pipes(tenant_id)
        pumps = await self._fetch_pump_stations(tenant_id)
        demand_profile = parameters.get('demand_profile', {})
        
        results = await self.water_simulator.simulate_water_network(
            pipes, pumps, demand_profile
        )
        
        return results
    
    async def _run_power_simulation(
        self,
        tenant_id: int,
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run power grid simulation"""
        
        power_lines = await self._fetch_power_lines(tenant_id)
        substations = await self._fetch_substations(tenant_id)
        load_profile = parameters.get('load_profile', {})
        
        results = await self.power_simulator.simulate_power_grid(
            power_lines, substations, load_profile
        )
        
        return results
    
    async def _run_urban_growth_simulation(
        self,
        tenant_id: int,
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run urban growth simulation"""
        
        current_state = await self._fetch_city_state(tenant_id)
        years_ahead = parameters.get('years_ahead', 10)
        growth_scenarios = parameters.get('growth_scenarios', {})
        
        results = await self.urban_growth_simulator.simulate_urban_growth(
            current_state, years_ahead, growth_scenarios
        )
        
        return results
    
    # Database helper methods
    
    async def _create_simulation_run(
        self,
        tenant_id: int,
        simulation_type: SimulationType,
        name: str,
        parameters: Dict[str, Any]
    ) -> SimulationRun:
        """Create simulation run record"""
        
        row = await self.db_pool.fetchrow("""
            INSERT INTO twin_simulation_runs (
                tenant_id, simulation_type, name, status,
                start_time, parameters, initial_conditions
            )
            VALUES ($1, $2, $3, 'initializing', NOW(), $4, '{}')
            RETURNING run_id, start_time
        """, tenant_id, simulation_type.value, name, json.dumps(parameters))
        
        return SimulationRun(
            run_id=row['run_id'],
            tenant_id=tenant_id,
            simulation_type=simulation_type,
            name=name,
            description="",
            status=SimulationStatus.INITIALIZING,
            start_time=row['start_time'],
            end_time=None,
            duration_seconds=None,
            parameters=parameters,
            initial_conditions={},
            environmental_model_id=None,
            created_by="system"
        )
    
    async def _update_run_status(self, run_id: int, status: SimulationStatus):
        """Update simulation run status"""
        await self.db_pool.execute("""
            UPDATE twin_simulation_runs
            SET status = $1, updated_at = NOW()
            WHERE run_id = $2
        """, status.value, run_id)
    
    async def _store_simulation_results(self, run_id: int, results: Dict[str, Any]):
        """Store simulation results"""
        # Store as JSONB for flexibility
        await self.db_pool.execute("""
            UPDATE twin_simulation_runs
            SET results = $1
            WHERE run_id = $2
        """, json.dumps(results), run_id)
    
    async def _fetch_entity(self, entity_id: int) -> TwinEntity:
        """Fetch digital twin entity"""
        row = await self.db_pool.fetchrow("""
            SELECT * FROM twin_entities WHERE entity_id = $1
        """, entity_id)
        
        return TwinEntity(
            entity_id=row['entity_id'],
            tenant_id=row['tenant_id'],
            entity_type=EntityType[row['entity_type'].upper()],
            name=row['name'],
            properties=row['properties'],
            geometry=row['geometry'],
            current_state=row['current_state'],
            last_updated=row['last_updated'],
            connected_entities=row['connected_entities'] or [],
            sensors_attached=row['sensors_attached'] or [],
            metadata=row['metadata']
        )
    
    async def _fetch_connected_network(self, entity: TwinEntity) -> List[TwinEntity]:
        """Fetch connected network entities"""
        rows = await self.db_pool.fetch("""
            SELECT * FROM twin_entities
            WHERE entity_id = ANY($1) OR $2 = ANY(connected_entities)
        """, entity.connected_entities, entity.entity_id)
        
        return [self._row_to_entity(row) for row in rows]
    
    async def _fetch_road_network(self, tenant_id: int) -> List[TwinEntity]:
        """Fetch road network"""
        rows = await self.db_pool.fetch("""
            SELECT * FROM twin_entities
            WHERE tenant_id = $1 AND entity_type = 'road'
        """, tenant_id)
        
        return [self._row_to_entity(row) for row in rows]
    
    async def _fetch_water_pipes(self, tenant_id: int) -> List[TwinEntity]:
        """Fetch water pipes"""
        rows = await self.db_pool.fetch("""
            SELECT * FROM twin_entities
            WHERE tenant_id = $1 AND entity_type = 'water_pipe'
        """, tenant_id)
        
        return [self._row_to_entity(row) for row in rows]
    
    async def _fetch_pump_stations(self, tenant_id: int) -> List[TwinEntity]:
        """Fetch pump stations"""
        rows = await self.db_pool.fetch("""
            SELECT * FROM twin_entities
            WHERE tenant_id = $1 AND entity_type = 'pump_station'
        """, tenant_id)
        
        return [self._row_to_entity(row) for row in rows]
    
    async def _fetch_power_lines(self, tenant_id: int) -> List[TwinEntity]:
        """Fetch power lines"""
        rows = await self.db_pool.fetch("""
            SELECT * FROM twin_entities
            WHERE tenant_id = $1 AND entity_type = 'power_line'
        """, tenant_id)
        
        return [self._row_to_entity(row) for row in rows]
    
    async def _fetch_substations(self, tenant_id: int) -> List[TwinEntity]:
        """Fetch substations"""
        rows = await self.db_pool.fetch("""
            SELECT * FROM twin_entities
            WHERE tenant_id = $1 AND entity_type = 'substation'
        """, tenant_id)
        
        return [self._row_to_entity(row) for row in rows]
    
    async def _fetch_city_state(self, tenant_id: int) -> Dict[str, Any]:
        """Fetch current city state"""
        # Simplified - would integrate with various data sources
        return {
            "population": 150000,
            "building_count": 7500,
            "urban_area_km2": 65.0
        }
    
    def _row_to_entity(self, row) -> TwinEntity:
        """Convert database row to TwinEntity"""
        return TwinEntity(
            entity_id=row['entity_id'],
            tenant_id=row['tenant_id'],
            entity_type=EntityType[row['entity_type'].upper()],
            name=row['name'],
            properties=row['properties'],
            geometry=row['geometry'],
            current_state=row['current_state'],
            last_updated=row['last_updated'],
            connected_entities=row.get('connected_entities', []),
            sensors_attached=row.get('sensors_attached', []),
            metadata=row.get('metadata', {})
        )


# ============================================================================
# ENGINE INITIALIZATION
# ============================================================================

_engine_instance: Optional[AdvancedDigitalTwinEngine] = None

async def initialize_advanced_digital_twin_engine(db_pool: asyncpg.Pool):
    """Initialize the advanced digital twin engine"""
    global _engine_instance
    
    _engine_instance = AdvancedDigitalTwinEngine(db_pool)
    logger.info("✅ Advanced Digital Twin Engine initialized")
    
    return _engine_instance

def get_advanced_digital_twin_engine() -> Optional[AdvancedDigitalTwinEngine]:
    """Get the advanced digital twin engine instance"""
    return _engine_instance
