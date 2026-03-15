#!/usr/bin/env python3
"""
GIS Assistant Database Schema Setup
Creates tables for intelligent spatial data understanding and analysis
Phase 13: Intelligent GIS Assistant Engine
"""

import psycopg2
from psycopg2.extras import RealDictCursor
import sys

# Database configuration
DB_CONFIG = {
    'host': 'postgres',
    'port': 5432,
    'database': 'digital_employees',
    'user': 'digital',
    'password': 'DigitalPass2026!'
}

def create_gis_assistant_schema():
    """Create database tables for GIS Assistant system"""
    
    print("\n" + "="*80)
    print("Setting up GIS Assistant Database Schema...")
    print("="*80 + "\n")
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        
        # Enable PostGIS if not already enabled
        cur.execute("CREATE EXTENSION IF NOT EXISTS postgis;")
        cur.execute("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\";")
        
        # =====================================================================
        # TABLE 1: uploaded_datasets
        # Stores metadata about uploaded spatial datasets
        # =====================================================================
        cur.execute("""
            CREATE TABLE IF NOT EXISTS uploaded_datasets (
                dataset_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                project_id UUID REFERENCES unified_projects(project_id) ON DELETE CASCADE,
                authority_id UUID NOT NULL,
                
                -- Dataset identification
                dataset_name VARCHAR(255) NOT NULL,
                original_filename VARCHAR(500) NOT NULL,
                file_format VARCHAR(50) NOT NULL, -- geojson, shapefile, csv, gpx, kml, kmz
                file_size_bytes BIGINT,
                
                -- Spatial characteristics
                dataset_type VARCHAR(100), -- schools, roads, water_network, buildings, parcels, infrastructure
                geometry_type VARCHAR(50), -- Point, LineString, Polygon, MultiPoint, etc.
                entity_category VARCHAR(100), -- education, transportation, utilities, residential, etc.
                total_features INTEGER DEFAULT 0,
                
                -- Spatial coverage
                spatial_extent GEOMETRY(POLYGON, 4326), -- bounding box
                coverage_area_sqkm DECIMAL(15, 4),
                center_point GEOMETRY(POINT, 4326),
                
                -- Attribute metadata
                attribute_fields JSONB, -- {field_name: {type, sample_values, null_count}}
                attribute_summary JSONB, -- statistical summary of numeric fields
                
                -- Understanding results
                auto_detected_purpose TEXT, -- AI-inferred dataset purpose
                entity_examples JSONB, -- sample feature names
                confidence_score DECIMAL(5, 4) DEFAULT 0.0, -- 0.0 to 1.0
                
                -- Map visualization
                symbology JSONB, -- {color, icon, size, style}
                layer_visibility BOOLEAN DEFAULT TRUE,
                layer_order INTEGER DEFAULT 0,
                
                -- Status
                processing_status VARCHAR(50) DEFAULT 'uploaded', -- uploaded, analyzing, ready, error
                error_message TEXT,
                
                -- Metadata
                uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                analyzed_at TIMESTAMP WITH TIME ZONE,
                last_accessed TIMESTAMP WITH TIME ZONE,
                uploaded_by VARCHAR(255),
                
                CONSTRAINT valid_confidence CHECK (confidence_score >= 0 AND confidence_score <= 1)
            );
        """)
        
        # Indexes for uploaded_datasets
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_uploaded_datasets_project 
            ON uploaded_datasets(project_id);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_uploaded_datasets_authority 
            ON uploaded_datasets(authority_id);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_uploaded_datasets_type 
            ON uploaded_datasets(dataset_type);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_uploaded_datasets_status 
            ON uploaded_datasets(processing_status);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_uploaded_datasets_spatial_extent 
            ON uploaded_datasets USING GIST(spatial_extent);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_uploaded_datasets_center 
            ON uploaded_datasets USING GIST(center_point);
        """)
        
        print("✅ Table 'uploaded_datasets' created successfully")
        
        # =====================================================================
        # TABLE 2: dataset_analysis_results
        # Stores automatic and on-demand spatial analysis results
        # =====================================================================
        cur.execute("""
            CREATE TABLE IF NOT EXISTS dataset_analysis_results (
                analysis_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                dataset_id UUID REFERENCES uploaded_datasets(dataset_id) ON DELETE CASCADE,
                project_id UUID REFERENCES unified_projects(project_id) ON DELETE CASCADE,
                
                -- Analysis metadata
                analysis_type VARCHAR(100) NOT NULL, -- preliminary, maintenance_priority, accessibility, risk_assessment
                analysis_name VARCHAR(255) NOT NULL,
                analysis_description TEXT,
                
                -- Analysis results
                summary_statistics JSONB, -- {total_objects, high_risk, medium_risk, low_risk, etc.}
                risk_breakdown JSONB, -- {critical: 5, high: 12, medium: 34, low: 23}
                spatial_patterns JSONB, -- detected spatial patterns and clusters
                
                -- Specific findings
                high_priority_objects JSONB, -- [{id, name, priority_score, reason}]
                risk_zone_proximity JSONB, -- {flood_risk: 5, conflict_zones: 3, subsidence: 2}
                infrastructure_conflicts JSONB, -- detected conflicts with other infrastructure
                
                -- Recommendations
                suggested_actions JSONB, -- prioritized recommendations
                maintenance_priorities JSONB, -- maintenance ranking if applicable
                
                -- Analysis quality
                confidence_score DECIMAL(5, 4) DEFAULT 0.0,
                data_quality_score DECIMAL(5, 4) DEFAULT 0.0,
                completeness_percentage DECIMAL(5, 2) DEFAULT 100.0,
                
                -- Execution metadata
                analysis_parameters JSONB, -- parameters used for analysis
                processing_time_seconds DECIMAL(10, 3),
                analyzed_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                analyzed_by VARCHAR(255),
                
                CONSTRAINT valid_analysis_confidence CHECK (confidence_score >= 0 AND confidence_score <= 1),
                CONSTRAINT valid_data_quality CHECK (data_quality_score >= 0 AND data_quality_score <= 1)
            );
        """)
        
        # Indexes for dataset_analysis_results
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_dataset_analysis_dataset 
            ON dataset_analysis_results(dataset_id);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_dataset_analysis_project 
            ON dataset_analysis_results(project_id);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_dataset_analysis_type 
            ON dataset_analysis_results(analysis_type);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_dataset_analysis_date 
            ON dataset_analysis_results(analyzed_at);
        """)
        
        print("✅ Table 'dataset_analysis_results' created successfully")
        
        # =====================================================================
        # TABLE 3: dataset_reports
        # Stores generated reports for datasets
        # =====================================================================
        cur.execute("""
            CREATE TABLE IF NOT EXISTS dataset_reports (
                report_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                dataset_id UUID REFERENCES uploaded_datasets(dataset_id) ON DELETE CASCADE,
                analysis_id UUID REFERENCES dataset_analysis_results(analysis_id) ON DELETE SET NULL,
                project_id UUID REFERENCES unified_projects(project_id) ON DELETE CASCADE,
                
                -- Report metadata
                report_type VARCHAR(100) NOT NULL, -- preliminary, detailed, maintenance, risk_assessment
                report_title VARCHAR(255) NOT NULL,
                report_format VARCHAR(50) NOT NULL, -- pdf, excel, json, html
                
                -- Report content
                report_sections JSONB, -- {executive_summary, findings, recommendations, appendix}
                charts_data JSONB, -- data for generating charts
                tables_data JSONB, -- tabular data
                map_snapshots JSONB, -- references to map images
                
                -- Generation metadata
                template_used VARCHAR(100),
                generation_parameters JSONB,
                
                -- File storage
                file_path TEXT, -- path to generated file
                file_url TEXT, -- download URL
                file_size_bytes BIGINT,
                
                -- Distribution
                emailed_to JSONB, -- list of email addresses
                download_count INTEGER DEFAULT 0,
                last_downloaded_at TIMESTAMP WITH TIME ZONE,
                
                -- Status
                generation_status VARCHAR(50) DEFAULT 'pending', -- pending, generating, ready, failed
                error_message TEXT,
                
                -- Metadata
                generated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                generated_by VARCHAR(255),
                expires_at TIMESTAMP WITH TIME ZONE
            );
        """)
        
        # Indexes for dataset_reports
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_dataset_reports_dataset 
            ON dataset_reports(dataset_id);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_dataset_reports_project 
            ON dataset_reports(project_id);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_dataset_reports_type 
            ON dataset_reports(report_type);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_dataset_reports_status 
            ON dataset_reports(generation_status);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_dataset_reports_generated 
            ON dataset_reports(generated_at);
        """)
        
        print("✅ Table 'dataset_reports' created successfully")
        
        # =====================================================================
        # TABLE 4: dataset_layer_registry
        # Manages map layers and visualization for datasets
        # =====================================================================
        cur.execute("""
            CREATE TABLE IF NOT EXISTS dataset_layer_registry (
                layer_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                dataset_id UUID REFERENCES uploaded_datasets(dataset_id) ON DELETE CASCADE,
                project_id UUID REFERENCES unified_projects(project_id) ON DELETE CASCADE,
                
                -- Layer identification
                layer_name VARCHAR(255) NOT NULL,
                layer_type VARCHAR(50) NOT NULL, -- uploaded, suggested, generated, reference
                layer_category VARCHAR(100), -- infrastructure, risk, population, accessibility
                
                -- Layer source
                source_type VARCHAR(100), -- user_upload, system_generated, external_api
                source_url TEXT,
                
                -- Spatial data
                geometry_type VARCHAR(50),
                feature_count INTEGER DEFAULT 0,
                spatial_extent GEOMETRY(POLYGON, 4326),
                
                -- Visualization
                symbology JSONB NOT NULL, -- {type: 'simple'|'categorized'|'graduated', style: {...}}
                label_field VARCHAR(100), -- field to use for labels
                opacity DECIMAL(3, 2) DEFAULT 1.0, -- 0.0 to 1.0
                z_index INTEGER DEFAULT 0,
                
                -- Interactivity
                is_visible BOOLEAN DEFAULT TRUE,
                is_clickable BOOLEAN DEFAULT TRUE,
                popup_template JSONB, -- template for feature popups
                tooltip_fields JSONB, -- fields to show in tooltip
                
                -- Suggestions
                suggested_for_analysis BOOLEAN DEFAULT FALSE,
                suggestion_reason TEXT,
                relevance_score DECIMAL(5, 4) DEFAULT 0.0,
                
                -- Access control
                is_public BOOLEAN DEFAULT FALSE,
                access_level VARCHAR(50) DEFAULT 'project', -- project, organization, public
                
                -- Metadata
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                created_by VARCHAR(255),
                
                CONSTRAINT valid_opacity CHECK (opacity >= 0 AND opacity <= 1),
                CONSTRAINT valid_relevance CHECK (relevance_score >= 0 AND relevance_score <= 1)
            );
        """)
        
        # Indexes for dataset_layer_registry
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_layer_registry_dataset 
            ON dataset_layer_registry(dataset_id);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_layer_registry_project 
            ON dataset_layer_registry(project_id);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_layer_registry_type 
            ON dataset_layer_registry(layer_type);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_layer_registry_category 
            ON dataset_layer_registry(layer_category);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_layer_registry_visible 
            ON dataset_layer_registry(is_visible);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_layer_registry_spatial 
            ON dataset_layer_registry USING GIST(spatial_extent);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_layer_registry_suggested 
            ON dataset_layer_registry(suggested_for_analysis);
        """)
        
        print("✅ Table 'dataset_layer_registry' created successfully")
        
        # =====================================================================
        # TABLE 5: map_query_history
        # Tracks natural language queries and map interactions
        # =====================================================================
        cur.execute("""
            CREATE TABLE IF NOT EXISTS map_query_history (
                query_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                project_id UUID REFERENCES unified_projects(project_id) ON DELETE CASCADE,
                dataset_id UUID REFERENCES uploaded_datasets(dataset_id) ON DELETE SET NULL,
                authority_id UUID NOT NULL,
                
                -- Query details
                query_text TEXT NOT NULL,
                query_type VARCHAR(100), -- search, analysis, navigation, visualization
                query_language VARCHAR(10) DEFAULT 'en', -- en, ar
                
                -- Query understanding
                parsed_intent VARCHAR(255), -- show_schools_in_risk_zones, find_overlapping_projects
                extracted_entities JSONB, -- {location: 'Tripoli', object_type: 'schools', filter: 'flood_risk'}
                confidence_score DECIMAL(5, 4) DEFAULT 0.0,
                
                -- Query execution
                spatial_operation VARCHAR(100), -- intersect, buffer, proximity, overlay
                filters_applied JSONB,
                results_count INTEGER DEFAULT 0,
                
                -- Map interaction
                map_action VARCHAR(100), -- zoom_to, highlight, center_on, show_popup
                target_geometry GEOMETRY(GEOMETRY, 4326),
                map_bounds GEOMETRY(POLYGON, 4326), -- viewport bounds after query
                
                -- Response
                response_summary TEXT,
                result_features JSONB, -- returned features/objects
                response_time_ms INTEGER,
                
                -- User feedback
                user_rating INTEGER, -- 1-5 stars
                user_feedback TEXT,
                query_successful BOOLEAN DEFAULT TRUE,
                
                -- Metadata
                queried_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                queried_by VARCHAR(255),
                session_id UUID,
                
                CONSTRAINT valid_query_confidence CHECK (confidence_score >= 0 AND confidence_score <= 1),
                CONSTRAINT valid_rating CHECK (user_rating IS NULL OR (user_rating >= 1 AND user_rating <= 5))
            );
        """)
        
        # Indexes for map_query_history
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_map_query_project 
            ON map_query_history(project_id);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_map_query_dataset 
            ON map_query_history(dataset_id);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_map_query_authority 
            ON map_query_history(authority_id);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_map_query_type 
            ON map_query_history(query_type);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_map_query_date 
            ON map_query_history(queried_at);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_map_query_intent 
            ON map_query_history(parsed_intent);
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_map_query_target 
            ON map_query_history USING GIST(target_geometry);
        """)
        
        print("✅ Table 'map_query_history' created successfully")
        
        # Commit all changes
        conn.commit()
        
        print("\n" + "="*80)
        print("✅ GIS Assistant Schema Created Successfully!")
        print("="*80)
        
        # Verify tables were created
        cur.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_name IN (
                'uploaded_datasets',
                'dataset_analysis_results',
                'dataset_reports',
                'dataset_layer_registry',
                'map_query_history'
            )
            ORDER BY table_name;
        """)
        
        tables = [row[0] for row in cur.fetchall()]
        print(f"\n✅ Found {len(tables)}/5 tables: {tables}")
        
        # Insert test data for demonstration
        print("\n" + "-"*80)
        print("Inserting test data...")
        print("-"*80)
        
        # Get a test project
        cur.execute("""
            SELECT project_id, authority_id 
            FROM unified_projects 
            LIMIT 1;
        """)
        test_project = cur.fetchone()
        
        if test_project:
            project_id, authority_id = test_project
            
            # Test dataset 1: Schools
            cur.execute("""
                INSERT INTO uploaded_datasets (
                    project_id, authority_id, dataset_name, original_filename,
                    file_format, dataset_type, geometry_type, entity_category,
                    total_features, spatial_extent, center_point, confidence_score,
                    auto_detected_purpose, symbology, processing_status
                ) VALUES (
                    %s, %s, 'Tripoli Schools', 'tripoli_schools.geojson',
                    'geojson', 'schools', 'Point', 'education',
                    84, 
                    ST_MakeEnvelope(13.1, 32.8, 13.2, 32.95, 4326),
                    ST_SetSRID(ST_MakePoint(13.15, 32.875), 4326),
                    0.92,
                    'Educational facilities dataset covering Tripoli area with building condition data',
                    '{"color": "#FFA500", "icon": "school", "size": 10, "style": "circle"}'::jsonb,
                    'ready'
                ) RETURNING dataset_id;
            """, (project_id, authority_id))
            
            dataset_id = cur.fetchone()[0]
            print(f"✅ Test dataset 'Tripoli Schools' created: {dataset_id}")
            
            # Test analysis result
            cur.execute("""
                INSERT INTO dataset_analysis_results (
                    dataset_id, project_id, analysis_type, analysis_name,
                    summary_statistics, risk_breakdown, confidence_score
                ) VALUES (
                    %s, %s, 'preliminary', 'Automatic Preliminary Analysis',
                    '{"total_objects": 84, "districts_covered": 12, "avg_condition_score": 7.2}'::jsonb,
                    '{"high_risk": 5, "medium_risk": 12, "low_risk": 67}'::jsonb,
                    0.88
                ) RETURNING analysis_id;
            """, (dataset_id, project_id))
            
            analysis_id = cur.fetchone()[0]
            print(f"✅ Test analysis created: {analysis_id}")
            
            # Test layer registry
            cur.execute("""
                INSERT INTO dataset_layer_registry (
                    dataset_id, project_id, layer_name, layer_type,
                    layer_category, source_type, geometry_type, feature_count,
                    symbology, is_visible, suggested_for_analysis, relevance_score
                ) VALUES (
                    %s, %s, 'Tripoli Schools Layer', 'uploaded',
                    'infrastructure', 'user_upload', 'Point', 84,
                    '{"type": "simple", "style": {"color": "#FFA500", "icon": "school", "size": 10}}'::jsonb,
                    TRUE, FALSE, 1.0
                ) RETURNING layer_id;
            """, (dataset_id, project_id))
            
            layer_id = cur.fetchone()[0]
            print(f"✅ Test layer created: {layer_id}")
            
            # Test suggested layer
            cur.execute("""
                INSERT INTO dataset_layer_registry (
                    dataset_id, project_id, layer_name, layer_type,
                    layer_category, source_type, symbology, is_visible,
                    suggested_for_analysis, suggestion_reason, relevance_score
                ) VALUES (
                    %s, %s, 'Flood Risk Zones', 'suggested',
                    'risk', 'system_generated',
                    '{"type": "graduated", "style": {"colors": ["#FFFF00", "#FFA500", "#FF0000"]}}'::jsonb,
                    FALSE, TRUE,
                    'Schools in flood zones require priority maintenance and evacuation planning',
                    0.85
                );
            """, (dataset_id, project_id))
            
            print("✅ Test suggested layer created")
            
            # Test map query
            cur.execute("""
                INSERT INTO map_query_history (
                    project_id, dataset_id, authority_id, query_text,
                    query_type, parsed_intent, extracted_entities,
                    confidence_score, results_count, response_summary
                ) VALUES (
                    %s, %s, %s, 'Show schools in flood risk zones',
                    'search', 'filter_by_risk_zone',
                    '{"object_type": "schools", "filter": "flood_risk"}'::jsonb,
                    0.94, 2, 'Found 2 schools in flood risk zones'
                );
            """, (project_id, dataset_id, authority_id))
            
            print("✅ Test query history created")
            
            conn.commit()
        
        # Display table statistics
        print("\n" + "-"*80)
        print("📊 Table Statistics:")
        print("-"*80)
        
        for table in tables:
            cur.execute(f"SELECT COUNT(*) FROM {table};")
            count = cur.fetchone()[0]
            print(f"{table}: {count} records")
        
        print("\n✅ Setup complete!")
        
        cur.close()
        conn.close()
        
        return True
        
    except psycopg2.Error as e:
        print(f"❌ Database error: {e}")
        print(f"Error code: {e.pgcode}")
        print(f"Error details: {e.pgerror}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = create_gis_assistant_schema()
    sys.exit(0 if success else 1)
