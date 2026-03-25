"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🗺️ AI-MAP COMMUNICATION LAYER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose: Real-time communication channel between AI Assistant and
         GIS Map interface for dynamic map control and visualization.

Protocol: Server-Sent Events (SSE) for simplicity
         (WebSocket alternative for future enhancement)

Message Types:
  1. highlight_asset - Highlight specific assets
  2. zoom_to_location - Navigate to location
  3. draw_route - Draw path between points
  4. show_risk_zone - Display risk overlay
  5. filter_assets - Apply asset filters
  6. cluster_view - Show asset clusters
  7. heatmap_overlay - Display density heatmap

Example Flow:
  User: "أين أقرب محطة ضخ؟"
  AI → processes query
  AI → finds nearest pump station  
  AI → sends map command: highlight_asset + zoom_to_location
  Map → animates to location and highlights asset

Created: March 16, 2026
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from typing import Dict, List, Any, AsyncGenerator, Optional
import asyncio
import json
import logging
from datetime import datetime
from collections import defaultdict

logger = logging.getLogger(__name__)

# Global message queue for map actions
# Key: user_session_id, Value: asyncio.Queue
map_action_queues: Dict[str, asyncio.Queue] = defaultdict(asyncio.Queue)

router = APIRouter(prefix="/api/v1/map", tags=["AI-Map Communication"])


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAP EVENT STREAM (Server-Sent Events)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/events")
async def map_event_stream(request: Request, session_id: str = "default"):
    """
    Server-Sent Events stream for AI → Map commands
    
    Usage from frontend:
    ```javascript
    const eventSource = new EventSource('/api/v1/map/events?session_id=user123');
    
    eventSource.onmessage = (event) => {
        const action = JSON.parse(event.data);
        handleMapAction(action);
    };
    ```
    
    Args:
        session_id: Unique session identifier for user
        
    Returns:
        SSE stream of map actions
    """
    
    async def event_generator():
        """Generate SSE events"""
        queue = map_action_queues[session_id]
        
        # Send initial connection message
        yield {
            "event": "connected",
            "data": json.dumps({
                "session_id": session_id,
                "timestamp": datetime.now().isoformat(),
                "message": "AI-Map communication established"
            })
        }
        
        try:
            while True:
                # Check if client disconnected
                if await request.is_disconnected():
                    logger.info(f"🔌 Client disconnected: {session_id}")
                    break
                
                try:
                    # Wait for action with timeout
                    action = await asyncio.wait_for(queue.get(), timeout=1.0)
                    
                    # Send map action to client
                    yield {
                        "event": "map_action",
                        "data": json.dumps(action)
                    }
                    
                    logger.info(f"📤 Map action sent to {session_id}: {action.get('type')}")
                    
                except asyncio.TimeoutError:
                    # Send heartbeat to keep connection alive
                    yield {
                        "event": "heartbeat",
                        "data": json.dumps({"timestamp": datetime.now().isoformat()})
                    }
                    
        except asyncio.CancelledError:
            logger.info(f"🚫 Connection cancelled: {session_id}")
        finally:
            # Cleanup
            if session_id in map_action_queues:
                del map_action_queues[session_id]
    
    return StreamingResponse(
        _format_sse(event_generator()),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"  # Disable nginx buffering
        }
    )


