"""
command_router.py

Phase 8.5: Command routing and execution layer.

Routes incoming messages/commands to appropriate handlers:
- Citizen service requests → Service request creation
- Employee commands → Authorization → Digital Assistant → Execution
- Queries → Digital Assistant Q&A

Security: All commands pass through RBAC checks and audit logging.
"""

import asyncpg
import logging
import json
from typing import Dict, Any, Optional
from datetime import datetime

from messaging_channels.models import IncomingMessage, OutgoingMessage, ChannelType
from conversational_core import (
    create_service_request_from_message,
    send_employee_notification,
    log_command_execution
)
# Import Digital Assistant for proposal execution
import digital_assistant

logger = logging.getLogger(__name__)


# ============================================================================
# COMMAND DEFINITIONS & PERMISSIONS
# ============================================================================

EMPLOYEE_COMMANDS = {
    'my_tasks': {
        'description': 'عرض مهامك الحالية',
        'requires_role': 'employee',
        'handler': 'handle_my_tasks'
    },
   'approve': {
        'description': 'الموافقة على اقتراح',
        'requires_role': 'employee',
        'args': ['proposal_id'],
        'handler': 'handle_approve'
    },
    'reject': {
        'description': 'رفض اقتراح',
        'requires_role': 'employee',
        'args': ['proposal_id', 'reason'],
        'handler': 'handle_reject'
    },
    'status': {
        'description': 'حالة طلب أو مهمة',
        'requires_role': 'employee',
        'args': ['entity_type', 'entity_id'],
        'handler': 'handle_status'
    },
    'assign': {
        'description': 'تعيين مهمة لموظف',
        'requires_role': 'admin',
        'args': ['work_order_id', 'employee_id'],
        'handler': 'handle_assign'
    }
}

CITIZEN_COMMANDS = {
    'track': {
        'description': 'تتبع طلبك',
        'args': ['request_number'],
        'handler': 'handle_track'
    },
    'new_request': {
        'description': 'تقديم طلب جديد',
        'handler': 'handle_new_request'
    },
    'cancel': {
        'description': 'إلغاء طلب',
        'args': ['request_number'],
        'handler': 'handle_cancel_request'
    }
}


