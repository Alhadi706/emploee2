import re

with open('/home/alhadi/digital_employees/backend/routers/engineering_workspace_router.py', 'r') as f:
    content = f.read()

# Add new columns via ALTER TABLE instead of CREATE TABLE to handle existing database
alter_statements = """
            -- Add new project columns
            ALTER TABLE workspace.projects ADD COLUMN IF NOT EXISTS organization TEXT;
            ALTER TABLE workspace.projects ADD COLUMN IF NOT EXISTS start_date TEXT;
            
            -- Add new layer columns
            ALTER TABLE workspace.layers ADD COLUMN IF NOT EXISTS layer_type TEXT;
            ALTER TABLE workspace.layers ADD COLUMN IF NOT EXISTS owner_email TEXT;
            ALTER TABLE workspace.layers ADD COLUMN IF NOT EXISTS owner_phone TEXT;
"""

content = content.replace(
    'CREATE SCHEMA IF NOT EXISTS workspace;',
    'CREATE SCHEMA IF NOT EXISTS workspace;\n' + alter_statements
)

# Update models
content = content.replace(
    'class ProjectBase(BaseModel):\n    name: str\n    description: Optional[str] = None\n    owner_name: Optional[str] = None',
    'class ProjectBase(BaseModel):\n    name: str\n    description: Optional[str] = None\n    owner_name: Optional[str] = None\n    organization: Optional[str] = None\n    start_date: Optional[str] = None'
)

content = content.replace(
    'class LayerBase(BaseModel):\n    project_id: str\n    name: str\n    description: Optional[str] = None\n    owner_name: Optional[str] = None\n    department: Optional[str] = None\n    color: str = "#3b82f6"\n    visible: bool = True',
    'class LayerBase(BaseModel):\n    project_id: str\n    name: str\n    layer_type: Optional[str] = None\n    description: Optional[str] = None\n    owner_name: Optional[str] = None\n    owner_email: Optional[str] = None\n    owner_phone: Optional[str] = None\n    department: Optional[str] = None\n    color: str = "#3b82f6"\n    visible: bool = True'
)

# Update Project Insert and Select
content = content.replace(
    'SELECT id, name, description, owner_name FROM workspace.projects',
    'SELECT id, name, description, owner_name, organization, start_date FROM workspace.projects'
)
content = content.replace(
    '{"id": str(r["id"]), "name": r["name"], "description": r["description"], "owner_name": r["owner_name"]}',
    '{"id": str(r["id"]), "name": r["name"], "description": r["description"], "owner_name": r["owner_name"], "organization": r.get("organization"), "start_date": r.get("start_date")}'
)

content = content.replace(
    'INSERT INTO workspace.projects (name, description, owner_name)',
    'INSERT INTO workspace.projects (name, description, owner_name, organization, start_date)'
)
content = content.replace(
    'VALUES ($1, $2, $3) RETURNING id;',
    'VALUES ($1, $2, $3, $4, $5) RETURNING id;'
)
content = content.replace(
    'project.name, project.description, project.owner_name)',
    'project.name, project.description, project.owner_name, project.organization, project.start_date)'
)

# Update Layer Insert and Select
content = content.replace(
    'SELECT id, project_id, name, description, owner_name, department, color, visible FROM workspace.layers',
    'SELECT id, project_id, name, layer_type, description, owner_name, owner_email, owner_phone, department, color, visible FROM workspace.layers'
)
content = content.replace(
    '{"id": str(r["id"]), "projectId": str(r["project_id"]), "name": r["name"], "description": r["description"], "owner_name": r["owner_name"], "department": r["department"], "color": r["color"], "visible": r["visible"]}',
    '{"id": str(r["id"]), "projectId": str(r["project_id"]), "name": r["name"], "layer_type": r.get("layer_type"), "description": r["description"], "owner_name": r["owner_name"], "owner_email": r.get("owner_email"), "owner_phone": r.get("owner_phone"), "department": r["department"], "color": r["color"], "visible": r["visible"]}'
)

content = content.replace(
    'INSERT INTO workspace.layers (project_id, name, description, owner_name, department, color, visible)',
    'INSERT INTO workspace.layers (project_id, name, layer_type, description, owner_name, owner_email, owner_phone, department, color, visible)'
)
content = content.replace(
    'VALUES ($1::uuid, $2, $3, $4, $5, $6, $7) RETURNING id;',
    'VALUES ($1::uuid, $2, $3, $4, $5, $6, $7, $8, $9, $10) RETURNING id;'
)
content = content.replace(
    'layer.project_id, layer.name, layer.description, layer.owner_name, layer.department, layer.color, layer.visible)',
    'layer.project_id, layer.name, layer.layer_type, layer.description, layer.owner_name, layer.owner_email, layer.owner_phone, layer.department, layer.color, layer.visible)'
)

with open('/home/alhadi/digital_employees/backend/routers/engineering_workspace_router.py', 'w') as f:
    f.write(content)

