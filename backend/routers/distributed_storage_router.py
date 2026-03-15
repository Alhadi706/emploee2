"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🌐 DISTRIBUTED STORAGE ENGINE - REST API ROUTER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Phase 28: Enterprise Distributed Storage and Backup

Provides REST API endpoints for:
✓ GET /nodes - List all storage nodes
✓ POST /register-node - Register new storage node
✓ POST /enable-node - Enable/disable storage node
✓ GET /status - Get network health status
✓ POST /rebalance - Trigger storage rebalancing
✓ POST /upload - Upload file to distributed storage
✓ GET /download/{file_id} - Download file from distributed storage
✓ POST /heal - Trigger self-healing

Author: Digital Platform Team
Version: 1.0.0
Created: March 7, 2026
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from fastapi import APIRouter, HTTPException, Depends, Query, UploadFile, File, status
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field, validator
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
import io

# Import Distributed Storage Engine
from distributed_storage_engine import (
    get_distributed_storage_engine,
    DeviceInfo,
    StorageNode,
    NodeType,
    NodeStatus,
    DeviceCapability
)

# Configure logging
logger = logging.getLogger(__name__)

# ══════════════════════════════════════════════════════════════════════════════
# ROUTER CONFIGURATION
# ══════════════════════════════════════════════════════════════════════════════

router = APIRouter(
    prefix="/storage",
    tags=["Distributed Storage"],
    responses={
        404: {"description": "Resource not found"},
        500: {"description": "Internal server error"}
    }
)

# ══════════════════════════════════════════════════════════════════════════════
# PYDANTIC MODELS - REQUEST/RESPONSE SCHEMAS
# ══════════════════════════════════════════════════════════════════════════════

# ──────────────────────────────────────────────────────────────────────────────
# Request Models
# ──────────────────────────────────────────────────────────────────────────────

class NodeRegistrationRequest(BaseModel):
    """Request to register new storage node"""
    tenant_id: str = Field(..., description="Tenant identifier")
    user_id: str = Field(..., description="User identifier")
    auto_detect: bool = Field(default=True, description="Auto-detect device specifications")
    device_info: Optional[Dict[str, Any]] = Field(default=None, description="Manual device info")
    
    class Config:
        schema_extra = {
            "example": {
                "tenant_id": "riyadh_gov",
                "user_id": "user_12345",
                "auto_detect": True
            }
        }


class NodeUpdateRequest(BaseModel):
    """Request to update node configuration"""
    node_id: str = Field(..., description="Node identifier")
    status: Optional[str] = Field(None, description="New status")
    enabled: Optional[bool] = Field(None, description="Enable/disable node")
    priority: Optional[int] = Field(None, ge=1, le=10, description="Priority level (1-10)")
    max_storage_gb: Optional[float] = Field(None, ge=0, description="Maximum storage limit in GB")
    
    @validator('status')
    def validate_status(cls, v):
        if v and v not in ['online', 'offline', 'syncing', 'degraded', 'maintenance']:
            raise ValueError(f"Invalid status: {v}")
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "node_id": "riyadh_gov:abc123def456",
                "enabled": True,
                "priority": 8,
                "max_storage_gb": 100
            }
        }


class FileUploadMetadata(BaseModel):
    """Metadata for file upload"""
    filename: str = Field(..., description="Original filename")
    mime_type: Optional[str] = Field(None, description="MIME type")
    tags: Optional[List[str]] = Field(default=[], description="File tags")
    metadata: Optional[Dict[str, Any]] = Field(default={}, description="Additional metadata")


class RebalanceRequest(BaseModel):
    """Request to trigger storage rebalancing"""
    tenant_id: str = Field(..., description="Tenant identifier")
    force: bool = Field(default=False, description="Force rebalancing even if balanced")
    
    class Config:
        schema_extra = {
            "example": {
                "tenant_id": "riyadh_gov",
                "force": False
            }
        }


class HealRequest(BaseModel):
    """Request to trigger self-healing"""
    tenant_id: str = Field(..., description="Tenant identifier")
    
    class Config:
        schema_extra = {
            "example": {
                "tenant_id": "riyadh_gov"
            }
        }


# ──────────────────────────────────────────────────────────────────────────────
# Response Models
# ──────────────────────────────────────────────────────────────────────────────

class DeviceInfoResponse(BaseModel):
    """Device information response"""
    device_id: str
    hostname: str
    os_type: str
    os_version: str
    cpu_count: int
    cpu_freq_mhz: float
    ram_total_gb: float
    ram_available_gb: float
    disk_total_gb: float
    disk_free_gb: float
    network_speed_mbps: float
    ip_address: str
    capability: str


