import re

with open('core/router_loader.py', 'r') as f:
    content = f.read()

new_router = """        {
            "name": "Engineering Workspace Router",
            "import_path": "routers.engineering_workspace_router",
            "router_var": "router",
            "description": "Spatial mapping & OpenLayers Backend"
        },
"""

if 'engineering_workspace_router' not in content:
    content = content.replace(
        '"GIS & Spatial": [',
        '"GIS & Spatial": [\n' + new_router
    )
    with open('core/router_loader.py', 'w') as f:
        f.write(content)
        print("Patched registry successfully")
else:
    print("Already patched")
