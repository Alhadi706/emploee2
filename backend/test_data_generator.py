"""
Test Data Generator
Created: March 6, 2026
Purpose: Generate realistic test data for all system components
"""

import asyncio
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import uuid
from faker import Faker

# Initialize Faker with Arabic locale
faker_ar = Faker('ar_SA')
faker_en = Faker('en_US')


class TestDataGenerator:
    """Generate test data for system integration testing"""
    
    def __init__(self, db_pool):
        self.db_pool = db_pool
        self.faker_ar = faker_ar
        self.faker_en = faker_en
    
    # ============================================================================
    # TENANT DATA
    # ============================================================================
    
    async def generate_tenants(self, count: int = 5) -> List[Dict[str, Any]]:
        """Generate test tenants (municipalities)"""
        
        municipalities = [
            {"name": "أمانة الرياض", "name_en": "Riyadh Municipality", "region": "الرياض"},
            {"name": "أمانة جدة", "name_en": "Jeddah Municipality", "region": "مكة المكرمة"},
            {"name": "أمانة الدمام", "name_en": "Dammam Municipality", "region": "الشرقية"},
            {"name": "أمانة مكة المكرمة", "name_en": "Makkah Municipality", "region": "مكة المكرمة"},
            {"name": "أمانة المدينة المنورة", "name_en": "Madinah Municipality", "region": "المدينة المنورة"},
        ]
        
        tenants = []
        async with self.db_pool.acquire() as conn:
            for i, muni in enumerate(municipalities[:count]):
                tenant_id = f"tenant_{uuid.uuid4().hex[:8]}"
                
                await conn.execute("""
                    INSERT INTO tenants (
                        tenant_id, tenant_name, tenant_name_en,
                        region, status, settings, created_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                    ON CONFLICT (tenant_id) DO NOTHING
                """, tenant_id, muni["name"], muni["name_en"], 
                     muni["region"], "active", {}, datetime.now())
                
                tenants.append({
                    "tenant_id": tenant_id,
                    "name": muni["name"],
                    "name_en": muni["name_en"],
                    "region": muni["region"]
                })
        
        return tenants
    
    # ============================================================================
    # USER DATA
    # ============================================================================
    
    async def generate_users(self, tenant_id: str, count: int = 50) -> List[Dict[str, Any]]:
        """Generate test users for a tenant"""
        
        user_types = [
            ("citizen", 0.60),      # 60% citizens
            ("employee", 0.15),     # 15% employees
            ("municipality_staff", 0.10),  # 10% municipality staff
            ("government_agency", 0.05),   # 5% government agency
            ("operator", 0.05),     # 5% operators
            ("administrator", 0.03), # 3% administrators
            ("executive", 0.02)     # 2% executives
        ]
        
        users = []
        async with self.db_pool.acquire() as conn:
            for i in range(count):
                user_id = f"user_{uuid.uuid4().hex[:12]}"
                
                # Select user type based on distribution
                rand = random.random()
                cumulative = 0
                selected_type = "citizen"
                for user_type, probability in user_types:
                    cumulative += probability
                    if rand <= cumulative:
                        selected_type = user_type
                        break
                
                # Generate Arabic name
                if random.random() > 0.3:
                    name = self.faker_ar.name()
                else:
                    name = self.faker_en.name()
                
                email = f"user{i}_{uuid.uuid4().hex[:6]}@example.com"
                phone = f"+9665{random.randint(10000000, 99999999)}"
                
                await conn.execute("""
                    INSERT INTO users (
                        user_id, tenant_id, name, email, phone,
                        user_type, status, metadata, created_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                    ON CONFLICT (user_id) DO NOTHING
                """, user_id, tenant_id, name, email, phone,
                     selected_type, "active", {}, datetime.now())
                
                users.append({
                    "user_id": user_id,
                    "tenant_id": tenant_id,
                    "name": name,
                    "email": email,
                    "phone": phone,
                    "user_type": selected_type
                })
        
        return users
    
    # ============================================================================
    # ROLE AND PERMISSION DATA
    # ============================================================================
    
    async def generate_roles_and_permissions(self) -> Dict[str, Any]:
        """Generate standard roles and permissions"""
        
        roles = [
            {
                "role_name": "citizen",
                "description": "مواطن - يمكنه تقديم البلاغات والاستفسارات",
                "permissions": ["submit_report", "view_own_reports", "send_messages"]
            },
            {
                "role_name": "employee",
                "description": "موظف - يمكنه معالجة البلاغات",
                "permissions": ["view_reports", "update_report_status", "send_messages", "view_analytics"]
            },
            {
                "role_name": "municipality_staff",
                "description": "موظف أمانة - صلاحيات إدارة البنية التحتية",
                "permissions": ["view_reports", "update_report_status", "create_work_order", 
                               "view_infrastructure", "update_infrastructure", "view_analytics"]
            },
            {
                "role_name": "operator",
                "description": "مشغل النظام - صلاحيات المراقبة والتشغيل",
                "permissions": ["view_all_reports", "assign_reports", "view_monitoring",
                               "execute_operations", "view_all_analytics"]
            },
            {
                "role_name": "administrator",
                "description": "مدير النظام - صلاحيات كاملة",
                "permissions": ["*"]  # All permissions
            },
            {
                "role_name": "executive",
                "description": "قيادي - عرض التقارير التنفيذية والقرارات الاستراتيجية",
                "permissions": ["view_executive_dashboard", "view_all_analytics",
                               "approve_budget", "strategic_decisions"]
            }
        ]
        
        # Define all permissions
        all_permissions = [
            "submit_report", "view_own_reports", "view_reports", "view_all_reports",
            "update_report_status", "assign_reports", "create_work_order",
            "view_infrastructure", "update_infrastructure", "delete_infrastructure",
            "view_analytics", "view_all_analytics", "view_executive_dashboard",
            "send_messages", "view_monitoring", "execute_operations",
            "manage_users", "manage_roles", "approve_budget", "strategic_decisions",
            "system_configuration"
        ]
        
        result = {"roles": [], "permissions": []}
        
        async with self.db_pool.acquire() as conn:
            # Insert permissions
            for perm in all_permissions:
                perm_id = f"perm_{uuid.uuid4().hex[:8]}"
                await conn.execute("""
                    INSERT INTO permissions (permission_id, permission_name, description, created_at)
                    VALUES ($1, $2, $3, $4)
                    ON CONFLICT (permission_name) DO NOTHING
                """, perm_id, perm, f"Permission: {perm}", datetime.now())
                
                result["permissions"].append({"permission_id": perm_id, "permission_name": perm})
            
            # Insert roles
            for role in roles:
                role_id = f"role_{uuid.uuid4().hex[:8]}"
                await conn.execute("""
                    INSERT INTO roles (role_id, role_name, description, created_at)
                    VALUES ($1, $2, $3, $4)
                    ON CONFLICT (role_name) DO NOTHING
                """, role_id, role["role_name"], role["description"], datetime.now())
                
                # Assign permissions to role
                if role["permissions"] == ["*"]:
                    # Administrator gets all permissions
                    for perm in all_permissions:
                        perm_id = await conn.fetchval(
                            "SELECT permission_id FROM permissions WHERE permission_name = $1", perm
                        )
                        if perm_id:
                            await conn.execute("""
                                INSERT INTO role_permissions (role_id, permission_id)
                                VALUES ($1, $2)
                                ON CONFLICT DO NOTHING
                            """, role_id, perm_id)
                else:
                    # Assign specific permissions
                    for perm_name in role["permissions"]:
                        perm_id = await conn.fetchval(
                            "SELECT permission_id FROM permissions WHERE permission_name = $1", perm_name
                        )
                        if perm_id:
                            await conn.execute("""
                                INSERT INTO role_permissions (role_id, permission_id)
                                VALUES ($1, $2)
                                ON CONFLICT DO NOTHING
                            """, role_id, perm_id)
                
                result["roles"].append({
                    "role_id": role_id,
                    "role_name": role["role_name"],
                    "description": role["description"]
                })
        
        return result
    
    async def assign_roles_to_users(self, users: List[Dict[str, Any]]) -> int:
        """Assign roles to users based on their user_type"""
        
        count = 0
        async with self.db_pool.acquire() as conn:
            for user in users:
                # Map user_type to role_name
                role_name = user["user_type"]
                
                role_id = await conn.fetchval(
                    "SELECT role_id FROM roles WHERE role_name = $1", role_name
                )
                
                if role_id:
                    await conn.execute("""
                        INSERT INTO user_roles (user_id, role_id, assigned_at)
                        VALUES ($1, $2, $3)
                        ON CONFLICT DO NOTHING
                    """, user["user_id"], role_id, datetime.now())
                    count += 1
        
        return count
    
    # ============================================================================
    # CONVERSATION DATA
    # ============================================================================
    
    async def generate_conversations(self, tenant_id: str, users: List[Dict[str, Any]], 
                                     count: int = 100) -> List[Dict[str, Any]]:
        """Generate test conversations"""
        
        conversation_templates = [
            {
                "query": "هناك حفرة كبيرة في {street}",
                "intent": "report_pothole",
                "entity_type": "road_damage"
            },
            {
                "query": "المصباح لا يعمل في شارع {street}",
                "intent": "report_streetlight",
                "entity_type": "streetlight_malfunction"
            },
            {
                "query": "هناك تسرب مياه في {street}",
                "intent": "report_water_leak",
                "entity_type": "water_leak"
            },
            {
                "query": "الحاويات ممتلئة ولم يتم تفريغها",
                "intent": "report_garbage",
                "entity_type": "waste_management"
            },
            {
                "query": "متى سيتم إصلاح الطريق في {street}",
                "intent": "inquiry_project_status",
                "entity_type": "project_inquiry"
            },
            {
                "query": "أريد الاستفسار عن رخصة البناء",
                "intent": "inquiry_building_permit",
                "entity_type": "permit_inquiry"
            }
        ]
        
        streets = [
            "شارع الملك فهد", "شارع الملك عبدالله", "شارع التحلية",
            "شارع العليا", "شارع النصر", "شارع الأمير محمد بن سلمان",
            "طريق الخرج", "طريق الدمام", "شارع الروضة"
        ]
        
        conversations = []
        async with self.db_pool.acquire() as conn:
            for i in range(count):
                conv_id = f"conv_{uuid.uuid4().hex[:10]}"
                user = random.choice([u for u in users if u["user_type"] == "citizen"])
                template = random.choice(conversation_templates)
                street = random.choice(streets)
                
                query = template["query"].replace("{street}", street)
                
                await conn.execute("""
                    INSERT INTO conversations (
                        conversation_id, tenant_id, user_id, channel,
                        status, context, created_at, updated_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                """, conv_id, tenant_id, user["user_id"], "webchat",
                     "active", {"intent": template["intent"]}, datetime.now(), datetime.now())
                
                # Create initial message
                msg_id = f"msg_{uuid.uuid4().hex[:10]}"
                await conn.execute("""
                    INSERT INTO conversation_messages (
                        message_id, conversation_id, sender_type, sender_id,
                        message_text, intent, confidence, created_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                """, msg_id, conv_id, "user", user["user_id"],
                     query, template["intent"], random.uniform(0.85, 0.99), datetime.now())
                
                conversations.append({
                    "conversation_id": conv_id,
                    "user_id": user["user_id"],
                    "query": query,
                    "intent": template["intent"],
                    "entity_type": template["entity_type"]
                })
        
        return conversations
    
    # ============================================================================
    # EVENT DATA
    # ============================================================================
    
    async def generate_events(self, tenant_id: str, conversations: List[Dict[str, Any]],
                              count: int = 50) -> List[Dict[str, Any]]:
        """Generate test events from conversations"""
        
        events = []
        async with self.db_pool.acquire() as conn:
            for conv in conversations[:count]:
                event_id = f"evt_{uuid.uuid4().hex[:10]}"
                
                event_type = f"{conv['entity_type']}_reported"
                
                event_data = {
                    "conversation_id": conv["conversation_id"],
                    "report_type": conv["entity_type"],
                    "description": conv["query"],
                    "severity": random.choice(["low", "medium", "high"]),
                    "location": {
                        "latitude": random.uniform(24.6, 24.8),
                        "longitude": random.uniform(46.6, 46.8)
                    }
                }
                
                await conn.execute("""
                    INSERT INTO system_events (
                        event_id, tenant_id, event_type, entity_type, entity_id,
                        event_data, status, created_at, processed_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                """, event_id, tenant_id, event_type, conv["entity_type"],
                     conv["conversation_id"], event_data, "processed",
                     datetime.now(), datetime.now())
                
                events.append({
                    "event_id": event_id,
                    "event_type": event_type,
                    "entity_type": conv["entity_type"],
                    "data": event_data
                })
        
        return events
    
    # ============================================================================
    # INFRASTRUCTURE OPERATIONS DATA
    # ============================================================================
    
    async def generate_operations(self, tenant_id: str, events: List[Dict[str, Any]],
                                  users: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate infrastructure operations from events"""
        
        operations = []
        operators = [u for u in users if u["user_type"] in ["operator", "municipality_staff"]]
        
        async with self.db_pool.acquire() as conn:
            for event in events:
                op_id = f"op_{uuid.uuid4().hex[:10]}"
                
                operation_type = event["entity_type"].replace("_reported", "_repair")
                severity = event["data"]["severity"]
                
                # Map severity to priority
                priority_map = {"low": 3, "medium": 2, "high": 1}
                priority = priority_map.get(severity, 2)
                
                assigned_to = random.choice(operators)["user_id"] if operators else None
                
                location = event["data"]["location"]
                
                await conn.execute("""
                    INSERT INTO infrastructure_operations (
                        operation_id, tenant_id, operation_type, priority,
                        status, description, location, assigned_to,
                        event_id, created_at, updated_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, ST_Point($7, $8), $9, $10, $11, $12)
                """, op_id, tenant_id, operation_type, priority,
                     "pending", event["data"]["description"],
                     location["longitude"], location["latitude"],
                     assigned_to, event["event_id"], datetime.now(), datetime.now())
                
                operations.append({
                    "operation_id": op_id,
                    "operation_type": operation_type,
                    "priority": priority,
                    "assigned_to": assigned_to,
                    "event_id": event["event_id"]
                })
        
        return operations
    
    # ============================================================================
    # MASTER GENERATION METHOD
    # ============================================================================
    
    async def generate_full_dataset(self, tenant_count: int = 2,
                                    users_per_tenant: int = 50,
                                    conversations_per_tenant: int = 100) -> Dict[str, Any]:
        """Generate complete test dataset"""
        
        print("🚀 Starting Test Data Generation...")
        print("="*60)
        
        result = {
            "tenants": [],
            "users": [],
            "roles": {},
            "conversations": [],
            "events": [],
            "operations": []
        }
        
        # 1. Generate roles and permissions (global)
        print("📋 [1/6] Generating roles and permissions...")
        result["roles"] = await self.generate_roles_and_permissions()
        print(f"  ✓ {len(result['roles']['roles'])} roles created")
        print(f"  ✓ {len(result['roles']['permissions'])} permissions created")
        
        # 2. Generate tenants
        print(f"\n🏢 [2/6] Generating {tenant_count} tenants...")
        result["tenants"] = await self.generate_tenants(tenant_count)
        print(f"  ✓ {len(result['tenants'])} tenants created")
        
        for tenant in result["tenants"]:
            tenant_id = tenant["tenant_id"]
            print(f"\n📍 Processing tenant: {tenant['name']}")
            
            # 3. Generate users
            print(f"  👥 [3/6] Generating {users_per_tenant} users...")
            users = await self.generate_users(tenant_id, users_per_tenant)
            result["users"].extend(users)
            print(f"    ✓ {len(users)} users created")
            
            # 4. Assign roles
            print(f"  🔐 [4/6] Assigning roles to users...")
            role_count = await self.assign_roles_to_users(users)
            print(f"    ✓ {role_count} role assignments")
            
            # 5. Generate conversations
            print(f"  💬 [5/6] Generating {conversations_per_tenant} conversations...")
            conversations = await self.generate_conversations(tenant_id, users, conversations_per_tenant)
            result["conversations"].extend(conversations)
            print(f"    ✓ {len(conversations)} conversations created")
            
            # 6. Generate events
            event_count = min(50, len(conversations))
            print(f"  📡 [6/6] Generating {event_count} events...")
            events = await self.generate_events(tenant_id, conversations, event_count)
            result["events"].extend(events)
            print(f"    ✓ {len(events)} events created")
            
            # 7. Generate operations
            print(f"  🔧 [7/7] Generating operations from events...")
            operations = await self.generate_operations(tenant_id, events, users)
            result["operations"].extend(operations)
            print(f"    ✓ {len(operations)} operations created")
        
        print("\n" + "="*60)
        print("✅ Test Data Generation Complete!")
        print("="*60)
        print(f"📊 Summary:")
        print(f"  • Tenants: {len(result['tenants'])}")
        print(f"  • Users: {len(result['users'])}")
        print(f"  • Roles: {len(result['roles']['roles'])}")
        print(f"  • Permissions: {len(result['roles']['permissions'])}")
        print(f"  • Conversations: {len(result['conversations'])}")
        print(f"  • Events: {len(result['events'])}")
        print(f"  • Operations: {len(result['operations'])}")
        print("="*60 + "\n")
        
        return result


# ============================================================================
# COMMAND LINE INTERFACE
# ============================================================================

async def main():
    """CLI entry point"""
    import sys
    import db_pool
    
    print("\n🧪 Test Data Generator")
    print("="*60 + "\n")
    
    # Initialize database pool
    print("📊 Initializing database connection...")
    await db_pool.create_pool()
    print("  ✓ Database connected\n")
    
    # Create generator
    generator = TestDataGenerator(db_pool.pool)
    
    # Generate data
    result = await generator.generate_full_dataset(
        tenant_count=2,
        users_per_tenant=50,
        conversations_per_tenant=100
    )
    
    # Close pool
    await db_pool.close_pool()
    print("  ✓ Database connection closed\n")
    
    return result


if __name__ == "__main__":
    asyncio.run(main())
