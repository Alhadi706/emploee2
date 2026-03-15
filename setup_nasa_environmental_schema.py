#!/usr/bin/env python3
"""
NASA Environmental Data Integration - Database Schema Setup
Phase 14 - Digital Employees Spatial Intelligence System

Creates tables for storing NASA environmental datasets:
- nasa_ndvi (vegetation health from MODIS)
- nasa_soil_moisture (from SMAP)
- nasa_rainfall (from GPM)
- project_environmental_context (aggregated metrics per project)

Author: Digital Employees System
Date: March 4, 2026
"""

import psycopg2
from psycopg2.extras import RealDictCursor
import uuid
from datetime import datetime, timedelta

# Database connection parameters
DB_CONFIG = {
    'host': 'localhost',
    'database': 'digital_employees',
    'user': 'digital',
    'password': 'DigitalPass2026!',
    'port': 5432
}

def create_nasa_tables():
    """Create NASA environmental data tables with spatial support"""
    
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    
    print("🛰️ Setting up NASA Environmental Data Integration...")
    print("=" * 60)
    
    # Enable PostGIS if not already enabled
    try:
        cur.execute("CREATE EXTENSION IF NOT EXISTS postgis;")
        conn.commit()
        print("✅ PostGIS extension verified")
    except Exception as e:
        print(f"⚠️ PostGIS extension: {e}")
        conn.rollback()
    
    # Table 1: NASA NDVI (Vegetation Health)
    print("\n[1/4] Creating nasa_ndvi table...")
    cur.execute("""
        DROP TABLE IF EXISTS nasa_ndvi CASCADE;
        CREATE TABLE nasa_ndvi (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            geometry GEOMETRY(POINT, 4326) NOT NULL,
            tile_bounds GEOMETRY(POLYGON, 4326),
            timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
            ndvi_value FLOAT NOT NULL CHECK (ndvi_value BETWEEN -1.0 AND 1.0),
            data_quality VARCHAR(20) DEFAULT 'good',
            source_dataset VARCHAR(100) DEFAULT 'MODIS_NDVI_250m',
            spatial_resolution_meters INT DEFAULT 250,
            cloud_cover_percentage FLOAT,
            processing_level VARCHAR(20) DEFAULT 'L3',
            processed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            metadata JSONB,
            CONSTRAINT valid_quality CHECK (data_quality IN ('excellent', 'good', 'fair', 'poor'))
        );
        
        -- Spatial index for geometry queries
        CREATE INDEX idx_nasa_ndvi_geometry 
        ON nasa_ndvi USING GIST(geometry);
        
        -- Spatial index for tile bounds
        CREATE INDEX idx_nasa_ndvi_tile_bounds 
        ON nasa_ndvi USING GIST(tile_bounds);
        
        -- Time-based index for temporal queries
        CREATE INDEX idx_nasa_ndvi_timestamp 
        ON nasa_ndvi (timestamp DESC);
        
        -- Value index for range queries
        CREATE INDEX idx_nasa_ndvi_value 
        ON nasa_ndvi (ndvi_value);
        
        -- Source dataset index
        CREATE INDEX idx_nasa_ndvi_source 
        ON nasa_ndvi (source_dataset);
        
        COMMENT ON TABLE nasa_ndvi IS 'MODIS NDVI vegetation health data - tracks vegetation stress and environmental change';
        COMMENT ON COLUMN nasa_ndvi.ndvi_value IS 'Normalized Difference Vegetation Index: -1 (water) to +1 (dense vegetation)';
        COMMENT ON COLUMN nasa_ndvi.tile_bounds IS 'Spatial extent of the MODIS tile';
    """)
    conn.commit()
    print("✅ Table 'nasa_ndvi' created successfully")
    
    # Table 2: NASA Soil Moisture
    print("\n[2/4] Creating nasa_soil_moisture table...")
    cur.execute("""
        DROP TABLE IF EXISTS nasa_soil_moisture CASCADE;
        CREATE TABLE nasa_soil_moisture (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            geometry GEOMETRY(POINT, 4326) NOT NULL,
            tile_bounds GEOMETRY(POLYGON, 4326),
            timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
            soil_moisture_value FLOAT NOT NULL CHECK (soil_moisture_value BETWEEN 0.0 AND 1.0),
            depth_cm INT DEFAULT 5 CHECK (depth_cm > 0),
            data_quality VARCHAR(20) DEFAULT 'good',
            source_dataset VARCHAR(100) DEFAULT 'SMAP_L3_9km',
            spatial_resolution_meters INT DEFAULT 9000,
            retrieval_quality_flag INT,
            processing_level VARCHAR(20) DEFAULT 'L3',
            processed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            metadata JSONB,
            CONSTRAINT valid_moisture_quality CHECK (data_quality IN ('excellent', 'good', 'fair', 'poor'))
        );
        
        -- Spatial index for geometry queries
        CREATE INDEX idx_nasa_soil_moisture_geometry 
        ON nasa_soil_moisture USING GIST(geometry);
        
        -- Spatial index for tile bounds
        CREATE INDEX idx_nasa_soil_moisture_tile_bounds 
        ON nasa_soil_moisture USING GIST(tile_bounds);
        
        -- Time-based index
        CREATE INDEX idx_nasa_soil_moisture_timestamp 
        ON nasa_soil_moisture (timestamp DESC);
        
        -- Value index for range queries
        CREATE INDEX idx_nasa_soil_moisture_value 
        ON nasa_soil_moisture (soil_moisture_value);
        
        -- Depth index for layer queries
        CREATE INDEX idx_nasa_soil_moisture_depth 
        ON nasa_soil_moisture (depth_cm);
        
        -- Source dataset index
        CREATE INDEX idx_nasa_soil_moisture_source 
        ON nasa_soil_moisture (source_dataset);
        
        COMMENT ON TABLE nasa_soil_moisture IS 'SMAP soil moisture data - detects saturated soil and ground instability risk';
        COMMENT ON COLUMN nasa_soil_moisture.soil_moisture_value IS 'Volumetric soil moisture: 0.0 (dry) to 1.0 (saturated)';
        COMMENT ON COLUMN nasa_soil_moisture.depth_cm IS 'Soil depth in centimeters (SMAP measures 0-5cm)';
    """)
    conn.commit()
    print("✅ Table 'nasa_soil_moisture' created successfully")
    
    # Table 3: NASA Rainfall (GPM)
    print("\n[3/4] Creating nasa_rainfall table...")
    cur.execute("""
        DROP TABLE IF EXISTS nasa_rainfall CASCADE;
        CREATE TABLE nasa_rainfall (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            geometry GEOMETRY(POINT, 4326) NOT NULL,
            tile_bounds GEOMETRY(POLYGON, 4326),
            timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
            rainfall_mm FLOAT NOT NULL CHECK (rainfall_mm >= 0),
            accumulation_hours INT DEFAULT 1 CHECK (accumulation_hours > 0),
            rainfall_rate_mmh FLOAT CHECK (rainfall_rate_mmh >= 0),
            data_quality VARCHAR(20) DEFAULT 'good',
            source_dataset VARCHAR(100) DEFAULT 'GPM_IMERG_30min',
            spatial_resolution_meters INT DEFAULT 10000,
            precipitation_type VARCHAR(20),
            processing_level VARCHAR(20) DEFAULT 'L3',
            processed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            metadata JSONB,
            CONSTRAINT valid_rainfall_quality CHECK (data_quality IN ('excellent', 'good', 'fair', 'poor')),
            CONSTRAINT valid_precip_type CHECK (precipitation_type IN ('rain', 'snow', 'mixed', 'unknown', NULL))
        );
        
        -- Spatial index for geometry queries
        CREATE INDEX idx_nasa_rainfall_geometry 
        ON nasa_rainfall USING GIST(geometry);
        
        -- Spatial index for tile bounds
        CREATE INDEX idx_nasa_rainfall_tile_bounds 
        ON nasa_rainfall USING GIST(tile_bounds);
        
        -- Time-based index
        CREATE INDEX idx_nasa_rainfall_timestamp 
        ON nasa_rainfall (timestamp DESC);
        
        -- Value index for range queries
        CREATE INDEX idx_nasa_rainfall_value 
        ON nasa_rainfall (rainfall_mm);
        
        -- Accumulation period index
        CREATE INDEX idx_nasa_rainfall_accumulation 
        ON nasa_rainfall (accumulation_hours);
        
        -- Source dataset index
        CREATE INDEX idx_nasa_rainfall_source 
        ON nasa_rainfall (source_dataset);
        
        COMMENT ON TABLE nasa_rainfall IS 'GPM rainfall data - detects heavy rainfall events and infrastructure failure correlation';
        COMMENT ON COLUMN nasa_rainfall.rainfall_mm IS 'Accumulated rainfall in millimeters';
        COMMENT ON COLUMN nasa_rainfall.rainfall_rate_mmh IS 'Rainfall rate in mm/hour';
    """)
    conn.commit()
    print("✅ Table 'nasa_rainfall' created successfully")
    
    # Table 4: Project Environmental Context (Aggregated Metrics)
    print("\n[4/4] Creating project_environmental_context table...")
    cur.execute("""
        DROP TABLE IF EXISTS project_environmental_context CASCADE;
        CREATE TABLE project_environmental_context (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            project_id UUID NOT NULL,
            authority_id UUID NOT NULL,
            
            -- Time window for analysis
            analysis_start_date TIMESTAMP WITH TIME ZONE NOT NULL,
            analysis_end_date TIMESTAMP WITH TIME ZONE NOT NULL,
            
            -- NDVI metrics
            avg_ndvi FLOAT CHECK (avg_ndvi BETWEEN -1.0 AND 1.0),
            min_ndvi FLOAT CHECK (min_ndvi BETWEEN -1.0 AND 1.0),
            max_ndvi FLOAT CHECK (max_ndvi BETWEEN -1.0 AND 1.0),
            ndvi_trend VARCHAR(20),
            ndvi_data_points INT DEFAULT 0,
            vegetation_status VARCHAR(30),
            
            -- Soil moisture metrics
            avg_soil_moisture FLOAT CHECK (avg_soil_moisture BETWEEN 0.0 AND 1.0),
            min_soil_moisture FLOAT CHECK (min_soil_moisture BETWEEN 0.0 AND 1.0),
            max_soil_moisture FLOAT CHECK (max_soil_moisture BETWEEN 0.0 AND 1.0),
            soil_moisture_trend VARCHAR(20),
            soil_moisture_data_points INT DEFAULT 0,
            soil_saturation_days INT DEFAULT 0,
            
            -- Rainfall metrics
            total_rainfall_mm FLOAT CHECK (total_rainfall_mm >= 0),
            avg_daily_rainfall_mm FLOAT CHECK (avg_daily_rainfall_mm >= 0),
            max_daily_rainfall_mm FLOAT CHECK (max_daily_rainfall_mm >= 0),
            heavy_rainfall_events INT DEFAULT 0,
            rainfall_data_points INT DEFAULT 0,
            
            -- Environmental risk assessment
            environmental_risk_level VARCHAR(20) DEFAULT 'low',
            risk_score FLOAT CHECK (risk_score BETWEEN 0.0 AND 1.0),
            risk_factors JSONB,
            
            -- Alerts and recommendations
            active_alerts JSONB,
            recommendations TEXT,
            notes TEXT,
            
            -- Metadata
            buffer_distance_meters INT DEFAULT 1000,
            data_quality_score FLOAT CHECK (data_quality_score BETWEEN 0.0 AND 1.0),
            last_updated TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            computed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            
            CONSTRAINT valid_ndvi_trend CHECK (ndvi_trend IN ('improving', 'stable', 'declining', 'insufficient_data', NULL)),
            CONSTRAINT valid_soil_trend CHECK (soil_moisture_trend IN ('increasing', 'stable', 'decreasing', 'insufficient_data', NULL)),
            CONSTRAINT valid_risk_level CHECK (environmental_risk_level IN ('low', 'moderate', 'high', 'critical', 'insufficient_data')),
            CONSTRAINT valid_veg_status CHECK (vegetation_status IN ('healthy', 'stressed', 'degraded', 'barren', 'water', 'insufficient_data', NULL))
        );
        
        -- Foreign key to projects (if projects table exists)
        -- ALTER TABLE project_environmental_context 
        -- ADD CONSTRAINT fk_project 
        -- FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE;
        
        -- Indexes for queries
        CREATE INDEX idx_project_env_context_project 
        ON project_environmental_context (project_id);
        
        CREATE INDEX idx_project_env_context_authority 
        ON project_environmental_context (authority_id);
        
        CREATE INDEX idx_project_env_context_risk 
        ON project_environmental_context (environmental_risk_level);
        
        CREATE INDEX idx_project_env_context_dates 
        ON project_environmental_context (analysis_start_date, analysis_end_date);
        
        CREATE INDEX idx_project_env_context_updated 
        ON project_environmental_context (last_updated DESC);
        
        -- GIN index for JSONB fields
        CREATE INDEX idx_project_env_context_risk_factors 
        ON project_environmental_context USING GIN(risk_factors);
        
        CREATE INDEX idx_project_env_context_alerts 
        ON project_environmental_context USING GIN(active_alerts);
        
        COMMENT ON TABLE project_environmental_context IS 'Aggregated environmental metrics per project from NASA datasets';
        COMMENT ON COLUMN project_environmental_context.risk_score IS 'Computed environmental risk score (0=safe, 1=critical)';
        COMMENT ON COLUMN project_environmental_context.buffer_distance_meters IS 'Distance buffer around project for environmental analysis';
    """)
    conn.commit()
    print("✅ Table 'project_environmental_context' created successfully")
    
    # Verify tables
    print("\n" + "=" * 60)
    print("Verifying table creation...")
    
    tables_to_check = [
        'nasa_ndvi',
        'nasa_soil_moisture',
        'nasa_rainfall',
        'project_environmental_context'
    ]
    
    for table_name in tables_to_check:
        cur.execute("""
            SELECT COUNT(*) FROM information_schema.tables 
            WHERE table_name = %s AND table_schema = 'public'
        """, (table_name,))
        exists = cur.fetchone()[0] > 0
        print(f"{'✅' if exists else '❌'} Table '{table_name}': {'Found' if exists else 'Missing'}")
    
    # Insert sample test data
    print("\n" + "=" * 60)
    print("Inserting sample test data...")
    
    # Sample NDVI data for Tripoli area
    tripoli_point = "POINT(13.1913 32.8872)"  # Tripoli, Libya
    now = datetime.now()
    
    # NDVI samples
    cur.execute("""
        INSERT INTO nasa_ndvi (geometry, timestamp, ndvi_value, data_quality, source_dataset)
        VALUES 
            (ST_GeomFromText(%s, 4326), %s, 0.45, 'good', 'MODIS_NDVI_250m'),
            (ST_GeomFromText('POINT(13.2 32.9)', 4326), %s, 0.38, 'good', 'MODIS_NDVI_250m'),
            (ST_GeomFromText('POINT(13.15 32.85)', 4326), %s, 0.52, 'excellent', 'MODIS_NDVI_250m')
        RETURNING id;
    """, (tripoli_point, now - timedelta(days=8), now - timedelta(days=8), now - timedelta(days=8)))
    ndvi_ids = [row[0] for row in cur.fetchall()]
    print(f"✅ Inserted {len(ndvi_ids)} NDVI test records")
    
    # Soil moisture samples
    cur.execute("""
        INSERT INTO nasa_soil_moisture (geometry, timestamp, soil_moisture_value, data_quality, source_dataset)
        VALUES 
            (ST_GeomFromText(%s, 4326), %s, 0.28, 'good', 'SMAP_L3_9km'),
            (ST_GeomFromText('POINT(13.2 32.9)', 4326), %s, 0.35, 'good', 'SMAP_L3_9km'),
            (ST_GeomFromText('POINT(13.15 32.85)', 4326), %s, 0.42, 'fair', 'SMAP_L3_9km')
        RETURNING id;
    """, (tripoli_point, now - timedelta(days=1), now - timedelta(days=1), now - timedelta(days=1)))
    moisture_ids = [row[0] for row in cur.fetchall()]
    print(f"✅ Inserted {len(moisture_ids)} soil moisture test records")
    
    # Rainfall samples
    cur.execute("""
        INSERT INTO nasa_rainfall (geometry, timestamp, rainfall_mm, accumulation_hours, data_quality, source_dataset)
        VALUES 
            (ST_GeomFromText(%s, 4326), %s, 12.5, 24, 'good', 'GPM_IMERG_30min'),
            (ST_GeomFromText('POINT(13.2 32.9)', 4326), %s, 8.2, 24, 'good', 'GPM_IMERG_30min'),
            (ST_GeomFromText('POINT(13.15 32.85)', 4326), %s, 15.7, 24, 'good', 'GPM_IMERG_30min')
        RETURNING id;
    """, (tripoli_point, now - timedelta(days=2), now - timedelta(days=2), now - timedelta(days=2)))
    rainfall_ids = [row[0] for row in cur.fetchall()]
    print(f"✅ Inserted {len(rainfall_ids)} rainfall test records")
    
    conn.commit()
    
    # Table statistics
    print("\n" + "=" * 60)
    print("Table Statistics:")
    
    for table_name in tables_to_check:
        cur.execute(f"SELECT COUNT(*) FROM {table_name}")
        count = cur.fetchone()[0]
        print(f"  {table_name}: {count} records")
    
    cur.close()
    conn.close()
    
    print("\n" + "=" * 60)
    print("✅ NASA Environmental Data Integration schema setup complete!")
    print("=" * 60)

if __name__ == "__main__":
    try:
        create_nasa_tables()
    except Exception as e:
        print(f"\n❌ Error during setup: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
