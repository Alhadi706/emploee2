"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔥 PHASE 10: COMMAND_ROUTER.PY CODE CHANGES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Implementation guide for integrating Phase 10 UX improvements
into command_router.py

CRITICAL: These changes implement Phase 9 findings
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

# ============================================================================
# STEP 1: ADD IMPORTS (Top of command_router.py)
# ============================================================================

# Add these imports after existing imports:
"""
from BOT_RESPONSE_TEMPLATES import (
    ResponseTemplates,
    calculate_sla_remaining,
    format_sla_countdown,
    should_escalate
)
"""

# ============================================================================
# STEP 2: ADD /START COMMAND TO COMMAND DEFINITIONS
# ============================================================================

# Add to CITIZEN_COMMANDS dictionary:
"""
CITIZEN_COMMANDS = {
    'start': {
        'description': 'القائمة الرئيسية',
        'handler': 'handle_start'
    },
    'track': {
        'description': 'تتبع طلبك',
        'args': ['request_number'],
        'handler': 'handle_track'
    },
    # ... existing commands
}
"""

# Add to EMPLOYEE_COMMANDS dictionary:
"""
EMPLOYEE_COMMANDS = {
    'start': {
        'description': 'لوحة التحكم',
        'requires_role': 'employee',
        'handler': 'handle_start'
    },
    'my_tasks': {
        'description': 'عرض مهامك الحالية',
        'requires_role': 'employee',
        'handler': 'handle_my_tasks'
    },
    # ... existing commands
}
"""

# ============================================================================
# STEP 3: IMPLEMENT /START HANDLER (Add to CommandRouter class)
# ============================================================================

"""
async def handle_start(self, message: IncomingMessage, args: list):
    '''
    /start command - Role-specific welcome message
    
    Shows:
    - Citizen: Top 5 actions + examples
    - Employee: Role-specific tasks
    - Manager: Pending approvals + performance summary
    '''
    try:
        async with self.pool.acquire() as conn:
            # Get user info
            user = await conn.fetchrow('''
                SELECT id, username, first_name, role, employee_id
                FROM conversational_core.users
                WHERE channel = $1 AND channel_user_id = $2
            ''', message.channel.value, message.user.channel_user_id)
            
            if not user:
                # Create new user
                await conn.execute('''
                    INSERT INTO conversational_core.users (
                        channel, channel_user_id, username, first_name, 
                        role, is_active, created_at
                    ) VALUES ($1, $2, $3, $4, 'citizen', true, CURRENT_TIMESTAMP)
                ''', message.channel.value, message.user.channel_user_id,
                    message.user.username or '', message.user.first_name or 'المواطن')
                
                # Send citizen welcome
                response = ResponseTemplates.start_citizen(
                    user_name=message.user.first_name or 'المواطن'
                )
                await self._send_response(message, response)
                return
            
            # Route based on role
            if user['role'] == 'citizen':
                response = ResponseTemplates.start_citizen(
                    user_name=user['first_name'] or 'المواطن'
                )
            
            elif user['role'] in ['employee', 'front_desk', 'technician']:
                response = ResponseTemplates.start_employee(
                    user_name=user['first_name'],
                    role=user['role']
                )
            
            elif user['role'] in ['manager', 'admin']:
                # Get pending approvals count
                pending_count = await conn.fetchval('''
                    SELECT COUNT(*)
                    FROM assistant_proposals
                    WHERE status = 'pending'
                ''') or 0
                
                # Get overdue count
                overdue_count = await conn.fetchval('''
                    SELECT COUNT(*)
                    FROM assistant_proposals
                    WHERE status = 'pending'
                    AND created_at < CURRENT_TIMESTAMP - INTERVAL '4 hours'
                ''') or 0
                
                response = ResponseTemplates.start_manager(
                    user_name=user['first_name'],
                    department='الصيانة',  # TODO: Get from employee record
                    pending_count=pending_count,
                    overdue_count=overdue_count
                )
            
            else:
                response = ResponseTemplates.start_citizen(user_name=user['first_name'])
            
            await self._send_response(message, response)
    
    except Exception as e:
        logger.error(f\"Error in handle_start: {e}\", exc_info=True)
        await self._send_response(message, \"❌ خطأ في تحميل القائمة الرئيسية\")
"""