class StorageNodeResponse(BaseModel):
    """Storage node response"""
    node_id: str
    tenant_id: str
    device_info: DeviceInfoResponse
    node_type: str
    status: str
    enabled: bool
    priority: int
    max_storage_gb: float
    current_storage_gb: float
    available_storage_gb: float
    utilization_percent: float
    chunk_count: int
    last_seen: datetime
    registered_at: datetime
    metadata: Dict[str, Any]


class NodesListResponse(BaseModel):
    """List of storage nodes"""
    success: bool
    total_count: int
    online_count: int
    offline_count: int
    storage_nodes_count: int
    nodes: List[StorageNodeResponse]


class NetworkHealthResponse(BaseModel):
    """Network health status"""
    success: bool
    tenant_id: str
    timestamp: datetime
    
    # Node statistics
    total_nodes: int
    online_nodes: int
    offline_nodes: int
    storage_nodes: int
    enabled_nodes: int
    
    # Storage capacity
    total_capacity_gb: float
    used_storage_gb: float
    available_storage_gb: float
    utilization_percent: float
    
    # Chunk distribution
    total_chunks: int
    avg_chunks_per_node: float
    
    # Health indicators
    avg_response_time_ms: Optional[float]
    errors_24h: int


class FileUploadResponse(BaseModel):
    """File upload response"""
    success: bool
    message: str
    file_id: str
    filename: str
    file_size: int
    chunks_created: int
    parity_chunks: int
    total_chunks: int
    replicas_per_chunk: int
    uploaded_at: datetime


class FileDownloadInfo(BaseModel):
    """File download information"""
    file_id: str
    filename: str
    file_size: int
    mime_type: Optional[str]
    created_at: datetime


class RebalanceResponse(BaseModel):
    """Rebalancing operation response"""
    success: bool
    message: str
    status: str
    nodes_rebalanced: int
    chunks_moved: int
    started_at: datetime
    completed_at: datetime


class HealResponse(BaseModel):
    """Healing operation response"""
    success: bool
    message: str
    chunks_checked: int
    chunks_rebuilt: int
    chunks_redistributed: int
    nodes_rebalanced: int
    errors: List[str]


# ══════════════════════════════════════════════════════════════════════════════
# UTILITY FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════════

def format_device_info(device_info: DeviceInfo) -> DeviceInfoResponse:
    """Format device info for API response"""
    return DeviceInfoResponse(
        device_id=device_info.device_id,
        hostname=device_info.hostname,
        os_type=device_info.os_type,
        os_version=device_info.os_version,
        cpu_count=device_info.cpu_count,
        cpu_freq_mhz=device_info.cpu_freq_mhz,
        ram_total_gb=device_info.ram_total_gb,
        ram_available_gb=device_info.ram_available_gb,
        disk_total_gb=device_info.disk_total_gb,
        disk_free_gb=device_info.disk_free_gb,
        network_speed_mbps=device_info.network_speed_mbps,
        ip_address=device_info.ip_address,
        capability=device_info.capability.value
    )


def format_storage_node(node: StorageNode) -> StorageNodeResponse:
    """Format storage node for API response"""
    return StorageNodeResponse(
        node_id=node.node_id,
        tenant_id=node.tenant_id,
        device_info=format_device_info(node.device_info),
        node_type=node.node_type.value,
        status=node.status.value,
        enabled=node.enabled,
        priority=node.priority,
        max_storage_gb=node.max_storage_gb,
        current_storage_gb=node.current_storage_gb,
        available_storage_gb=node.available_storage_gb(),
        utilization_percent=node.utilization_percent(),
        chunk_count=node.chunk_count,
        last_seen=node.last_seen,
        registered_at=node.registered_at,
        metadata=node.metadata
    )


# ══════════════════════════════════════════════════════════════════════════════
# API ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

# ──────────────────────────────────────────────────────────────────────────────
# ENDPOINT 1: GET /nodes - List Storage Nodes
# ──────────────────────────────────────────────────────────────────────────────

