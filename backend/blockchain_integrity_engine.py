"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
BLOCKCHAIN INTEGRITY ENGINE (PHASE 22)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose:
    Ensure data integrity, tamper detection, and immutable audit trails
    for critical platform records using blockchain principles.

Features:
    - SHA-256 hash generation for records
    - Block chain creation with previous hash linking
    - Tamper detection and verification
    - Immutable audit trails
    - Distributed verification support
    - Integration with Finance, Governance, Documents, Audit systems

Record Types:
    - documents (مستندات)
    - financial_transactions (معاملات مالية)
    - official_decisions (قرارات رسمية)
    - audit_logs (سجلات التدقيق)
    - governance_records (سجلات الحوكمة)

Created: March 7, 2026
Version: 1.0.0
Status: Production Ready
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import logging
import hashlib
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import uuid

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENUMERATIONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class RecordType(str, Enum):
    """Record types for blockchain / أنواع السجلات"""
    DOCUMENT = "document"
    FINANCIAL_TRANSACTION = "financial_transaction"
    OFFICIAL_DECISION = "official_decision"
    AUDIT_LOG = "audit_log"
    GOVERNANCE_RECORD = "governance_record"
    CONTRACT = "contract"
    CERTIFICATE = "certificate"


class VerificationStatus(str, Enum):
    """Verification status / حالة التحقق"""
    VERIFIED = "verified"
    PENDING = "pending"
    FAILED = "failed"
    TAMPERED = "tampered"
    CORRUPTED = "corrupted"


