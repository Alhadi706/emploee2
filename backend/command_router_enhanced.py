# Enhanced handle_approve with safety guards and execution
# Replace the handle_approve method in command_router.py with this implementation

async def handle_approve(self, message: IncomingMessage, args: list):
    """Approve a proposal and execute it immediately with safety guards"""
    if not args:
        await self._send_response(message, "❌ يرجى تحديد رقم الاقتراح\n\nمثال: `/approve 123`")
        return
    
    try:
        proposal_id = int(args[0])
        
        # Get employee ID
        async with self.pool.acquire() as conn:
            user_record = await conn.fetchrow(
                "SELECT id, employee_id, role FROM conversational_core.users WHERE channel = $1 AND channel_user_id = $2",
                message.channel.value, message.user.channel_user_id
            )
            
            if not user_record or not user_record['employee_id']:
                await self._send_response(message, "⚠️ لم يتم ربط حسابك بموظف في النظام")
                return
            
            employee_id = user_record['employee_id']
            
            # Fetch proposal details before approval
            proposal = await conn.fetchrow("""
                SELECT id, action_type, payload, status, user_id
                FROM assistant_proposals
                WHERE id = $1
            """, proposal_id)
            
            if not proposal:
                await self._send_response(message, f"⚠️ الاقتراح {proposal_id} غير موجود")
                return
            
            # ═══════════════════════════════════════════════════════════════
            # SAFETY GUARDS
            # ═══════════════════════════════════════════════════════════════
            
            # SAFETY GUARD 1: Prevent double execution
            if proposal['status'] in ['approved', 'executed']:
                await self._send_response(
                    message, 
                    f"⚠️ **الاقتراح {proposal_id} تمت الموافقة عليه مسبقاً**\n\n"
                    f"الحالة الحالية: `{proposal['status']}`\n\n"
                    f"❌ لا يمكن الموافقة عليه مرة أخرى (منع التنفيذ المزدوج)"
                )
                return
            
            # SAFETY GUARD 2: Prevent approval of rejected proposals
            if proposal['status'] == 'rejected':
                await self._send_response(
                    message,
                    f"❌ **الاقتراح {proposal_id} مرفوض**\n\n"
                    f"لا يمكن الموافقة على اقتراح مرفوض.\n"
                    f"يرجى إنشاء اقتراح جديد."
                )
                return
            
            # SAFETY GUARD 3: Only approve pending proposals
            if proposal['status'] != 'pending':
                await self._send_response(
                    message,
                    f"⚠️ **لا يمكن الموافقة على الاقتراح {proposal_id}**\n\n"
                    f"الحالة الحالية: `{proposal['status']}`\n\n"
                    f"✓ فقط الاقتراحات المعلقة (pending) يمكن الموافقة عليها."
                )
                return
            
            # ═══════════════════════════════════════════════════════════════
            # APPROVE PROPOSAL (Atomic transaction-safe)
            # ═══════════════════════════════════════════════════════════════
            
            approval_result = await conn.execute("""
                UPDATE assistant_proposals
                SET status = 'approved',
                    approved_by = $2,
                    approval_notes = $3,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = $1 AND status = 'pending'
            """, proposal_id, employee_id, f"Approved via {message.channel.value.upper()} by employee {employee_id}")
            
            # Check if update succeeded (race condition protection)
            if approval_result == "UPDATE 0":
                await self._send_response(
                    message, 
                    f"⚠️ **فشل تحديث حالة الاقتراح {proposal_id}**\n\n"
                    f"ربما تمت الموافقة عليه من قبل مستخدم آخر في نفس اللحظة.\n"
                    f"(حماية من race condition)"
                )
                return
            
            # Send approval confirmation
            await self._send_response(
                message,
                f"✅ **تمت الموافقة على الاقتراح {proposal_id}**\n\n"
                f"⏳ جاري التنفيذ عبر Digital Assistant..."
            )
            
            # ═══════════════════════════════════════════════════════════════
            # EXECUTE PROPOSAL
            # ═══════════════════════════════════════════════════════════════
            
            execution_start = datetime.utcnow()
            execution_result = await digital_assistant.execute_proposal(
                self.pool,
                proposal_id,
                str(employee_id)
            )
            execution_time_ms = int((datetime.utcnow() - execution_start).total_seconds() * 1000)
            
            # ═══════════════════════════════════════════════════════════════
            # LOG TO AUDIT TRAIL
            # ═══════════════════════════════════════════════════════════════
            
            await log_command_execution(
                self.pool,
                message_id=None,  # Message already stored
                user_id=user_record['id'],
                employee_id=employee_id,
                command_name='approve',
                command_args={'proposal_id': proposal_id},
                full_command_text=f"/approve {proposal_id}",
                role=user_record['role'],
                authorization_status='authorized',
                execution_status='executed' if execution_result.get('success') else 'failed',
                execution_result=execution_result,
                proposal_id=proposal_id,
                requires_approval=False,  # Already approved (this IS the approval)
                created_entity_type=proposal['action_type']
            )
            
            # ═══════════════════════════════════════════════════════════════
            # SEND EXECUTION RESULT TO USER
            # ═══════════════════════════════════════════════════════════════
            
            if execution_result.get('success'):
                result_summary = execution_result.get('result', {})
                entity_id = result_summary.get('entity_id') if isinstance(result_summary, dict) else None
                
                response = (
                    f"🎉 **تم التنفيذ بنجاح!**\n\n"
                    f"✓ الاقتراح: {proposal_id}\n"
                    f"✓ النوع: `{proposal['action_type']}`\n"
                    f"✓ وقت التنفيذ: {execution_time_ms}ms\n"
                )
                
                if entity_id:
                    response += f"✓ المعرف: {entity_id}\n"
                
                response += "\n✅ تم تسجيل العملية في سجل التدقيق."
                
                await self._send_response(message, response)
            else:
                error_msg = execution_result.get('error', 'Unknown error')
                await self._send_response(
                    message,
                    f"❌ **فشل التنفيذ**\n\n"
                    f"الاقتراح: {proposal_id}\n"
                    f"السبب: `{error_msg}`\n\n"
                    f"⚠️ تم تسجيل المحاولة الفاشلة في سجل التدقيق."
                )
            
            logger.info(
                f"Proposal {proposal_id} approved and {'executed' if execution_result.get('success') else 'failed'} "
                f"by employee {employee_id} via {message.channel.value}. Time: {execution_time_ms}ms"
            )
    
    except ValueError:
        await self._send_response(message, "❌ رقم الاقتراح يجب أن يكون رقماً صحيحاً")
    except Exception as e:
        logger.error(f"Error in handle_approve: {e}", exc_info=True)
        await self._send_response(message, "❌ خطأ غير متوقع في معالجة الموافقة. يرجى المحاولة مرة أخرى.")
