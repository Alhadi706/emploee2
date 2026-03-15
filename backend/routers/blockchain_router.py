"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
BLOCKCHAIN INTEGRITY ROUTER (PHASE 22)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Purpose:
    REST API endpoints for blockchain integrity verification

Endpoints:
    POST   /api/v1/blockchain/record - Create blockchain record
    POST   /api/v1/blockchain/ verify/{record_id} - Verify record
    GET    /api/v1/blockchain/chain/status - Get chain status
    POST   /api/v1/blockchain/verify/document - Verify document integrity
    POST   /api/v1/blockchain/verify/financial - Verify financial record
    POST   /api/v1/blockchain/chain/validate - Validate entire chain
    GET    /api/v1/blockchain/history/{reference_id} - Get record history
    GET    /api/v1/blockchain/records - List blockchain records
    GET    /api/v1/blockchain/alerts - Get tamper alerts
    POST   /api/v1/blockchain/node/register - Register verification node

Created: March 7, 2026
Version: 1.0.0
Status: Production Ready
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
import logging

from blockchain_integrity_engine import (
    get_blockchain_integrity_engine,
    RecordType,
    VerificationStatus,
    BlockchainStatus
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ROUTER SETUP
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

router = APIRouter(
    prefix="/api/v1/blockchain",
    tags=["Blockchain Integrity"],
    responses={
        404: {"description": "Not found"},
        500: {"description": "Internal server error"}
    }
)

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PYDANTIC MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class CreateBlockchainRecordRequest(BaseModel):
    """Request model for creating blockchain record"""
    record_type: RecordType = Field(..., description="Type of record")
    record_reference_id: str = Field(..., description="Reference ID to original record")
    record_data: Dict[str, Any] = Field(..., description="Record data to hash")
    tenant_id: Optional[int] = Field(None, description="Optional tenant ID")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Optional metadata")
    
    class Config:
        json_schema_extra = {
            "example": {
                "record_type": "financial_transaction",
                "record_reference_id": "TXN-12345",
                "record_data": {
                    "transaction_id": "TXN-12345",
                    "amount": 5000.00,
                    "from_account": "ACC-001",
                    "to_account": "ACC-002",
                    "status": "completed"
                },
                "tenant_id": 1,
                "metadata": {
                    "department": "Finance",
                    "approved_by": "manager@example.com"
                }
            }
        }


class VerifyDocumentRequest(BaseModel):
    """Request model for document verification"""
    document_id: str = Field(..., description="Document ID to verify")
    current_document_data: Dict[str, Any] = Field(..., description="Current document data")
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_id": "DOC-98765",
                "current_document_data": {
                    "title": "Official Report",
                    "content": "Report content...",
                    "author": "admin@example.com",
                    "version": "1.0"
                }
            }
        }


class VerifyFinancialRecordRequest(BaseModel):
    """Request model for financial record verification"""
    transaction_id: str = Field(..., description="Transaction ID to verify")
    current_transaction_data: Dict[str, Any] = Field(..., description="Current transaction data")
    
    class Config:
        json_schema_extra = {
            "example": {
                "transaction_id": "TXN-12345",
                "current_transaction_data": {
                    "amount": 5000.00,
                    "status": "completed",
                    "timestamp": "2026-03-07T10:30:00Z"
                }
            }
        }


class ValidateChainRequest(BaseModel):
    """Request model for chain validation"""
    tenant_id: Optional[int] = Field(None, description="Optional tenant filter")
    start_date: Optional[datetime] = Field(None, description="Optional start date")
    end_date: Optional[datetime] = Field(None, description="Optional end date")
    
    class Config:
        json_schema_extra = {
            "example": {
                "tenant_id": 1,
                "start_date": "2026-01-01T00:00:00Z",
                "end_date": "2026-03-07T23:59:59Z"
            }
        }


class RegisterVerificationNodeRequest(BaseModel):
    """Request model for registering verification node"""
    node_name: str = Field(..., description="Node name")
    node_url: str = Field(..., description="Node URL")
    
    class Config:
        json_schema_extra = {
            "example": {
                "node_name": "External Verifier 1",
                "node_url": "https://verifier1.example.com"
            }
        }


class BlockchainRecordResponse(BaseModel):
    """Response model for blockchain record"""
    record_id: str
    record_type: str
    record_reference_id: str
    data_hash: str
    previous_hash: str
    block_hash: str
    block_timestamp: str
    verification_status: str


