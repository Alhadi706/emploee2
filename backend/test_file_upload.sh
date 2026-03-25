#!/bin/bash
# 🧪 اختبار نظام رفع الملفات المكانية
# Test File Upload System

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🧪 File Upload System Test"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Backend URL
BACKEND_URL="http://localhost:7860"
TENANT_ID="demo_tenant"
USER_ID="test_user"

echo ""
echo "🔍 Step 1: Check Backend Health"
echo "─────────────────────────────────────────────"
curl -s "${BACKEND_URL}/health" | jq '.'

echo ""
echo "📋 Step 2: Supported File Types"
echo "─────────────────────────────────────────────"
echo "✅ Excel (.xlsx, .xls)"
echo "✅ CSV (.csv)"
echo "✅ KML/KMZ (.kml, .kmz)"
echo "✅ Shapefile (.shp in .zip)"
echo "✅ GeoJSON (.geojson, .json)"
echo "✅ GPX (.gpx)"
echo "⏳ DXF (.dxf) - قيد التطوير"

echo ""
echo "🔧 Step 3: Check GIS Router"
echo "─────────────────────────────────────────────"
if curl -s "${BACKEND_URL}/docs" | grep -q "gis"; then
    echo "✅ GIS Router is loaded"
else
    echo "❌ GIS Router not found"
fi

echo ""
echo "🧠 Step 4: Check Required Engines"
echo "─────────────────────────────────────────────"

# Check if spatial_engine.py exists
if [ -f "spatial_engine.py" ]; then
    echo "✅ Spatial Engine: spatial_engine.py"
else
    echo "❌ Spatial Engine: NOT FOUND"
fi

# Check if KML parser exists
if [ -f "brain/kml_kmz_parser.py" ]; then
    echo "✅ KML/KMZ Parser: brain/kml_kmz_parser.py"
else
    echo "❌ KML/KMZ Parser: NOT FOUND"
fi

echo ""
echo "📝 Step 5: Test File Upload (Example)"
echo "─────────────────────────────────────────────"
echo "Command:"
echo "curl -X POST ${BACKEND_URL}/gis/upload \\"
echo "  -H 'X-Tenant-ID: ${TENANT_ID}' \\"
echo "  -F 'file=@your_file.kmz' \\"
echo "  -F 'user_id=${USER_ID}'"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Test Complete"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📚 For more info, see: test_file_upload.md"
