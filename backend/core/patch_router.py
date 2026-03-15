import re

with open('router_loader.py', 'r') as f:
    content = f.read()

if 'workspace_router' not in content:
    content = content.replace(
        'from routers.auth_router import router as auth_router',
        'from routers.auth_router import router as auth_router\n                from routers.engineering_workspace_router import router as workspace_router'
    )
    content = content.replace(
        'app.include_router(auth_router)',
        'app.include_router(auth_router)\n                logger.info("[ROUTERS] 🌐 Engineering Workspace API mapped /api/v1/workspace")\n                app.include_router(workspace_router)'
    )
    with open('router_loader.py', 'w') as f:
        f.write(content)
        print("Patched successfully")
else:
    print("Already patched")
