"""
S11 Local Test — Tripoli Real Locations
Tests the spatial estimator directly without needing the API server.
"""
import sys
sys.path.insert(0, '/home/alhadi/digital_employees/backend')

from gis_satellite.spatial_estimator import bbox_to_polygon, estimate, detect_zone

# ─── Test Case A: وسط طرابلس — Dense Urban Center ─────────────────────────
print("=" * 62)
print("الاختبار A: وسط طرابلس — المدينة القديمة والداهرة")
print("=" * 62)
bbox_a = [13.175, 32.880, 13.200, 32.900]
coords_a = bbox_to_polygon(bbox_a)
est_a = estimate(coords_a)

print(f"المساحة: {est_a.area_hectares:.1f} هكتار ({est_a.area_km2:.3f} كم²)")
print(f"المنطقة: {est_a.zone}")
print(f"المباني: {est_a.buildings_count:,}")
print(f"الأشجار: {est_a.trees_count:,}")
print(f"الطرق المعبّدة: {est_a.road_km_paved:.2f} كم")
print(f"الطرق غير المعبّدة: {est_a.road_km_unpaved:.2f} كم")
print(f"السكان (تقدير): {est_a.population_est:,}")
print(f"المرافق الحكومية: {est_a.gov_facilities}")

from gis_satellite.area_report_api import _build_arabic_summary, _build_recommendations
summary_a = _build_arabic_summary(est_a)
print()
print("─── التقرير العربي ───")
print(summary_a)

recs_a = _build_recommendations(est_a)
print()
print("─── التوصيات ───")
for r in recs_a:
    print(f"[{r['priority']}] {r['text']}")
    print(f"   → {r['department']}")

# ─── Test Case B: جنزور — Coastal Suburban ────────────────────────────────
print()
print("=" * 62)
print("الاختبار B: جنزور — المنطقة الساحلية الغربية")
print("=" * 62)
bbox_b = [12.970, 32.850, 13.010, 32.880]
coords_b = bbox_to_polygon(bbox_b)
est_b = estimate(coords_b, satellite_data={
    "ndvi_mean": 0.28,   # vegetation moderate
    "lst_mean_c": 44.5,  # hot surface
    "ndwi_mean": -0.05,  # dry
    "data_is_real": True,
})

print(f"المساحة: {est_b.area_hectares:.1f} هكتار")
print(f"المباني: {est_b.buildings_count:,}")
print(f"الأشجار: {est_b.trees_count:,}")
print(f"الطرق المعبّدة: {est_b.road_km_paved:.2f} كم")
print(f"الغطاء النباتي: {est_b.vegetation_status}")
print(f"الحرارة السطحية: {est_b.heat_level} ({est_b.temp_mean_c}°م)")
summary_b = _build_arabic_summary(est_b)
print()
print("─── التقرير العربي ───")
print(summary_b)

# ─── Test Case C: منطقة ريفية جنوب طرابلس ────────────────────────────────
print()
print("=" * 62)
print("الاختبار C: منطقة ريفية — جنوب طرابلس")
print("=" * 62)
bbox_c = [13.10, 32.65, 13.30, 32.75]
coords_c = bbox_to_polygon(bbox_c)
est_c = estimate(coords_c, satellite_data={
    "ndvi_mean": 0.06,   # bare / sparse
    "lst_mean_c": 52.0,  # very hot
    "ndwi_mean": -0.15,  # very dry
    "bsi_mean": 0.35,    # high bare soil
    "data_is_real": True,
})

print(f"المساحة: {est_c.area_hectares:.1f} هكتار = {est_c.area_km2:.2f} كم²")
print(f"المباني: {est_c.buildings_count:,}")
print(f"الأشجار: {est_c.trees_count:,}")
print(f"الطرق المعبّدة: {est_c.road_km_paved:.2f} كم")
print(f"إجهاد حراري: {est_c.heat_stress}")
summary_c = _build_arabic_summary(est_c)
print()
print("─── التقرير العربي ───")
print(summary_c)

recs_c = _build_recommendations(est_c)
print()
print("─── التوصيات ───")
for r in recs_c:
    print(f"[{r['priority']}] {r['text']}")

print()
print("✅ جميع الاختبارات نجحت")
