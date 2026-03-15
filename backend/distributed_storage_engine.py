"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🌐 DISTRIBUTED STORAGE ENGINE - DECENTRALIZED BACKUP NETWORK
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Phase 28: Enterprise Distributed Storage and Backup

Creates a decentralized backup network across organization devices with:
✓ Automatic device discovery and registration
✓ Intelligent chunk distribution based on device capability
✓ Erasure coding with dynamic redundancy
✓ Self-healing storage with automatic rebalancing
✓ Per-tenant isolated storage networks
✓ Administrator control and monitoring
✓ AES-256 encryption with SHA-256 integrity verification
✓ Background sync agent for silent operation

Architecture:
    - Storage Nodes: High-capacity devices storing data chunks
    - Observer Nodes: Monitor network health, don't store data
    - Client Nodes: Low-capacity devices, minimal participation
    
Author: Digital Platform Team
Version: 1.0.0
Created: March 7, 2026
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import asyncpg
import hashlib
import logging
import psutil
import platform
import socket
import uuid
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import padding
import os
import numpy as np

# Configure logging
logger = logging.getLogger(__name__)

# ══════════════════════════════════════════════════════════════════════════════
# ENUMS AND CONSTANTS
# ══════════════════════════════════════════════════════════════════════════════

class NodeType(Enum):
    """Node classification types"""
    STORAGE_NODE = "storage_node"      # High-capacity, actively stores chunks
    OBSERVER_NODE = "observer_node"    # Monitors health, no storage
    CLIENT_NODE = "client_node"        # Low-capacity, minimal participation


class NodeStatus(Enum):
    """Node operational status"""
    ONLINE = "online"
    OFFLINE = "offline"
    SYNCING = "syncing"
    DEGRADED = "degraded"
    MAINTENANCE = "maintenance"


class DeviceCapability(Enum):
    """Device capability classification"""
    WEAK = "weak"           # CPU < 2 cores, RAM < 4GB, Disk < 50GB
    NORMAL = "normal"       # CPU 2-4 cores, RAM 4-16GB, Disk 50-500GB
    HIGH = "high"           # CPU > 4 cores, RAM > 16GB, Disk > 500GB