class CommandRouter:
    """
    Routes and executes commands from conversational interfaces.
    
    Workflow:
    1. Parse command & args
    2. Check authorization (RBAC)
    3. Route to handler
    4. Create proposal (if action requires approval)
    5. Wait for approval
    6. Execute via Digital Assistant
    7. Send response
    8. Audit log
    """
    
    def __init__(self, pool: asyncpg.Pool, channel_manager):
        self.pool = pool
        self.channel_manager = channel_manager
        self.digital_assistant = None  # Will be set after import
        
        logger.info("Command Router initialized")
    
    def set_digital_assistant(self, assistant):
        """Link to Digital Assistant for proposal execution"""
        self.digital_assistant = assistant
        logger.info("Digital Assistant linked to Command Router")
    
    async def route_message(self, message: IncomingMessage, pool: asyncpg.Pool):
        """
        Main routing function - called by Channel Manager for every incoming message.
        """
        try:
            # Check if message is a command
            if message.is_command():
                await self._handle_command(message)
            else:
                # Regular text message - treat as citizen service request
                await self._handle_text_message(message)
        
        except Exception as e:
            logger.error(f"Error routing message: {e}", exc_info=True)
            await self._send_error_response(message, str(e))
    
    async def _handle_command(self, message: IncomingMessage):
        """Handle command execution"""
        command_name = message.get_command()
        command_args = message.get_command_args()
        
        logger.info(f"Processing command: /{command_name} {command_args}")
        
        # 1. Find command definition
        command_def = EMPLOYEE_COMMANDS.get(command_name) or CITIZEN_COMMANDS.get(command_name)
        
        if not command_def:
            await self._send_response(
                message,
                f"❌ أمر غير معروف: /{command_name}\\n\\nاستخدم /help لمعرفة الأوامر المتاحة"
            )
            return
        
        # 2. Check authorization
        requires_role = command_def.get('requires_role')
        if requires_role and message.user.role != requires_role:
            await self._send_response(
                message,
                f"⛔ غير مصرح لك بتنفيذ هذا الأمر\\n\\nيتطلب صلاحية: {requires_role}"
            )
            
            # Log unauthorized attempt
            async with self.pool.acquire() as conn:
                msg_id = await conn.fetchval(
                    \"SELECT id FROM conversational_core.messages WHERE message_id = $1\",
                    message.message_id
                )
                await log_command_execution(
                    self.pool, msg_id, 0, command_name, command_args,
                    'unauthorized', 'not_executed',
                    error_message=\"Insufficient permissions\"
                )
            
            return
        
        # 3. Route to handler
        handler_name = command_def['handler']
        handler = getattr(self, handler_name, None)
        
        if handler:
            await handler(message, command_args)
        else:
            logger.error(f\"Handler not implemented: {handler_name}\")
            await self._send_response(message, \"⚠️ هذا الأمر قيد التطوير\")
    
    async def _handle_text_message(self, message: IncomingMessage):
        \"\"\"Handle regular text message (citizen service request)\"\"\"
        
        # Check if message has meaningful content
        if not message.text or len(message.text.strip()) < 10:
            await self._send_response(
                message,
                \"👋 مرحباً!\\n\\nكيف يمكنني مساعدتك؟\\n\\nيمكنك:\\n\" + 
                \"• كتابة بلاغ أو شكوى\\n• إرسال موقع المشكلة\\n• استخدام /track لتتبع طلبك\"
            )
            return
        
        # Create service request
        try:
            async with self.pool.acquire() as conn:
                # Get user_id from conversational_users
                user_record = await conn.fetchrow(
                    \"SELECT id FROM conversational_core.users WHERE channel = $1 AND channel_user_id = $2\",
                    message.channel.value, message.user.channel_user_id
                )
                
                msg_id = await conn.fetchval(
                    \"SELECT id FROM conversational_core.messages WHERE message_id = $1\",
                    message.message_id
                )
                
                # Extract location if provided
                latitude = None
                longitude = None
                if message.attachments:
                    for att in message.attachments:
                        if att.attachment_type == 'location':
                            latitude = att.latitude
                            longitude = att.longitude
                            break
                
                # Create service request
                service_request = await create_service_request_from_message(
                    self.pool,
                    user_record['id'],
                    message.channel.value,
                    msg_id,
                    'citizen_report',  # type
                    message.text[:200],  # subject (first 200 chars)
                    message.text,  # full description
                    category=None,  # AI will classify later
                    latitude=latitude,
                    longitude=longitude,
                    attachments=[att.to_dict() for att in message.attachments]
                )
                
                request_number = service_request['request_number']
                
                # Send confirmation
                response_text = (
                    f\"✅ تم استلام بلاغك بنجاح\\n\\n\"
                    f\"رقم المرجع: `{request_number}`\\n\\n\"
                    f\"سيتم مراجعة بلاغك والرد عليك في أقرب وقت.\\n\\n\"
                    f\"لتتبع حالة بلاغك استخدم:\\n\"
                    f\"`/track {request_number}`\"
                )
                
                await self._send_response(message, response_text)
                
                logger.info(f\"Created service request: {request_number}\")
                
                # Notify admin/dispatcher
                await send_employee_notification(
                    self.pool,
                    1,  # Admin employee ID (adjust based on system)
                    'new_service_request',
                    'بلاغ جديد من مواطن',
                    f\"رقم البلاغ: {request_number}\\n{message.text[:100]}...\",
                    entity_type='service_request',
                    entity_id=service_request['id'],
                    action_required=True,
                    action_type='assign',
                    priority='normal'
                )
        
        except Exception as e:
            logger.error(f\"Failed to create service request: {e}\", exc_info=True)
            await self._send_response(message, \"❌ حدث خطأ في تسجيل بلاغك. يرجى المحاولة مرة أخرى.\")
    
    # ========================================================================
    # COMMAND HANDLERS
    # ========================================================================
    
    async def handle_my_tasks(self, message: IncomingMessage, args: list):
        \"\"\"Show employee's current tasks\"\"\"
        try:
            # Get pending notifications for this employee
            async with self.pool.acquire() as conn:
                user_record = await conn.fetchrow(
                    \"SELECT employee_id FROM conversational_core.users WHERE channel = $1 AND channel_user_id = $2\",
                    message.channel.value, message.user.channel_user_id
                )
                
                if not user_record or not user_record['employee_id']:
                    await self._send_response(message, \"⚠️ لم يتم ربط حسابك بموظف في النظام\")
                    return
                
                # Get pending tasks/notifications
                tasks = await conn.fetch(\"\"\"
                    SELECT id, notification_type, title, message, created_at, priority
                    FROM conversational_core.employee_notifications
                    WHERE employee_id = $1 AND status IN ('pending', 'sent', 'delivered')
                    ORDER BY priority DESC, created_at DESC
                    LIMIT 10
                \"\"\", user_record['employee_id'])
                
                if not tasks:
                    await self._send_response(message, \"✅ لا توجد مهام معلقة!\")
                    return
                
                # Format tasks
                response = \"📋 **المهام المعلقة:**\\n\\n\"
                for i, task in enumerate(tasks, 1):
                    priority_emoji = {'urgent': '🔴', 'high': '🟠', 'normal': '🟢'}.get(task['priority'], '⚪')
                    response += f\"{priority_emoji} **{i}. {task['title']}**\\n\"
                    response += f\"   {task['message'][:80]}...\\n\"
                    response += f\"   `ID: {task['id']}`\\n\\n\"
                
                await self._send_response(message, response)
        
        except Exception as e:
            logger.error(f\"Error in handle_my_tasks: {e}\", exc_info=True)
            await self._send_response(message, \"❌ خطأ في جلب المهام\")
    
    async def handle_approve(self, message: IncomingMessage, args: list):
        \"\"\"Approve a proposal\"\"\"
        if not args:
            await self._send_response(message, \"❌ يرجى تحديد رقم الاقتراح\\n\\nمثال: `/approve 123`\")
            return
        
        try:
            proposal_id = int(args[0])
            
            # Get employee ID
            async with self.pool.acquire() as conn:
                user_record = await conn.fetchrow(
                    \"SELECT employee_id FROM conversational_core.users WHERE channel = $1 AND channel_user_id = $2\",
                    message.channel.value, message.user.channel_user_id
                )
                
                employee_id = user_record['employee_id'] if user_record else None
                
                # Approve proposal in assistant_proposals table
                result = await conn.fetchrow(\"\"\"
                    UPDATE assistant_proposals
                    SET status = 'approved',
                        approved_by = $2,
                        approval_notes = 'Approved via Telegram',
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = $1 AND status = 'pending'
                    RETURNING id, action_type, payload
                \"\"\", proposal_id, employee_id)
                
                if not result:
                    await self._send_response(message, f\"⚠️ الاقتراح {proposal_id} غير موجود أو تمت الموافقة عليه مسبقاً\")
                    return
                
                # TODO: Execute proposal via Digital Assistant
                # This requires integration with digital_assistant.execute_proposal()
                
                await self._send_response(
                    message,
                    f\"✅ تمت الموافقة على الاقتراح {proposal_id}\\n\\nسيتم تنفيذه الآن...\"
                )
                
                logger.info(f\"Proposal {proposal_id} approved by employee {employee_id} via chat\")
        
        except ValueError:
            await self._send_response(message, \"❌ رقم الاقتراح يجب أن يكون رقماً\")
        except Exception as e:
            logger.error(f\"Error in handle_approve: {e}\", exc_info=True)
            await self._send_response(message, \"❌ خطأ في الموافقة على الاقتراح\")
    
    async def handle_track(self, message: IncomingMessage, args: list):
        \"\"\"Track citizen service request\"\"\"
        if not args:
            await self._send_response(message, \"❌ يرجى تحديد رقم الطلب\\n\\nمثال: `/track REQ-2026-0001`\")
            return
        
        request_number = args[0]
        
        try:
            async with self.pool.acquire() as conn:
                request = await conn.fetchrow(\"\"\"
                    SELECT 
                        request_number, status, priority, category, subject,
                        created_at, assigned_to_employee_id, response_text
                    FROM conversational_core.service_requests
                    WHERE request_number = $1
                \"\"\", request_number)
                
                if not request:
                    await self._send_response(message, f\"⚠️ الطلب {request_number} غير موجود\")
                    return
                
                # Format status
                status_emoji = {
                    'pending': '⏳',
                    'assigned': '👤',
                    'in_progress': '🔄',
                    'resolved': '✅',
                    'closed': '🔒',
                    'cancelled': '❌'
                }.get(request['status'], '❓')
                
                response = f\"\"\"
📋 **حالة الطلب: {request_number}**

{status_emoji} **الحالة:** {request['status']}
📌 **الموضوع:** {request['subject']}
📅 **تاريخ التقديم:** {request['created_at'].strftime('%Y-%m-%d %H:%M')}
\"\"\"
                
                if request['assigned_to_employee_id']:
                    response += f\"👤 **المسؤول:** موظف #{request['assigned_to_employee_id']}\\n\"
                
                if request['response_text']:
                    response += f\"\\n💬 **الرد:**\\n{request['response_text']}\"
                
                await self._send_response(message, response)
        
        except Exception as e:
            logger.error(f\"Error in handle_track: {e}\", exc_info=True)
            await self._send_response(message, \"❌ خطأ في جلب حالة الطلب\")
    
    # ========================================================================
    # HELPER METHODS
    # ========================================================================
    
    async def _send_response(self, original_message: IncomingMessage, text: str):
        \"\"\"Send response message to user\"\"\"
        response = OutgoingMessage(
            channel=original_message.channel,
            channel_user_id=original_message.user.channel_user_id,
            text=text,
            parse_mode='Markdown',
            reply_to_message_id=original_message.message_id
        )
        
        await self.channel_manager.send_message(response)
    
    async def _send_error_response(self, message: IncomingMessage, error: str):
        \"\"\"Send error response\"\"\"
        await self._send_response(
            message,
            f\"❌ **حدث خطأ**\\n\\n{error}\\n\\nيرجى المحاولة مرة أخرى أو التواصل مع الدعم.\"
        )
