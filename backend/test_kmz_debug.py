#!/usr/bin/env python3
"""
Debug script to test KMZ parser with sample file
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from brain.kml_kmz_parser import KMLKMZParser
import json
import zipfile
import io

# Test with a simple KML content
simple_kml = b'''<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>Test Center Line</name>
    <Placemark>
      <name>Test Line</name>
      <LineString>
        <coordinates>
          13.18,32.87,0
          13.19,32.88,0
          13.20,32.89,0
        </coordinates>
      </LineString>
    </Placemark>
  </Document>
</kml>'''

# gx:Track KML (common in KMZ exports)
gx_track_kml = b'''<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2" xmlns:gx="http://www.google.com/kml/ext/2.2">
  <Document>
    <name>GX Track Test</name>
    <Placemark>
      <name>Center Line Track</name>
      <gx:Track>
        <gx:coord>13.18 32.87 0</gx:coord>
        <gx:coord>13.19 32.88 0</gx:coord>
        <gx:coord>13.20 32.89 0</gx:coord>
      </gx:Track>
    </Placemark>
  </Document>
</kml>'''


def build_kmz(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as z:
        for path, content in files.items():
            z.writestr(path, content)
    return buf.getvalue()

print("="*60)
print("KMZ PARSER DEBUG TEST")
print("="*60)

parser = KMLKMZParser()

# Test 1: Process plain KML
print("\n[TEST 1] Processing plain KML...")
result = parser.process_file(simple_kml, "test.kml")

print(f"Success: {result.get('success')}")
print(f"Feature Count: {result.get('feature_count')}")
print(f"Error: {result.get('error', 'None')}")

if result.get('success'):
    geojson = result.get('geojson', {})
    print(f"GeoJSON features: {len(geojson.get('features', []))}")
    print(f"Metadata: {json.dumps(result.get('metadata', {}), indent=2, ensure_ascii=False)}")
    print(f"AI Summary: {result.get('ai_summary', 'None')}")
else:
    print(f"Error message: {result.get('message_ar', result.get('error'))}")

# Test 2: Check if KMZ file exists
print("\n" + "="*60)
print("[TEST 2] Processing KMZ with DOC.KML (uppercase)...")
print("="*60)

kmz_upper_doc = build_kmz({"DOC.KML": simple_kml})
result2 = parser.process_file(kmz_upper_doc, "center line (3).kmz")
print(f"Success: {result2.get('success')}")
print(f"Feature Count: {result2.get('feature_count')}")
if not result2.get("success"):
  print(f"Error: {result2.get('message_ar', result2.get('error'))}")
  print(f"Debug: {json.dumps(result2.get('debug', {}), indent=2, ensure_ascii=False)}")
else:
  md2 = result2.get("metadata") or {}
  print(f"KMZ extracted path: {(md2.get('kmz') or {}).get('kml_path')}")

print("\n" + "="*60)
print("[TEST 3] Processing KMZ with nested doc.kml + multiple KMLs...")
print("="*60)

kmz_nested = build_kmz({
  "nested/doc.kml": simple_kml,
  "other/styles.kml": b"<kml></kml>",
})
result3 = parser.process_file(kmz_nested, "nested_example.kmz")
print(f"Success: {result3.get('success')}")
print(f"Feature Count: {result3.get('feature_count')}")
if not result3.get("success"):
  print(f"Error: {result3.get('message_ar', result3.get('error'))}")
  print(f"Debug: {json.dumps(result3.get('debug', {}), indent=2, ensure_ascii=False)}")
else:
  md3 = result3.get("metadata") or {}
  print(f"KMZ extracted path: {(md3.get('kmz') or {}).get('kml_path')}")

print("\n" + "="*60)
print("[TEST 4] Processing KMZ gx:Track...")
print("="*60)

kmz_track = build_kmz({"doc.kml": gx_track_kml})
result4 = parser.process_file(kmz_track, "track.kmz")
print(f"Success: {result4.get('success')}")
print(f"Feature Count: {result4.get('feature_count')}")
if not result4.get("success"):
  print(f"Error: {result4.get('message_ar', result4.get('error'))}")
  print(f"Debug: {json.dumps(result4.get('debug', {}), indent=2, ensure_ascii=False)}")
else:
  md4 = result4.get("metadata") or {}
  print(f"Total length km: {md4.get('total_length_km')}")

print("\n" + "="*60)
print("[TEST 5] Checking for uploaded KML/KMZ files on disk...")
print("="*60)

# Common upload directories
upload_dirs = [
    "/tmp",
    "/home/alhadi/digital_employees/backend/uploads",
    "/home/alhadi/digital_employees/backend/temp"
]

for dir_path in upload_dirs:
    if os.path.exists(dir_path):
        kmz_files = [f for f in os.listdir(dir_path) if f.endswith(('.kmz', '.kml'))]
        if kmz_files:
            print(f"\nFound KML/KMZ files in {dir_path}:")
            for f in kmz_files[:5]:  # Show first 5
                file_path = os.path.join(dir_path, f)
                size = os.path.getsize(file_path)
                print(f"  - {f} ({size} bytes)")

print("\n" + "="*60)
print("DIAGNOSIS COMPLETE")
print("="*60)