@router.get(
    "/nodes",
    response_model=NodesListResponse,
    status_code=status.HTTP_200_OK,
    summary="List Storage Nodes",
    description="""
    Retrieve all storage nodes for a tenant with optional filtering.
    
    **Filters:**
    - node_type: Filter by node type (storage_node, observer_node, client_node)
    - status: Filter by status (online, offline, syncing, degraded, maintenance)
    - enabled: Filter by enabled status
    
    **Returns:**
    - Complete list of storage nodes with device specs and statistics
    - Network summary statistics
    """
)
async def get_nodes(
    tenant_id: str = Query(..., description="Tenant identifier"),
    node_type: Optional[str] = Query(None, description="Filter by node type"),
    status: Optional[str] = Query(None, description="Filter by status"),
    enabled: Optional[bool] = Query(None, description="Filter by enabled status")
) -> NodesListResponse:
    """
    List all storage nodes for tenant
    
    Args:
        tenant_id: Tenant identifier
        node_type: Optional node type filter
        status: Optional status filter
        enabled: Optional enabled filter
        
    Returns:
        List of storage nodes with statistics
    """
    try:
        logger.info(f"Listing nodes for tenant {tenant_id}")
        
        # Get engine
        engine = get_distributed_storage_engine()
        if not engine:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Distributed Storage Engine not initialized"
            )
        
        # Convert filters to enums
        node_type_enum = NodeType(node_type) if node_type else None
        status_enum = NodeStatus(status) if status else None
        
        # Get nodes
        nodes = await engine.get_tenant_nodes(
            tenant_id=tenant_id,
            node_type=node_type_enum,
            status=status_enum
        )
        
        # Apply enabled filter
        if enabled is not None:
            nodes = [n for n in nodes if n.enabled == enabled]
        
        # Format response
        formatted_nodes = [format_storage_node(node) for node in nodes]
        
        # Calculate statistics
        online_count = len([n for n in nodes if n.status == NodeStatus.ONLINE])
        offline_count = len([n for n in nodes if n.status == NodeStatus.OFFLINE])
        storage_count = len([n for n in nodes if n.node_type == NodeType.STORAGE_NODE])
        
        response = NodesListResponse(
            success=True,
            total_count=len(formatted_nodes),
            online_count=online_count,
            offline_count=offline_count,
            storage_nodes_count=storage_count,
            nodes=formatted_nodes
        )
        
        logger.info(f"Retrieved {len(formatted_nodes)} nodes for tenant {tenant_id}")
        return response
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid parameter: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Error listing nodes: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list nodes: {str(e)}"
        )


# ──────────────────────────────────────────────────────────────────────────────
# ENDPOINT 2: POST /register-node - Register Storage Node
# ──────────────────────────────────────────────────────────────────────────────

@router.post(
    "/register-node",
    response_model=StorageNodeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register Storage Node",
    description="""
    Register a new storage node in the distributed network.
    
    **Auto-Detection:**
    - Automatically detects device specifications (CPU, RAM, Disk, Network)
    - Classifies device capability (weak, normal, high)
    - Determines appropriate node type
    - Calculates optimal storage allocation
    
    **Node Types:**
    - Storage Node: Actively stores data chunks
    - Observer Node: Monitors network health
    - Client Node: Limited participation
    
    **Returns:**
    - Registered node with assigned type and storage limits
    """
)
async def register_node(
    request: NodeRegistrationRequest
) -> StorageNodeResponse:
    """
    Register new storage node
    
    Args:
        request: Node registration request
        
    Returns:
        Registered storage node
    """
    try:
        logger.info(f"Registering node for tenant {request.tenant_id}, user {request.user_id}")
        
        # Get engine
        engine = get_distributed_storage_engine()
        if not engine:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Distributed Storage Engine not initialized"
            )
        
        # Register node
        device_info = None
        if not request.auto_detect and request.device_info:
            # Manual device info (TODO: parse from request)
            pass
        
        node = await engine.register_node(
            tenant_id=request.tenant_id,
            user_id=request.user_id,
            device_info=device_info
        )
        
        response = format_storage_node(node)
        
        logger.info(f"Node registered: {node.node_id} - Type: {node.node_type.value}")
        return response
        
    except Exception as e:
        logger.error(f"Error registering node: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to register node: {str(e)}"
        )


# ──────────────────────────────────────────────────────────────────────────────
# ENDPOINT 3: POST /enable-node - Enable/Disable Node
# ──────────────────────────────────────────────────────────────────────────────