class VerificationResponse(BaseModel):
    """Response model for verification"""
    is_valid: bool
    record_id: Optional[str] = None
    data_hash_valid: Optional[bool] = None
    block_hash_valid: Optional[bool] = None
    previous_hash_valid: Optional[bool] = None
    verification_status: str
    verified_at: str
    error: Optional[str] = None


class ChainStatusResponse(BaseModel):
    """Response model for chain status"""
    status: str
    total_blocks: int
    verified_blocks: int
    tampered_blocks: int
    record_types: int
    first_block_time: Optional[str]
    last_block_time: Optional[str]


class ChainValidationResponse(BaseModel):
    """Response model for chain validation"""
    is_valid: bool
    total_blocks: int
    invalid_blocks: int
    status: str
    validated_at: str
    invalid_block_details: Optional[List[Dict[str, Any]]] = None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: CREATE BLOCKCHAIN RECORD
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/record",
    response_model=BlockchainRecordResponse,
    summary="Create Blockchain Record (إنشاء سجل بلوك تشين)",
    description="""
    Create a new immutable blockchain record for critical data.
    
    **Record Types:**
    - document: Official documents
    - financial_transaction: Financial records
    - official_decision: Government decisions
    - audit_log: Audit trail
    - governance_record: Governance records
    - contract: Legal contracts
    - certificate: Digital certificates
    
    **Features:**
    - SHA-256 hash generation
    - Block linking with previous hash
    - Tamper-proof storage
    - Automatic verification
    """
)
async def create_blockchain_record(request: CreateBlockchainRecordRequest):
    """Create blockchain record"""
    try:
        engine = get_blockchain_integrity_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Blockchain Integrity Engine not available"
            )
        
        logger.info(f"🔐 Creating blockchain record: {request.record_type} - {request.record_reference_id}")
        
        # Create block
        result = await engine.create_block(
            record_type=request.record_type,
            record_reference_id=request.record_reference_id,
            record_data=request.record_data,
            tenant_id=request.tenant_id,
            metadata=request.metadata
        )
        
        return BlockchainRecordResponse(**result)
        
    except Exception as e:
        logger.error(f"❌ Create blockchain record error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: VERIFY RECORD
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/verify/{record_id}",
    response_model=VerificationResponse,
    summary="Verify Blockchain Record (التحقق من سجل البلوك تشين)",
    description="""
    Verify the integrity of a blockchain record.
    
    **Verification Checks:**
    1. Data hash matches record data
    2. Block hash is correct
    3. Previous hash links to previous block
    4. No tampering detected
    
    **Use Cases:**
    - Regular integrity audits
    - Tamper detection
    - Compliance verification
    """
)
async def verify_blockchain_record(
    record_id: str,
    verify_chain: bool = Query(False, description="Verify entire chain up to this block")
):
    """Verify blockchain record"""
    try:
        engine = get_blockchain_integrity_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Blockchain Integrity Engine not available"
            )
        
        logger.info(f"🔍 Verifying blockchain record: {record_id}")
        
        # Verify block
        result = await engine.verify_block(record_id, verify_chain=verify_chain)
        
        return VerificationResponse(**result)
        
    except Exception as e:
        logger.error(f"❌ Verify blockchain record error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: GET CHAIN STATUS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/chain/status",
    response_model=ChainStatusResponse,
    summary="Get Blockchain Chain Status (حالة سلسلة البلوك تشين)",
    description="""
    Get the current status and statistics of the blockchain.
    
    **Status Values:**
    - healthy: All blocks verified, no issues
    - degraded: Some blocks pending verification
    - compromised: Tampered blocks detected
    - rebuilding: Chain being rebuilt
    
    **Metrics:**
    - Total blocks
    - Verified blocks
    - Tampered blocks
    - Record types
    - Time range
    """
)
async def get_chain_status(
    tenant_id: Optional[int] = Query(None, description="Optional tenant filter")
):
    """Get blockchain chain status"""
    try:
        engine = get_blockchain_integrity_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Blockchain Integrity Engine not available"
            )
        
        logger.info("📊 Getting blockchain chain status")
        
        # Get status
        status = await engine.get_chain_status(tenant_id=tenant_id)
        
        return ChainStatusResponse(**status)
        
    except Exception as e:
        logger.error(f"❌ Get chain status error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: VERIFY DOCUMENT INTEGRITY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/verify/document",
    summary="Verify Document Integrity (التحقق من سلامة المستند)",
    description="""
    Verify that a document has not been tampered with since blockchain registration.
    
    **Process:**
    1. Retrieve blockchain record for document
    2. Generate hash of current document data
    3. Compare with stored hash
    4. Report any discrepancies
    
    **Use Cases:**
    - Document authenticity verification
    - Audit trail validation
    - Compliance checks
    - Legal evidence verification
    """
)
async def verify_document_integrity(request: VerifyDocumentRequest):
    """Verify document integrity"""
    try:
        engine = get_blockchain_integrity_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Blockchain Integrity Engine not available"
            )
        
        logger.info(f"🔍 Verifying document integrity: {request.document_id}")
        
        # Verify document
        result = await engine.verify_document_integrity(
            document_id=request.document_id,
            current_document_data=request.current_document_data
        )
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Verify document integrity error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: VERIFY FINANCIAL RECORD INTEGRITY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/verify/financial",
    summary="Verify Financial Record Integrity (التحقق من سلامة السجل المالي)",
    description="""
    Verify that a financial transaction has not been altered.
    
    **Critical for:**
    - Financial audits
    - Fraud detection
    - Regulatory compliance
    - Transaction disputes
    
    **Detects:**
    - Amount modifications
    - Status changes
    - Account alterations
    - Timestamp tampering
    """
)
async def verify_financial_record_integrity(request: VerifyFinancialRecordRequest):
    """Verify financial record integrity"""
    try:
        engine = get_blockchain_integrity_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Blockchain Integrity Engine not available"
            )
        
        logger.info(f"🔍 Verifying financial record integrity: {request.transaction_id}")
        
        # Verify financial record
        result = await engine.verify_financial_record_integrity(
            transaction_id=request.transaction_id,
            current_transaction_data=request.current_transaction_data
        )
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Verify financial record integrity error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: VALIDATE ENTIRE CHAIN
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/chain/validate",
    response_model=ChainValidationResponse,
    summary="Validate Entire Blockchain (التحقق من السلسلة الكاملة)",
    description="""
    Validate the integrity of the entire blockchain.
    
    **Validation Process:**
    1. Retrieve all blocks in chronological order
    2. Verify each block's hashes
    3. Verify chain linkage (previous_hash)
    4. Detect any broken links or tampering
    5. Generate comprehensive report
    
    **Use Cases:**
    - Scheduled integrity audits
    - Post-incident verification
    - Compliance reporting
    - System health checks
    """
)
async def validate_blockchain_chain(request: ValidateChainRequest):
    """Validate entire blockchain chain"""
    try:
        engine = get_blockchain_integrity_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Blockchain Integrity Engine not available"
            )
        
        logger.info("🔍 Validating entire blockchain chain")
        
        # Validate chain
        result = await engine.validate_chain(
            tenant_id=request.tenant_id,
            start_date=request.start_date,
            end_date=request.end_date
        )
        
        return ChainValidationResponse(**result)
        
    except Exception as e:
        logger.error(f"❌ Validate chain error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: GET RECORD HISTORY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/history/{reference_id}",
    summary="Get Record History (تاريخ السجل)",
    description="""
    Get complete blockchain history for a specific record.
    
    **Returns:**
    - All blockchain entries for the record
    - Chronological order
    - Hash values
    - Verification status
    - Timestamps
    
    **Use Cases:**
    - Audit trails
    - Version history
    - Change tracking
    - Compliance reporting
    """
)
async def get_record_history(
    reference_id: str,
    record_type: Optional[RecordType] = Query(None, description="Optional record type filter")
):
    """Get record blockchain history"""
    try:
        engine = get_blockchain_integrity_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Blockchain Integrity Engine not available"
            )
        
        logger.info(f"📜 Getting record history: {reference_id}")
        
        # Get history
        history = await engine.get_record_history(
            record_reference_id=reference_id,
            record_type=record_type
        )
        
        return {
            "reference_id": reference_id,
            "record_type": str(record_type) if record_type else "all",
            "total_records": len(history),
            "history": history
        }
        
    except Exception as e:
        logger.error(f"❌ Get record history error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: LIST BLOCKCHAIN RECORDS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/records",
    summary="List Blockchain Records (قائمة سجلات البلوك تشين)",
    description="List blockchain records with filtering options"
)
async def list_blockchain_records(
    record_type: Optional[RecordType] = Query(None, description="Filter by record type"),
    verification_status: Optional[VerificationStatus] = Query(None, description="Filter by status"),
    tenant_id: Optional[int] = Query(None, description="Filter by tenant"),
    limit: int = Query(50, ge=1, le=500, description="Maximum results")
):
    """List blockchain records"""
    try:
        engine = get_blockchain_integrity_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Blockchain Integrity Engine not available"
            )
        
        if not engine.db_pool:
            return {"records": [], "total": 0}
        
        # Build query
        query = "SELECT * FROM blockchain_records WHERE 1=1"
        params = []
        param_count = 0
        
        if record_type:
            param_count += 1
            query += f" AND record_type = ${param_count}"
            params.append(str(record_type))
        
        if verification_status:
            param_count += 1
            query += f" AND verification_status = ${param_count}"
            params.append(str(verification_status))
        
        if tenant_id is not None:
            param_count += 1
            query += f" AND tenant_id = ${param_count}"
            params.append(tenant_id)
        
        param_count += 1
        query += f" ORDER BY block_timestamp DESC LIMIT ${param_count}"
        params.append(limit)
        
        # Execute query
        async with engine.db_pool.acquire() as conn:
            rows = await conn.fetch(query, *params)
        
        records = [
            {
                'record_id': str(row['record_id']),
                'record_type': row['record_type'],
                'record_reference_id': row['record_reference_id'],
                'data_hash': row['data_hash'],
                'block_hash': row['block_hash'],
                'block_timestamp': row['block_timestamp'].isoformat(),
                'verification_status': row['verification_status']
            }
            for row in rows
        ]
        
        return {
            "records": records,
            "total": len(records)
        }
        
    except Exception as e:
        logger.error(f"❌ List blockchain records error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: GET TAMPER ALERTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get(
    "/alerts",
    summary="Get Tamper Alerts (تنبيهات التلاعب)",
    description="""
    Get tamper detection alerts.
    
    **Alert Types:**
    - hash_mismatch: Data hash doesn't match
    - chain_break: Previous hash link broken
    - data_tampering: Record data modified
    - missing_block: Block missing from chain
    
    **Severity Levels:**
    - critical: Immediate action required
    - high: Investigate soon
    - medium: Review when possible
    - low: Informational
    """
)
async def get_tamper_alerts(
    severity: Optional[str] = Query(None, description="Filter by severity"),
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(50, ge=1, le=500)
):
    """Get tamper alerts"""
    try:
        engine = get_blockchain_integrity_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Blockchain Integrity Engine not available"
            )
        
        if not engine.db_pool:
            return {"alerts": [], "total": 0}
        
        # Build query
        query = "SELECT * FROM tamper_alerts WHERE 1=1"
        params = []
        param_count = 0
        
        if severity:
            param_count += 1
            query += f" AND alert_severity = ${param_count}"
            params.append(severity)
        
        if status:
            param_count += 1
            query += f" AND alert_status = ${param_count}"
            params.append(status)
        
        param_count += 1
        query += f" ORDER BY detected_at DESC LIMIT ${param_count}"
        params.append(limit)
        
        # Execute query
        async with engine.db_pool.acquire() as conn:
            rows = await conn.fetch(query, *params)
        
        alerts = [
            {
                'alert_id': str(row['alert_id']),
                'record_id': str(row['record_id']),
                'record_type': row['record_type'],
                'record_reference_id': row['record_reference_id'],
                'alert_severity': row['alert_severity'],
                'alert_type': row['alert_type'],
                'detected_at': row['detected_at'].isoformat(),
                'alert_status': row['alert_status']
            }
            for row in rows
        ]
        
        return {
            "alerts": alerts,
            "total": len(alerts)
        }
        
    except Exception as e:
        logger.error(f"❌ Get tamper alerts error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT: REGISTER VERIFICATION NODE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post(
    "/node/register",
    summary="Register Verification Node (تسجيل عقدة تحقق)",
    description="""
    Register an external verification node for distributed verification.
    
    **Distributed Verification:**
    - Multiple nodes verify each block
    - Consensus-based verification
    - Enhanced security
    - Reduced single point of failure
    
    **Node Requirements:**
    - HTTPS endpoint
    - API authentication
    - Uptime > 95%
    - Response time < 1000ms
    """
)
async def register_verification_node(request: RegisterVerificationNodeRequest):
    """Register external verification node"""
    try:
        engine = get_blockchain_integrity_engine()
        
        if not engine:
            raise HTTPException(
                status_code=503,
                detail="Blockchain Integrity Engine not available"
            )
        
        logger.info(f"📡 Registering verification node: {request.node_name}")
        
        # Register node
        result = await engine.register_verification_node(
            node_url=request.node_url,
            node_name=request.node_name
        )
        
        return {
            "message": "Verification node registered successfully",
            **result
        }
        
    except Exception as e:
        logger.error(f"❌ Register verification node error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