async def _format_sse(generator: AsyncGenerator[Dict, None]):
    """Format messages as Server-Sent Events"""
    async for message in generator:
        event = message.get("event", "message")
        data = message.get("data", "{}")
        
        yield f"event: {event}\n"
        yield f"data: {data}\n\n"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAP ACTION SENDER (AI → Map)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def send_map_action(
    session_id: str,
    action_type: str,
    params: Dict[str, Any],
    metadata: Optional[Dict] = None
):
    """
    Send map action from AI to map interface
    
    This is called by AI Assistant when it wants to control the map.
    
    Args:
        session_id: User session ID
        action_type: Type of map action
        params: Action parameters
        metadata: Optional metadata
        
    Example:
        await send_map_action(
            session_id="user123",
            action_type="highlight_asset",
            params={"asset_id": "A-456", "color": "#FF5722"}
        )
    """
    
    action = {
        "type": action_type,
        "params": params,
        "metadata": metadata or {},
        "timestamp": datetime.now().isoformat()
    }
    
    # Add to queue
    queue = map_action_queues[session_id]
    await queue.put(action)
    
    logger.info(f"📥 Map action queued for {session_id}: {action_type}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PRE-DEFINED MAP ACTIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class MapActions:
    """Helper class for common map actions"""
    
    @staticmethod
    async def highlight_asset(
        session_id: str,
        asset_id: str,
        color: str = "#FF5722",
        duration: int = 5000
    ):
        """Highlight an asset on the map"""
        await send_map_action(
            session_id=session_id,
            action_type="highlight_asset",
            params={
                "asset_id": asset_id,
                "color": color,
                "duration": duration,
                "pulse": True
            }
        )
    
    
    @staticmethod
    async def zoom_to_location(
        session_id: str,
        lat: float,
        lng: float,
        zoom: int = 16
    ):
        """Zoom map to specific location"""
        await send_map_action(
            session_id=session_id,
            action_type="zoom_to_location",
            params={
                "lat": lat,
                "lng": lng,
                "zoom": zoom,
                "animate": True
            }
        )
    
    
    @staticmethod
    async def draw_route(
        session_id: str,
        waypoints: List[Dict[str, float]],
        color: str = "#4CAF50",
        label: str = ""
    ):
        """Draw route on map"""
        await send_map_action(
            session_id=session_id,
            action_type="draw_route",
            params={
                "waypoints": waypoints,
                "color": color,
                "label": label,
                "animated": True
            }
        )
    
    
    @staticmethod
    async def show_risk_zone(
        session_id: str,
        center: Dict[str, float],
        radius_meters: float,
        severity: str = "high"
    ):
        """Display risk zone overlay"""
        colors = {
            "critical": "#F44336",
            "high": "#FF9800",
            "medium": "#FFC107",
            "low": "#8BC34A"
        }
        
        await send_map_action(
            session_id=session_id,
            action_type="show_risk_zone",
            params={
                "center": center,
                "radius_meters": radius_meters,
                "color": colors.get(severity, "#FF9800"),
                "opacity": 0.3
            }
        )
    
    
    @staticmethod
    async def filter_assets(
        session_id: str,
        filters: Dict[str, Any]
    ):
        """Apply asset filters to map"""
        await send_map_action(
            session_id=session_id,
            action_type="filter_assets",
            params=filters
        )
    
    
    @staticmethod
    async def show_heatmap(
        session_id: str,
        data_type: str = "degradation",
        intensity: float = 0.7
    ):
        """Display heatmap overlay"""
        await send_map_action(
            session_id=session_id,
            action_type="show_heatmap",
            params={
                "data_type": data_type,
                "intensity": intensity
            }
        )
    
    
    @staticmethod
    async def cluster_view(
        session_id: str,
        cluster_threshold: int = 10
    ):
        """Switch to cluster view"""
        await send_map_action(
            session_id=session_id,
            action_type="cluster_view",
            params={
                "threshold": cluster_threshold,
                "enabled": True
            }
        )
    
    
    @staticmethod  
    async def clear_overlays(session_id: str):
        """Clear all map overlays"""
        await send_map_action(
            session_id=session_id,
            action_type="clear_overlays",
            params={}
        )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAP STATE FEEDBACK (Map → AI)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

from pydantic import BaseModel

class MapStateUpdate(BaseModel):
    """Map state update from frontend"""
    session_id: str
    bounds: Dict[str, float]  # {north, south, east, west}
    center: Dict[str, float]  # {lat, lng}
    zoom: int
    visible_assets: List[str]


@router.post("/state")
async def update_map_state(state: MapStateUpdate):
    """
    Receive map state updates from frontend
    
    AI Assistant can use this to understand what user is looking at
    """
    
    # Store map state (could be cached in Redis)
    logger.info(f"🗺️ Map state updated for {state.session_id}")
    
    return {
        "status": "received",
        "session_id": state.session_id,
        "timestamp": datetime.now().isoformat()
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# EXPORT FOR USE IN AI ASSISTANT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

__all__ = [
    "router",
    "send_map_action",
    "MapActions"
]
