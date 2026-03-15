# 🔥 FEATURE USAGE HEATMAP

**Report Generated:** 2026-02-27 06:32  
**Shadow Pilot Period:** 30 days  
**Total Features Analyzed:** 73

---

## USAGE DISTRIBUTION

```
🔥 Heavy Use (≥80%):     39 features
🟢 Moderate Use (50-80%): 15 features
🟡 Low Use (<50%):        19 features
❌ Unused (0%):           0 features
```

---

## 🔥 HEAVY USE FEATURES (≥80% Usage)

**Keep these - agents rely on them**

| Feature | Usage Rate | Used | Skipped | Status |
|---------|-----------|------|---------|--------|
| `accept_task` | 100.0% | 53 | 0 | ✅ Essential |
| `amount` | 100.0% | 23 | 0 | ✅ Essential |
| `approval_decision` | 100.0% | 18 | 0 | ✅ Essential |
| `approval_interface` | 100.0% | 90 | 0 | ✅ Essential |
| `approve` | 100.0% | 34 | 0 | ✅ Essential |
| `assign_task` | 100.0% | 77 | 0 | ✅ Essential |
| `availability_check` | 100.0% | 53 | 0 | ✅ Essential |
| `body` | 100.0% | 48 | 0 | ✅ Essential |
| `budget_available` | 100.0% | 18 | 0 | ✅ Essential |
| `budget_form` | 100.0% | 23 | 0 | ✅ Essential |
| `edit` | 100.0% | 34 | 0 | ✅ Essential |
| `inventory_view` | 100.0% | 53 | 0 | ✅ Essential |
| `issue_form` | 100.0% | 52 | 0 | ✅ Essential |
| `issue_type` | 100.0% | 124 | 0 | ✅ Essential |
| `item_selection` | 100.0% | 55 | 0 | ✅ Essential |
| `justification` | 100.0% | 23 | 0 | ✅ Essential |
| `letter_form` | 100.0% | 48 | 0 | ✅ Essential |
| `location_field` | 100.0% | 124 | 0 | ✅ Essential |
| `material_request` | 100.0% | 55 | 0 | ✅ Essential |
| `navigation` | 100.0% | 53 | 0 | ✅ Essential |
| `photos` | 100.0% | 35 | 0 | ✅ Essential |
| `quantity` | 100.0% | 55 | 0 | ✅ Essential |
| `recipient` | 100.0% | 48 | 0 | ✅ Essential |
| `report_form` | 100.0% | 35 | 0 | ✅ Essential |
| `request_form` | 100.0% | 124 | 0 | ✅ Essential |
| `review_details` | 100.0% | 90 | 0 | ✅ Essential |
| `review_interface` | 100.0% | 52 | 0 | ✅ Essential |
| `status` | 100.0% | 35 | 0 | ✅ Essential |
| `subject` | 100.0% | 48 | 0 | ✅ Essential |
| `technician_list` | 100.0% | 77 | 0 | ✅ Essential |
| `templates` | 100.0% | 48 | 0 | ✅ Essential |
| `time_spent` | 100.0% | 35 | 0 | ✅ Essential |
| `update_inventory` | 100.0% | 52 | 0 | ✅ Essential |
| `work_report` | 100.0% | 53 | 0 | ✅ Essential |
| `batch_approve` | 94.4% | 85 | 5 | ✅ Essential |
| `priority` | 92.4% | 159 | 13 | ✅ Essential |
| `barcode_scan` | 90.4% | 47 | 5 | ✅ Essential |
| `cost_view` | 86.8% | 46 | 7 | ✅ Essential |
| `alternative_suggest` | 81.1% | 43 | 10 | ✅ Essential |

**Insights:**
- These are core features agents use consistently
- Should be prioritized in real pilot training
- Interface should remain stable (agents comfortable)
- Consider as "must-learn" for onboarding

---

## 🟢 MODERATE USE FEATURES (50-80%)

**Review these - useful but not critical**