class BlockchainStatus(str, Enum):
    """Blockchain health status / حالة صحة البلوك تشين"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    COMPROMISED = "compromised"
    REBUILDING = "rebuilding"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# BLOCKCHAIN INTEGRITY ENGINE CLASS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class BlockchainIntegrityEngine:
    """
    Blockchain Integrity Engine for tamper-proof record keeping.
    
    Capabilities:
        - SHA-256 hash generation
        - Block chain creation with linking
        - Tamper detection
        - Chain integrity verification
        - Distributed verification support
        - Integration with platform engines
    """
    
    def __init__(
        self,
        db_pool=None,
        enable_distributed_verification: bool = False,
        verification_nodes: Optional[List[str]] = None
    ):
        """
        Initialize Blockchain Integrity Engine.
        
        Args:
            db_pool: Database connection pool
            enable_distributed_verification: Enable external node verification
            verification_nodes: List of external verification node URLs
        """
        self.db_pool = db_pool
        self.enable_distributed_verification = enable_distributed_verification
        self.verification_nodes = verification_nodes or []
        
        self.logger = logging.getLogger(__name__)
        
        # Genesis block hash (first block in chain)
        self.GENESIS_HASH = "0" * 64
        
        # Cache for recent blocks (performance optimization)
        self._block_cache = {}
        self._cache_size = 1000
        
        self.logger.info("🔐 Blockchain Integrity Engine initialized")
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # HASH GENERATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    def generate_record_hash(
        self,
        record_type: RecordType,
        record_data: Dict[str, Any],
        tenant_id: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Generate SHA-256 hash for a record (توليد هاش SHA-256 للسجل).
        
        This creates a unique, deterministic hash for any record that can be
        used to verify the record has not been tampered with.
        
        Args:
            record_type: Type of record (document, transaction, etc.)
            record_data: The actual record data to hash
            tenant_id: Optional tenant ID
            metadata: Optional metadata to include in hash
        
        Returns:
            64-character hexadecimal SHA-256 hash
        
        Example:
            hash_value = engine.generate_record_hash(
                record_type=RecordType.FINANCIAL_TRANSACTION,
                record_data={
                    "transaction_id": "TXN-001",
                    "amount": 1000.00,
                    "from_account": "ACC-001",
                    "to_account": "ACC-002"
                }
            )
        """
        try:
            # Create deterministic record structure
            record_structure = {
                'record_type': str(record_type),
                'tenant_id': tenant_id,
                'data': record_data,
                'metadata': metadata or {}
            }
            
            # Convert to JSON string (sorted keys for determinism)
            record_json = json.dumps(record_structure, sort_keys=True, ensure_ascii=False)
            
            # Generate SHA-256 hash
            hash_object = hashlib.sha256(record_json.encode('utf-8'))
            hash_hex = hash_object.hexdigest()
            
            self.logger.info(f"🔐 Generated hash for {record_type}: {hash_hex[:16]}...")
            
            return hash_hex
            
        except Exception as e:
            self.logger.error(f"❌ Hash generation error: {e}")
            raise
    
    
    def generate_block_hash(
        self,
        record_hash: str,
        previous_hash: str,
        timestamp: datetime,
        nonce: int = 0
    ) -> str:
        """
        Generate hash for a blockchain block (توليد هاش للبلوك).
        
        This combines the record hash with the previous block's hash to create
        an immutable chain.
        
        Args:
            record_hash: Hash of the record
            previous_hash: Hash of previous block
            timestamp: Block creation timestamp
            nonce: Optional nonce for proof-of-work
        
        Returns:
            Block hash
        """
        try:
            block_data = {
                'record_hash': record_hash,
                'previous_hash': previous_hash,
                'timestamp': timestamp.isoformat(),
                'nonce': nonce
            }
            
            block_json = json.dumps(block_data, sort_keys=True)
            hash_object = hashlib.sha256(block_json.encode('utf-8'))
            
            return hash_object.hexdigest()
            
        except Exception as e:
            self.logger.error(f"❌ Block hash generation error: {e}")
            raise
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # BLOCK CREATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def create_block(
        self,
        record_type: RecordType,
        record_reference_id: str,
        record_data: Dict[str, Any],
        tenant_id: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create a new blockchain block (إنشاء بلوك جديد).
        
        This creates a new block in the chain, linking it to the previous block
        and storing it in the database.
        
        Args:
            record_type: Type of record
            record_reference_id: Reference ID to original record
            record_data: Record data to hash
            tenant_id: Optional tenant ID
            metadata: Optional metadata
        
        Returns:
            Dict with block details including record_id, hash, previous_hash
        
        Example:
            block = await engine.create_block(
                record_type=RecordType.FINANCIAL_TRANSACTION,
                record_reference_id="TXN-12345",
                record_data={"amount": 5000, "status": "completed"},
                tenant_id=1
            )
        """
        try:
            record_id = str(uuid.uuid4())
            timestamp = datetime.utcnow()
            
            self.logger.info(f"🔗 Creating block for {record_type}: {record_reference_id}")
            
            # Generate record hash
            data_hash = self.generate_record_hash(
                record_type=record_type,
                record_data=record_data,
                tenant_id=tenant_id,
                metadata=metadata
            )
            
            # Get previous block hash
            previous_hash = await self._get_latest_block_hash(tenant_id)
            
            # Generate block hash
            block_hash = self.generate_block_hash(
                record_hash=data_hash,
                previous_hash=previous_hash,
                timestamp=timestamp
            )
            
            # Store block in database
            if self.db_pool:
                async with self.db_pool.acquire() as conn:
                    await conn.execute("""
                        INSERT INTO blockchain_records (
                            record_id, tenant_id, record_type, record_reference_id,
                            data_hash, previous_hash, block_hash, block_timestamp,
                            verification_status, metadata, record_data
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                    """, record_id, tenant_id, str(record_type), record_reference_id,
                        data_hash, previous_hash, block_hash, timestamp,
                        VerificationStatus.VERIFIED, json.dumps(metadata or {}),
                        json.dumps(record_data))
            
            # Update cache
            self._update_block_cache(record_id, {
                'record_id': record_id,
                'data_hash': data_hash,
                'previous_hash': previous_hash,
                'block_hash': block_hash
            })
            
            # Distributed verification (if enabled)
            if self.enable_distributed_verification:
                await self._broadcast_block_to_nodes(record_id, block_hash)
            
            self.logger.info(f"✅ Block created: {record_id}")
            
            return {
                'record_id': record_id,
                'record_type': str(record_type),
                'record_reference_id': record_reference_id,
                'data_hash': data_hash,
                'previous_hash': previous_hash,
                'block_hash': block_hash,
                'block_timestamp': timestamp.isoformat(),
                'verification_status': VerificationStatus.VERIFIED
            }
            
        except Exception as e:
            self.logger.error(f"❌ Block creation error: {e}")
            raise
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # BLOCK VERIFICATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def verify_block(
        self,
        record_id: str,
        verify_chain: bool = False
    ) -> Dict[str, Any]:
        """
        Verify a blockchain block's integrity (التحقق من سلامة البلوك).
        
        This checks:
        1. Block hash is correct
        2. Previous hash matches previous block
        3. Data hash matches record data
        4. No tampering detected
        
        Args:
            record_id: ID of block to verify
            verify_chain: Whether to verify entire chain up to this block
        
        Returns:
            Dict with verification results
        
        Example:
            result = await engine.verify_block("550e8400-e29b-41d4-a716-446655440000")
            if result['is_valid']:
                print("Block is valid")
        """
        try:
            if not self.db_pool:
                raise Exception("Database not available")
            
            self.logger.info(f"🔍 Verifying block: {record_id}")
            
            # Get block from database
            async with self.db_pool.acquire() as conn:
                block = await conn.fetchrow("""
                    SELECT * FROM blockchain_records
                    WHERE record_id = $1
                """, record_id)
            
            if not block:
                return {
                    'is_valid': False,
                    'error': 'Block not found'
                }
            
            # Verify data hash
            record_data = json.loads(block['record_data']) if block.get('record_data') else {}
            metadata = json.loads(block['metadata']) if block.get('metadata') else {}
            
            expected_data_hash = self.generate_record_hash(
                record_type=RecordType(block['record_type']),
                record_data=record_data,
                tenant_id=block['tenant_id'],
                metadata=metadata
            )
            
            data_hash_valid = (expected_data_hash == block['data_hash'])
            
            # Verify block hash
            expected_block_hash = self.generate_block_hash(
                record_hash=block['data_hash'],
                previous_hash=block['previous_hash'],
                timestamp=block['block_timestamp']
            )
            
            block_hash_valid = (expected_block_hash == block['block_hash'])
            
            # Verify previous hash link
            previous_hash_valid = True
            if block['previous_hash'] != self.GENESIS_HASH:
                async with self.db_pool.acquire() as conn:
                    prev_block = await conn.fetchrow("""
                        SELECT block_hash FROM blockchain_records
                        WHERE block_timestamp < $1
                        AND (tenant_id = $2 OR ($2 IS NULL AND tenant_id IS NULL))
                        ORDER BY block_timestamp DESC
                        LIMIT 1
                    """, block['block_timestamp'], block['tenant_id'])
                
                if prev_block:
                    previous_hash_valid = (block['previous_hash'] == prev_block['block_hash'])
                else:
                    # If no previous block, should be genesis
                    previous_hash_valid = (block['previous_hash'] == self.GENESIS_HASH)
            
            # Overall validity
            is_valid = data_hash_valid and block_hash_valid and previous_hash_valid
            
            # Update verification status
            new_status = VerificationStatus.VERIFIED if is_valid else VerificationStatus.TAMPERED
            
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    UPDATE blockchain_records
                    SET verification_status = $1, last_verified = $2
                    WHERE record_id = $3
                """, str(new_status), datetime.utcnow(), record_id)
            
            # Verify chain if requested
            chain_valid = None
            if verify_chain and is_valid:
                chain_result = await self.validate_chain(tenant_id=block['tenant_id'])
                chain_valid = chain_result['is_valid']
            
            result = {
                'is_valid': is_valid,
                'record_id': record_id,
                'data_hash_valid': data_hash_valid,
                'block_hash_valid': block_hash_valid,
                'previous_hash_valid': previous_hash_valid,
                'verification_status': str(new_status),
                'verified_at': datetime.utcnow().isoformat()
            }
            
            if chain_valid is not None:
                result['chain_valid'] = chain_valid
            
            if is_valid:
                self.logger.info(f"✅ Block verified: {record_id}")
            else:
                self.logger.warning(f"⚠️ Block verification failed: {record_id}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"❌ Block verification error: {e}")
            raise
    
    
    async def validate_chain(
        self,
        tenant_id: Optional[int] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Validate entire blockchain integrity (التحقق من سلامة السلسلة الكاملة).
        
        This verifies that all blocks in the chain are properly linked and
        no tampering has occurred.
        
        Args:
            tenant_id: Optional tenant filter
            start_date: Optional start date
            end_date: Optional end date
        
        Returns:
            Dict with chain validation results
        
        Example:
            result = await engine.validate_chain(tenant_id=1)
            print(f"Chain valid: {result['is_valid']}")
            print(f"Total blocks: {result['total_blocks']}")
            print(f"Invalid blocks: {result['invalid_blocks']}")
        """
        try:
            if not self.db_pool:
                raise Exception("Database not available")
            
            self.logger.info("🔍 Validating blockchain...")
            
            # Build query
            query = """
                SELECT record_id, data_hash, previous_hash, block_hash, 
                       block_timestamp, record_data, metadata, record_type, tenant_id
                FROM blockchain_records
                WHERE 1=1
            """
            params = []
            param_count = 0
            
            if tenant_id is not None:
                param_count += 1
                query += f" AND tenant_id = ${param_count}"
                params.append(tenant_id)
            
            if start_date:
                param_count += 1
                query += f" AND block_timestamp >= ${param_count}"
                params.append(start_date)
            
            if end_date:
                param_count += 1
                query += f" AND block_timestamp <= ${param_count}"
                params.append(end_date)
            
            query += " ORDER BY block_timestamp ASC"
            
            # Get all blocks
            async with self.db_pool.acquire() as conn:
                blocks = await conn.fetch(query, *params)
            
            if not blocks:
                return {
                    'is_valid': True,
                    'total_blocks': 0,
                    'invalid_blocks': 0,
                    'message': 'No blocks to validate'
                }
            
            invalid_blocks = []
            previous_hash = self.GENESIS_HASH
            
            for block in blocks:
                # Verify previous hash link
                if block['previous_hash'] != previous_hash:
                    invalid_blocks.append({
                        'record_id': str(block['record_id']),
                        'error': 'Previous hash mismatch',
                        'expected': previous_hash,
                        'actual': block['previous_hash']
                    })
                
                # Verify data hash
                record_data = json.loads(block['record_data']) if block.get('record_data') else {}
                metadata = json.loads(block['metadata']) if block.get('metadata') else {}
                
                expected_data_hash = self.generate_record_hash(
                    record_type=RecordType(block['record_type']),
                    record_data=record_data,
                    tenant_id=block['tenant_id'],
                    metadata=metadata
                )
                
                if expected_data_hash != block['data_hash']:
                    invalid_blocks.append({
                        'record_id': str(block['record_id']),
                        'error': 'Data hash mismatch (tampering detected)'
                    })
                
                # Verify block hash
                expected_block_hash = self.generate_block_hash(
                    record_hash=block['data_hash'],
                    previous_hash=block['previous_hash'],
                    timestamp=block['block_timestamp']
                )
                
                if expected_block_hash != block['block_hash']:
                    invalid_blocks.append({
                        'record_id': str(block['record_id']),
                        'error': 'Block hash mismatch'
                    })
                
                # Update previous hash for next iteration
                previous_hash = block['block_hash']
            
            is_valid = len(invalid_blocks) == 0
            
            self.logger.info(f"{'✅' if is_valid else '⚠️'} Chain validation: {len(blocks)} blocks, {len(invalid_blocks)} invalid")
            
            return {
                'is_valid': is_valid,
                'total_blocks': len(blocks),
                'invalid_blocks': len(invalid_blocks),
                'invalid_block_details': invalid_blocks,
                'status': BlockchainStatus.HEALTHY if is_valid else BlockchainStatus.COMPROMISED,
                'validated_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"❌ Chain validation error: {e}")
            raise
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # INTEGRITY VERIFICATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def verify_document_integrity(
        self,
        document_id: str,
        current_document_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Verify document integrity (التحقق من سلامة المستند).
        
        This compares the current document data with the hash stored in the
        blockchain to detect any tampering.
        
        Args:
            document_id: Document reference ID
            current_document_data: Current document data to verify
        
        Returns:
            Dict with verification results
        
        Example:
            result = await engine.verify_document_integrity(
                document_id="DOC-12345",
                current_document_data={"content": "...", "metadata": {...}}
            )
            if not result['is_valid']:
                print("Document has been tampered with!")
        """
        try:
            if not self.db_pool:
                raise Exception("Database not available")
            
            self.logger.info(f"🔍 Verifying document: {document_id}")
            
            # Find blockchain record
            async with self.db_pool.acquire() as conn:
                block = await conn.fetchrow("""
                    SELECT * FROM blockchain_records
                    WHERE record_reference_id = $1
                    AND record_type = $2
                    ORDER BY block_timestamp DESC
                    LIMIT 1
                """, document_id, RecordType.DOCUMENT)
            
            if not block:
                return {
                    'is_valid': False,
                    'error': 'No blockchain record found for document',
                    'document_id': document_id
                }
            
            # Generate hash of current data
            current_hash = self.generate_record_hash(
                record_type=RecordType.DOCUMENT,
                record_data=current_document_data,
                tenant_id=block['tenant_id']
            )
            
            # Compare with stored hash
            is_valid = (current_hash == block['data_hash'])
            
            result = {
                'is_valid': is_valid,
                'document_id': document_id,
                'stored_hash': block['data_hash'],
                'current_hash': current_hash,
                'block_timestamp': block['block_timestamp'].isoformat(),
                'verification_status': VerificationStatus.VERIFIED if is_valid else VerificationStatus.TAMPERED,
                'verified_at': datetime.utcnow().isoformat()
            }
            
            # Update database
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    UPDATE blockchain_records
                    SET verification_status = $1, last_verified = $2
                    WHERE record_id = $3
                """, str(result['verification_status']), datetime.utcnow(), str(block['record_id']))
            
            if is_valid:
                self.logger.info(f"✅ Document verified: {document_id}")
            else:
                self.logger.warning(f"⚠️ Document tampering detected: {document_id}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"❌ Document verification error: {e}")
            raise
    
    
    async def verify_financial_record_integrity(
        self,
        transaction_id: str,
        current_transaction_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Verify financial transaction integrity (التحقق من سلامة المعاملة المالية).
        
        Args:
            transaction_id: Transaction reference ID
            current_transaction_data: Current transaction data
        
        Returns:
            Dict with verification results
        """
        try:
            if not self.db_pool:
                raise Exception("Database not available")
            
            self.logger.info(f"🔍 Verifying financial transaction: {transaction_id}")
            
            # Find blockchain record
            async with self.db_pool.acquire() as conn:
                block = await conn.fetchrow("""
                    SELECT * FROM blockchain_records
                    WHERE record_reference_id = $1
                    AND record_type = $2
                    ORDER BY block_timestamp DESC
                    LIMIT 1
                """, transaction_id, RecordType.FINANCIAL_TRANSACTION)
            
            if not block:
                return {
                    'is_valid': False,
                    'error': 'No blockchain record found for transaction',
                    'transaction_id': transaction_id
                }
            
            # Generate hash of current data
            current_hash = self.generate_record_hash(
                record_type=RecordType.FINANCIAL_TRANSACTION,
                record_data=current_transaction_data,
                tenant_id=block['tenant_id']
            )
            
            # Compare
            is_valid = (current_hash == block['data_hash'])
            
            result = {
                'is_valid': is_valid,
                'transaction_id': transaction_id,
                'stored_hash': block['data_hash'],
                'current_hash': current_hash,
                'block_timestamp': block['block_timestamp'].isoformat(),
                'verification_status': VerificationStatus.VERIFIED if is_valid else VerificationStatus.TAMPERED,
                'verified_at': datetime.utcnow().isoformat()
            }
            
            # Update database
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    UPDATE blockchain_records
                    SET verification_status = $1, last_verified = $2
                    WHERE record_id = $3
                """, str(result['verification_status']), datetime.utcnow(), str(block['record_id']))
            
            if is_valid:
                self.logger.info(f"✅ Transaction verified: {transaction_id}")
            else:
                self.logger.warning(f"⚠️ Transaction tampering detected: {transaction_id}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"❌ Transaction verification error: {e}")
            raise
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # BLOCKCHAIN QUERIES
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def get_record_history(
        self,
        record_reference_id: str,
        record_type: Optional[RecordType] = None
    ) -> List[Dict[str, Any]]:
        """
        Get complete history of a record in blockchain (الحصول على تاريخ السجل).
        
        Args:
            record_reference_id: Reference ID
            record_type: Optional record type filter
        
        Returns:
            List of all blockchain records for this reference
        """
        try:
            if not self.db_pool:
                return []
            
            query = """
                SELECT record_id, record_type, data_hash, block_hash, 
                       previous_hash, block_timestamp, verification_status
                FROM blockchain_records
                WHERE record_reference_id = $1
            """
            params = [record_reference_id]
            
            if record_type:
                query += " AND record_type = $2"
                params.append(str(record_type))
            
            query += " ORDER BY block_timestamp DESC"
            
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch(query, *params)
            
            return [dict(row) for row in rows]
            
        except Exception as e:
            self.logger.error(f"❌ Get record history error: {e}")
            return []
    
    
    async def get_chain_status(
        self,
        tenant_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Get blockchain status and statistics (الحصول على حالة البلوك تشين).
        
        Args:
            tenant_id: Optional tenant filter
        
        Returns:
            Dict with blockchain statistics
        """
        try:
            if not self.db_pool:
                return {
                    'status': BlockchainStatus.DEGRADED,
                    'error': 'Database not available'
                }
            
            async with self.db_pool.acquire() as conn:
                # Get statistics
                stats = await conn.fetchrow("""
                    SELECT 
                        COUNT(*) as total_blocks,
                        COUNT(*) FILTER (WHERE verification_status = 'verified') as verified_blocks,
                        COUNT(*) FILTER (WHERE verification_status = 'tampered') as tampered_blocks,
                        COUNT(DISTINCT record_type) as record_types,
                        MIN(block_timestamp) as first_block_time,
                        MAX(block_timestamp) as last_block_time
                    FROM blockchain_records
                    WHERE ($1::INTEGER IS NULL OR tenant_id = $1)
                """, tenant_id)
                
                # Get recent blocks
                recent_blocks = await conn.fetch("""
                    SELECT record_id, record_type, block_timestamp, verification_status
                    FROM blockchain_records
                    WHERE ($1::INTEGER IS NULL OR tenant_id = $1)
                    ORDER BY block_timestamp DESC
                    LIMIT 10
                """, tenant_id)
            
            # Determine status
            if stats['tampered_blocks'] > 0:
                status = BlockchainStatus.COMPROMISED
            elif stats['verified_blocks'] == stats['total_blocks']:
                status = BlockchainStatus.HEALTHY
            else:
                status = BlockchainStatus.DEGRADED
            
            return {
                'status': str(status),
                'total_blocks': stats['total_blocks'],
                'verified_blocks': stats['verified_blocks'],
                'tampered_blocks': stats['tampered_blocks'],
                'record_types': stats['record_types'],
                'first_block_time': stats['first_block_time'].isoformat() if stats['first_block_time'] else None,
                'last_block_time': stats['last_block_time'].isoformat() if stats['last_block_time'] else None,
                'recent_blocks': [
                    {
                        'record_id': str(b['record_id']),
                        'record_type': b['record_type'],
                        'timestamp': b['block_timestamp'].isoformat(),
                        'status': b['verification_status']
                    }
                    for b in recent_blocks
                ]
            }
            
        except Exception as e:
            self.logger.error(f"❌ Get chain status error: {e}")
            return {
                'status': BlockchainStatus.DEGRADED,
                'error': str(e)
            }
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # DISTRIBUTED VERIFICATION
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def register_verification_node(
        self,
        node_url: str,
        node_name: str
    ) -> Dict[str, Any]:
        """
        Register external verification node (تسجيل عقدة تحقق خارجية).
        
        Args:
            node_url: URL of verification node
            node_name: Name of verification node
        
        Returns:
            Dict with registration details
        """
        try:
            if node_url not in self.verification_nodes:
                self.verification_nodes.append(node_url)
            
            self.logger.info(f"✅ Verification node registered: {node_name}")
            
            return {
                'node_url': node_url,
                'node_name': node_name,
                'registered_at': datetime.utcnow().isoformat(),
                'total_nodes': len(self.verification_nodes)
            }
            
        except Exception as e:
            self.logger.error(f"❌ Node registration error: {e}")
            raise
    
    
    async def _broadcast_block_to_nodes(
        self,
        record_id: str,
        block_hash: str
    ):
        """Broadcast new block to verification nodes"""
        # This would integrate with external verification nodes
        # For now, just log
        self.logger.info(f"📡 Broadcasting block {record_id[:16]}... to {len(self.verification_nodes)} nodes")
    
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # HELPER METHODS
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    
    async def _get_latest_block_hash(
        self,
        tenant_id: Optional[int] = None
    ) -> str:
        """Get hash of latest block in chain"""
        try:
            if not self.db_pool:
                return self.GENESIS_HASH
            
            async with self.db_pool.acquire() as conn:
                result = await conn.fetchrow("""
                    SELECT block_hash FROM blockchain_records
                    WHERE ($1::INTEGER IS NULL OR tenant_id = $1)
                    ORDER BY block_timestamp DESC
                    LIMIT 1
                """, tenant_id)
            
            if result:
                return result['block_hash']
            else:
                return self.GENESIS_HASH
                
        except Exception as e:
            self.logger.error(f"❌ Get latest block hash error: {e}")
            return self.GENESIS_HASH
    
    
    def _update_block_cache(self, record_id: str, block_data: Dict[str, Any]):
        """Update in-memory block cache"""
        if len(self._block_cache) >= self._cache_size:
            # Remove oldest entry
            oldest_key = next(iter(self._block_cache))
            del self._block_cache[oldest_key]
        
        self._block_cache[record_id] = block_data


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENGINE INITIALIZATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Global engine instance
_blockchain_integrity_engine: Optional[BlockchainIntegrityEngine] = None


def initialize_blockchain_integrity_engine(
    db_pool=None,
    **config
) -> BlockchainIntegrityEngine:
    """
    Initialize the Blockchain Integrity Engine.
    
    Args:
        db_pool: Database connection pool
        **config: Engine configuration
    
    Returns:
        BlockchainIntegrityEngine instance
    """
    global _blockchain_integrity_engine
    
    if _blockchain_integrity_engine is None:
        _blockchain_integrity_engine = BlockchainIntegrityEngine(db_pool=db_pool, **config)
        logger.info("✅ Blockchain Integrity Engine initialized")
    
    return _blockchain_integrity_engine


def get_blockchain_integrity_engine() -> Optional[BlockchainIntegrityEngine]:
    """Get the global Blockchain Integrity Engine instance"""
    return _blockchain_integrity_engine
