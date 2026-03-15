"""
Digital Twin Engine - Dynamic Simulation Model
Created: March 6, 2026
Purpose: Create real-time digital representation of city infrastructure with simulation capabilities

Features:
- Infrastructure entity state management
- Simulation scenario execution
- Cascading impact prediction
- Service disruption analysis
- Dependency graph modeling
- Real-time sensor integration
"""

import asyncio
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from decimal import Decimal
import random
import math


class DigitalTwinEngine:
    """
    Digital Twin Engine for city infrastructure simulation
    
    Capabilities:
    - Real-time state tracking of infrastructure entities
    - Multi-scenario simulation execution
    - Cascading failure prediction
    - Service disruption calculation
    - Population impact estimation
    - Recovery time prediction
    """
    
    def __init__(self, db_pool):
        self.db_pool = db_pool
        self.active_simulations = {}
        self.event_listeners = {}
        
        # Simulation parameters
        self.cascade_decay_factor = 0.8  # Impact reduces by 20% per cascade level
        self.min_cascade_threshold = 0.1  # Stop cascading when impact < 10%
        self.max_cascade_depth = 5
        
        # Integration references
        self.ontology_engine = None
        self.forecasting_engine = None
        self.early_warning_engine = None
        self.spatial_conflict_engine = None
    
    
    # ========================================================================
    # STATE MANAGEMENT
    # ========================================================================
    
    async def update_entity_state(
        self,
        entity_id: str,
        condition_score: float = None,
        service_capacity: float = None,
        risk_score: float = None,
        sensor_readings: Dict[str, float] = None
    ) -> Dict[str, Any]:
        """
        Update digital twin state for an infrastructure entity
        
        Args:
            entity_id: Unique entity identifier
            condition_score: Physical condition (0-100)
            service_capacity: Service capacity percentage (0-100)
            risk_score: Risk assessment score (0-100)
            sensor_readings: Real-time sensor data
        
        Returns:
            Updated state and alert flags
        """
        async with self.db_pool.acquire() as conn:
            # Get current state
            current_state = await conn.fetchrow("""
                SELECT * FROM digital_twin_states
                WHERE entity_id = $1
            """, entity_id)
            
            if not current_state:
                raise ValueError(f"Entity {entity_id} not found in digital twin")
            
            # Build update values
            updates = []
            values = []
            param_idx = 1
            
            if condition_score is not None:
                updates.append(f"condition_score = ${param_idx}")
                values.append(condition_score)
                param_idx += 1
                
                # Determine condition status
                if condition_score >= 80:
                    condition_status = 'operational'
                elif condition_score >= 50:
                    condition_status = 'degraded'
                elif condition_score >= 20:
                    condition_status = 'failed'
                else:
                    condition_status = 'offline'
                
                updates.append(f"current_condition = ${param_idx}")
                values.append(condition_status)
                param_idx += 1
            
            if service_capacity is not None:
                updates.append(f"service_capacity_percentage = ${param_idx}")
                values.append(service_capacity)
                param_idx += 1
                
                # Determine service status
                if service_capacity >= 80:
                    service_status = 'available'
                elif service_capacity >= 40:
                    service_status = 'limited'
                else:
                    service_status = 'unavailable'
                
                updates.append(f"service_status = ${param_idx}")
                values.append(service_status)
                param_idx += 1
            
            if risk_score is not None:
                updates.append(f"risk_score = ${param_idx}")
                values.append(risk_score)
                param_idx += 1
                
                # Determine risk level
                if risk_score >= 80:
                    risk_level = 'critical'
                elif risk_score >= 60:
                    risk_level = 'high'
                elif risk_score >= 40:
                    risk_level = 'medium'
                else:
                    risk_level = 'low'
                
                updates.append(f"risk_level = ${param_idx}")
                values.append(risk_level)
                param_idx += 1
            
            # Update timestamp
            updates.append(f"last_updated = NOW()")
            
            if sensor_readings:
                updates.append(f"last_sensor_reading = NOW()")
                updates.append(f"metadata = metadata || ${param_idx}::jsonb")
                values.append(json.dumps({'last_sensor_data': sensor_readings}))
                param_idx += 1
            
            # Execute update
            values.append(entity_id)
            query = f"""
                UPDATE digital_twin_states
                SET {', '.join(updates)}
                WHERE entity_id = ${param_idx}
                RETURNING *
            """
            
            updated_state = await conn.fetchrow(query, *values)
            
            # Check for critical thresholds
            alerts = []
            
            # Critical risk threshold
            if (current_state['risk_level'] != 'critical' and 
                updated_state['risk_level'] == 'critical'):
                alerts.append({
                    'type': 'critical_risk',
                    'message': f"Entity {entity_id} escalated to CRITICAL risk",
                    'entity_id': entity_id
                })
            
            # Service failure
            if (current_state['service_status'] in ('available', 'limited') and 
                updated_state['service_status'] == 'unavailable'):
                alerts.append({
                    'type': 'service_failure',
                    'message': f"Service UNAVAILABLE for entity {entity_id}",
                    'entity_id': entity_id
                })
            
            # Condition failure
            if (current_state['current_condition'] in ('operational', 'degraded') and 
                updated_state['current_condition'] == 'failed'):
                alerts.append({
                    'type': 'condition_failure',
                    'message': f"Entity {entity_id} FAILED",
                    'entity_id': entity_id
                })
                
                # Trigger automatic simulation for critical failures
                if updated_state['risk_level'] in ('critical', 'high'):
                    await self._trigger_automatic_simulation(entity_id, 'infrastructure_failure')
            
            # Trigger events
            for alert in alerts:
                await self._trigger_event('state_alert', alert)
            
            return {
                'entity_id': entity_id,
                'previous_state': dict(current_state),
                'updated_state': dict(updated_state),
                'alerts': alerts
            }
    
    
    async def get_entity_state(self, entity_id: str) -> Dict[str, Any]:
        """Get current digital twin state for an entity"""
        async with self.db_pool.acquire() as conn:
            state = await conn.fetchrow("""
                SELECT * FROM digital_twin_states
                WHERE entity_id = $1
            """, entity_id)
            
            if not state:
                raise ValueError(f"Entity {entity_id} not found")
            
            return dict(state)
    
    
    async def get_infrastructure_health(
        self,
        tenant_id: str,
        entity_type: str = None
    ) -> Dict[str, Any]:
        """Get infrastructure health metrics"""
        async with self.db_pool.acquire() as conn:
            if entity_type:
                health = await conn.fetch("""
                    SELECT * FROM v_infrastructure_health
                    WHERE tenant_id = $1 AND entity_type = $2
                """, tenant_id, entity_type)
            else:
                health = await conn.fetch("""
                    SELECT * FROM v_infrastructure_health
                    WHERE tenant_id = $1
                """, tenant_id)
            
            return [dict(h) for h in health]
    
    
    async def get_high_risk_entities(
        self,
        tenant_id: str,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get entities requiring immediate attention"""
        async with self.db_pool.acquire() as conn:
            entities = await conn.fetch("""
                SELECT * FROM v_high_risk_entities
                WHERE tenant_id = $1
                LIMIT $2
            """, tenant_id, limit)
            
            return [dict(e) for e in entities]
    
    
    # ========================================================================
    # SIMULATION ENGINE
    # ========================================================================
    
    async def simulate_event(
        self,
        tenant_id: str,
        scenario_code: str,
        target_entity_id: str,
        severity_level: str = 'medium',
        parameters: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Execute simulation scenario
        
        Args:
            tenant_id: Tenant identifier
            scenario_code: Scenario template code
            target_entity_id: Epicenter entity
            severity_level: low, medium, high, catastrophic
            parameters: Custom simulation parameters
        
        Returns:
            Simulation results with impacts
        """
        simulation_id = f"sim_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{random.randint(1000, 9999)}"
        
        async with self.db_pool.acquire() as conn:
            # Get scenario template
            scenario = await conn.fetchrow("""
                SELECT * FROM simulation_scenarios
                WHERE scenario_code = $1 AND (tenant_id = $2 OR tenant_id = 'default')
                ORDER BY tenant_id DESC
                LIMIT 1
            """, scenario_code, tenant_id)
            
            if not scenario:
                raise ValueError(f"Scenario {scenario_code} not found")
            
            # Get target entity state
            target_entity = await conn.fetchrow("""
                SELECT * FROM digital_twin_states
                WHERE entity_id = $1 AND tenant_id = $2
            """, target_entity_id, tenant_id)
            
            if not target_entity:
                raise ValueError(f"Target entity {target_entity_id} not found")
            
            # Create simulation record
            start_time = datetime.now()
            
            await conn.execute("""
                INSERT INTO digital_twin_simulations (
                    simulation_id, tenant_id, scenario_id, scenario_code,
                    simulation_name, simulation_type, trigger_type, triggered_by,
                    target_entity_id, target_entity_type, severity_level,
                    duration_hours, start_time, status, parameters
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
            """, simulation_id, tenant_id, scenario['scenario_id'], scenario_code,
                f"Simulation: {scenario['scenario_name']} on {target_entity['entity_name']}",
                'scenario_based', 'manual', 'system', target_entity_id,
                target_entity['entity_type'], severity_level,
                scenario['duration_hours'], start_time, 'running',
                json.dumps(parameters or {}))
            
            # Store in active simulations
            self.active_simulations[simulation_id] = {
                'start_time': start_time,
                'status': 'running'
            }
            
            # Execute simulation
            try:
                # Step 1: Calculate direct impact on target entity
                direct_impact = await self._calculate_direct_impact(
                    target_entity, scenario, severity_level, parameters
                )
                
                # Step 2: Predict cascading impacts
                cascade_impacts = await self._calculate_cascade_impacts(
                    tenant_id, target_entity_id, direct_impact['impact_score'],
                    scenario['max_cascade_depth']
                )
                
                # Step 3: Calculate service disruptions
                service_disruptions = await self._calculate_service_disruptions(
                    tenant_id, [direct_impact] + cascade_impacts
                )
                
                # Step 4: Store impacts
                all_impacts = [direct_impact] + cascade_impacts
                
                for impact in all_impacts:
                    impact_id = f"imp_{simulation_id}_{impact['entity_id']}"
                    
                    await conn.execute("""
                        INSERT INTO simulation_impacts (
                            impact_id, simulation_id, tenant_id, entity_id, entity_type,
                            entity_name, impact_type, impact_source, cascade_level,
                            baseline_condition_score, baseline_service_capacity,
                            predicted_condition_score, predicted_service_capacity,
                            condition_degradation_percentage, service_reduction_percentage,
                            service_disrupted, disruption_severity,
                            estimated_downtime_hours, affected_population,
                            propagated_from_entity_id, impact_onset_time
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, 
                                  $14, $15, $16, $17, $18, $19, $20, $21)
                    """, impact_id, simulation_id, tenant_id, impact['entity_id'],
                        impact['entity_type'], impact.get('entity_name'),
                        impact['impact_type'], impact.get('impact_source', 'primary_event'),
                        impact['cascade_level'], impact['baseline_condition'],
                        impact['baseline_service_capacity'], impact['predicted_condition'],
                        impact['predicted_service_capacity'],
                        impact['condition_degradation_pct'], impact['service_reduction_pct'],
                        impact['service_disrupted'], impact['disruption_severity'],
                        impact.get('estimated_downtime_hours'),
                        impact.get('affected_population', 0),
                        impact.get('propagated_from'), start_time)
                
                # Step 5: Calculate summary metrics
                total_entities = len(all_impacts)
                failed_entities = sum(1 for i in all_impacts if i['predicted_condition'] < 20)
                degraded_entities = sum(1 for i in all_impacts if 20 <= i['predicted_condition'] < 50)
                total_population = sum(i.get('affected_population', 0) for i in all_impacts)
                total_disruption = sum(i.get('disruption_score', 0) for i in all_impacts)
                
                # Complete simulation
                end_time = datetime.now()
                execution_time = (end_time - start_time).total_seconds()
                
                await conn.execute("""
                    UPDATE digital_twin_simulations
                    SET 
                        status = 'completed',
                        progress_percentage = 100,
                        total_entities_analyzed = $1,
                        entities_impacted = $2,
                        entities_failed = $3,
                        entities_degraded = $4,
                        total_service_disruption_score = $5,
                        population_affected = $6,
                        cascade_depth_reached = $7,
                        cascade_entities_count = $8,
                        completed_at = $9,
                        execution_time_seconds = $10
                    WHERE simulation_id = $11
                """, total_entities, total_entities, failed_entities, degraded_entities,
                    total_disruption, total_population,
                    max(i['cascade_level'] for i in all_impacts),
                    len(cascade_impacts), end_time, execution_time, simulation_id)
                
                # Remove from active
                if simulation_id in self.active_simulations:
                    del self.active_simulations[simulation_id]
                
                # Trigger event
                await self._trigger_event('simulation_completed', {
                    'simulation_id': simulation_id,
                    'scenario_code': scenario_code,
                    'entities_impacted': total_entities,
                    'severity_level': severity_level
                })
                
                return {
                    'simulation_id': simulation_id,
                    'status': 'completed',
                    'execution_time_seconds': execution_time,
                    'summary': {
                        'total_entities_analyzed': total_entities,
                        'entities_impacted': total_entities,
                        'entities_failed': failed_entities,
                        'entities_degraded': degraded_entities,
                        'population_affected': total_population,
                        'cascade_depth_reached': max(i['cascade_level'] for i in all_impacts),
                        'service_disruption_score': total_disruption
                    },
                    'impacts': all_impacts,
                    'service_disruptions': service_disruptions
                }
            
            except Exception as e:
                # Mark simulation as failed
                await conn.execute("""
                    UPDATE digital_twin_simulations
                    SET status = 'failed', completed_at = NOW()
                    WHERE simulation_id = $1
                """, simulation_id)
                
                if simulation_id in self.active_simulations:
                    del self.active_simulations[simulation_id]
                
                raise e
    
    
    async def predict_impact(
        self,
        tenant_id: str,
        entity_id: str,
        event_type: str,
        severity_factor: float = 1.0
    ) -> Dict[str, Any]:
        """
        Predict impact of an event on specific entity (without full simulation)
        
        Quick assessment for decision support
        """
        async with self.db_pool.acquire() as conn:
            entity = await conn.fetchrow("""
                SELECT * FROM digital_twin_states
                WHERE entity_id = $1 AND tenant_id = $2
            """, entity_id, tenant_id)
            
            if not entity:
                raise ValueError(f"Entity {entity_id} not found")
            
            # Calculate predicted condition degradation
            baseline_condition = float(entity['condition_score'])
            degradation_factor = severity_factor * 1.5
            predicted_condition = max(0, baseline_condition - (degradation_factor * 20))
            
            # Calculate service capacity reduction
            baseline_capacity = float(entity['service_capacity_percentage'])
            capacity_reduction = severity_factor * 30
            predicted_capacity = max(0, baseline_capacity - capacity_reduction)
            
            # Estimate affected population
            affected_population = await self._estimate_affected_population(entity)
            
            # Determine disruption severity
            if predicted_capacity < 20 or predicted_condition < 20:
                disruption_severity = 'complete'
            elif predicted_capacity < 50 or predicted_condition < 50:
                disruption_severity = 'severe'
            elif predicted_capacity < 70 or predicted_condition < 70:
                disruption_severity = 'moderate'
            else:
                disruption_severity = 'minimal'
            
            return {
                'entity_id': entity_id,
                'entity_type': entity['entity_type'],
                'entity_name': entity['entity_name'],
                'event_type': event_type,
                'severity_factor': severity_factor,
                'baseline': {
                    'condition_score': baseline_condition,
                    'service_capacity': baseline_capacity,
                    'risk_level': entity['risk_level']
                },
                'predicted': {
                    'condition_score': predicted_condition,
                    'service_capacity': predicted_capacity,
                    'disruption_severity': disruption_severity
                },
                'impact': {
                    'condition_degradation_pct': ((baseline_condition - predicted_condition) / baseline_condition * 100) if baseline_condition > 0 else 0,
                    'service_reduction_pct': ((baseline_capacity - predicted_capacity) / baseline_capacity * 100) if baseline_capacity > 0 else 0,
                    'service_disrupted': predicted_capacity < 50,
                    'affected_population': affected_population
                }
            }
    
    
    async def calculate_service_disruption(
        self,
        tenant_id: str,
        entity_ids: List[str]
    ) -> Dict[str, Any]:
        """
        Calculate aggregate service disruption across multiple entities
        """
        async with self.db_pool.acquire() as conn:
            entities = await conn.fetch("""
                SELECT * FROM digital_twin_states
                WHERE entity_id = ANY($1) AND tenant_id = $2
            """, entity_ids, tenant_id)
            
            if not entities:
                return {
                    'total_disruption_score': 0,
                    'entities_disrupted': 0,
                    'affected_population': 0
                }
            
            total_disruption = 0
            entities_disrupted = 0
            total_population = 0
            disruptions_by_type = {}
            
            for entity in entities:
                # Calculate disruption score for this entity
                service_capacity = float(entity['service_capacity_percentage'])
                condition_score = float(entity['condition_score'])
                
                # Disruption score: inverse of service availability
                disruption_score = (100 - service_capacity) * (100 - condition_score) / 100
                total_disruption += disruption_score
                
                if service_capacity < 70 or condition_score < 70:
                    entities_disrupted += 1
                
                # Estimate affected population
                pop = await self._estimate_affected_population(dict(entity))
                total_population += pop
                
                # Track by entity type
                entity_type = entity['entity_type']
                if entity_type not in disruptions_by_type:
                    disruptions_by_type[entity_type] = {
                        'count': 0,
                        'total_score': 0,
                        'population': 0
                    }
                
                disruptions_by_type[entity_type]['count'] += 1
                disruptions_by_type[entity_type]['total_score'] += disruption_score
                disruptions_by_type[entity_type]['population'] += pop
            
            return {
                'total_entities': len(entities),
                'entities_disrupted': entities_disrupted,
                'total_disruption_score': total_disruption,
                'avg_disruption_score': total_disruption / len(entities) if entities else 0,
                'affected_population': total_population,
                'disruptions_by_type': disruptions_by_type
            }
    
    
    async def identify_affected_entities(
        self,
        tenant_id: str,
        source_entity_id: str,
        max_depth: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Identify all entities affected by failure of source entity through dependency graph
        """
        async with self.db_pool.acquire() as conn:
            # Use recursive SQL function to calculate cascade
            affected = await conn.fetch("""
                SELECT * FROM calculate_cascade_impact($1, $2, $3)
            """, source_entity_id, 1.0, max_depth)
            
            # Enrich with entity details
            entity_ids = [a['entity_id'] for a in affected]
            
            if not entity_ids:
                return []
            
            entities = await conn.fetch("""
                SELECT * FROM digital_twin_states
                WHERE entity_id = ANY($1) AND tenant_id = $2
            """, entity_ids, tenant_id)
            
            entity_map = {e['entity_id']: dict(e) for e in entities}
            
            result = []
            for impact in affected:
                entity = entity_map.get(impact['entity_id'])
                if entity:
                    result.append({
                        'entity_id': impact['entity_id'],
                        'entity_type': impact['entity_type'],
                        'entity_name': entity.get('entity_name'),
                        'cascade_level': impact['cascade_level'],
                        'impact_score': float(impact['impact_score']),
                        'current_condition': entity['current_condition'],
                        'current_risk_level': entity['risk_level']
                    })
            
            return result
    
    
    # ========================================================================
    # SIMULATION INTERNAL METHODS
    # ========================================================================
    
    async def _calculate_direct_impact(
        self,
        entity: Dict,
        scenario: Dict,
        severity_level: str,
        parameters: Dict = None
    ) -> Dict[str, Any]:
        """Calculate direct impact on target entity"""
        
        # Severity multipliers
        severity_multipliers = {
            'low': 0.5,
            'medium': 1.0,
            'high': 2.0,
            'catastrophic': 4.0
        }
        severity_mult = severity_multipliers.get(severity_level, 1.0)
        
        # Get scenario factors
        condition_factor = float(scenario.get('condition_degradation_factor', 1.0)) * severity_mult
        capacity_factor = float(scenario.get('capacity_reduction_factor', 1.0)) * severity_mult
        risk_factor = float(scenario.get('risk_amplification_factor', 1.0)) * severity_mult
        
        # Calculate predicted values
        baseline_condition = float(entity['condition_score'])
        baseline_capacity = float(entity['service_capacity_percentage'])
        
        predicted_condition = max(0, baseline_condition - (condition_factor * 25))
        predicted_capacity = max(0, baseline_capacity * (1 - capacity_factor * 0.3))
        
        # Calculate degradation percentages
        condition_degradation = ((baseline_condition - predicted_condition) / baseline_condition * 100) if baseline_condition > 0 else 0
        service_reduction = ((baseline_capacity - predicted_capacity) / baseline_capacity * 100) if baseline_capacity > 0 else 0
        
        # Determine disruption severity
        if predicted_capacity < 20 or predicted_condition < 20:
            disruption_severity = 'complete'
        elif predicted_capacity < 50 or predicted_condition < 50:
            disruption_severity = 'severe'
        elif predicted_capacity < 70 or predicted_condition < 70:
            disruption_severity = 'moderate'
        else:
            disruption_severity = 'minimal'
        
        # Estimate affected population
        affected_pop = await self._estimate_affected_population(entity)
        
        # Calculate disruption score
        disruption_score = (100 - predicted_capacity) * (100 - predicted_condition) / 100
        
        return {
            'entity_id': entity['entity_id'],
            'entity_type': entity['entity_type'],
            'entity_name': entity.get('entity_name'),
            'impact_type': 'direct',
            'cascade_level': 0,
            'baseline_condition': baseline_condition,
            'baseline_service_capacity': baseline_capacity,
            'predicted_condition': predicted_condition,
            'predicted_service_capacity': predicted_capacity,
            'condition_degradation_pct': condition_degradation,
            'service_reduction_pct': service_reduction,
            'service_disrupted': predicted_capacity < 50,
            'disruption_severity': disruption_severity,
            'disruption_score': disruption_score,
            'estimated_downtime_hours': scenario.get('duration_hours', 24),
            'affected_population': affected_pop,
            'impact_score': condition_factor * capacity_factor * risk_factor
        }
    
    
    async def _calculate_cascade_impacts(
        self,
        tenant_id: str,
        source_entity_id: str,
        base_impact_score: float,
        max_depth: int
    ) -> List[Dict[str, Any]]:
        """Calculate cascading impacts through dependency graph"""
        
        async with self.db_pool.acquire() as conn:
            # Get cascade entities using SQL function
            cascade_entities = await conn.fetch("""
                SELECT * FROM calculate_cascade_impact($1, $2, $3)
            """, source_entity_id, base_impact_score, max_depth)
            
            if not cascade_entities:
                return []
            
            # Get entity states
            entity_ids = [c['entity_id'] for c in cascade_entities]
            entities = await conn.fetch("""
                SELECT * FROM digital_twin_states
                WHERE entity_id = ANY($1) AND tenant_id = $2
            """, entity_ids, tenant_id)
            
            entity_map = {e['entity_id']: dict(e) for e in entities}
            
            # Calculate impact for each cascaded entity
            impacts = []
            
            for cascade in cascade_entities:
                entity = entity_map.get(cascade['entity_id'])
                if not entity:
                    continue
                
                impact_score = float(cascade['impact_score'])
                cascade_level = cascade['cascade_level']
                
                # Impact decreases with cascade depth
                effective_factor = impact_score * (self.cascade_decay_factor ** cascade_level)
                
                # Stop if impact too small
                if effective_factor < self.min_cascade_threshold:
                    continue
                
                # Calculate predicted values
                baseline_condition = float(entity['condition_score'])
                baseline_capacity = float(entity['service_capacity_percentage'])
                
                predicted_condition = max(0, baseline_condition - (effective_factor * 15))
                predicted_capacity = max(0, baseline_capacity * (1 - effective_factor * 0.2))
                
                condition_degradation = ((baseline_condition - predicted_condition) / baseline_condition * 100) if baseline_condition > 0 else 0
                service_reduction = ((baseline_capacity - predicted_capacity) / baseline_capacity * 100) if baseline_capacity > 0 else 0
                
                # Disruption severity
                if predicted_capacity < 20:
                    disruption_severity = 'complete'
                elif predicted_capacity < 50:
                    disruption_severity = 'severe'
                elif predicted_capacity < 70:
                    disruption_severity = 'moderate'
                else:
                    disruption_severity = 'minimal'
                
                affected_pop = await self._estimate_affected_population(entity)
                disruption_score = (100 - predicted_capacity) * (100 - predicted_condition) / 100
                
                impacts.append({
                    'entity_id': entity['entity_id'],
                    'entity_type': entity['entity_type'],
                    'entity_name': entity.get('entity_name'),
                    'impact_type': 'cascading',
                    'cascade_level': cascade_level,
                    'baseline_condition': baseline_condition,
                    'baseline_service_capacity': baseline_capacity,
                    'predicted_condition': predicted_condition,
                    'predicted_service_capacity': predicted_capacity,
                    'condition_degradation_pct': condition_degradation,
                    'service_reduction_pct': service_reduction,
                    'service_disrupted': predicted_capacity < 50,
                    'disruption_severity': disruption_severity,
                    'disruption_score': disruption_score,
                    'affected_population': affected_pop,
                    'impact_score': effective_factor,
                    'propagated_from': source_entity_id
                })
            
            return impacts
    
    
    async def _calculate_service_disruptions(
        self,
        tenant_id: str,
        impacts: List[Dict]
    ) -> Dict[str, Any]:
        """Calculate service disruption metrics"""
        
        total_disruption = sum(i.get('disruption_score', 0) for i in impacts)
        total_population = sum(i.get('affected_population', 0) for i in impacts)
        
        service_disrupted_count = sum(1 for i in impacts if i.get('service_disrupted', False))
        
        severity_counts = {
            'complete': sum(1 for i in impacts if i.get('disruption_severity') == 'complete'),
            'severe': sum(1 for i in impacts if i.get('disruption_severity') == 'severe'),
            'moderate': sum(1 for i in impacts if i.get('disruption_severity') == 'moderate'),
            'minimal': sum(1 for i in impacts if i.get('disruption_severity') == 'minimal')
        }
        
        by_type = {}
        for impact in impacts:
            entity_type = impact['entity_type']
            if entity_type not in by_type:
                by_type[entity_type] = {
                    'count': 0,
                    'disrupted': 0,
                    'total_score': 0,
                    'population': 0
                }
            
            by_type[entity_type]['count'] += 1
            by_type[entity_type]['total_score'] += impact.get('disruption_score', 0)
            by_type[entity_type]['population'] += impact.get('affected_population', 0)
            
            if impact.get('service_disrupted'):
                by_type[entity_type]['disrupted'] += 1
        
        return {
            'total_entities': len(impacts),
            'service_disrupted_count': service_disrupted_count,
            'total_disruption_score': total_disruption,
            'avg_disruption_score': total_disruption / len(impacts) if impacts else 0,
            'total_population_affected': total_population,
            'severity_distribution': severity_counts,
            'by_entity_type': by_type
        }
    
    
    async def _estimate_affected_population(self, entity: Dict) -> int:
        """Estimate population affected by entity failure"""
        
        # Simplified population estimation based on entity type
        # In production, this would use census data and service area analysis
        
        entity_type = entity.get('entity_type', '')
        service_capacity = float(entity.get('service_capacity_percentage', 100))
        
        base_population = {
            'road': 5000,
            'bridge': 8000,
            'utility': 15000,
            'drainage': 3000,
            'building': 500,
            'park': 2000,
            'traffic_signal': 4000
        }.get(entity_type, 1000)
        
        # Scale by service capacity (higher capacity = more users)
        adjusted_population = int(base_population * (service_capacity / 100))
        
        return adjusted_population
    
    
    async def _trigger_automatic_simulation(
        self,
        entity_id: str,
        event_type: str
    ):
        """Trigger automatic simulation when critical threshold crossed"""
        
        # Prevent simulation spam
        if len(self.active_simulations) >= 5:
            return
        
        async with self.db_pool.acquire() as conn:
            entity = await conn.fetchrow("""
                SELECT * FROM digital_twin_states
                WHERE entity_id = $1
            """, entity_id)
            
            if entity:
                # Run simulation in background
                asyncio.create_task(self.simulate_event(
                    tenant_id=entity['tenant_id'],
                    scenario_code=event_type,
                    target_entity_id=entity_id,
                    severity_level='high',
                    parameters={'auto_triggered': True}
                ))
    
    
    # ========================================================================
    # SIMULATION QUERIES
    # ========================================================================
    
    async def get_simulation(self, simulation_id: str) -> Dict[str, Any]:
        """Get simulation details with impacts"""
        async with self.db_pool.acquire() as conn:
            simulation = await conn.fetchrow("""
                SELECT * FROM digital_twin_simulations
                WHERE simulation_id = $1
            """, simulation_id)
            
            if not simulation:
                raise ValueError(f"Simulation {simulation_id} not found")
            
            impacts = await conn.fetch("""
                SELECT * FROM simulation_impacts
                WHERE simulation_id = $1
                ORDER BY cascade_level, disruption_severity DESC
            """, simulation_id)
            
            return {
                **dict(simulation),
                'impacts': [dict(i) for i in impacts]
            }
    
    
    async def get_recent_simulations(
        self,
        tenant_id: str,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Get recent simulation runs"""
        async with self.db_pool.acquire() as conn:
            simulations = await conn.fetch("""
                SELECT * FROM v_recent_simulations
                WHERE tenant_id = $1
                LIMIT $2
            """, tenant_id, limit)
            
            return [dict(s) for s in simulations]
    
    
    async def get_scenario_templates(
        self,
        tenant_id: str
    ) -> List[Dict[str, Any]]:
        """Get available simulation scenarios"""
        async with self.db_pool.acquire() as conn:
            scenarios = await conn.fetch("""
                SELECT * FROM simulation_scenarios
                WHERE (tenant_id = $1 OR tenant_id = 'default') AND is_active = true
                ORDER BY scenario_category, scenario_name
            """, tenant_id)
            
            return [dict(s) for s in scenarios]
    
    
    # ========================================================================
    # INTEGRATION
    # ========================================================================
    
    def integrate_with_ontology_engine(self, ontology_engine):
        """Integrate with ontology engine for entity definitions"""
        self.ontology_engine = ontology_engine
    
    
    def integrate_with_forecasting_engine(self, forecasting_engine):
        """Integrate with forecasting engine for predictions"""
        self.forecasting_engine = forecasting_engine
    
    
    def integrate_with_early_warning_engine(self, early_warning_engine):
        """Integrate with early warning engine for alerts"""
        self.early_warning_engine = early_warning_engine
    
    
    def integrate_with_spatial_conflict_engine(self, spatial_conflict_engine):
        """Integrate with spatial conflict engine for geographic analysis"""
        self.spatial_conflict_engine = spatial_conflict_engine
    
    
    # ========================================================================
    # EVENT SYSTEM
    # ========================================================================
    
    def register_event_listener(self, event_type: str, callback):
        """Register callback for digital twin events"""
        if event_type not in self.event_listeners:
            self.event_listeners[event_type] = []
        
        self.event_listeners[event_type].append(callback)
    
    
    async def _trigger_event(self, event_type: str, event_data: Dict):
        """Trigger event to listeners"""
        if event_type in self.event_listeners:
            for callback in self.event_listeners[event_type]:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        await callback(event_data)
                    else:
                        callback(event_data)
                except Exception as e:
                    print(f"Error in event listener for {event_type}: {e}")


# ============================================================================
# GLOBAL INSTANCE
# ============================================================================

_digital_twin_engine_instance = None


def initialize_digital_twin_engine(db_pool):
    """Initialize global digital twin engine instance"""
    global _digital_twin_engine_instance
    _digital_twin_engine_instance = DigitalTwinEngine(db_pool)
    return _digital_twin_engine_instance


def get_digital_twin_engine() -> DigitalTwinEngine:
    """Get global digital twin engine instance"""
    if _digital_twin_engine_instance is None:
        raise RuntimeError("Digital twin engine not initialized. Call initialize_digital_twin_engine() first.")
    return _digital_twin_engine_instance
