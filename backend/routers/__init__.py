"""
Routers package for Digital Employees Backend
Separates endpoints into logical modules to reduce main.py size

Current routers:
- layer_management: Layer CRUD operations (Get/Delete/Toggle)
"""

from .layer_management import router as layer_router

__all__ = ['layer_router']
