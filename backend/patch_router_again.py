import re

with open('core/router_loader.py', 'r') as f:
    content = f.read()

if 'workspace_router' not in content:
    content = content.replace(
        'from routers.core_router import router as core_router',
        'from routers.core_router import router as core_router\n    from routers.engineering_workspace_router import router as workspace_router'
    )
    content = content.replace(
        'app.include_router(core_router)',
        'app.include_router(core_router)\n    app.include_router(workspace_router)\n    logger.info("Workspace router loaded")'
    )
    with open('core/router_loader.py', 'w') as f:
        f.write(content)
        print("Patched successfully")
else:
    print("Already patched")