# ============================================================================
# STEP 4: UPDATE handle_approve WITH SLA COUNTDOWN
# ============================================================================

"""
# Replace the approval notification section in handle_approve() with:

# After approval succeeds, send notification to citizen with context
citizen_message = await conn.fetchval('''
    SELECT u.first_name
    FROM conversational_core.users u
    WHERE u.id = $1
''', proposal['user_id'])

# Calculate SLA remaining
sla_remaining = calculate_sla_remaining(proposal['created_at'], sla_hours=4)

# Send approval notification to manager (if this was a different manager)
# Get proposal details for context
payload = json.loads(proposal['payload'])
request_type = payload.get('request_type', 'صيانة')
location = payload.get('location', 'غير محدد')
cost = payload.get('cost', 0)

# Send confirmation to approving manager
response = ResponseTemplates.approval_confirmed(
    proposal_id=proposal_id,
    request_type=request_type,
    location=location,
    cost=cost,
    pending_count=0  # TODO: Query remaining pending
)

await self._send_response(message, response)

# Auto-send status update to citizen
citizen_update = ResponseTemplates.auto_update_approved(
    request_id=payload.get('request_id', 'REQ-XXXX'),
    estimated_hours=4
)

# Send to citizen via channel (TODO: implement send_to_user helper)
# await self.channel_manager.send_message(citizen_channel, citizen_user_id, citizen_update)
"""

# ============================================================================
# STEP 5: UPDATE CONFIRMATION MESSAGES
# ============================================================================

"""
# In handle_citizen_message() after creating service request:

# Replace:
# await self._send_response(message, f\"✅ تم تسجيل بلاغك: {request_id}\")

# With:
response = ResponseTemplates.report_confirmed(
    request_id=request_id,
    request_type=request_type,
    location=location_text,
    timestamp=datetime.now()
)
await self._send_response(message, response)
"""

# ============================================================================
# STEP 6: IMPLEMENT /TRACK WITH CITIZEN-FRIENDLY STATUS
# ============================================================================

"""
async def handle_track(self, message: IncomingMessage, args: list):
    '''Track request status - citizen-friendly language'''
    if not args:
        await self._send_response(message, 
            \"❌ يرجى تحديد رقم الطلب\\n\\nمثال: `/track REQ-2026-0123`\")
        return
    
    try:
        request_id = args[0]
        
        async with self.pool.acquire() as conn:
            # Get request details
            request = await conn.fetchrow('''
                SELECT id, request_number, request_type, description,
                       location_text, status, priority, created_at
                FROM service_requests
                WHERE request_number = $1
            ''', request_id)
            
            if not request:
                response = ResponseTemplates.error_invalid_request_id(request_id)
                await self._send_response(message, response)
                return
            
            # Get status updates
            updates = await conn.fetch('''
                SELECT created_at as timestamp, description, 
                       CASE WHEN status IN ('completed', 'approved') 
                            THEN true ELSE false END as completed
                FROM service_request_history
                WHERE request_id = $1
                ORDER BY created_at ASC
            ''', request['id'])
            
            # Format response
            response = ResponseTemplates.track_response_citizen(
                request_id=request_id,
                status=request['status'],
                request_type=request['request_type'],
                location=request['location_text'],
                created_at=request['created_at'],
                priority=request['priority'],
                updates=[dict(u) for u in updates],
                estimated_completion_hours=4  # TODO: Calculate from status
            )
            
            await self._send_response(message, response)
    
    except Exception as e:
        logger.error(f\"Error in handle_track: {e}\", exc_info=True)
        await self._send_response(message, \"❌ خطأ في جلب حالة الطلب\")
"""