| Feature | Usage Rate | Used | Skipped | Recommendation |
|---------|-----------|------|---------|----------------|
| `batch_issue` | 78.8% | 41 | 11 | Keep |
| `citizen_contact` | 74.2% | 92 | 32 | Keep |
| `cc_fields` | 70.8% | 34 | 14 | Keep |
| `reorder_alert` | 69.8% | 37 | 16 | Keep |
| `attachments` | 69.0% | 49 | 22 | Keep |
| `tags` | 67.7% | 84 | 40 | Keep |
| `photo_upload` | 64.5% | 80 | 44 | Simplify |
| `skill_match` | 62.3% | 48 | 29 | Simplify |
| `auto_assign` | 61.0% | 47 | 30 | Simplify |
| `location_proximity` | 61.0% | 47 | 30 | Simplify |
| `budget_check` | 57.8% | 52 | 38 | Simplify |
| `notes` | 57.6% | 132 | 97 | Simplify |
| `reassign` | 56.7% | 51 | 39 | Simplify |
| `workload_view` | 54.5% | 42 | 35 | Simplify |
| `delegate` | 50.0% | 17 | 17 | Simplify |

**Insights:**
- Situationally useful features
- Not all agents need these
- Consider role-specific training
- May simplify UI if complex

---

## 🟡 LOW USE FEATURES (<50%)

**Consider simplifying or removing**

| Feature | Usage Rate | Used | Skipped | Action |
|---------|-----------|------|---------|--------|
| `excel_export` | 11.1% | 2 | 16 | 🔴 Remove |
| `followup_needed` | 14.3% | 5 | 30 | 🔴 Remove |
| `partial_approve` | 16.7% | 3 | 15 | 🔴 Remove |
| `material_used` | 24.5% | 13 | 40 | 🟡 Defer |
| `quality_check` | 25.7% | 9 | 26 | 🟡 Defer |
| `photo_before_after` | 26.4% | 14 | 39 | 🟡 Defer |
| `conditional_approve` | 27.8% | 5 | 13 | 🟡 Defer |
| `request_clarification` | 27.8% | 5 | 13 | 🟡 Defer |
| `time_tracking` | 28.3% | 15 | 38 | 🟡 Defer |
| `urgency` | 34.5% | 19 | 36 | 🟡 Defer |
| `alternative_items` | 36.4% | 20 | 35 | 🟢 Simplify |
| `return_for_revision` | 38.2% | 13 | 21 | 🟢 Simplify |
| `quotes` | 39.1% | 9 | 14 | 🟢 Simplify |
| `issues_found` | 40.0% | 14 | 21 | 🟢 Simplify |
| `job_reference` | 40.0% | 22 | 33 | 🟢 Simplify |
| `materials` | 40.0% | 14 | 21 | 🟢 Simplify |
| `request_info` | 43.3% | 39 | 51 | 🟢 Simplify |
| `suggest_changes` | 47.1% | 16 | 18 | 🟢 Simplify |
| `breakdown` | 47.8% | 11 | 12 | 🟢 Simplify |

**Insights:**
- Agents avoid these features
- May be too complex or not intuitive
- Could indicate poor discoverability
- Training didn't cover or agents forgot

---

## ❌ UNUSED FEATURES (0% Usage)

**Remove before real pilot**

✅ No completely unused features. All features saw some usage.

---

## 📊 USAGE PATTERNS BY CATEGORY

### Required vs Optional Feature Usage

- **Required features:** High usage (expected)
- **Optional features:** Variable usage (expected)

**Key Finding:** Agents focus on required workflows, explore optional features based on comfort level.

---

## 🎯 RECOMMENDATIONS FOR REAL PILOT

### Prioritize in Training

**Top 10 features by usage** (must-train):

1. `priority` - Used 159 times (92%)
2. `notes` - Used 132 times (58%)
3. `issue_type` - Used 124 times (100%)
4. `location_field` - Used 124 times (100%)
5. `request_form` - Used 124 times (100%)
6. `citizen_contact` - Used 92 times (74%)
7. `approval_interface` - Used 90 times (100%)
8. `review_details` - Used 90 times (100%)
9. `batch_approve` - Used 85 times (94%)
10. `tags` - Used 84 times (68%)

### Simplify Before Launch

**Features offered frequently but rarely used** (confusion indicators):

- `material_used`: Offered 53 times, used only 25%
- `photo_before_after`: Offered 53 times, used only 26%
- `time_tracking`: Offered 53 times, used only 28%
- `followup_needed`: Offered 35 times, used only 14%
- `quality_check`: Offered 35 times, used only 26%

### Remove Before Launch

**2 features recommended for removal:**

1. `excel_export`
2. `followup_needed`

---

*Feature usage based on 30-day shadow pilot with 8 simulated agents.*

