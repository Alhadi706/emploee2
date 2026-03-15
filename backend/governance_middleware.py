"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🛡️ GOVERNANCE MIDDLEWARE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Automatic audit logging middleware for all FastAPI requests
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import time
import json
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from governance import (
    log_action, 
    ActionType, 
    extract_user_id_from_request,
    get_client_ip,
    get_user_role
)
import logging

logger = logging.getLogger(__name__)


class AuditMiddleware(BaseHTTPMiddleware):
    """Middleware to automatically log all requests for audit purposes"""
    
    # Endpoints that should always be logged
    ALWAYS_LOG = [
        "/gis/upload",
        "/projects",
        "/ai/query",
        "/governance/",
        "/admin/"
    ]
    
    # Methods that indicate write operations
    WRITE_METHODS = ["POST", "PUT", "PATCH", "DELETE"]
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.time()
        
        # Extract user information
        user_id = extract_user_id_from_request(request)
        ip_address = get_client_ip(request)
        
        # Determine if we should log this request
        should_log = self._should_log(request)
        
        # Get user role if we're logging
        user_role = None
        if should_log:
            try:
                from db import get_pool
                pool = get_pool()
                user_role = await get_user_role(pool, user_id)
            except Exception as e:
                logger.warning(f"⚠️ Could not fetch user role: {e}")
        
        # Process the request
        try:
            response = await call_next(request)
            status_code = response.status_code
        except Exception as e:
            status_code = 500
            logger.error(f"❌ Request failed: {e}")
            raise
        finally:
            # Calculate duration
            duration_ms = int((time.time() - start_time) * 1000)
            
            # Log if necessary
            if should_log:
                await self._log_request(
                    request=request,
                    user_id=user_id,
                    user_role=user_role,
                    status_code=status_code,
                    ip_address=ip_address,
                    duration_ms=duration_ms
                )
        
        return response
    
    def _should_log(self, request: Request) -> bool:
        """Determine if this request should be logged"""
        path = request.url.path
        method = request.method
        
        # Always log write operations
        if method in self.WRITE_METHODS:
            return True
        
        # Always log specific endpoints
        for pattern in self.ALWAYS_LOG:
            if pattern in path:
                return True
        
        # Don't log health checks or static files
        if path in ["/", "/health", "/docs", "/openapi.json", "/redoc"]:
            return False
        
        # Log AI queries
        if "/ai/" in path:
            return True
        
        return False
    
    async def _log_request(
        self,
        request: Request,
        user_id: str,
        user_role,
        status_code: int,
        ip_address: str,
        duration_ms: int
    ):
        """Log the request to audit log"""
        try:
            from db import get_pool
            pool = get_pool()
            
            # Determine action type
            if "/ai/" in request.url.path:
                action_type = ActionType.AI_QUERY
            elif request.method in self.WRITE_METHODS:
                if request.method == "DELETE":
                    action_type = ActionType.DELETE
                else:
                    action_type = ActionType.WRITE
            else:
                action_type = ActionType.READ
            
            # Extract request body (for write operations only)
            request_body = None
            if request.method in self.WRITE_METHODS and hasattr(request.state, 'body_bytes'):
                try:
                    body_str = request.state.body_bytes.decode('utf-8')
                    request_body = json.loads(body_str) if body_str else None
                except:
                    pass
            
            # Log the action
            await log_action(
                pool=pool,
                user_id=user_id,
                user_role=user_role,
                action_type=action_type,
                endpoint=request.url.path,
                method=request.method,
                request_body=request_body,
                response_status=status_code,
                ip_address=ip_address,
                duration_ms=duration_ms,
                metadata={
                    "query_params": dict(request.query_params),
                    "user_agent": request.headers.get("user-agent", "unknown")
                }
            )
        except Exception as e:
            # Never fail the request due to logging errors
            logger.error(f"❌ Failed to log request: {e}")


async def save_request_body(request: Request, call_next):
    """Middleware to save request body for logging"""
    # Read and save body
    body_bytes = await request.body()
    request.state.body_bytes = body_bytes
    
    # Create a new receive function that returns the saved body
    async def receive():
        return {"type": "http.request", "body": body_bytes}
    
    request._receive = receive
    
    response = await call_next(request)
    return response
