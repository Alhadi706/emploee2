"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🤖 READ-ONLY AI QUERY SERVICE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Foundation for AI-powered analytics queries
Maps natural language questions to predefined database queries

CORE RULES (NON-NEGOTIABLE):
  ✅ Read-only (no modifications)
  ✅ PostgreSQL-backed (no RAM storage)
  ✅ Structured responses only
  ✅ Predefined query patterns
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncpg
import logging
import re
from typing import Dict, List, Optional, Any
from analytics_db import (
    get_project_summary,
    get_all_projects_summary,
    get_asset_distribution,
    get_dataset_timeline,
    get_user_activity,
    get_project_spatial_extent,
    count_features_by_geometry_type,
    get_assets_near_location,
    get_top_projects_by_assets,
    get_projects_with_no_data,
    get_system_statistics
)

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# QUERY PATTERN DEFINITIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

QUERY_PATTERNS = {
    "project_summary": {
        "patterns": [
            r"project (\d+) summary",
            r"summary (of|for) project (\d+)",
            r"tell me about project (\d+)",
            r"show project (\d+)",
            r"معلومات المشروع (\d+)",
            r"ملخص المشروع (\d+)"
        ],
        "function": "get_project_summary",
        "description": "Get comprehensive summary for a specific project",
        "example": "Show me project 1 summary"
    },
    
    "all_projects": {
        "patterns": [
            r"all projects",
            r"list all projects",
            r"show (all|my) projects",
            r"project list",
            r"كل المشاريع",
            r"قائمة المشاريع"
        ],
        "function": "get_all_projects_summary",
        "description": "Get summary of all projects",
        "example": "Show all projects"
    },
    
    "asset_distribution": {
        "patterns": [
            r"asset distribution (for|in) project (\d+)",
            r"what assets (in|are in) project (\d+)",
            r"project (\d+) assets",
            r"توزيع الأصول في المشروع (\d+)",
            r"أصول المشروع (\d+)"
        ],
        "function": "get_asset_distribution",
        "description": "Get asset distribution by type for a project",
        "example": "Show asset distribution for project 1"
    },
    
    "recent_uploads": {
        "patterns": [
            r"recent (uploads|datasets)",
            r"latest (uploads|datasets)",
            r"what (was|has been) uploaded recently",
            r"upload (history|timeline)",
            r"آخر البيانات المرفوعة",
            r"أحدث الملفات"
        ],
        "function": "get_dataset_timeline",
        "description": "Get recent dataset uploads",
        "example": "Show recent uploads"
    },
    
    "user_activity": {
        "patterns": [
            r"user activity",
            r"my activity",
            r"what have i (uploaded|created)",
            r"نشاط المستخدم",
            r"نشاطي"
        ],
        "function": "get_user_activity",
        "description": "Get user activity summary",
        "example": "Show my activity"
    },
    
    "top_projects": {
        "patterns": [
            r"top projects",
            r"largest projects",
            r"projects with most (assets|data)",
            r"biggest projects",
            r"أكبر المشاريع",
            r"المشاريع الأكبر"
        ],
        "function": "get_top_projects_by_assets",
        "description": "Get projects ranked by number of assets",
        "example": "Show top projects"
    },
    
    "empty_projects": {
        "patterns": [
            r"empty projects",
            r"projects with no data",
            r"projects without (assets|data)",
            r"المشاريع الفارغة",
            r"مشاريع بدون بيانات"
        ],
        "function": "get_projects_with_no_data",
        "description": "Get projects without GIS data",
        "example": "Show empty projects"
    },
    
    "system_stats": {
        "patterns": [
            r"system (statistics|stats)",
            r"overall (statistics|stats)",
            r"how many (projects|datasets|assets)",
            r"total (projects|datasets|assets)",
            r"إحصائيات النظام",
            r"إحصائيات عامة"
        ],
        "function": "get_system_statistics",
        "description": "Get overall system statistics",
        "example": "Show system statistics"
    },
    
    "spatial_extent": {
        "patterns": [
            r"project (\d+) (extent|bounds|area)",
            r"where is project (\d+)",
            r"project (\d+) location",
            r"حدود المشروع (\d+)",
            r"موقع المشروع (\d+)"
        ],
        "function": "get_project_spatial_extent",
        "description": "Get spatial extent of a project",
        "example": "Show project 1 extent"
    },
    
    "geometry_types": {
        "patterns": [
            r"project (\d+) geometry types",
            r"what (types|geometries) in project (\d+)",
            r"feature types (in|for) project (\d+)",
            r"أنواع الهندسة في المشروع (\d+)"
        ],
        "function": "count_features_by_geometry_type",
        "description": "Count features by geometry type",
        "example": "Show geometry types in project 1"
    },
    
    "nearby_assets": {
        "patterns": [
            r"assets near ([\d.]+),\s*([\d.]+)",
            r"what is near ([\d.]+),\s*([\d.]+)",
            r"find (assets|features) near ([\d.]+),\s*([\d.]+)",
            r"الأصول بالقرب من ([\d.]+),\s*([\d.]+)"
        ],
        "function": "get_assets_near_location",
        "description": "Find assets near a location",
        "example": "Show assets near 32.8872, 13.1913"
    }
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# QUERY MATCHING ENGINE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def match_query_pattern(question: str) -> Optional[Dict[str, Any]]:
    """Match a question to a predefined query pattern"""
    question_lower = question.lower().strip()
    
    for pattern_name, pattern_info in QUERY_PATTERNS.items():
        for pattern in pattern_info["patterns"]:
            match = re.search(pattern, question_lower, re.IGNORECASE)
            if match:
                return {
                    "pattern_name": pattern_name,
                    "function": pattern_info["function"],
                    "description": pattern_info["description"],
                    "params": match.groups() if match.groups() else []
                }
    
    return None


def get_available_queries() -> List[Dict[str, str]]:
    """Get list of all available query patterns"""
    return [
        {
            "name": name,
            "description": info["description"],
            "example": info["example"]
        }
        for name, info in QUERY_PATTERNS.items()
    ]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AI QUERY EXECUTOR
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def execute_ai_query(pool: asyncpg.Pool, question: str, context: Dict = None) -> Dict[str, Any]:
    """
    Execute an AI query by mapping the question to a predefined pattern
    
    Args:
        pool: Database connection pool
        question: Natural language question
        context: Optional context (user_id, project_id, etc.)
    
    Returns:
        Structured response with data and metadata
    """
    context = context or {}
    
    # Match question to pattern
    match = match_query_pattern(question)
    
    if not match:
        return {
            "status": "no_match",
            "question": question,
            "message": "I couldn't understand your question. Try one of the available patterns.",
            "available_queries": get_available_queries(),
            "data": None
        }
    
    # Extract function name and parameters
    function_name = match["function"]
    params = list(match["params"])
    
    try:
        # Execute the appropriate query
        if function_name == "get_project_summary":
            project_id = int(params[0]) if params else None
            if not project_id:
                raise ValueError("Project ID is required")
            data = await get_project_summary(pool, project_id)
        
        elif function_name == "get_all_projects_summary":
            user_id = context.get("user_id")
            data = await get_all_projects_summary(pool, user_id)
        
        elif function_name == "get_asset_distribution":
            # Extract project_id from last captured group
            project_id = None
            for p in params:
                if p and p.isdigit():
                    project_id = int(p)
                    break
            data = await get_asset_distribution(pool, project_id)
        
        elif function_name == "get_dataset_timeline":
            project_id = context.get("project_id")
            data = await get_dataset_timeline(pool, project_id)
        
        elif function_name == "get_user_activity":
            user_id = context.get("user_id")
            data = await get_user_activity(pool, user_id)
        
        elif function_name == "get_top_projects_by_assets":
            data = await get_top_projects_by_assets(pool)
        
        elif function_name == "get_projects_with_no_data":
            data = await get_projects_with_no_data(pool)
        
        elif function_name == "get_system_statistics":
            data = await get_system_statistics(pool)
        
        elif function_name == "get_project_spatial_extent":
            project_id = int(params[0]) if params else None
            if not project_id:
                raise ValueError("Project ID is required")
            data = await get_project_spatial_extent(pool, project_id)
        
        elif function_name == "count_features_by_geometry_type":
            project_id = int(params[0]) if params else None
            if not project_id:
                raise ValueError("Project ID is required")
            data = await count_features_by_geometry_type(pool, project_id)
        
        elif function_name == "get_assets_near_location":
            if len(params) < 2:
                raise ValueError("Latitude and longitude are required")
            lat = float(params[0])
            lon = float(params[1])
            project_id = context.get("project_id")
            data = await get_assets_near_location(pool, lat, lon, project_id=project_id)
        
        else:
            return {
                "status": "error",
                "question": question,
                "message": f"Function {function_name} not implemented",
                "data": None
            }
        
        return {
            "status": "success",
            "question": question,
            "pattern": match["pattern_name"],
            "description": match["description"],
            "data": data,
            "record_count": len(data) if isinstance(data, list) else (1 if data else 0)
        }
    
    except Exception as e:
        logger.error(f"❌ Error executing AI query: {e}")
        return {
            "status": "error",
            "question": question,
            "message": f"Error: {str(e)}",
            "data": None
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CONVERSATIONAL HELPERS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def format_response_as_text(response: Dict) -> str:
    """Format a structured response as human-readable text"""
    if response["status"] == "no_match":
        return (
            f"❓ I couldn't understand: '{response['question']}'\n\n"
            f"Available queries:\n" +
            "\n".join(f"  • {q['description']} (Example: {q['example']})" 
                     for q in response['available_queries'][:5])
        )
    
    if response["status"] == "error":
        return f"❌ Error: {response['message']}"
    
    if response["status"] == "success":
        data = response.get("data")
        count = response.get("record_count", 0)
        
        if not data:
            return f"✅ Query executed successfully, but no data found."
        
        if isinstance(data, list):
            return (
                f"✅ Query: {response['description']}\n"
                f"📊 Found {count} record(s)\n\n"
                f"Sample: {data[0] if data else 'None'}"
            )
        
        if isinstance(data, dict):
            return (
                f"✅ Query: {response['description']}\n"
                f"📊 Result:\n" +
                "\n".join(f"  • {k}: {v}" for k, v in list(data.items())[:10])
            )
    
    return "Unknown response status"


def suggest_follow_up_questions(response: Dict) -> List[str]:
    """Suggest relevant follow-up questions based on the response"""
    pattern = response.get("pattern")
    
    suggestions = {
        "all_projects": [
            "Show top projects",
            "Show empty projects"
        ],
        "project_summary": [
            "Show asset distribution for project {id}",
            "Show project {id} extent"
        ],
        "system_stats": [
            "Show all projects",
            "Show recent uploads"
        ],
        "recent_uploads": [
            "Show user activity"
        ]
    }
    
    return suggestions.get(pattern, ["Show system statistics", "Show all projects"])
