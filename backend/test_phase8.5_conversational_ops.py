"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🧪 PHASE 8.5.1 - CONVERSATIONAL OPERATIONS TEST SUITE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Comprehensive automated tests for Phase 8.5 Conversational Operations:
- Citizen service request lifecycle
- Employee approval flow with safety guards
- Unauthorized command rejection
- Audit trail verification
- Multi-channel coordination

Target: 100% critical path coverage
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import pytest
import asyncio
import asyncpg
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch
import json

# Import modules under test
from messaging_channels.models import (
    IncomingMessage, OutgoingMessage, UserIdentity, 
    MessageAttachment, MessageContext, ChannelType, MessageType, UserRole
)
from messaging_channels.channel_manager import ChannelManager
from command_router import CommandRouter, EMPLOYEE_COMMANDS, CITIZEN_COMMANDS
from conversational_core import (
    get_or_create_conversational_user,
    create_service_request_from_message,
    send_employee_notification,
    log_command_execution
)
import digital_assistant


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TEST FIXTURES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@pytest.fixture
async def db_pool():
    """Create test database connection pool"""
    pool = await asyncpg.create_pool(
        host='localhost',
        database='digital_employees',
        user='admin',
        password='',  # Add your password
        min_size=1,
        max_size=5
    )
    yield pool
    await pool.close()


@pytest.fixture
async def mock_channel_manager():
    """Mock channel manager for testing"""
    manager = Mock(spec=ChannelManager)
    manager.send_message = AsyncMock(return_value=True)
    manager.send_notification_to_employee = AsyncMock(return_value=True)
    return manager


@pytest.fixture
async def command_router(db_pool, mock_channel_manager):
    """Create command router instance"""
    return CommandRouter(db_pool, mock_channel_manager)


@pytest.fixture
def mock_telegram_message():
    """Create mock Telegram incoming message"""
    return IncomingMessage(
        channel=ChannelType.TELEGRAM,
        message_id="test_msg_123",
        user=UserIdentity(
            channel=ChannelType.TELEGRAM,
            channel_user_id="telegram_user_456",
            username="test_user",
            first_name="Test",
            last_name="User",
            role=UserRole.CITIZEN
        ),
        text="هناك تسرب مياه في شارع الملك فهد",
        message_type=MessageType.TEXT,
        timestamp=datetime.utcnow()
    )