@router.post(
    "/enable-node",
    response_model=StorageNodeResponse,
    status_code=status.HTTP_200_OK,
    summary="Update Node Configuration",
    description="""
    Update storage node configuration.
    
    **Configurable Parameters:**
    - enabled: Enable/disable node for storage
    - priority: Set node priority (1-10, higher = more preferred)
    - max_storage_gb: Set maximum storage allocation
    - status: Change node status
    
    **Administrator Control:**
    - Allows administrators to manage storage participation
    - Control storage distribution priorities
    - Set per-device storage limits
    
    **Returns:**
    - Updated node configuration
    """
)
async def enable_node(
    request: NodeUpdateRequest
) -> StorageNodeResponse:
    """
    Update node configuration
    
    Args:
        request: Node update request
        
    Returns:
        Updated storage node
    """
    try:
        logger.info(f"Updating node {request.node_id}")
        
        # Get engine
        engine = get_distributed_storage_engine()
        if not engine:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Distributed Storage Engine not initialized"
            )
        
        # Convert status to enum
        status_enum = NodeStatus(request.status) if request.status else None
        
        # Update node
        node = await engine.update_node_status(
            node_id=request.node_id,
            status=status_enum,
            enabled=request.enabled,
            priority=request.priority,
            max_storage_gb=request.max_storage_gb
        )
        
        response = format_storage_node(node)
        
        logger.info(f"Node updated: {node.node_id}")
        return response
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Node not found: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Error updating node: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update node: {str(e)}"
        )


# ──────────────────────────────────────────────────────────────────────────────
# ENDPOINT 4: GET /status - Network Health Status
# ──────────────────────────────────────────────────────────────────────────────

@router.get(
    "/status",
    response_model=NetworkHealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Network Health Status",
    description="""
    Retrieve comprehensive health status of distributed storage network.
    
    **Metrics Included:**
    - Node statistics (total, online, offline, by type)
    - Storage capacity (total, used, available, utilization)
    - Chunk distribution statistics
    - Performance indicators
    - Recent error counts
    
    **Use Cases:**
    - Monitor network health
    - Capacity planning
    - Performance monitoring
    - Alert triggering
    """
)
async def get_status(
    tenant_id: str = Query(..., description="Tenant identifier")
) -> NetworkHealthResponse:
    """
    Get network health status
    
    Args:
        tenant_id: Tenant identifier
        
    Returns:
        Network health metrics
    """
    try:
        logger.info(f"Getting network status for tenant {tenant_id}")
        
        # Get engine
        engine = get_distributed_storage_engine()
        if not engine:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Distributed Storage Engine not initialized"
            )
        
        # Get all nodes
        nodes = await engine.get_tenant_nodes(tenant_id=tenant_id)
        
        # Calculate statistics
        total_nodes = len(nodes)
        online_nodes = len([n for n in nodes if n.status == NodeStatus.ONLINE])
        offline_nodes = len([n for n in nodes if n.status == NodeStatus.OFFLINE])
        storage_nodes = len([n for n in nodes if n.node_type == NodeType.STORAGE_NODE])
        enabled_nodes = len([n for n in nodes if n.enabled])
        
        total_capacity = sum(n.max_storage_gb for n in nodes)
        used_storage = sum(n.current_storage_gb for n in nodes)
        available_storage = total_capacity - used_storage
        utilization = (used_storage / total_capacity * 100) if total_capacity > 0 else 0
        
        total_chunks = sum(n.chunk_count for n in nodes)
        avg_chunks = (total_chunks / len(nodes)) if nodes else 0
        
        # Get error count (simplified)
        errors_24h = 0
        
        response = NetworkHealthResponse(
            success=True,
            tenant_id=tenant_id,
            timestamp=datetime.now(),
            total_nodes=total_nodes,
            online_nodes=online_nodes,
            offline_nodes=offline_nodes,
            storage_nodes=storage_nodes,
            enabled_nodes=enabled_nodes,
            total_capacity_gb=round(total_capacity, 2),
            used_storage_gb=round(used_storage, 2),
            available_storage_gb=round(available_storage, 2),
            utilization_percent=round(utilization, 2),
            total_chunks=total_chunks,
            avg_chunks_per_node=round(avg_chunks, 2),
            avg_response_time_ms=None,
            errors_24h=errors_24h
        )
        
        logger.info(f"Network status: {online_nodes}/{total_nodes} nodes online, {utilization:.1f}% utilized")
        return response
        
    except Exception as e:
        logger.error(f"Error getting network status: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get network status: {str(e)}"
        )


# ──────────────────────────────────────────────────────────────────────────────
# ENDPOINT 5: POST /rebalance - Trigger Storage Rebalancing
# ──────────────────────────────────────────────────────────────────────────────