# ============================================================================
# STEP 7: UPDATE ERROR MESSAGES
# ============================================================================

"""
# Replace generic error messages with template versions:

# Permission denied:
# OLD: await self._send_response(message, \"❌ ليس لديك صلاحية\")
# NEW:
response = ResponseTemplates.error_permission_denied(
    user_role=user['role'],
    command=message.command
)
await self._send_response(message, response)

# Invalid request ID:
# OLD: await self._send_response(message, f\"Request {req_id} not found\")
# NEW:
response = ResponseTemplates.error_invalid_request_id(req_id)
await self._send_response(message, response)
"""

# ============================================================================
# STEP 8: ADD APPROVAL NOTIFICATION WITH SLA TO send_employee_notification
# ============================================================================

"""
# In conversational_core.py, update send_employee_notification():

async def send_approval_notification_with_sla(
    pool: asyncpg.Pool,
    channel_manager,
    proposal_id: int,
    employee_id: int
):
    '''
    Send approval notification WITH SLA countdown
    
    Key improvement: Manager sees urgency + all context
    Expected impact: -60% approval delays
    '''
    async with pool.acquire() as conn:
        # Get proposal details
        proposal = await conn.fetchrow('''
            SELECT p.id, p.action_type, p.payload, p.created_at,
                   sr.request_type, sr.description, sr.location_text,
                   sr.priority
            FROM assistant_proposals p
            LEFT JOIN service_requests sr ON (p.payload->>'request_id')::int = sr.id
            WHERE p.id = $1
        ''', proposal_id)
        
        if not proposal:
            return
        
        payload = json.loads(proposal['payload'])
        
        # Calculate SLA remaining
        sla_remaining = calculate_sla_remaining(proposal['created_at'], sla_hours=4)
        
        # Get employee channel info
        employee = await conn.fetchrow('''
            SELECT channel, channel_user_id
            FROM conversational_core.users
            WHERE employee_id = $1
        ''', employee_id)
        
        if not employee:
            return
        
        # Format notification
        notification = ResponseTemplates.approval_notification_urgent(
            proposal_id=proposal_id,
            request_type=proposal['request_type'] or 'صيانة',
            description=proposal['description'] or payload.get('description', ''),
            location=proposal['location_text'] or 'غير محدد',
            priority=proposal['priority'] or 'medium',
            cost=payload.get('cost', 0),
            technician_name=payload.get('technician_name', 'غير محدد'),
            hours_remaining=sla_remaining
        )
        
        # Send via channel manager
        await channel_manager.send_message(
            channel=ChannelType(employee['channel']),
            user_id=employee['channel_user_id'],
            text=notification
        )
"""

# ============================================================================
# IMPLEMENTATION CHECKLIST
# ============================================================================

"""
□ Step 1: Import BOT_RESPONSE_TEMPLATES
□ Step 2: Add /start to command definitions
□ Step 3: Implement handle_start()
□ Step 4: Update handle_approve() with SLA countdown
□ Step 5: Update confirmation messages
□ Step 6: Implement handle_track() with citizen-friendly status
□ Step 7: Update all error messages
□ Step 8: Add SLA notifications to approval flow
□ Step 9: Test all flows
□ Step 10: Measure reduction in confusion/delays
"""

# ============================================================================
# EXPECTED IMPACT
# ============================================================================

"""
Based on Phase 9 simulation findings:

Metric                          Before    After    Improvement
─────────────────────────────────────────────────────────────
Confusion Rate                  6.8%      <4.0%    -41%
Timeout Rate                    2.5%      <1.5%    -40%
Avg Approval Time               18.3h     <8.0h    -56%
Feature Discovery Rate          42%       >70%     +67%
"What do I do?" Questions       35%       <10%     -71%
"Where is my request?"          40%       <15%     -63%
Manager Response Time           12-48h    2-8h     -75%
Finance Response Time           24-48h    4-12h    -75%
"""