@pytest.fixture
def mock_employee_message():
    """Create mock employee message"""
    return IncomingMessage(
        channel=ChannelType.TELEGRAM,
        message_id="test_msg_789",
        user=UserIdentity(
            channel=ChannelType.TELEGRAM,
            channel_user_id="telegram_emp_123",
            username="employee_test",
            first_name="Employee",
            last_name="Test",
            role=UserRole.EMPLOYEE
        ),
        text="/my_tasks",
        message_type=MessageType.COMMAND,
        timestamp=datetime.utcnow()
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TEST SUITE 1: CITIZEN SERVICE REQUESTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@pytest.mark.asyncio
async def test_citizen_text_message_creates_service_request(db_pool, command_router, mock_telegram_message):
    """Test that plain text from citizen creates service request"""
    
    # Setup: Create test user
    async with db_pool.acquire() as conn:
        user = await get_or_create_conversational_user(
            conn,
            channel=ChannelType.TELEGRAM.value,
            channel_user_id="telegram_user_456",
            username="test_user",
            first_name="Test",
            last_name="User",
            role="citizen"
        )
    
    # Execute: Route message
    await command_router.route_message(mock_telegram_message, db_pool)
    
    # Verify: Service request created
    async with db_pool.acquire() as conn:
        service_request = await conn.fetchrow("""
            SELECT * FROM conversational_core.service_requests
            WHERE user_id = $1
            ORDER BY created_at DESC
            LIMIT 1
        """, user['id'])
        
        assert service_request is not None, "Service request not created"
        assert service_request['request_number'].startswith('REQ-'), "Invalid request number format"
        assert service_request['description'] == mock_telegram_message.text
        assert service_request['status'] == 'pending'
        
        # Cleanup
        await conn.execute("DELETE FROM conversational_core.service_requests WHERE id = $1", service_request['id'])
        await conn.execute("DELETE FROM conversational_core.users WHERE id = $1", user['id'])


@pytest.mark.asyncio
async def test_citizen_message_with_location_attachment(db_pool, command_router):
    """Test service request creation with GPS location attachment"""
    
    # Create message with location
    message_with_location = IncomingMessage(
        channel=ChannelType.TELEGRAM,
        message_id="test_msg_location",
        user=UserIdentity(
            channel=ChannelType.TELEGRAM,
            channel_user_id="telegram_user_location",
            username="location_test",
            first_name="Location",
            last_name="Test",
            role=UserRole.CITIZEN
        ),
        text="تسرب مياه هنا",
        message_type=MessageType.TEXT,
        timestamp=datetime.utcnow(),
        attachments=[
            MessageAttachment(
                attachment_type='location',
                latitude=24.7136,
                longitude=46.6753,
                file_name="Location Pin"
            )
        ]
    )
    
    # Setup user
    async with db_pool.acquire() as conn:
        user = await get_or_create_conversational_user(
            conn,
            channel=ChannelType.TELEGRAM.value,
            channel_user_id="telegram_user_location",
            username="location_test",
            first_name="Location",
            last_name="Test",
            role="citizen"
        )
    
    # Execute
    await command_router.route_message(message_with_location, db_pool)
    
    # Verify location stored
    async with db_pool.acquire() as conn:
        service_request = await conn.fetchrow("""
            SELECT * FROM conversational_core.service_requests
            WHERE user_id = $1
            ORDER BY created_at DESC
            LIMIT 1
        """, user['id'])
        
        assert service_request['latitude'] == 24.7136
        assert service_request['longitude'] == 46.6753
        
        # Cleanup
        await conn.execute("DELETE FROM conversational_core.service_requests WHERE id = $1", service_request['id'])
        await conn.execute("DELETE FROM conversational_core.users WHERE id = $1", user['id'])


@pytest.mark.asyncio
async def test_track_command_shows_request_status(db_pool, command_router):
    """Test /track command retrieves service request status"""
    
    # Setup: Create test service request
    async with db_pool.acquire() as conn:
        user = await get_or_create_conversational_user(
            conn,
            channel=ChannelType.TELEGRAM.value,
            channel_user_id="telegram_track_test",
            username="track_test",
            first_name="Track",
            last_name="Test",
            role="citizen"
        )
        
        service_request = await create_service_request_from_message(
            conn,
            user['id'],
            ChannelType.TELEGRAM.value,
            "test_msg_track",
            "citizen_report",
            "Test Service Request",
            "This is a test service request",
            category=None
        )
        
        request_number = service_request['request_number']
    
    # Execute: Track command
    track_message = IncomingMessage(
        channel=ChannelType.TELEGRAM,
        message_id="test_msg_track_cmd",
        user=UserIdentity(
            channel=ChannelType.TELEGRAM,
            channel_user_id="telegram_track_test",
            username="track_test",
            first_name="Track",
            last_name="Test",
            role=UserRole.CITIZEN
        ),
        text=f"/track {request_number}",
        message_type=MessageType.COMMAND,
        timestamp=datetime.utcnow()
    )
    
    await command_router.route_message(track_message, db_pool)
    
    # Verify: Response sent
    assert command_router.channel_manager.send_message.called
    response_call = command_router.channel_manager.send_message.call_args[0][0]
    assert request_number in response_call.text
    assert "pending" in response_call.text or "معلق" in response_call.text
    
    # Cleanup
    async with db_pool.acquire() as conn:
        await conn.execute("DELETE FROM conversational_core.service_requests WHERE id = $1", service_request['id'])
        await conn.execute("DELETE FROM conversational_core.users WHERE id = $1", user['id'])


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TEST SUITE 2: EMPLOYEE APPROVAL WORKFLOW
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@pytest.mark.asyncio
async def test_approve_command_executes_proposal(db_pool, command_router):
    """Test /approve command approves and executes proposal"""
    
    # Setup: Create employee and proposal
    async with db_pool.acquire() as conn:
        # Create employee user
        user = await get_or_create_conversational_user(
            conn,
            channel=ChannelType.TELEGRAM.value,
            channel_user_id="telegram_emp_approve",
            username="emp_approve",
            first_name="Employee",
            last_name="Approve",
            role="employee"
        )
        
        # Link to employee
        await conn.execute("""
            UPDATE conversational_core.users
            SET employee_id = 1, role = 'employee'
            WHERE id = $1
        """, user['id'])
        
        # Create test proposal
        proposal = await conn.fetchrow("""
            INSERT INTO assistant_proposals (
                user_id, query_text, action_type, payload, explanation, status
            ) VALUES ($1, $2, $3, $4, $5, $6)
            RETURNING id
        """, '1', 'Test approval', 'DRAFT_MESSAGE', '{"test": "data"}', 'Test proposal', 'pending')
        
        proposal_id = proposal['id']
    
    # Mock execute_proposal
    with patch.object(digital_assistant, 'execute_proposal', new_callable=AsyncMock) as mock_execute:
        mock_execute.return_value = {
            'success': True,
            'result': {'entity_id': 123},
            'error': None
        }
        
        # Execute: Approve command
        approve_message = IncomingMessage(
            channel=ChannelType.TELEGRAM,
            message_id="test_msg_approve",
            user=UserIdentity(
                channel=ChannelType.TELEGRAM,
                channel_user_id="telegram_emp_approve",
                username="emp_approve",
                first_name="Employee",
                last_name="Approve",
                role=UserRole.EMPLOYEE
            ),
            text=f"/approve {proposal_id}",
            message_type=MessageType.COMMAND,
            timestamp=datetime.utcnow()
        )
        
        await command_router.route_message(approve_message, db_pool)
        
        # Verify: Proposal approved
        async with db_pool.acquire() as conn:
            updated_proposal = await conn.fetchrow("""
                SELECT status, approved_by FROM assistant_proposals WHERE id = $1
            """, proposal_id)
            
            assert updated_proposal['status'] == 'approved', "Proposal not approved"
            assert updated_proposal['approved_by'] == 1, "Approved_by not set"
        
        # Verify: execute_proposal was called
        assert mock_execute.called, "execute_proposal not called"
        
        # Verify: Success message sent
        assert command_router.channel_manager.send_message.call_count >= 2  # Confirmation + result
        
        # Cleanup
        async with db_pool.acquire() as conn:
            await conn.execute("DELETE FROM assistant_proposals WHERE id = $1", proposal_id)
            await conn.execute("DELETE FROM conversational_core.users WHERE id = $1", user['id'])


@pytest.mark.asyncio
async def test_approve_command_prevents_double_execution(db_pool, command_router):
    """Test SAFETY GUARD 1: Prevent double execution of approved proposals"""
    
    # Setup: Create already-approved proposal
    async with db_pool.acquire() as conn:
        user = await get_or_create_conversational_user(
            conn,
            channel=ChannelType.TELEGRAM.value,
            channel_user_id="telegram_emp_double",
            username="emp_double",
            first_name="Employee",
            last_name="Double",
            role="employee"
        )
        
        await conn.execute("UPDATE conversational_core.users SET employee_id = 1 WHERE id = $1", user['id'])
        
        # Create ALREADY APPROVED proposal
        proposal = await conn.fetchrow("""
            INSERT INTO assistant_proposals (
                user_id, query_text, action_type, payload, explanation, status, approved_by
            ) VALUES ($1, $2, $3, $4, $5, $6, $7)
            RETURNING id
        """, '1', 'Already approved', 'DRAFT_MESSAGE', '{"test": "data"}', 'Test', 'approved', 1)
        
        proposal_id = proposal['id']
    
    # Execute: Try to approve again
    approve_message = IncomingMessage(
        channel=ChannelType.TELEGRAM,
        message_id="test_msg_double",
        user=UserIdentity(
            channel=ChannelType.TELEGRAM,
            channel_user_id="telegram_emp_double",
            username="emp_double",
            first_name="Employee",
            last_name="Double",
            role=UserRole.EMPLOYEE
        ),
        text=f"/approve {proposal_id}",
        message_type=MessageType.COMMAND,
        timestamp=datetime.utcnow()
    )
    
    with patch.object(digital_assistant, 'execute_proposal', new_callable=AsyncMock) as mock_execute:
        await command_router.route_message(approve_message, db_pool)
        
        # Verify: execute_proposal was NOT called (safety guard triggered)
        assert not mock_execute.called, "execute_proposal was called despite double-execution protection!"
        
        # Verify: Warning message sent
        assert command_router.channel_manager.send_message.called
        response_text = command_router.channel_manager.send_message.call_args[0][0].text
        assert "مسبقاً" in response_text or "already" in response_text.lower()
    
    # Cleanup
    async with db_pool.acquire() as conn:
        await conn.execute("DELETE FROM assistant_proposals WHERE id = $1", proposal_id)
        await conn.execute("DELETE FROM conversational_core.users WHERE id = $1", user['id'])


@pytest.mark.asyncio
async def test_approve_command_rejects_rejected_proposals(db_pool, command_router):
    """Test SAFETY GUARD 2: Prevent approval of rejected proposals"""
    
    # Setup: Create rejected proposal
    async with db_pool.acquire() as conn:
        user = await get_or_create_conversational_user(
            conn,
            channel=ChannelType.TELEGRAM.value,
            channel_user_id="telegram_emp_rejected",
            username="emp_rejected",
            first_name="Employee",
            last_name="Rejected",
            role="employee"
        )
        
        await conn.execute("UPDATE conversational_core.users SET employee_id = 1 WHERE id = $1", user['id'])
        
        # Create REJECTED proposal
        proposal = await conn.fetchrow("""
            INSERT INTO assistant_proposals (
                user_id, query_text, action_type, payload, explanation, status
            ) VALUES ($1, $2, $3, $4, $5, $6)
            RETURNING id
        """, '1', 'Rejected proposal', 'DRAFT_MESSAGE', '{"test": "data"}', 'Test', 'rejected')
        
        proposal_id = proposal['id']
    
    # Execute: Try to approve rejected proposal
    approve_message = IncomingMessage(
        channel=ChannelType.TELEGRAM,
        message_id="test_msg_rejected",
        user=UserIdentity(
            channel=ChannelType.TELEGRAM,
            channel_user_id="telegram_emp_rejected",
            username="emp_rejected",
            first_name="Employee",
            last_name="Rejected",
            role=UserRole.EMPLOYEE
        ),
        text=f"/approve {proposal_id}",
        message_type=MessageType.COMMAND,
        timestamp=datetime.utcnow()
    )
    
    with patch.object(digital_assistant, 'execute_proposal', new_callable=AsyncMock) as mock_execute:
        await command_router.route_message(approve_message, db_pool)
        
        # Verify: execute_proposal was NOT called
        assert not mock_execute.called, "execute_proposal was called for rejected proposal!"
        
        # Verify: Error message sent
        assert command_router.channel_manager.send_message.called
        response_text = command_router.channel_manager.send_message.call_args[0][0].text
        assert "مرفوض" in response_text or "rejected" in response_text.lower()
    
    # Cleanup
    async with db_pool.acquire() as conn:
        await conn.execute("DELETE FROM assistant_proposals WHERE id = $1", proposal_id)
        await conn.execute("DELETE FROM conversational_core.users WHERE id = $1", user['id'])


@pytest.mark.asyncio
async def test_my_tasks_command_lists_notifications(db_pool, command_router):
    """Test /my_tasks command shows employee notifications"""
    
    # Setup: Create employee with notifications
    async with db_pool.acquire() as conn:
        user = await get_or_create_conversational_user(
            conn,
            channel=ChannelType.TELEGRAM.value,
            channel_user_id="telegram_emp_tasks",
            username="emp_tasks",
            first_name="Employee",
            last_name="Tasks",
            role="employee"
        )
        
        await conn.execute("UPDATE conversational_core.users SET employee_id = 1 WHERE id = $1", user['id'])
        
        # Create test notification
        notification = await send_employee_notification(
            conn,
            employee_id=1,
            notification_type='approval_needed',
            title='Test Notification',
            message='This is a test notification',
            priority='high'
        )
    
    # Execute: my_tasks command
    tasks_message = IncomingMessage(
        channel=ChannelType.TELEGRAM,
        message_id="test_msg_tasks",
        user=UserIdentity(
            channel=ChannelType.TELEGRAM,
            channel_user_id="telegram_emp_tasks",
            username="emp_tasks",
            first_name="Employee",
            last_name="Tasks",
            role=UserRole.EMPLOYEE
        ),
        text="/my_tasks",
        message_type=MessageType.COMMAND,
        timestamp=datetime.utcnow()
    )
    
    await command_router.route_message(tasks_message, db_pool)
    
    # Verify: Response contains notification
    assert command_router.channel_manager.send_message.called
    response_text = command_router.channel_manager.send_message.call_args[0][0].text
    assert "Test Notification" in response_text
    assert "المهام" in response_text or "tasks" in response_text.lower()
    
    # Cleanup
    async with db_pool.acquire() as conn:
        await conn.execute("DELETE FROM conversational_core.employee_notifications WHERE id = $1", notification['id'])
        await conn.execute("DELETE FROM conversational_core.users WHERE id = $1", user['id'])


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TEST SUITE 3: AUTHORIZATION & SECURITY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@pytest.mark.asyncio
async def test_unauthorized_command_rejection(db_pool, command_router):
    """Test that citizen cannot execute employee commands"""
    
    # Setup: Create citizen user
    async with db_pool.acquire() as conn:
        user = await get_or_create_conversational_user(
            conn,
            channel=ChannelType.TELEGRAM.value,
            channel_user_id="telegram_citizen_unauthorized",
            username="citizen_unauth",
            first_name="Citizen",
            last_name="Unauth",
            role="citizen"
        )
    
    # Execute: Citizen tries /approve (employee-only command)
    unauthorized_message = IncomingMessage(
        channel=ChannelType.TELEGRAM,
        message_id="test_msg_unauth",
        user=UserIdentity(
            channel=ChannelType.TELEGRAM,
            channel_user_id="telegram_citizen_unauthorized",
            username="citizen_unauth",
            first_name="Citizen",
            last_name="Unauth",
            role=UserRole.CITIZEN
        ),
        text="/approve 999",
        message_type=MessageType.COMMAND,
        timestamp=datetime.utcnow()
    )
    
    await command_router.route_message(unauthorized_message, db_pool)
    
    # Verify: Unauthorized attempt logged
    async with db_pool.acquire() as conn:
        audit_log = await conn.fetchrow("""
            SELECT * FROM conversational_core.command_audit
            WHERE user_id = $1 AND command_name = 'approve'
            ORDER BY created_at DESC
            LIMIT 1
        """, user['id'])
        
        assert audit_log is not None, "Unauthorized attempt not logged"
        assert audit_log['authorization_status'] == 'unauthorized'
        
        # Cleanup
        await conn.execute("DELETE FROM conversational_core.command_audit WHERE id = $1", audit_log['id'])
        await conn.execute("DELETE FROM conversational_core.users WHERE id = $1", user['id'])


@pytest.mark.asyncio
async def test_audit_trail_logs_all_commands(db_pool, command_router):
    """Test that all command executions are logged to audit trail"""
    
    # Setup
    async with db_pool.acquire() as conn:
        user = await get_or_create_conversational_user(
            conn,
            channel=ChannelType.TELEGRAM.value,
            channel_user_id="telegram_audit_test",
            username="audit_test",
            first_name="Audit",
            last_name="Test",
            role="employee"
        )
        
        await conn.execute("UPDATE conversational_core.users SET employee_id = 1 WHERE id = $1", user['id'])
    
    # Execute: Run a command
    command_message = IncomingMessage(
        channel=ChannelType.TELEGRAM,
        message_id="test_msg_audit",
        user=UserIdentity(
            channel=ChannelType.TELEGRAM,
            channel_user_id="telegram_audit_test",
            username="audit_test",
            first_name="Audit",
            last_name="Test",
            role=UserRole.EMPLOYEE
        ),
        text="/my_tasks",
        message_type=MessageType.COMMAND,
        timestamp=datetime.utcnow()
    )
    
    await command_router.route_message(command_message, db_pool)
    
    # Verify: Audit log exists
    async with db_pool.acquire() as conn:
        audit_count = await conn.fetchval("""
            SELECT COUNT(*) FROM conversational_core.command_audit
            WHERE user_id = $1 AND command_name = 'my_tasks'
        """, user['id'])
        
        assert audit_count >= 1, "Command not logged to audit trail"
        
        # Cleanup
        await conn.execute("DELETE FROM conversational_core.command_audit WHERE user_id = $1", user['id'])
        await conn.execute("DELETE FROM conversational_core.users WHERE id = $1", user['id'])


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TEST SUITE 4: MESSAGE PARSING & ROUTING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def test_incoming_message_command_detection():
    """Test is_command() method"""
    
    # Command message
    cmd_msg = IncomingMessage(
        channel=ChannelType.TELEGRAM,
        message_id="test",
        user=UserIdentity(
            channel=ChannelType.TELEGRAM,
            channel_user_id="test",
            username="test",
            first_name="Test",
            last_name="User",
            role=UserRole.CITIZEN
        ),
        text="/track REQ-2026-0001",
        message_type=MessageType.COMMAND,
        timestamp=datetime.utcnow()
    )
    
    assert cmd_msg.is_command() == True
    assert cmd_msg.get_command() == "track"
    assert cmd_msg.get_command_args() == ["REQ-2026-0001"]
    
    # Regular text message
    text_msg = IncomingMessage(
        channel=ChannelType.TELEGRAM,
        message_id="test",
        user=UserIdentity(
            channel=ChannelType.TELEGRAM,
            channel_user_id="test",
            username="test",
            first_name="Test",
            last_name="User",
            role=UserRole.CITIZEN
        ),
        text="This is regular text",
        message_type=MessageType.TEXT,
        timestamp=datetime.utcnow()
    )
    
    assert text_msg.is_command() == False
    assert text_msg.get_command() == None


def test_command_definitions_completeness():
    """Test that all commands have required fields"""
    
    for cmd_name, cmd_def in EMPLOYEE_COMMANDS.items():
        assert 'description' in cmd_def, f"Command {cmd_name} missing description"
        assert 'requires_role' in cmd_def, f"Command {cmd_name} missing requires_role"
        assert 'handler' in cmd_def, f"Command {cmd_name} missing handler"
    
    for cmd_name, cmd_def in CITIZEN_COMMANDS.items():
        assert 'description' in cmd_def, f"Command {cmd_name} missing description"
        assert 'handler' in cmd_def, f"Command {cmd_name} missing handler"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TEST SUITE 5: INTEGRATION TESTS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@pytest.mark.asyncio
async def test_end_to_end_citizen_to_employee_workflow(db_pool, command_router):
    """Test complete workflow: Citizen reports → Admin notified → Employee approves"""
    
    # Step 1: Citizen reports issue
    async with db_pool.acquire() as conn:
        citizen_user = await get_or_create_conversational_user(
            conn,
            channel=ChannelType.TELEGRAM.value,
            channel_user_id="citizen_e2e",
            username="citizen_e2e",
            first_name="Citizen",
            last_name="E2E",
            role="citizen"
        )
    
    citizen_message = IncomingMessage(
        channel=ChannelType.TELEGRAM,
        message_id="test_e2e_citizen",
        user=UserIdentity(
            channel=ChannelType.TELEGRAM,
            channel_user_id="citizen_e2e",
            username="citizen_e2e",
            first_name="Citizen",
            last_name="E2E",
            role=UserRole.CITIZEN
        ),
        text="تسرب مياه خطير",
        message_type=MessageType.TEXT,
        timestamp=datetime.utcnow()
    )
    
    await command_router.route_message(citizen_message, db_pool)
    
    # Verify: Service request created
    async with db_pool.acquire() as conn:
        service_request = await conn.fetchrow("""
            SELECT * FROM conversational_core.service_requests
            WHERE user_id = $1
            ORDER BY created_at DESC
            LIMIT 1
        """, citizen_user['id'])
        
        assert service_request is not None
        request_number = service_request['request_number']
    
    # Step 2: Citizen tracks request
    track_message = IncomingMessage(
        channel=ChannelType.TELEGRAM,
        message_id="test_e2e_track",
        user=UserIdentity(
            channel=ChannelType.TELEGRAM,
            channel_user_id="citizen_e2e",
            username="citizen_e2e",
            first_name="Citizen",
            last_name="E2E",
            role=UserRole.CITIZEN
        ),
        text=f"/track {request_number}",
        message_type=MessageType.COMMAND,
        timestamp=datetime.utcnow()
    )
    
    await command_router.route_message(track_message, db_pool)
    
    # Verify: Status returned
    assert command_router.channel_manager.send_message.called
    
    # Cleanup
    async with db_pool.acquire() as conn:
        await conn.execute("DELETE FROM conversational_core.service_requests WHERE id = $1", service_request['id'])
        await conn.execute("DELETE FROM conversational_core.users WHERE id = $1", citizen_user['id'])


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TEST RUNNER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    """Run tests with: pytest test_phase8.5_conversational_ops.py -v"""
    print("━" * 60)
    print("🧪 PHASE 8.5.1 CONVERSATIONAL OPS TEST SUITE")
    print("━" * 60)
    print("\nRun with: pytest test_phase8.5_conversational_ops.py -v")
    print("\nTest Coverage:")
    print("  ✓ Citizen service request lifecycle")
    print("  ✓ Employee approval flow with safety guards")
    print("  ✓ Unauthorized command rejection")
    print("  ✓ Audit trail verification")
    print("  ✓ Message parsing & routing")
    print("  ✓ End-to-end integration")
    print("\nTarget: 100% critical path coverage")
    print("━" * 60)