@router.post(
    "/rebalance",
    response_model=RebalanceResponse,
    status_code=status.HTTP_200_OK,
    summary="Trigger Storage Rebalancing",
    description="""
    Trigger storage rebalancing across network nodes.
    
    **Rebalancing Process:**
    - Identifies overloaded and underutilized nodes
    - Moves chunks from overloaded to underutilized nodes
    - Maintains minimum replica requirements
    - Optimizes storage distribution
    
    **Automatic Triggers:**
    - Utilization imbalance > 20%
    - New nodes join network
    - Nodes leave network
    
    **Returns:**
    - Rebalancing results with chunks moved
    """
)
async def rebalance_storage(
    request: RebalanceRequest
) -> RebalanceResponse:
    """
    Trigger storage rebalancing
    
    Args:
        request: Rebalance request
        
    Returns:
        Rebalancing results
    """
    try:
        logger.info(f"Starting storage rebalancing for tenant {request.tenant_id}")
        
        started_at = datetime.now()
        
        # Get engine
        engine = get_distributed_storage_engine()
        if not engine:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Distributed Storage Engine not initialized"
            )
        
        # Trigger rebalancing
        result = await engine.rebalance_storage(tenant_id=request.tenant_id)
        
        completed_at = datetime.now()
        
        response = RebalanceResponse(
            success=True,
            message=f"Rebalancing {result.get('status', 'completed')}",
            status=result.get('status', 'completed'),
            nodes_rebalanced=result.get('nodes_rebalanced', 0),
            chunks_moved=result.get('chunks_moved', 0),
            started_at=started_at,
            completed_at=completed_at
        )
        
        logger.info(f"Rebalancing completed: {response.chunks_moved} chunks moved")
        return response
        
    except Exception as e:
        logger.error(f"Error rebalancing storage: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to rebalance storage: {str(e)}"
        )


# ──────────────────────────────────────────────────────────────────────────────
# ENDPOINT 6: POST /upload - Upload File
# ──────────────────────────────────────────────────────────────────────────────

@router.post(
    "/upload",
    response_model=FileUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload File to Distributed Storage",
    description="""
    Upload file to distributed storage network.
    
    **Distribution Process:**
    1. Split file into 4MB chunks
    2. Generate parity chunks for redundancy
    3. Encrypt each chunk with AES-256
    4. Distribute chunks across storage nodes
    5. Maintain minimum 3 replicas per chunk
    
    **Features:**
    - Automatic chunking and encryption
    - Erasure coding for redundancy
    - Intelligent chunk placement
    - Multi-replica for fault tolerance
    
    **Returns:**
    - File ID for retrieval
    - Distribution statistics
    """
)
async def upload_file(
    tenant_id: str = Query(..., description="Tenant identifier"),
    file: UploadFile = File(..., description="File to upload"),
    metadata: Optional[str] = Query(None, description="JSON metadata")
) -> FileUploadResponse:
    """
    Upload file to distributed storage
    
    Args:
        tenant_id: Tenant identifier
        file: File to upload
        metadata: Optional JSON metadata
        
    Returns:
        Upload result with file ID
    """
    try:
        logger.info(f"Uploading file {file.filename} for tenant {tenant_id}")
        
        # Get engine
        engine = get_distributed_storage_engine()
        if not engine:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Distributed Storage Engine not initialized"
            )
        
        # Read file data
        file_data = await file.read()
        
        # Parse metadata
        import json
        file_metadata = json.loads(metadata) if metadata else {}
        file_metadata['mime_type'] = file.content_type
        
        # Distribute file
        distributed_file = await engine.distribute_file(
            tenant_id=tenant_id,
            filename=file.filename,
            file_data=file_data,
            metadata=file_metadata
        )
        
        response = FileUploadResponse(
            success=True,
            message=f"File uploaded and distributed successfully",
            file_id=distributed_file.file_id,
            filename=distributed_file.original_filename,
            file_size=distributed_file.file_size,
            chunks_created=distributed_file.chunk_count,
            parity_chunks=distributed_file.parity_count,
            total_chunks=distributed_file.total_chunks,
            replicas_per_chunk=3,  # MIN_REPLICAS
            uploaded_at=distributed_file.created_at
        )
        
        logger.info(f"File uploaded: {distributed_file.file_id} ({distributed_file.total_chunks} chunks)")
        return response
        
    except Exception as e:
        logger.error(f"Error uploading file: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload file: {str(e)}"
        )


# ──────────────────────────────────────────────────────────────────────────────
# ENDPOINT 7: GET /download/{file_id} - Download File
# ──────────────────────────────────────────────────────────────────────────────

