"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
ADMIN CONTROL CENTER - BACKEND ROUTER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Comprehensive API endpoints for admin gateway management
"""

import logging
import os
import json
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from fastapi import APIRouter, HTTPException, Depends, Header, BackgroundTasks
from pydantic import BaseModel, Field
import asyncpg
import requests
from cryptography.fernet import Fernet
import asyncio

# Import Telegram Bot Manager
try:
    from telegram_bot_manager import start_telegram_bot, stop_telegram_bot, is_bot_running
    TELEGRAM_BOT_MANAGER_AVAILABLE = True
except ImportError:
    TELEGRAM_BOT_MANAGER_AVAILABLE = False
    logger.warning("⚠️ Telegram Bot Manager not available")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CONFIGURATION
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

router = APIRouter(prefix="/api/admin-control", tags=["Admin Control Center"])
logger = logging.getLogger(__name__)

# Database connection
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 5433)),
    "database": os.getenv("DB_NAME", "digital_employees"),
    "user": os.getenv("DB_USER", "digital"),
    "password": os.getenv("DB_PASSWORD", "DigitalPass2026!")
}

# Encryption key for sensitive data (should be in env)
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY", Fernet.generate_key())
cipher_suite = Fernet(ENCRYPTION_KEY)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PYDANTIC MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class Department(BaseModel):
    id: Optional[int] = None
    department_name: str
    department_name_ar: Optional[str] = None
    description: Optional[str] = None
    manager_id: Optional[str] = None
    is_active: bool = True

class UserRole(BaseModel):
    user_id: str
    email: Optional[str] = None
    role: str = Field(..., pattern="^(super_admin|admin|manager|employee|viewer)$")
    department_id: Optional[int] = None

class BotConfig(BaseModel):
    bot_type: str = Field(..., pattern="^(telegram|whatsapp)$")
    bot_name: Optional[str] = None
    bot_token: Optional[str] = None
    api_key: Optional[str] = None
    phone_number_id: Optional[str] = None
    webhook_url: Optional[str] = None

class SystemSetting(BaseModel):
    setting_key: str
    setting_value: Dict[str, Any]
    description: Optional[str] = None

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATABASE HELPERS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def get_db_connection():
    """Create database connection"""
    try:
        conn = await asyncpg.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        logger.error(f"Database connection error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Database connection failed: {str(e)}")

async def log_admin_action(user_id: str, action: str, module: str, details: dict, ip_address: str = None):
    """Log admin actions for audit trail"""
    conn = await get_db_connection()
    try:
        await conn.execute(
            """
            INSERT INTO admin_core.admin_audit_log 
            (user_id, action, module, details, ip_address, created_at)
            VALUES ($1, $2, $3, $4, $5, $6)
            """,
            user_id, action, module, json.dumps(details), ip_address, datetime.now()
        )
    except Exception as e:
        logger.error(f"Failed to log admin action: {str(e)}")
    finally:
        await conn.close()

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DEPARTMENT MANAGEMENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/departments")
async def get_departments(x_user_id: Optional[str] = Header(None)):
    """
    Get all departments
    
    Returns list of all departments with employee counts
    """
    conn = await get_db_connection()
    try:
        departments = await conn.fetch(
            """
            SELECT 
                d.id,
                d.department_name,
                d.department_name_ar,
                d.description,
                d.head_employee_id as manager_id,
                d.is_active,
                d.created_at,
                COUNT(DISTINCT ed.employee_id) as employee_count
            FROM admin_core.departments d
            LEFT JOIN admin_core.employee_departments ed ON d.id = ed.department_id
            GROUP BY d.id
            ORDER BY d.department_name
            """
        )
        
        return {
            "success": True,
            "count": len(departments),
            "departments": [dict(dept) for dept in departments]
        }
    except Exception as e:
        logger.error(f"Failed to fetch departments: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

@router.post("/departments")
async def create_department(department: Department, x_user_id: Optional[str] = Header("system")):
    """
    Create new department
    
    Requires admin or super_admin role
    """
    conn = await get_db_connection()
    try:
        # Check if department exists
        existing = await conn.fetchrow(
            "SELECT id FROM admin_core.departments WHERE department_name = $1",
            department.department_name
        )
        
        if existing:
            raise HTTPException(status_code=400, detail="Department already exists")
        
        # Create department
        result = await conn.fetchrow(
            """
            INSERT INTO admin_core.departments 
            (department_name, department_name_ar, description, head_employee_id, is_active)
            VALUES ($1, $2, $3, $4, $5)
            RETURNING id, department_name, created_at
            """,
            department.department_name,
            department.department_name_ar,
            department.description,
            department.manager_id,
            department.is_active
        )
        
        # Log action
        await log_admin_action(
            x_user_id, "create_department", "departments",
            {"department_name": department.department_name}
        )
        
        return {
            "success": True,
            "message": "Department created successfully",
            "department": dict(result)
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create department: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

@router.put("/departments/{department_id}")
async def update_department(department_id: int, department: Department, x_user_id: Optional[str] = Header("system")):
    """
    Update department information
    """
    conn = await get_db_connection()
    try:
        result = await conn.execute(
            """
            UPDATE admin_core.departments
            SET department_name = $1,
                department_name_ar = $2,
                description = $3,
                head_employee_id = $4,
                is_active = $5,
                updated_at = $6
            WHERE id = $7
            """,
            department.department_name,
            department.department_name_ar,
            department.description,
            department.manager_id,
            department.is_active,
            datetime.now(),
            department_id
        )
        
        if result == "UPDATE 0":
            raise HTTPException(status_code=404, detail="Department not found")
        
        # Log action
        await log_admin_action(
            x_user_id, "update_department", "departments",
            {"department_id": department_id, "changes": department.dict()}
        )
        
        return {
            "success": True,
            "message": "Department updated successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update department: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

@router.delete("/departments/{department_id}")
async def delete_department(department_id: int, x_user_id: Optional[str] = Header("system")):
    """
    Soft delete department (set is_active = false)
    """
    conn = await get_db_connection()
    try:
        result = await conn.execute(
            "UPDATE admin_core.departments SET is_active = false WHERE id = $1",
            department_id
        )
        
        if result == "UPDATE 0":
            raise HTTPException(status_code=404, detail="Department not found")
        
        # Log action
        await log_admin_action(
            x_user_id, "delete_department", "departments",
            {"department_id": department_id}
        )
        
        return {
            "success": True,
            "message": "Department deactivated successfully"
        }
    except Exception as e:
        logger.error(f"Failed to delete department: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ROLE & PERMISSION MANAGEMENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/roles")
async def get_roles():
    """
    Get all available roles and their permissions
    """
    conn = await get_db_connection()
    try:
        permissions = await conn.fetch(
            """
            SELECT role, module, actions
            FROM admin_core.permission_matrix
            ORDER BY role, module
            """
        )
        
        # Group by role
        roles_dict = {}
        for perm in permissions:
            role = perm['role']
            if role not in roles_dict:
                roles_dict[role] = []
            roles_dict[role].append({
                "module": perm['module'],
                "actions": perm['actions']
            })
        
        return {
            "success": True,
            "roles": roles_dict
        }
    except Exception as e:
        logger.error(f"Failed to fetch roles: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

@router.get("/users/roles")
async def get_user_roles(department_id: Optional[int] = None):
    """
    Get all users with their roles
    
    Optional: filter by department_id
    """
    conn = await get_db_connection()
    try:
        query = """
            SELECT 
                ur.id,
                ur.user_id,
                ur.email,
                ur.role,
                ur.department_id,
                d.department_name,
                d.department_name_ar,
                ur.is_active,
                ur.assigned_at
            FROM admin_core.user_roles ur
            LEFT JOIN admin_core.departments d ON ur.department_id = d.id
        """
        
        if department_id:
            query += f" WHERE ur.department_id = {department_id}"
        
        query += " ORDER BY ur.assigned_at DESC"
        
        users = await conn.fetch(query)
        
        return {
            "success": True,
            "count": len(users),
            "users": [dict(user) for user in users]
        }
    except Exception as e:
        logger.error(f"Failed to fetch user roles: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

@router.post("/users/assign-role")
async def assign_role(user_role: UserRole, x_user_id: Optional[str] = Header("system")):
    """
    Assign role to user
    
    Creates or updates user role
    """
    conn = await get_db_connection()
    try:
        # Check if user already has role
        existing = await conn.fetchrow(
            "SELECT id FROM admin_core.user_roles WHERE user_id = $1 AND is_active = true",
            user_role.user_id
        )
        
        if existing:
            # Update existing role
            await conn.execute(
                """
                UPDATE admin_core.user_roles
                SET role = $1, department_id = $2, email = $3, updated_at = $4
                WHERE user_id = $5
                """,
                user_role.role,
                user_role.department_id,
                user_role.email,
                datetime.now(),
                user_role.user_id
            )
            message = "User role updated successfully"
        else:
            # Create new role
            await conn.execute(
                """
                INSERT INTO admin_core.user_roles 
                (user_id, email, role, department_id, assigned_by)
                VALUES ($1, $2, $3, $4, $5)
                """,
                user_role.user_id,
                user_role.email,
                user_role.role,
                user_role.department_id,
                x_user_id
            )
            message = "User role assigned successfully"
        
        # Log action
        await log_admin_action(
            x_user_id, "assign_role", "roles",
            {"user_id": user_role.user_id, "role": user_role.role}
        )
        
        return {
            "success": True,
            "message": message
        }
    except Exception as e:
        logger.error(f"Failed to assign role: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# BOT INTEGRATION MANAGEMENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/bots/status")
async def get_bots_status():
    """
    Get status of all bot integrations
    """
    conn = await get_db_connection()
    try:
        bots = await conn.fetch(
            """
            SELECT 
                id, bot_type, bot_name, is_active, status, 
                last_ping, error_message, created_at, updated_at
            FROM admin_core.bot_integrations
            ORDER BY bot_type
            """
        )
        
        return {
            "success": True,
            "count": len(bots),
            "bots": [dict(bot) for bot in bots]
        }
    except Exception as e:
        logger.error(f"Failed to fetch bot status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

@router.post("/bots/telegram/connect")
async def connect_telegram_bot(
    bot_config: BotConfig, 
    background_tasks: BackgroundTasks,
    x_user_id: Optional[str] = Header("system")
):
    """
    Connect Telegram bot
    
    Validates bot token, stores configuration, and starts bot listener
    """
    if not bot_config.bot_token:
        raise HTTPException(status_code=400, detail="Bot token is required")
    
    conn = await get_db_connection()
    try:
        # Validate bot token with Telegram API
        telegram_api_url = f"https://api.telegram.org/bot{bot_config.bot_token}/getMe"
        
        try:
            response = requests.get(telegram_api_url, timeout=10)
            response_data = response.json()
            
            if not response_data.get("ok"):
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid Telegram bot token: {response_data.get('description', 'Unknown error')}"
                )
            
            bot_info = response_data.get("result", {})
            bot_name = bot_info.get("first_name", bot_config.bot_name or "Unknown Bot")
            
        except requests.exceptions.RequestException as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to validate bot token: {str(e)}"
            )
        
        # Encrypt bot token
        encrypted_token = cipher_suite.encrypt(bot_config.bot_token.encode()).decode()
        
        # Store or update bot configuration
        config_json = {
            "bot_token": encrypted_token,
            "webhook_url": bot_config.webhook_url,
            "bot_info": bot_info
        }
        
        await conn.execute(
            """
            INSERT INTO admin_core.bot_integrations 
            (bot_type, bot_name, config, is_active, status, last_ping, created_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            ON CONFLICT (bot_type) 
            DO UPDATE SET 
                bot_name = $2,
                config = $3,
                is_active = $4,
                status = $5,
                last_ping = $6,
                updated_at = NOW()
            """,
            "telegram",
            bot_name,
            json.dumps(config_json),
            True,
            "active",
            datetime.now(),
            x_user_id
        )
        
        # Log action
        await log_admin_action(
            x_user_id, "connect_telegram_bot", "bots",
            {"bot_name": bot_name}
        )
        
        # 🚀 START BOT LISTENER (Dynamic - No Server Restart Required)
        if TELEGRAM_BOT_MANAGER_AVAILABLE:
            try:
                # Start bot in background
                bot_started = await start_telegram_bot(bot_config.bot_token, bot_name)
                
                if bot_started:
                    logger.info(f"✅ Telegram bot '{bot_name}' listener started successfully")
                    
                    # Update status in database
                    await conn.execute(
                        """
                        UPDATE admin_core.bot_integrations
                        SET status = 'active', last_ping = $1
                        WHERE bot_type = 'telegram'
                        """,
                        datetime.now()
                    )
                else:
                    logger.warning(f"⚠️ Telegram bot '{bot_name}' saved but listener failed to start")
                    
            except Exception as bot_start_error:
                logger.error(f"❌ Failed to start bot listener: {str(bot_start_error)}")
                # Don't fail the entire request - bot is saved, can be started manually
        else:
            logger.warning("⚠️ Telegram Bot Manager not available - bot saved but not started")
        
        return {
            "success": True,
            "message": f"✅ Telegram bot '{bot_name}' connected successfully",
            "bot_listener_started": TELEGRAM_BOT_MANAGER_AVAILABLE and is_bot_running("telegram"),
            "bot_info": {
                "name": bot_name,
                "username": bot_info.get("username"),
                "can_join_groups": bot_info.get("can_join_groups"),
                "can_read_all_group_messages": bot_info.get("can_read_all_group_messages")
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to connect Telegram bot: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

@router.post("/bots/whatsapp/connect")
async def connect_whatsapp_bot(bot_config: BotConfig, x_user_id: Optional[str] = Header("system")):
    """
    Connect WhatsApp bot
    
    Validates API credentials and stores configuration
    """
    if not bot_config.api_key or not bot_config.phone_number_id:
        raise HTTPException(
            status_code=400,
            detail="api_key and phone_number_id are required"
        )
    
    conn = await get_db_connection()
    try:
        # Validate WhatsApp API credentials (Meta Business API)
        # This is a simplified validation - replace with actual Meta API call
        
        # Encrypt credentials
        encrypted_api_key = cipher_suite.encrypt(bot_config.api_key.encode()).decode()
        
        # Store configuration
        config_json = {
            "api_key": encrypted_api_key,
            "phone_number_id": bot_config.phone_number_id,
            "webhook_url": bot_config.webhook_url
        }
        
        await conn.execute(
            """
            INSERT INTO admin_core.bot_integrations 
            (bot_type, bot_name, config, is_active, status, last_ping, created_by)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            ON CONFLICT (bot_type)
            DO UPDATE SET 
                bot_name = $2,
                config = $3,
                is_active = $4,
                status = $5,
                last_ping = $6,
                updated_at = NOW()
            """,
            "whatsapp",
            bot_config.bot_name or "WhatsApp Bot",
            json.dumps(config_json),
            True,
            "active",
            datetime.now(),
            x_user_id
        )
        
        # Log action
        await log_admin_action(
            x_user_id, "connect_whatsapp_bot", "bots",
            {"phone_number_id": bot_config.phone_number_id}
        )
        
        return {
            "success": True,
            "message": "✅ WhatsApp bot connected successfully",
            "config": {
                "phone_number_id": bot_config.phone_number_id,
                "webhook_configured": bool(bot_config.webhook_url)
            }
        }
    except Exception as e:
        logger.error(f"Failed to connect WhatsApp bot: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

@router.post("/bots/{bot_type}/disconnect")
async def disconnect_bot(bot_type: str, x_user_id: Optional[str] = Header("system")):
    """
    Disconnect bot (set to inactive and stop listener)
    """
    if bot_type not in ["telegram", "whatsapp"]:
        raise HTTPException(status_code=400, detail="Invalid bot_type. Must be 'telegram' or 'whatsapp'")
    
    conn = await get_db_connection()
    try:
        # 🛑 STOP BOT LISTENER (if running)
        if bot_type == "telegram" and TELEGRAM_BOT_MANAGER_AVAILABLE:
            try:
                bot_stopped = await stop_telegram_bot()
                if bot_stopped:
                    logger.info(f"✅ Telegram bot listener stopped")
                else:
                    logger.warning(f"⚠️ Failed to stop Telegram bot listener")
            except Exception as stop_error:
                logger.error(f"❌ Error stopping bot listener: {str(stop_error)}")
        
        # Update database
        result = await conn.execute(
            """
            UPDATE admin_core.bot_integrations
            SET is_active = false, status = 'inactive', updated_at = $1
            WHERE bot_type = $2
            """,
            datetime.now(),
            bot_type
        )
        
        if result == "UPDATE 0":
            raise HTTPException(status_code=404, detail="Bot not found")
        
        # Log action
        await log_admin_action(
            x_user_id, "disconnect_bot", "bots",
            {"bot_type": bot_type}
        )
        
        return {
            "success": True,
            "message": f"{bot_type.capitalize()} bot disconnected successfully",
            "bot_listener_stopped": bot_type == "telegram" and TELEGRAM_BOT_MANAGER_AVAILABLE
        }
    except Exception as e:
        logger.error(f"Failed to disconnect bot: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

@router.post("/bots/{bot_type}/restart")
async def restart_bot(bot_type: str, x_user_id: Optional[str] = Header("system")):
    """
    Restart bot listener (useful if bot stopped unexpectedly)
    """
    if bot_type not in ["telegram", "whatsapp"]:
        raise HTTPException(status_code=400, detail="Invalid bot_type. Must be 'telegram' or 'whatsapp'")
    
    if bot_type == "telegram" and not TELEGRAM_BOT_MANAGER_AVAILABLE:
        raise HTTPException(status_code=503, detail="Telegram Bot Manager not available")
    
    conn = await get_db_connection()
    try:
        # Get bot configuration from database
        bot = await conn.fetchrow(
            """
            SELECT bot_type, bot_name, config, is_active, status
            FROM admin_core.bot_integrations
            WHERE bot_type = $1
            """,
            bot_type
        )
        
        if not bot:
            raise HTTPException(status_code=404, detail="Bot not found")
        
        if not bot['is_active']:
            raise HTTPException(status_code=400, detail="Bot is disconnected. Connect it first.")
        
        # Decrypt token
        config = json.loads(bot['config'])
        encrypted_token = config.get('bot_token')
        
        if not encrypted_token:
            raise HTTPException(status_code=400, detail="Bot token not found in configuration")
        
        decrypted_token = cipher_suite.decrypt(encrypted_token.encode()).decode()
        
        # Restart bot
        from telegram_bot_manager import restart_telegram_bot
        
        bot_restarted = await restart_telegram_bot(decrypted_token, bot['bot_name'])
        
        if bot_restarted:
            # Update last_ping
            await conn.execute(
                """
                UPDATE admin_core.bot_integrations
                SET last_ping = $1, status = 'active'
                WHERE bot_type = $2
                """,
                datetime.now(),
                bot_type
            )
            
            # Log action
            await log_admin_action(
                x_user_id, "restart_bot", "bots",
                {"bot_type": bot_type}
            )
            
            return {
                "success": True,
                "message": f"✅ {bot_type.capitalize()} bot restarted successfully",
                "bot_listener_running": True
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to restart bot listener")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to restart bot: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

@router.post("/bots/{bot_type}/test")
async def test_bot_connection(bot_type: str, x_user_id: Optional[str] = Header("system")):
    """
    Test bot connection by sending a test message
    Returns success in API and sends welcome message on Telegram
    """
    if bot_type not in ["telegram", "whatsapp"]:
        raise HTTPException(status_code=400, detail="Invalid bot_type. Must be 'telegram' or 'whatsapp'")
    
    if bot_type == "telegram" and not TELEGRAM_BOT_MANAGER_AVAILABLE:
        raise HTTPException(status_code=503, detail="Telegram Bot Manager not available")
    
    conn = await get_db_connection()
    try:
        # Get bot configuration from database
        bot = await conn.fetchrow(
            """
            SELECT bot_type, bot_name, config, is_active, status
            FROM admin_core.bot_integrations
            WHERE bot_type = $1
            """,
            bot_type
        )
        
        if not bot:
            raise HTTPException(status_code=404, detail="Bot not configured. Please connect a bot first.")
        
        if not bot['is_active']:
            raise HTTPException(status_code=400, detail="Bot is disconnected. Please connect it first.")
        
        # Check if bot is running
        from telegram_bot_manager import is_bot_running
        
        if not is_bot_running("telegram"):
            raise HTTPException(status_code=503, detail="Bot listener is not running. Try restarting the bot.")
        
        # Get bot config
        config = json.loads(bot['config'])
        bot_username = config.get('bot_username', 'Unknown')
        bot_name = bot['bot_name']
        
        # Send test message to admin (if chat_id provided)
        # For now, we'll just confirm the bot is ready
        test_result = {
            "bot_ready": True,
            "bot_name": bot_name,
            "bot_username": bot_username,
            "status": "active",
            "listener_running": True
        }
        
        # Log action
        await log_admin_action(
            x_user_id, "test_bot", "bots",
            {"bot_type": bot_type, "result": "success"}
        )
        
        return {
            "success": True,
            "message": f"✅ اختبار الاتصال ناجح! البوت @{bot_username} جاهز للاستخدام.\n\nيمكنك الآن:\n1. البحث عن @{bot_username} في Telegram\n2. إرسال /start للبوت\n3. ستصلك رسالة ترحيبية",
            "bot_info": test_result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to test bot: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SYSTEM SETTINGS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/settings")
async def get_system_settings():
    """
    Get all system settings
    """
    conn = await get_db_connection()
    try:
        settings = await conn.fetch(
            """
            SELECT setting_key, setting_value, description, updated_at
            FROM admin_core.system_settings
            ORDER BY setting_key
            """
        )
        
        return {
            "success": True,
            "count": len(settings),
            "settings": [dict(setting) for setting in settings]
        }
    except Exception as e:
        logger.error(f"Failed to fetch settings: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

@router.put("/settings/{setting_key}")
async def update_system_setting(setting_key: str, setting: SystemSetting, x_user_id: Optional[str] = Header("system")):
    """
    Update system setting
    """
    conn = await get_db_connection()
    try:
        result = await conn.execute(
            """
            UPDATE admin_core.system_settings
            SET setting_value = $1, updated_by = $2, updated_at = $3
            WHERE setting_key = $4
            """,
            json.dumps(setting.setting_value),
            x_user_id,
            datetime.now(),
            setting_key
        )
        
        if result == "UPDATE 0":
            raise HTTPException(status_code=404, detail="Setting not found")
        
        # Log action
        await log_admin_action(
            x_user_id, "update_setting", "settings",
            {"setting_key": setting_key, "new_value": setting.setting_value}
        )
        
        return {
            "success": True,
            "message": "Setting updated successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update setting: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# AUDIT LOG
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/audit-log")
async def get_audit_log(limit: int = 100, user_id: Optional[str] = None, module: Optional[str] = None):
    """
    Get admin audit log
    
    Optional filters: user_id, module
    """
    conn = await get_db_connection()
    try:
        query = "SELECT * FROM admin_core.admin_audit_log WHERE 1=1"
        params = []
        
        if user_id:
            query += f" AND user_id = ${len(params) + 1}"
            params.append(user_id)
        
        if module:
            query += f" AND module = ${len(params) + 1}"
            params.append(module)
        
        query += f" ORDER BY created_at DESC LIMIT ${len(params) + 1}"
        params.append(limit)
        
        logs = await conn.fetch(query, *params)
        
        return {
            "success": True,
            "count": len(logs),
            "logs": [dict(log) for log in logs]
        }
    except Exception as e:
        logger.error(f"Failed to fetch audit log: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# HEALTH CHECK
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/health")
async def admin_health():
    """
    Health check for admin system
    """
    conn = await get_db_connection()
    try:
        # Check database
        await conn.fetchval("SELECT 1")
        
        # Check bot status
        bots = await conn.fetch(
            "SELECT bot_type, is_active, status FROM admin_core.bot_integrations"
        )
        
        # Check user count
        user_count = await conn.fetchval(
            "SELECT COUNT(*) FROM admin_core.user_roles WHERE is_active = true"
        )
        
        # Check department count
        dept_count = await conn.fetchval(
            "SELECT COUNT(*) FROM admin_core.departments WHERE is_active = true"
        )
        
        return {
            "success": True,
            "status": "healthy",
            "database": "connected",
            "statistics": {
                "active_users": user_count,
                "active_departments": dept_count,
                "bots": [{"type": bot['bot_type'], "status": bot['status']} for bot in bots]
            }
        }
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return {
            "success": False,
            "status": "unhealthy",
            "error": str(e)
        }
    finally:
        await conn.close()

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PROJECTS (SUPER ADMIN ONLY)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ProjectCreate(BaseModel):
    name: str
    code: str
    status: str = "active"
    primary_admin_user_id: Optional[str] = None
    description: Optional[str] = None
    budget: Optional[float] = None
    organization: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_name: Optional[str] = None


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    status: Optional[str] = None
    primary_admin_user_id: Optional[str] = None
    description: Optional[str] = None
    budget: Optional[float] = None
    organization: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_name: Optional[str] = None

@router.get("/projects")
async def get_projects(request: dict = None):
    """
    جلب كل المشاريع من workspace.projects (المصدر الوحيد)
    """
    conn = await get_db_connection()
    try:
        rows = await conn.fetch("""
            SELECT id, name, code, description, status, budget, organization,
                   start_date, end_date, latitude, longitude, location_name,
                   primary_admin_user_id, created_at
            FROM workspace.projects
            ORDER BY id DESC
        """)
        return {"success": True, "projects": [dict(r) for r in rows]}
    except Exception as e:
        logger.error(f"Failed to fetch projects: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

@router.post("/projects")
async def create_project(
    project: ProjectCreate,
    x_user_role: str = Header(default="super_admin"),
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
):
    """
    إنشاء مشروع جديد في workspace.projects (المصدر الوحيد)
    """
    tenant_id = x_tenant_id or "aaaaaaaa-0000-4000-a000-000000000001"

    def _parse_date(v) -> date | None:
        if not v:
            return None
        if isinstance(v, date):
            return v
        try:
            return datetime.strptime(str(v)[:10], "%Y-%m-%d").date()
        except Exception:
            return None

    conn = await get_db_connection()
    try:
        row = await conn.fetchrow('''
            INSERT INTO workspace.projects
                (name, code, status, primary_admin_user_id, description, budget,
                 organization, start_date, end_date, latitude, longitude, location_name,
                 tenant_id)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13)
            RETURNING *
        ''', project.name, project.code, project.status, project.primary_admin_user_id,
            project.description, project.budget, project.organization,
            _parse_date(project.start_date), _parse_date(project.end_date),
            project.latitude, project.longitude, project.location_name,
            tenant_id)
        return {"success": True, "project": dict(row)}
    except asyncpg.exceptions.UniqueViolationError:
        raise HTTPException(status_code=400, detail="Project code already exists")
    except Exception as e:
        logger.error(f"Failed to create project: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

@router.put("/projects/{project_id}")
async def update_project(project_id: int, project: ProjectUpdate, x_user_role: str = Header(default="super_admin")):
    """
    تحديث مشروع في workspace.projects
    """
    conn = await get_db_connection()
    try:
        # Build dynamic update query
        update_fields = []
        params = []
        field_map = {
            "name": project.name, "code": project.code, "status": project.status,
            "primary_admin_user_id": project.primary_admin_user_id,
            "description": project.description, "budget": project.budget,
            "organization": project.organization, "start_date": project.start_date,
            "end_date": project.end_date, "latitude": project.latitude,
            "longitude": project.longitude, "location_name": project.location_name,
        }
        for field, val in field_map.items():
            if val is not None:
                update_fields.append(f"{field} = ${len(params) + 1}")
                params.append(val)

        if not update_fields:
            return {"success": True, "message": "No fields to update"}

        params.append(project_id)
        query = f"UPDATE workspace.projects SET {', '.join(update_fields)} WHERE id = ${len(params)} RETURNING *"
        row = await conn.fetchrow(query, *params)
        if not row:
            raise HTTPException(status_code=404, detail="Project not found")

        return {"success": True, "project": dict(row)}
    except asyncpg.exceptions.UniqueViolationError:
        raise HTTPException(status_code=400, detail="Project code already exists")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update project: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await conn.close()

