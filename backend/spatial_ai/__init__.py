"""
Spatial AI Module - محرك الذكاء الاصطناعي المكاني
================================================

Geographic intelligence capabilities for the AI system.

Components:
    - spatial_queries: PostGIS query builders
    - map_command_generator: Map visualization commands
    - route_planner: Route optimization
    - risk_analyzer: Spatial risk assessment
    - spatial_engine: Main coordinator

Usage:
    from backend.spatial_ai import get_spatial_engine
    
    engine = get_spatial_engine()
    result = await engine.process_spatial_query("ما هي أقرب محطة ضخ؟")
"""

from .spatial_engine import get_spatial_engine, SpatialEngine
from .spatial_queries import get_spatial_queries, SpatialQueries
from .map_command_generator import get_map_command_generator, MapCommandGenerator
from .route_planner import get_route_planner, RoutePlanner
from .risk_analyzer import get_risk_analyzer, RiskAnalyzer

__all__ = [
    # Main engine
    'get_spatial_engine',
    'SpatialEngine',
    
    # Components
    'get_spatial_queries',
    'SpatialQueries',
    'get_map_command_generator',
    'MapCommandGenerator',
    'get_route_planner',
    'RoutePlanner',
    'get_risk_analyzer',
    'RiskAnalyzer',
]

__version__ = "1.0.0"