@router.get(
    "/download/{file_id}",
    status_code=status.HTTP_200_OK,
    summary="Download File from Distributed Storage",
    description="""
    Download file from distributed storage network.
    
    **Retrieval Process:**
    1. Fetch all chunks for file
    2. Verify chunk integrity (SHA-256)
    3. Reconstruct from parity if chunks missing
    4. Decrypt chunks with stored key
    5. Reassemble original file
    
    **Features:**
    - Automatic chunk reconstruction
    - Integrity verification
    - Decryption and reassembly
    - Streaming response
    
    **Returns:**
    - Original file content
    """
)
async def download_file(
    file_id: str,
    tenant_id: str = Query(..., description="Tenant identifier")
):
    """
    Download file from distributed storage
    
    Args:
        file_id: File identifier
        tenant_id: Tenant identifier
        
    Returns:
        File content as streaming response
    """
    try:
        logger.info(f"Downloading file {file_id} for tenant {tenant_id}")
        
        # Get engine
        engine = get_distributed_storage_engine()
        if not engine:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Distributed Storage Engine not initialized"
            )
        
        # Retrieve file
        file_data = await engine.retrieve_file(file_id=file_id, tenant_id=tenant_id)
        
        # Get file metadata
        file_metadata = await engine._get_distributed_file(file_id, tenant_id)
        if not file_metadata:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File {file_id} not found"
            )
        
        logger.info(f"File downloaded: {file_id} ({len(file_data)} bytes)")
        
        # Return as streaming response
        return StreamingResponse(
            io.BytesIO(file_data),
            media_type=file_metadata.metadata.get('mime_type', 'application/octet-stream'),
            headers={
                'Content-Disposition': f'attachment; filename="{file_metadata.original_filename}"'
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error downloading file: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to download file: {str(e)}"
        )


# ──────────────────────────────────────────────────────────────────────────────
# ENDPOINT 8: POST /heal - Trigger Self-Healing
# ──────────────────────────────────────────────────────────────────────────────

@router.post(
    "/heal",
    response_model=HealResponse,
    status_code=status.HTTP_200_OK,
    summary="Trigger Self-Healing",
    description="""
    Trigger self-healing process for storage network.
    
    **Healing Actions:**
    - Detect missing chunks
    - Rebuild from parity data
    - Verify chunk integrity
    - Redistribute chunks automatically
    - Rebalance if needed
    
    **Automatic Triggers:**
    - Chunk verification failures
    - Node offline detection
    - Replica count below minimum
    
    **Returns:**
    - Healing results with actions taken
    """
)
async def heal_storage(
    request: HealRequest
) -> HealResponse:
    """
    Trigger self-healing
    
    Args:
        request: Heal request
        
    Returns:
        Healing results
    """
    try:
        logger.info(f"Starting self-healing for tenant {request.tenant_id}")
        
        # Get engine
        engine = get_distributed_storage_engine()
        if not engine:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Distributed Storage Engine not initialized"
            )
        
        # Trigger healing
        result = await engine.heal_storage_network(tenant_id=request.tenant_id)
        
        response = HealResponse(
            success=True,
            message="Self-healing completed successfully",
            chunks_checked=result.get('chunks_checked', 0),
            chunks_rebuilt=result.get('chunks_rebuilt', 0),
            chunks_redistributed=result.get('chunks_redistributed', 0),
            nodes_rebalanced=result.get('nodes_rebalanced', 0),
            errors=result.get('errors', [])
        )
        
        logger.info(f"Healing completed: {response.chunks_rebuilt} chunks rebuilt")
        return response
        
    except Exception as e:
        logger.error(f"Error healing storage: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to heal storage: {str(e)}"
        )


# ══════════════════════════════════════════════════════════════════════════════
# HEALTH CHECK
# ══════════════════════════════════════════════════════════════════════════════

@router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    summary="Health Check",
    description="Check Distributed Storage Engine health status"
)
async def health_check():
    """
    Check engine health and readiness
    
    Returns:
        Health status with engine availability
    """
    try:
        engine = get_distributed_storage_engine()
        
        return {
            "status": "healthy" if engine else "unavailable",
            "service": "Distributed Storage Engine",
            "timestamp": datetime.now(),
            "version": "1.0.0"
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "service": "Distributed Storage Engine",
            "error": str(e),
            "timestamp": datetime.now()
        }


# ══════════════════════════════════════════════════════════════════════════════
# EXPORT
# ══════════════════════════════════════════════════════════════════════════════

__all__ = ["router"]