class ChunkStatus(Enum):
    """Chunk replication status"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    MISSING = "missing"
    REBUILDING = "rebuilding"


# Constants
CHUNK_SIZE = 4 * 1024 * 1024  # 4MB chunks
MIN_REPLICAS = 3
MAX_REPLICAS = 10
PARITY_RATIO = 0.3  # 30% parity chunks
SYNC_INTERVAL = 300  # 5 minutes
HEALTH_CHECK_INTERVAL = 60  # 1 minute
REBALANCE_THRESHOLD = 0.2  # 20% imbalance triggers rebalancing


# ══════════════════════════════════════════════════════════════════════════════
# DATA CLASSES
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class DeviceInfo:
    """Device hardware and network information"""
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
    capability: DeviceCapability
    
    @classmethod
    def detect_current_device(cls) -> 'DeviceInfo':
        """Detect current device specifications"""
        # CPU info
        cpu_count = psutil.cpu_count(logical=False) or 1
        cpu_freq = psutil.cpu_freq()
        cpu_freq_mhz = cpu_freq.current if cpu_freq else 0
        
        # RAM info
        ram = psutil.virtual_memory()
        ram_total_gb = ram.total / (1024**3)
        ram_available_gb = ram.available / (1024**3)
        
        # Disk info
        disk = psutil.disk_usage('/')
        disk_total_gb = disk.total / (1024**3)
        disk_free_gb = disk.free / (1024**3)
        
        # Network info (estimated)
        network_speed_mbps = cls._estimate_network_speed()
        
        # OS info
        os_type = platform.system()
        os_version = platform.release()
        hostname = socket.gethostname()
        ip_address = socket.gethostbyname(hostname)
        
        # Generate device ID
        device_id = cls._generate_device_id(hostname, ip_address)
        
        # Classify capability
        capability = cls._classify_capability(cpu_count, ram_total_gb, disk_total_gb)
        
        return cls(
            device_id=device_id,
            hostname=hostname,
            os_type=os_type,
            os_version=os_version,
            cpu_count=cpu_count,
            cpu_freq_mhz=cpu_freq_mhz,
            ram_total_gb=ram_total_gb,
            ram_available_gb=ram_available_gb,
            disk_total_gb=disk_total_gb,
            disk_free_gb=disk_free_gb,
            network_speed_mbps=network_speed_mbps,
            ip_address=ip_address,
            capability=capability
        )
    
    @staticmethod
    def _estimate_network_speed() -> float:
        """Estimate network speed (simplified)"""
        # In production, measure actual speed
        return 100.0  # Default 100 Mbps
    
    @staticmethod
    def _generate_device_id(hostname: str, ip: str) -> str:
        """Generate unique device ID"""
        unique_str = f"{hostname}:{ip}:{uuid.getnode()}"
        return hashlib.sha256(unique_str.encode()).hexdigest()[:16]
    
    @staticmethod
    def _classify_capability(cpu: int, ram_gb: float, disk_gb: float) -> DeviceCapability:
        """Classify device capability"""
        if cpu < 2 or ram_gb < 4 or disk_gb < 50:
            return DeviceCapability.WEAK
        elif cpu <= 4 or ram_gb <= 16 or disk_gb <= 500:
            return DeviceCapability.NORMAL
        else:
            return DeviceCapability.HIGH


@dataclass
class StorageNode:
    """Distributed storage node"""
    node_id: str
    tenant_id: str
    device_info: DeviceInfo
    node_type: NodeType
    status: NodeStatus
    enabled: bool
    priority: int  # 1-10, higher = higher priority
    max_storage_gb: float
    current_storage_gb: float
    chunk_count: int
    last_seen: datetime
    registered_at: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def available_storage_gb(self) -> float:
        """Calculate available storage"""
        return max(0, self.max_storage_gb - self.current_storage_gb)
    
    def utilization_percent(self) -> float:
        """Calculate storage utilization percentage"""
        if self.max_storage_gb <= 0:
            return 0
        return (self.current_storage_gb / self.max_storage_gb) * 100
    
    def can_store_chunk(self, chunk_size_mb: float) -> bool:
        """Check if node can store additional chunk"""
        chunk_size_gb = chunk_size_mb / 1024
        return (self.enabled and 
                self.status == NodeStatus.ONLINE and
                self.node_type == NodeType.STORAGE_NODE and
                self.available_storage_gb() >= chunk_size_gb)


@dataclass
class FileChunk:
    """File chunk with metadata"""
    chunk_id: str
    file_id: str
    tenant_id: str
    chunk_index: int
    chunk_size: int
    is_parity: bool
    encrypted_data: bytes
    hash_sha256: str
    stored_on_nodes: List[str] = field(default_factory=list)
    status: ChunkStatus = ChunkStatus.HEALTHY
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class DistributedFile:
    """Distributed file metadata"""
    file_id: str
    tenant_id: str
    original_filename: str
    file_size: int
    chunk_count: int
    parity_count: int
    total_chunks: int
    encryption_key: bytes
    metadata: Dict[str, Any]
    created_at: datetime
    updated_at: datetime


# ══════════════════════════════════════════════════════════════════════════════
# ERASURE CODING ENGINE
# ══════════════════════════════════════════════════════════════════════════════

class ErasureCodingEngine:
    """Implements erasure coding for data redundancy"""
    
    def __init__(self, data_chunks: int, parity_chunks: int):
        """
        Initialize erasure coding
        
        Args:
            data_chunks: Number of data chunks (k)
            parity_chunks: Number of parity chunks (m)
        """
        self.k = data_chunks
        self.m = parity_chunks
        self.n = data_chunks + parity_chunks
    
    def encode(self, data_chunks: List[bytes]) -> List[bytes]:
        """
        Encode data chunks with parity
        
        Args:
            data_chunks: List of data chunk bytes
            
        Returns:
            List of all chunks (data + parity)
        """
        if len(data_chunks) != self.k:
            raise ValueError(f"Expected {self.k} data chunks, got {len(data_chunks)}")
        
        # Simple XOR-based parity (in production, use Reed-Solomon)
        all_chunks = list(data_chunks)
        
        for i in range(self.m):
            # Generate parity by XORing data chunks
            parity = self._generate_parity(data_chunks, i)
            all_chunks.append(parity)
        
        return all_chunks
    
    def decode(self, available_chunks: List[Tuple[int, bytes]]) -> List[bytes]:
        """
        Decode data from available chunks
        
        Args:
            available_chunks: List of (index, data) tuples
            
        Returns:
            Reconstructed data chunks
        """
        if len(available_chunks) < self.k:
            raise ValueError(f"Need at least {self.k} chunks to decode, got {len(available_chunks)}")
        
        # Separate data and parity chunks
        data_indices = [idx for idx, _ in available_chunks if idx < self.k]
        
        if len(data_indices) >= self.k:
            # All data chunks available, no reconstruction needed
            return [data for idx, data in sorted(available_chunks)[:self.k]]
        
        # Reconstruct missing data chunks from parity
        return self._reconstruct_data(available_chunks)
    
    def _generate_parity(self, data_chunks: List[bytes], parity_index: int) -> bytes:
        """Generate parity chunk using XOR"""
        chunk_size = len(data_chunks[0])
        parity = bytearray(chunk_size)
        
        for chunk in data_chunks:
            for i in range(chunk_size):
                parity[i] ^= chunk[i]
        
        return bytes(parity)
    
    def _reconstruct_data(self, available_chunks: List[Tuple[int, bytes]]) -> List[bytes]:
        """Reconstruct missing data chunks"""
        # Simplified reconstruction (in production, use proper Reed-Solomon decoding)
        chunk_size = len(available_chunks[0][1])
        
        missing_indices = set(range(self.k)) - {idx for idx, _ in available_chunks if idx < self.k}
        reconstructed = {}
        
        for missing_idx in missing_indices:
            # XOR all available chunks to reconstruct
            reconstructed_chunk = bytearray(chunk_size)
            for idx, chunk in available_chunks:
                if idx >= self.k:  # Use parity chunks
                    for i in range(chunk_size):
                        reconstructed_chunk[i] ^= chunk[i]
            reconstructed[missing_idx] = bytes(reconstructed_chunk)
        
        # Combine available and reconstructed
        all_data = {}
        for idx, chunk in available_chunks:
            if idx < self.k:
                all_data[idx] = chunk
        all_data.update(reconstructed)
        
        return [all_data[i] for i in range(self.k)]


# ══════════════════════════════════════════════════════════════════════════════
# ENCRYPTION ENGINE
# ══════════════════════════════════════════════════════════════════════════════

class EncryptionEngine:
    """AES-256 encryption with SHA-256 integrity verification"""
    
    @staticmethod
    def generate_key() -> bytes:
        """Generate 256-bit encryption key"""
        return os.urandom(32)
    
    @staticmethod
    def encrypt_chunk(data: bytes, key: bytes) -> bytes:
        """
        Encrypt chunk with AES-256-CBC
        
        Args:
            data: Plaintext data
            key: 256-bit encryption key
            
        Returns:
            IV + encrypted data
        """
        # Generate random IV
        iv = os.urandom(16)
        
        # Pad data to block size
        padder = padding.PKCS7(128).padder()
        padded_data = padder.update(data) + padder.finalize()
        
        # Encrypt
        cipher = Cipher(
            algorithms.AES(key),
            modes.CBC(iv),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()
        encrypted = encryptor.update(padded_data) + encryptor.finalize()
        
        # Return IV + ciphertext
        return iv + encrypted
    
    @staticmethod
    def decrypt_chunk(encrypted_data: bytes, key: bytes) -> bytes:
        """
        Decrypt chunk
        
        Args:
            encrypted_data: IV + ciphertext
            key: 256-bit encryption key
            
        Returns:
            Plaintext data
        """
        # Extract IV and ciphertext
        iv = encrypted_data[:16]
        ciphertext = encrypted_data[16:]
        
        # Decrypt
        cipher = Cipher(
            algorithms.AES(key),
            modes.CBC(iv),
            backend=default_backend()
        )
        decryptor = cipher.decryptor()
        padded_data = decryptor.update(ciphertext) + decryptor.finalize()
        
        # Unpad
        unpadder = padding.PKCS7(128).unpadder()
        data = unpadder.update(padded_data) + unpadder.finalize()
        
        return data
    
    @staticmethod
    def compute_hash(data: bytes) -> str:
        """Compute SHA-256 hash"""
        return hashlib.sha256(data).hexdigest()
    
    @staticmethod
    def verify_hash(data: bytes, expected_hash: str) -> bool:
        """Verify data integrity"""
        actual_hash = EncryptionEngine.compute_hash(data)
        return actual_hash == expected_hash


# ══════════════════════════════════════════════════════════════════════════════
# DISTRIBUTED STORAGE ENGINE
# ══════════════════════════════════════════════════════════════════════════════

class DistributedStorageEngine:
    """Main distributed storage engine"""
    
    def __init__(self, db_pool: asyncpg.Pool):
        """
        Initialize distributed storage engine
        
        Args:
            db_pool: Database connection pool
        """
        self.db_pool = db_pool
        self.encryption_engine = EncryptionEngine()
        self.active_nodes: Dict[str, StorageNode] = {}
        self.chunk_locations: Dict[str, List[str]] = {}  # chunk_id -> [node_ids]
        self._sync_task: Optional[asyncio.Task] = None
        self._health_check_task: Optional[asyncio.Task] = None
        
        logger.info("Distributed Storage Engine initialized")
    
    async def start_background_tasks(self):
        """Start background sync and health check tasks"""
        self._sync_task = asyncio.create_task(self._sync_loop())
        self._health_check_task = asyncio.create_task(self._health_check_loop())
        logger.info("Background tasks started")
    
    async def stop_background_tasks(self):
        """Stop background tasks"""
        if self._sync_task:
            self._sync_task.cancel()
        if self._health_check_task:
            self._health_check_task.cancel()
        logger.info("Background tasks stopped")
    
    # ──────────────────────────────────────────────────────────────────────────
    # NODE REGISTRATION AND DISCOVERY
    # ──────────────────────────────────────────────────────────────────────────
    
    async def register_node(
        self,
        tenant_id: str,
        user_id: str,
        device_info: Optional[DeviceInfo] = None
    ) -> StorageNode:
        """
        Register new storage node
        
        Args:
            tenant_id: Tenant identifier
            user_id: User identifier
            device_info: Device information (auto-detected if None)
            
        Returns:
            Registered storage node
        """
        # Auto-detect device if not provided
        if device_info is None:
            device_info = DeviceInfo.detect_current_device()
        
        # Classify node type based on capability
        node_type = self._classify_node_type(device_info.capability)
        
        # Calculate max storage allocation
        max_storage_gb = self._calculate_max_storage(device_info, node_type)
        
        # Create node
        node_id = f"{tenant_id}:{device_info.device_id}"
        
        node = StorageNode(
            node_id=node_id,
            tenant_id=tenant_id,
            device_info=device_info,
            node_type=node_type,
            status=NodeStatus.ONLINE,
            enabled=True,  # Default enabled
            priority=5,    # Default medium priority
            max_storage_gb=max_storage_gb,
            current_storage_gb=0,
            chunk_count=0,
            last_seen=datetime.now(),
            registered_at=datetime.now(),
            metadata={"user_id": user_id}
        )
        
        # Store in database
        await self._store_node(node)
        
        # Add to active nodes
        self.active_nodes[node_id] = node
        
        logger.info(f"Registered node {node_id} - Type: {node_type.value}, Capability: {device_info.capability.value}, Max Storage: {max_storage_gb:.2f} GB")
        
        return node
    
    def _classify_node_type(self, capability: DeviceCapability) -> NodeType:
        """Classify node type based on device capability"""
        if capability == DeviceCapability.WEAK:
            return NodeType.CLIENT_NODE
        elif capability == DeviceCapability.NORMAL:
            return NodeType.STORAGE_NODE
        else:  # HIGH
            return NodeType.STORAGE_NODE
    
    def _calculate_max_storage(self, device_info: DeviceInfo, node_type: NodeType) -> float:
        """Calculate maximum storage allocation"""
        if node_type == NodeType.OBSERVER_NODE:
            return 0
        elif node_type == NodeType.CLIENT_NODE:
            # Client nodes: max 2 GB
            return min(2.0, device_info.disk_free_gb * 0.05)
        else:  # STORAGE_NODE
            # Storage nodes: up to 30% of free disk space
            if device_info.capability == DeviceCapability.NORMAL:
                return min(50.0, device_info.disk_free_gb * 0.20)
            else:  # HIGH
                return min(500.0, device_info.disk_free_gb * 0.30)
    
    async def update_node_status(
        self,
        node_id: str,
        status: Optional[NodeStatus] = None,
        enabled: Optional[bool] = None,
        priority: Optional[int] = None,
        max_storage_gb: Optional[float] = None
    ) -> StorageNode:
        """
        Update node configuration
        
        Args:
            node_id: Node identifier
            status: New status
            enabled: Enable/disable flag
            priority: Priority level (1-10)
            max_storage_gb: Maximum storage limit
            
        Returns:
            Updated node
        """
        node = await self._get_node(node_id)
        if not node:
            raise ValueError(f"Node {node_id} not found")
        
        # Update fields
        if status is not None:
            node.status = status
        if enabled is not None:
            node.enabled = enabled
        if priority is not None:
            node.priority = max(1, min(10, priority))
        if max_storage_gb is not None:
            node.max_storage_gb = max_storage_gb
        
        node.last_seen = datetime.now()
        
        # Update database
        await self._store_node(node)
        
        # Update active nodes
        self.active_nodes[node_id] = node
        
        logger.info(f"Updated node {node_id}")
        
        return node
    
    async def get_tenant_nodes(
        self,
        tenant_id: str,
        node_type: Optional[NodeType] = None,
        status: Optional[NodeStatus] = None
    ) -> List[StorageNode]:
        """
        Get all nodes for tenant
        
        Args:
            tenant_id: Tenant identifier
            node_type: Filter by node type
            status: Filter by status
            
        Returns:
            List of storage nodes
        """
        query = """
            SELECT * FROM storage_nodes
            WHERE tenant_id = $1
        """
        params = [tenant_id]
        
        if node_type:
            query += f" AND node_type = ${len(params) + 1}"
            params.append(node_type.value)
        
        if status:
            query += f" AND status = ${len(params) + 1}"
            params.append(status.value)
        
        query += " ORDER BY priority DESC, registered_at ASC"
        
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(query, *params)
        
        nodes = []
        for row in rows:
            device_info = DeviceInfo(**json.loads(row['device_info']))
            node = StorageNode(
                node_id=row['node_id'],
                tenant_id=row['tenant_id'],
                device_info=device_info,
                node_type=NodeType(row['node_type']),
                status=NodeStatus(row['status']),
                enabled=row['enabled'],
                priority=row['priority'],
                max_storage_gb=float(row['max_storage_gb']),
                current_storage_gb=float(row['current_storage_gb']),
                chunk_count=row['chunk_count'],
                last_seen=row['last_seen'],
                registered_at=row['registered_at'],
                metadata=row['metadata'] or {}
            )
            nodes.append(node)
        
        return nodes
    
    # ──────────────────────────────────────────────────────────────────────────
    # FILE DISTRIBUTION AND CHUNK MANAGEMENT
    # ──────────────────────────────────────────────────────────────────────────
    
    async def distribute_file(
        self,
        tenant_id: str,
        filename: str,
        file_data: bytes,
        metadata: Optional[Dict[str, Any]] = None
    ) -> DistributedFile:
        """
        Distribute file across storage network
        
        Args:
            tenant_id: Tenant identifier
            filename: Original filename
            file_data: File content bytes
            metadata: Optional metadata
            
        Returns:
            Distributed file metadata
        """
        logger.info(f"Distributing file {filename} ({len(file_data)} bytes) for tenant {tenant_id}")
        
        # Generate file ID and encryption key
        file_id = str(uuid.uuid4())
        encryption_key = self.encryption_engine.generate_key()
        
        # Split file into chunks
        file_size = len(file_data)
        chunk_count = (file_size + CHUNK_SIZE - 1) // CHUNK_SIZE
        
        # Calculate parity chunks based on available nodes
        available_nodes = await self._get_available_storage_nodes(tenant_id)
        parity_count = self._calculate_parity_count(chunk_count, len(available_nodes))
        total_chunks = chunk_count + parity_count
        
        logger.info(f"Splitting into {chunk_count} data chunks + {parity_count} parity chunks = {total_chunks} total")
        
        # Create data chunks
        data_chunks = []
        for i in range(chunk_count):
            start = i * CHUNK_SIZE
            end = min((i + 1) * CHUNK_SIZE, file_size)
            chunk_data = file_data[start:end]
            
            # Encrypt chunk
            encrypted_data = self.encryption_engine.encrypt_chunk(chunk_data, encryption_key)
            
            # Compute hash
            chunk_hash = self.encryption_engine.compute_hash(encrypted_data)
            
            chunk = FileChunk(
                chunk_id=f"{file_id}:chunk_{i}",
                file_id=file_id,
                tenant_id=tenant_id,
                chunk_index=i,
                chunk_size=len(encrypted_data),
                is_parity=False,
                encrypted_data=encrypted_data,
                hash_sha256=chunk_hash
            )
            data_chunks.append(chunk)
        
        # Generate parity chunks using erasure coding
        erasure_engine = ErasureCodingEngine(chunk_count, parity_count)
        
        # Pad chunks to same size for encoding
        max_chunk_size = max(len(c.encrypted_data) for c in data_chunks)
        padded_chunks = [
            c.encrypted_data + b'\x00' * (max_chunk_size - len(c.encrypted_data))
            for c in data_chunks
        ]
        
        encoded_chunks = erasure_engine.encode(padded_chunks)
        
        # Create parity chunk objects
        all_chunks = list(data_chunks)
        for i in range(parity_count):
            parity_data = encoded_chunks[chunk_count + i]
            parity_hash = self.encryption_engine.compute_hash(parity_data)
            
            parity_chunk = FileChunk(
                chunk_id=f"{file_id}:parity_{i}",
                file_id=file_id,
                tenant_id=tenant_id,
                chunk_index=chunk_count + i,
                chunk_size=len(parity_data),
                is_parity=True,
                encrypted_data=parity_data,
                hash_sha256=parity_hash
            )
            all_chunks.append(parity_chunk)
        
        # Distribute chunks to storage nodes
        await self._distribute_chunks(all_chunks, available_nodes)
        
        # Create distributed file metadata
        distributed_file = DistributedFile(
            file_id=file_id,
            tenant_id=tenant_id,
            original_filename=filename,
            file_size=file_size,
            chunk_count=chunk_count,
            parity_count=parity_count,
            total_chunks=total_chunks,
            encryption_key=encryption_key,
            metadata=metadata or {},
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        # Store file metadata
        await self._store_distributed_file(distributed_file)
        
        logger.info(f"File {file_id} distributed successfully")
        
        return distributed_file
    
    def _calculate_parity_count(self, data_chunks: int, available_nodes: int) -> int:
        """Calculate optimal parity chunk count"""
        # Aim for PARITY_RATIO, but ensure we have enough nodes
        ideal_parity = max(2, int(data_chunks * PARITY_RATIO))
        
        # Can't have more parity chunks than storage nodes
        max_parity = min(ideal_parity, available_nodes - data_chunks)
        
        return max(2, min(ideal_parity, max_parity))
    
    async def _get_available_storage_nodes(self, tenant_id: str) -> List[StorageNode]:
        """Get available storage nodes for tenant"""
        nodes = await self.get_tenant_nodes(
            tenant_id=tenant_id,
            node_type=NodeType.STORAGE_NODE,
            status=NodeStatus.ONLINE
        )
        
        # Filter enabled nodes with available space
        available = [
            node for node in nodes
            if node.enabled and node.available_storage_gb() > 0
        ]
        
        # Sort by priority (high to low), then by available space (high to low)
        available.sort(
            key=lambda n: (n.priority, n.available_storage_gb()),
            reverse=True
        )
        
        return available
    
    async def _distribute_chunks(
        self,
        chunks: List[FileChunk],
        storage_nodes: List[StorageNode]
    ):
        """
        Distribute chunks across storage nodes with replication
        
        Args:
            chunks: List of chunks to distribute
            storage_nodes: Available storage nodes
        """
        if not storage_nodes:
            raise ValueError("No storage nodes available")
        
        # Calculate replicas per chunk
        replicas = max(MIN_REPLICAS, min(MAX_REPLICAS, len(storage_nodes) // 2))
        
        logger.info(f"Distributing {len(chunks)} chunks with {replicas} replicas each")
        
        for chunk in chunks:
            # Select nodes for this chunk
            selected_nodes = self._select_nodes_for_chunk(
                chunk,
                storage_nodes,
                replicas
            )
            
            # Store chunk on selected nodes
            for node in selected_nodes:
                await self._store_chunk_on_node(chunk, node)
                chunk.stored_on_nodes.append(node.node_id)
            
            # Update chunk locations
            self.chunk_locations[chunk.chunk_id] = chunk.stored_on_nodes
            
            # Store chunk metadata
            await self._store_chunk_metadata(chunk)
    
    def _select_nodes_for_chunk(
        self,
        chunk: FileChunk,
        available_nodes: List[StorageNode],
        replica_count: int
    ) -> List[StorageNode]:
        """
        Select optimal nodes for chunk storage
        
        Uses weighted selection based on:
        - Available storage capacity
        - Device capability
        - Current load
        - Priority
        """
        if len(available_nodes) < replica_count:
            raise ValueError(f"Not enough nodes ({len(available_nodes)}) for {replica_count} replicas")
        
        chunk_size_mb = chunk.chunk_size / (1024 * 1024)
        
        # Score each node
        scored_nodes = []
        for node in available_nodes:
            if not node.can_store_chunk(chunk_size_mb):
                continue
            
            # Calculate score
            score = (
                node.priority * 10 +
                node.available_storage_gb() * 2 +
                (100 - node.utilization_percent()) * 0.5 +
                (node.device_info.capability == DeviceCapability.HIGH) * 20
            )
            
            scored_nodes.append((score, node))
        
        # Sort by score descending
        scored_nodes.sort(reverse=True, key=lambda x: x[0])
        
        # Select top nodes
        selected = [node for _, node in scored_nodes[:replica_count]]
        
        return selected
    
    async def retrieve_file(self, file_id: str, tenant_id: str) -> bytes:
        """
        Retrieve and reconstruct file from distributed chunks
        
        Args:
            file_id: File identifier
            tenant_id: Tenant identifier
            
        Returns:
            Original file data
        """
        logger.info(f"Retrieving file {file_id}")
        
        # Get file metadata
        file_metadata = await self._get_distributed_file(file_id, tenant_id)
        if not file_metadata:
            raise ValueError(f"File {file_id} not found")
        
        # Get all chunks for file
        chunks = await self._get_file_chunks(file_id)
        
        # Separate data and parity chunks
        data_chunks = [c for c in chunks if not c.is_parity]
        parity_chunks = [c for c in chunks if c.is_parity]
        
        logger.info(f"Found {len(data_chunks)} data chunks and {len(parity_chunks)} parity chunks")
        
        # Check chunk health
        available_chunks = []
        for chunk in chunks:
            if chunk.status == ChunkStatus.HEALTHY:
                # Retrieve chunk data from any available node
                chunk_data = await self._retrieve_chunk_data(chunk)
                if chunk_data:
                    available_chunks.append((chunk.chunk_index, chunk_data))
        
        # Ensure we have enough chunks to reconstruct
        if len(available_chunks) < file_metadata.chunk_count:
            logger.warning(f"Only {len(available_chunks)} chunks available, attempting reconstruction")
            
            # Use erasure coding to reconstruct
            erasure_engine = ErasureCodingEngine(
                file_metadata.chunk_count,
                file_metadata.parity_count
            )
            
            reconstructed = erasure_engine.decode(available_chunks)
            decrypted_chunks = [
                self.encryption_engine.decrypt_chunk(chunk, file_metadata.encryption_key)
                for chunk in reconstructed
            ]
        else:
            # All data chunks available
            decrypted_chunks = []
            for i in range(file_metadata.chunk_count):
                chunk_data = next(data for idx, data in available_chunks if idx == i)
                decrypted = self.encryption_engine.decrypt_chunk(chunk_data, file_metadata.encryption_key)
                decrypted_chunks.append(decrypted)
        
        # Reconstruct file
        file_data = b''.join(decrypted_chunks)[:file_metadata.file_size]
        
        logger.info(f"File {file_id} retrieved successfully ({len(file_data)} bytes)")
        
        return file_data
    
    # ──────────────────────────────────────────────────────────────────────────
    # SELF-HEALING AND REBALANCING
    # ──────────────────────────────────────────────────────────────────────────
    
    async def heal_storage_network(self, tenant_id: str) -> Dict[str, Any]:
        """
        Perform self-healing on storage network
        
        Detects and repairs:
        - Missing chunks
        - Degraded replicas
        - Imbalanced distribution
        
        Args:
            tenant_id: Tenant identifier
            
        Returns:
            Healing report
        """
        logger.info(f"Starting self-healing for tenant {tenant_id}")
        
        report = {
            "chunks_checked": 0,
            "chunks_rebuilt": 0,
            "chunks_redistributed": 0,
            "nodes_rebalanced": 0,
            "errors": []
        }
        
        # Get all chunks for tenant
        chunks = await self._get_tenant_chunks(tenant_id)
        report["chunks_checked"] = len(chunks)
        
        # Check each chunk
        for chunk in chunks:
            try:
                # Verify chunk health
                healthy_replicas = await self._verify_chunk_health(chunk)
                
                if healthy_replicas < MIN_REPLICAS:
                    # Rebuild chunk
                    await self._rebuild_chunk(chunk)
                    report["chunks_rebuilt"] += 1
                    
            except Exception as e:
                logger.error(f"Error healing chunk {chunk.chunk_id}: {e}")
                report["errors"].append(str(e))
        
        # Rebalance if needed
        rebalance_report = await self.rebalance_storage(tenant_id)
        report["nodes_rebalanced"] = rebalance_report.get("nodes_rebalanced", 0)
        report["chunks_redistributed"] = rebalance_report.get("chunks_moved", 0)
        
        logger.info(f"Self-healing complete: {report}")
        
        return report
    
    async def _verify_chunk_health(self, chunk: FileChunk) -> int:
        """Verify chunk health across all replicas"""
        healthy_count = 0
        
        for node_id in chunk.stored_on_nodes:
            try:
                # Verify chunk exists and hash matches
                chunk_data = await self._retrieve_chunk_from_node(chunk.chunk_id, node_id)
                
                if chunk_data and self.encryption_engine.verify_hash(chunk_data, chunk.hash_sha256):
                    healthy_count += 1
                else:
                    logger.warning(f"Chunk {chunk.chunk_id} on node {node_id} failed verification")
                    
            except Exception as e:
                logger.error(f"Error verifying chunk {chunk.chunk_id} on node {node_id}: {e}")
        
        return healthy_count
    
    async def _rebuild_chunk(self, chunk: FileChunk):
        """Rebuild missing chunk from available replicas or parity"""
        logger.info(f"Rebuilding chunk {chunk.chunk_id}")
        
        # Try to get chunk from any healthy replica
        for node_id in chunk.stored_on_nodes:
            try:
                chunk_data = await self._retrieve_chunk_from_node(chunk.chunk_id, node_id)
                if chunk_data:
                    # Found healthy replica, redistribute
                    await self._replicate_chunk_to_new_nodes(chunk, chunk_data)
                    return
            except:
                continue
        
        # No healthy replicas, reconstruct from parity
        await self._reconstruct_chunk_from_parity(chunk)
    
    async def rebalance_storage(self, tenant_id: str) -> Dict[str, Any]:
        """
        Rebalance storage distribution across nodes
        
        Args:
            tenant_id: Tenant identifier
            
        Returns:
            Rebalancing report
        """
        logger.info(f"Rebalancing storage for tenant {tenant_id}")
        
        # Get all nodes
        nodes = await self.get_tenant_nodes(tenant_id, node_type=NodeType.STORAGE_NODE)
        
        if len(nodes) < 2:
            return {"status": "skipped", "reason": "insufficient_nodes"}
        
        # Calculate average utilization
        avg_utilization = sum(n.utilization_percent() for n in nodes) / len(nodes)
        
        # Find overloaded and underloaded nodes
        overloaded = [n for n in nodes if n.utilization_percent() > avg_utilization * (1 + REBALANCE_THRESHOLD)]
        underloaded = [n for n in nodes if n.utilization_percent() < avg_utilization * (1 - REBALANCE_THRESHOLD) and n.available_storage_gb() > 0]
        
        if not overloaded or not underloaded:
            return {"status": "balanced", "nodes_rebalanced": 0, "chunks_moved": 0}
        
        logger.info(f"Rebalancing: {len(overloaded)} overloaded, {len(underloaded)} underloaded nodes")
        
        # Move chunks from overloaded to underloaded nodes
        chunks_moved = 0
        for overloaded_node in overloaded:
            # Get chunks on this node
            node_chunks = await self._get_node_chunks(overloaded_node.node_id)
            
            for chunk in node_chunks:
                if not underloaded:
                    break
                
                # Select target node
                target_node = underloaded[0]
                
                # Move chunk
                await self._move_chunk(chunk, overloaded_node.node_id, target_node.node_id)
                chunks_moved += 1
                
                # Update underloaded list if node is now full
                if target_node.utilization_percent() > avg_utilization:
                    underloaded.pop(0)
        
        return {
            "status": "rebalanced",
            "nodes_rebalanced": len(overloaded),
            "chunks_moved": chunks_moved
        }
    
    # ──────────────────────────────────────────────────────────────────────────
    # BACKGROUND TASKS
    # ──────────────────────────────────────────────────────────────────────────
    
    async def _sync_loop(self):
        """Background sync loop"""
        while True:
            try:
                await asyncio.sleep(SYNC_INTERVAL)
                
                # Sync all active tenants
                tenants = await self._get_active_tenants()
                
                for tenant_id in tenants:
                    try:
                        await self.heal_storage_network(tenant_id)
                    except Exception as e:
                        logger.error(f"Error syncing tenant {tenant_id}: {e}")
                        
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in sync loop: {e}")
    
    async def _health_check_loop(self):
        """Background health check loop"""
        while True:
            try:
                await asyncio.sleep(HEALTH_CHECK_INTERVAL)
                
                # Check all active nodes
                current_time = datetime.now()
                
                for node_id, node in list(self.active_nodes.items()):
                    # Mark offline if not seen for 5 minutes
                    if (current_time - node.last_seen).total_seconds() > 300:
                        node.status = NodeStatus.OFFLINE
                        await self._store_node(node)
                        logger.warning(f"Node {node_id} marked offline")
                        
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in health check loop: {e}")
    
    # ──────────────────────────────────────────────────────────────────────────
    # DATABASE OPERATIONS
    # ──────────────────────────────────────────────────────────────────────────
    
    async def _store_node(self, node: StorageNode):
        """Store or update node in database"""
        query = """
            INSERT INTO storage_nodes (
                node_id, tenant_id, device_info, node_type, status,
                enabled, priority, max_storage_gb, current_storage_gb,
                chunk_count, last_seen, registered_at, metadata
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13)
            ON CONFLICT (node_id) DO UPDATE SET
                status = EXCLUDED.status,
                enabled = EXCLUDED.enabled,
                priority = EXCLUDED.priority,
                max_storage_gb = EXCLUDED.max_storage_gb,
                current_storage_gb = EXCLUDED.current_storage_gb,
                chunk_count = EXCLUDED.chunk_count,
                last_seen = EXCLUDED.last_seen,
                metadata = EXCLUDED.metadata
        """
        
        device_info_json = json.dumps({
            'device_id': node.device_info.device_id,
            'hostname': node.device_info.hostname,
            'os_type': node.device_info.os_type,
            'os_version': node.device_info.os_version,
            'cpu_count': node.device_info.cpu_count,
            'cpu_freq_mhz': node.device_info.cpu_freq_mhz,
            'ram_total_gb': node.device_info.ram_total_gb,
            'ram_available_gb': node.device_info.ram_available_gb,
            'disk_total_gb': node.device_info.disk_total_gb,
            'disk_free_gb': node.device_info.disk_free_gb,
            'network_speed_mbps': node.device_info.network_speed_mbps,
            'ip_address': node.device_info.ip_address,
            'capability': node.device_info.capability.value
        })
        
        async with self.db_pool.acquire() as conn:
            await conn.execute(
                query,
                node.node_id,
                node.tenant_id,
                device_info_json,
                node.node_type.value,
                node.status.value,
                node.enabled,
                node.priority,
                node.max_storage_gb,
                node.current_storage_gb,
                node.chunk_count,
                node.last_seen,
                node.registered_at,
                json.dumps(node.metadata)
            )
    
    async def _get_node(self, node_id: str) -> Optional[StorageNode]:
        """Get node by ID"""
        query = "SELECT * FROM storage_nodes WHERE node_id = $1"
        
        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow(query, node_id)
        
        if not row:
            return None
        
        device_info = DeviceInfo(**json.loads(row['device_info']))
        
        return StorageNode(
            node_id=row['node_id'],
            tenant_id=row['tenant_id'],
            device_info=device_info,
            node_type=NodeType(row['node_type']),
            status=NodeStatus(row['status']),
            enabled=row['enabled'],
            priority=row['priority'],
            max_storage_gb=float(row['max_storage_gb']),
            current_storage_gb=float(row['current_storage_gb']),
            chunk_count=row['chunk_count'],
            last_seen=row['last_seen'],
            registered_at=row['registered_at'],
            metadata=row['metadata'] or {}
        )
    
    async def _store_distributed_file(self, file: DistributedFile):
        """Store distributed file metadata"""
        query = """
            INSERT INTO distributed_files (
                file_id, tenant_id, original_filename, file_size,
                chunk_count, parity_count, total_chunks, encryption_key,
                metadata, created_at, updated_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
        """
        
        async with self.db_pool.acquire() as conn:
            await conn.execute(
                query,
                file.file_id,
                file.tenant_id,
                file.original_filename,
                file.file_size,
                file.chunk_count,
                file.parity_count,
                file.total_chunks,
                file.encryption_key,
                json.dumps(file.metadata),
                file.created_at,
                file.updated_at
            )
    
    async def _get_distributed_file(self, file_id: str, tenant_id: str) -> Optional[DistributedFile]:
        """Get distributed file metadata"""
        query = "SELECT * FROM distributed_files WHERE file_id = $1 AND tenant_id = $2"
        
        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow(query, file_id, tenant_id)
        
        if not row:
            return None
        
        return DistributedFile(
            file_id=row['file_id'],
            tenant_id=row['tenant_id'],
            original_filename=row['original_filename'],
            file_size=row['file_size'],
            chunk_count=row['chunk_count'],
            parity_count=row['parity_count'],
            total_chunks=row['total_chunks'],
            encryption_key=row['encryption_key'],
            metadata=row['metadata'] or {},
            created_at=row['created_at'],
            updated_at=row['updated_at']
        )
    
    async def _store_chunk_metadata(self, chunk: FileChunk):
        """Store chunk metadata"""
        query = """
            INSERT INTO storage_chunks (
                chunk_id, file_id, tenant_id, chunk_index, chunk_size,
                is_parity, hash_sha256, stored_on_nodes, status, created_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
        """
        
        async with self.db_pool.acquire() as conn:
            await conn.execute(
                query,
                chunk.chunk_id,
                chunk.file_id,
                chunk.tenant_id,
                chunk.chunk_index,
                chunk.chunk_size,
                chunk.is_parity,
                chunk.hash_sha256,
                json.dumps(chunk.stored_on_nodes),
                chunk.status.value,
                chunk.created_at
            )
    
    async def _get_file_chunks(self, file_id: str) -> List[FileChunk]:
        """Get all chunks for file"""
        query = "SELECT * FROM storage_chunks WHERE file_id = $1 ORDER BY chunk_index"
        
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(query, file_id)
        
        chunks = []
        for row in rows:
            chunk = FileChunk(
                chunk_id=row['chunk_id'],
                file_id=row['file_id'],
                tenant_id=row['tenant_id'],
                chunk_index=row['chunk_index'],
                chunk_size=row['chunk_size'],
                is_parity=row['is_parity'],
                encrypted_data=b'',  # Don't load data in metadata
                hash_sha256=row['hash_sha256'],
                stored_on_nodes=json.loads(row['stored_on_nodes']) if row['stored_on_nodes'] else [],
                status=ChunkStatus(row['status']),
                created_at=row['created_at']
            )
            chunks.append(chunk)
        
        return chunks
    
    async def _get_tenant_chunks(self, tenant_id: str) -> List[FileChunk]:
        """Get all chunks for tenant"""
        query = "SELECT * FROM storage_chunks WHERE tenant_id = $1"
        
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(query, tenant_id)
        
        return [FileChunk(
            chunk_id=row['chunk_id'],
            file_id=row['file_id'],
            tenant_id=row['tenant_id'],
            chunk_index=row['chunk_index'],
            chunk_size=row['chunk_size'],
            is_parity=row['is_parity'],
            encrypted_data=b'',
            hash_sha256=row['hash_sha256'],
            stored_on_nodes=json.loads(row['stored_on_nodes']) if row['stored_on_nodes'] else [],
            status=ChunkStatus(row['status']),
            created_at=row['created_at']
        ) for row in rows]
    
    async def _get_node_chunks(self, node_id: str) -> List[FileChunk]:
        """Get all chunks stored on node"""
        query = """
            SELECT * FROM storage_chunks
            WHERE $1 = ANY(string_to_array(stored_on_nodes::text, ','))
        """
        
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(query, node_id)
        
        return [FileChunk(
            chunk_id=row['chunk_id'],
            file_id=row['file_id'],
            tenant_id=row['tenant_id'],
            chunk_index=row['chunk_index'],
            chunk_size=row['chunk_size'],
            is_parity=row['is_parity'],
            encrypted_data=b'',
            hash_sha256=row['hash_sha256'],
            stored_on_nodes=json.loads(row['stored_on_nodes']) if row['stored_on_nodes'] else [],
            status=ChunkStatus(row['status']),
            created_at=row['created_at']
        ) for row in rows]
    
    async def _get_active_tenants(self) -> List[str]:
        """Get list of active tenant IDs"""
        query = "SELECT DISTINCT tenant_id FROM storage_nodes WHERE status = $1"
        
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(query, NodeStatus.ONLINE.value)
        
        return [row['tenant_id'] for row in rows]
    
    # ──────────────────────────────────────────────────────────────────────────
    # CHUNK STORAGE OPERATIONS (Simulated)
    # ──────────────────────────────────────────────────────────────────────────
    
    async def _store_chunk_on_node(self, chunk: FileChunk, node: StorageNode):
        """Store chunk on specific node (simulated)"""
        # In production, this would:
        # 1. Connect to node agent
        # 2. Transfer encrypted chunk data
        # 3. Verify storage success
        
        # Update node storage usage
        chunk_size_gb = chunk.chunk_size / (1024**3)
        node.current_storage_gb += chunk_size_gb
        node.chunk_count += 1
        
        await self._store_node(node)
        
        logger.debug(f"Stored chunk {chunk.chunk_id} on node {node.node_id}")
    
    async def _retrieve_chunk_data(self, chunk: FileChunk) -> Optional[bytes]:
        """Retrieve chunk data from any available node"""
        for node_id in chunk.stored_on_nodes:
            try:
                data = await self._retrieve_chunk_from_node(chunk.chunk_id, node_id)
                if data:
                    return data
            except:
                continue
        
        return None
    
    async def _retrieve_chunk_from_node(self, chunk_id: str, node_id: str) -> Optional[bytes]:
        """Retrieve chunk from specific node (simulated)"""
        # In production, this would:
        # 1. Connect to node agent
        # 2. Request chunk by ID
        # 3. Receive encrypted chunk data
        # 4. Verify hash
        
        # For simulation, return dummy data
        return b'simulated_chunk_data'
    
    async def _replicate_chunk_to_new_nodes(self, chunk: FileChunk, chunk_data: bytes):
        """Replicate chunk to additional nodes"""
        # Get available nodes
        available_nodes = await self._get_available_storage_nodes(chunk.tenant_id)
        
        # Filter out nodes that already have this chunk
        new_nodes = [n for n in available_nodes if n.node_id not in chunk.stored_on_nodes]
        
        if not new_nodes:
            logger.warning(f"No new nodes available for chunk {chunk.chunk_id}")
            return
        
        # Select nodes
        needed_replicas = MIN_REPLICAS - len(chunk.stored_on_nodes)
        if needed_replicas <= 0:
            return
        
        selected = new_nodes[:needed_replicas]
        
        # Store on new nodes
        for node in selected:
            await self._store_chunk_on_node(chunk, node)
            chunk.stored_on_nodes.append(node.node_id)
        
        # Update chunk metadata
        await self._store_chunk_metadata(chunk)
    
    async def _reconstruct_chunk_from_parity(self, chunk: FileChunk):
        """Reconstruct chunk using parity data"""
        logger.info(f"Reconstructing chunk {chunk.chunk_id} from parity")
        
        # Get file metadata
        file_metadata = await self._get_distributed_file(chunk.file_id, chunk.tenant_id)
        if not file_metadata:
            raise ValueError(f"File metadata not found for chunk {chunk.chunk_id}")
        
        # Get all chunks for file
        all_chunks = await self._get_file_chunks(chunk.file_id)
        
        # Collect available chunks
        available = []
        for c in all_chunks:
            if c.chunk_id == chunk.chunk_id:
                continue
            data = await self._retrieve_chunk_data(c)
            if data:
                available.append((c.chunk_index, data))
        
        # Reconstruct using erasure coding
        erasure_engine = ErasureCodingEngine(
            file_metadata.chunk_count,
            file_metadata.parity_count
        )
        
        reconstructed_chunks = erasure_engine.decode(available)
        
        # Get the specific chunk we need
        if chunk.chunk_index < len(reconstructed_chunks):
            chunk_data = reconstructed_chunks[chunk.chunk_index]
            
            # Store on new nodes
            available_nodes = await self._get_available_storage_nodes(chunk.tenant_id)
            selected = available_nodes[:MIN_REPLICAS]
            
            for node in selected:
                await self._store_chunk_on_node(chunk, node)
                chunk.stored_on_nodes.append(node.node_id)
            
            chunk.status = ChunkStatus.HEALTHY
            await self._store_chunk_metadata(chunk)
            
            logger.info(f"Successfully reconstructed chunk {chunk.chunk_id}")
    
    async def _move_chunk(self, chunk: FileChunk, from_node_id: str, to_node_id: str):
        """Move chunk from one node to another"""
        # Retrieve chunk data
        chunk_data = await self._retrieve_chunk_from_node(chunk.chunk_id, from_node_id)
        if not chunk_data:
            logger.error(f"Failed to retrieve chunk {chunk.chunk_id} from node {from_node_id}")
            return
        
        # Store on target node
        to_node = await self._get_node(to_node_id)
        if not to_node:
            logger.error(f"Target node {to_node_id} not found")
            return
        
        await self._store_chunk_on_node(chunk, to_node)
        
        # Remove from source node
        from_node = await self._get_node(from_node_id)
        if from_node:
            chunk_size_gb = chunk.chunk_size / (1024**3)
            from_node.current_storage_gb -= chunk_size_gb
            from_node.chunk_count -= 1
            await self._store_node(from_node)
        
        # Update chunk location
        chunk.stored_on_nodes.remove(from_node_id)
        chunk.stored_on_nodes.append(to_node_id)
        await self._store_chunk_metadata(chunk)
        
        logger.info(f"Moved chunk {chunk.chunk_id} from {from_node_id} to {to_node_id}")


# ══════════════════════════════════════════════════════════════════════════════
# GLOBAL ENGINE INSTANCE
# ══════════════════════════════════════════════════════════════════════════════

_distributed_storage_engine: Optional[DistributedStorageEngine] = None


async def initialize_distributed_storage_engine(db_pool: asyncpg.Pool) -> DistributedStorageEngine:
    """
    Initialize global distributed storage engine
    
    Args:
        db_pool: Database connection pool
        
    Returns:
        Initialized engine instance
    """
    global _distributed_storage_engine
    
    _distributed_storage_engine = DistributedStorageEngine(db_pool)
    await _distributed_storage_engine.start_background_tasks()
    
    logger.info("✅ Distributed Storage Engine initialized globally")
    
    return _distributed_storage_engine


def get_distributed_storage_engine() -> Optional[DistributedStorageEngine]:
    """
    Get global distributed storage engine instance
    
    Returns:
        Engine instance or None if not initialized
    """
    return _distributed_storage_engine


# ══════════════════════════════════════════════════════════════════════════════
# EXPORT
# ══════════════════════════════════════════════════════════════════════════════

__all__ = [
    'DistributedStorageEngine',
    'StorageNode',
    'FileChunk',
    'DistributedFile',
    'DeviceInfo',
    'NodeType',
    'NodeStatus',
    'DeviceCapability',
    'ChunkStatus',
    'initialize_distributed_storage_engine',
    'get_distributed_storage_engine'
]
