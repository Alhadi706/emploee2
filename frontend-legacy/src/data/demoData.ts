import type { Alert, HealthScores, TopAction, OrganizationSummary, BudgetItem } from '../types'

// ============================================================
// AL-KHOBAR FIRE SCENARIO (February 27, 2026, 3:45 PM)
// ============================================================

export const DEMO_ALERTS: Alert[] = [
  // Tier 1: ACTIVE FIRE (Critical)
  {
    id: 1,
    priority_tier: 1,
    category: 'Fire',
    issue: 'حريق نشط في المنطقة السكنية - الحي السابع',
    location: 'District 7, Near Corniche Road',
    coordinates: { lat: 26.2885, lng: 50.2085 },
    detection_date: '2026-02-27T15:45:00Z',
    resolved: false,
    confidence: 95,
    size_hectares: 2.0,
    growth_direction: 'شمال شرق (رياح 15 كم/ساعة)',
    impact_assessment: 'مناطق سكنية وتعليمية معرضة للخطر',
    recommended_actions: [
      'إخلاء المدرسة الابتدائية (450 طالب) فوراً',
      'إخطار الدفاع المدني وإرسال 3 فرق إطفاء',
      'تخصيص ميزانية طوارئ 500,000 ريال',
      'إعداد مراكز إيواء مؤقتة (200 شخص)',
    ],
    affected_assets: [
      {
        type: 'school',
        name: 'مدرسة الخليج الابتدائية',
        distance_meters: 500,
        population_affected: 450,
        recommendation: 'إخلاء فوري - منطقة ريح معاكس',
      },
      {
        type: 'residential',
        name: 'حي السكني 7A',
        distance_meters: 300,
        population_affected: 200,
        recommendation: 'استعداد للإخلاء - تنبيه عبر الرسائل',
      },
      {
        type: 'infrastructure',
        name: 'خزان المياه الرئيسي',
        distance_meters: 1000,
        population_affected: 5000,
        recommendation: 'حماية بأولوية عالية',
      },
    ],
  },

  // Tier 2: Construction Violation (High)
  {
    id: 2,
    priority_tier: 2,
    category: 'Construction Violation',
    issue: 'مخالفة بناء: تجاوز حد البناء المسموح 3 أمتار',
    location: 'District 12, Block C',
    coordinates: { lat: 26.3156, lng: 50.2145 },
    detection_date: '2026-02-25T10:30:00Z',
    resolved: false,
    confidence: 88,
    impact_assessment: 'تجاوز على الطريق العام - خطر مروري',
    recommended_actions: [
      'إيقاف العمل فوراً',
      'إصدار مذكرة مخالفة',
      'إحالة إلى المحكمة إذا لم يتم التصحيح خلال 7 أيام',
    ],
  },

  // Tier 3: Overdue Work Orders (Medium - 18 items)
  {
    id: 3,
    priority_tier: 3,
    category: 'Overdue Work Orders',
    issue: '18 أمر عمل متأخر (متوسط التأخير: 12 يوم)',
    location: 'Multiple Districts',
    coordinates: { lat: 26.2985, lng: 50.2115 },
    detection_date: '2026-02-20T00:00:00Z',
    resolved: false,
    confidence: 100,
    impact_assessment: 'تراكم الصيانة قد يؤثر على الخدمات',
    recommended_actions: [
      'مراجعة أولويات الصيانة',
      'إعادة تخصيص الفرق الميدانية',
      'تمديد ساعات العمل لنهاية الأسبوع',
    ],
  },

  // Completed Work Orders (Green - for context)
  {
    id: 4,
    priority_tier: 3,
    category: 'Completed',
    issue: '12 أمر عمل مكتمل اليوم',
    location: 'Districts 1, 3, 5',
    coordinates: { lat: 26.3056, lng: 50.2095 },
    detection_date: '2026-02-27T08:00:00Z',
    resolved: true,
    confidence: 100,
    impact_assessment: 'أداء جيد - 67% معدل إنجاز',
  },
]

// ============================================================
// EXECUTIVE DASHBOARD DATA (Municipality of Al-Khobar)
// ============================================================

export const DEMO_HEALTH_SCORES: HealthScores = {
  operational: 87, // قبل الحريق: 92 - انخفض 5% بسبب الطوارئ
  financial: 76, // تحت الضغط بسبب ميزانية الطوارئ
  risk: 85, // ارتفع من 90 بسبب الحريق النشط
  overall: 82.7,
}

export const DEMO_TOP_ACTIONS: TopAction[] = [
  {
    id: 'action-fire-001',
    priority: 'critical',
    title: 'طوارئ: تخصيص ميزانية إطفاء',
    description: 'حريق نشط في الحي السابع - يتطلب موافقة فورية على 500,000 ريال لعمليات الإطفاء والإخلاء',
    deadline: '2026-02-27T16:00:00Z', // 15 دقيقة من الآن
    cost: 500000,
    options: [
      {
        label: 'الموافقة الفورية (موصى به)',
        value: 'approve',
        recommended: true,
      },
      {
        label: 'طلب مزيد من المعلومات',
        value: 'request_info',
      },
      {
        label: 'تأجيل 30 دقيقة',
        value: 'defer',
      },
    ],
  },
  {
    id: 'action-construction-002',
    priority: 'high',
    title: 'إصدار مذكرة وقف بناء',
    description: 'مخالفة بناء في الحي 12 - تجاوز 3 أمتار على الطريق العام',
    deadline: '2026-02-27T17:00:00Z', // اليوم 5 مساءً
    options: [
      {
        label: 'إصدار مذكرة فوراً',
        value: 'issue_injunction',
        recommended: true,
      },
      {
        label: 'إرسال تحذير أولي',
        value: 'send_warning',
      },
      {
        label: 'جدولة معاينة',
        value: 'schedule_inspection',
      },
    ],
  },
  {
    id: 'action-budget-003',
    priority: 'medium',
    title: 'إعادة توزيع ميزانية الصيانة',
    description: '18 أمر عمل متأخر - يحتاج إعادة تخصيص 2.5 مليون ريال من بنود أخرى',
    deadline: '2026-02-28T23:59:00Z', // غداً
    cost: 2500000,
    options: [
      {
        label: 'الموافقة على إعادة التوزيع',
        value: 'approve_reallocation',
        recommended: true,
      },
      {
        label: 'مراجعة البنود أولاً',
        value: 'review_items',
      },
      {
        label: 'تأجيل للأسبوع القادم',
        value: 'defer_week',
      },
    ],
  },
]

export const DEMO_YESTERDAY_SUMMARY = {
  date: '2026-02-26',
  highlights: [
    '✅ إنجاز 12 أمر عمل صيانة (67% معدل إنجاز)',
    '✅ تحصيل 850,000 ريال رسوم بلدية (+12% عن المتوقع)',
    '⚠️ تأخير في 5 مشاريع بناء بسبب تأخر التراخيص',
    '⚠️ 3 شكاوى مواطنين تحتاج متابعة',
  ],
  metrics: {
    work_orders_completed: 12,
    revenue_collected: 850000,
    delayed_projects: 5,
    pending_complaints: 3,
  },
}

// ============================================================
// MINISTRY DASHBOARD DATA (Ministry of Municipal Affairs)
// ============================================================

export const DEMO_MINISTRY_ENTITIES: OrganizationSummary[] = [
  {
    org_id: 5,
    org_name: 'بلدية الظهران',
    health_scores: { operational: 91, financial: 88, risk: 93, overall: 90.7 },
    status: 'healthy',
    rank: 1,
  },
  {
    org_id: 8,
    org_name: 'بلدية صفوى',
    health_scores: { operational: 89, financial: 86, risk: 91, overall: 88.7 },
    status: 'healthy',
    rank: 2,
  },
  {
    org_id: 3,
    org_name: 'بلدية القطيف',
    health_scores: { operational: 87, financial: 84, risk: 89, overall: 86.7 },
    status: 'healthy',
    rank: 3,
  },
  {
    org_id: 7,
    org_name: 'بلدية رأس تنورة',
    health_scores: { operational: 85, financial: 82, risk: 87, overall: 84.7 },
    status: 'healthy',
    rank: 4,
  },
  {
    org_id: 11,
    org_name: 'بلدية الجبيل',
    health_scores: { operational: 83, financial: 80, risk: 85, overall: 82.7 },
    status: 'healthy',
    rank: 5,
  },
  {
    org_id: 9,
    org_name: 'بلدية سيهات',
    health_scores: { operational: 81, financial: 78, risk: 83, overall: 80.7 },
    status: 'healthy',
    rank: 6,
  },
  {
    org_id: 4,
    org_name: 'بلدية الأحساء',
    health_scores: { operational: 79, financial: 76, risk: 81, overall: 78.7 },
    status: 'healthy',
    rank: 7,
  },
  {
    org_id: 6,
    org_name: 'بلدية عنك',
    health_scores: { operational: 74, financial: 71, risk: 76, overall: 73.7 },
    status: 'warning',
    rank: 8,
  },
  {
    org_id: 10,
    org_name: 'بلدية الخفجي',
    health_scores: { operational: 71, financial: 68, risk: 73, overall: 70.7 },
    status: 'warning',
    rank: 9,
  },
  {
    org_id: 12,
    org_name: 'بلدية النعيرية',
    health_scores: { operational: 68, financial: 65, risk: 70, overall: 67.7 },
    status: 'warning',
    rank: 10,
  },
  {
    org_id: 1,
    org_name: 'بلدية الدمام',
    health_scores: { operational: 62, financial: 59, risk: 64, overall: 61.7 },
    status: 'critical',
    rank: 11,
  },
  {
    org_id: 2, // Al-Khobar (affected by fire)
    org_name: 'بلدية الخبر',
    health_scores: DEMO_HEALTH_SCORES, // 87, 76, 85 → overall 82.7
    status: 'critical', // كانت Warning، انخفضت بسبب الحريق
    rank: 12,
  },
]

export const DEMO_BUDGET_COMPARISON: BudgetItem[] = [
  {
    org_id: 2,
    org_name: 'بلدية الخبر',
    total_budget: 50000000,
    consumed: 38000000,
    consumed_pct: 76, // 76% consumed
    expected_pct: 66.7, // We're 8 months into the year → expected 66.7%
    variance: 9.3, // overspending by 9.3%
    status: 'overspending',
  },
  {
    org_id: 1,
    org_name: 'بلدية الدمام',
    total_budget: 80000000,
    consumed: 71000000,
    consumed_pct: 88.75,
    expected_pct: 66.7,
    variance: 22.05,
    status: 'overspending',
  },
  {
    org_id: 5,
    org_name: 'بلدية الظهران',
    total_budget: 35000000,
    consumed: 22000000,
    consumed_pct: 62.86,
    expected_pct: 66.7,
    variance: -3.84,
    status: 'on_track',
  },
  {
    org_id: 3,
    org_name: 'بلدية القطيف',
    total_budget: 45000000,
    consumed: 27000000,
    consumed_pct: 60,
    expected_pct: 66.7,
    variance: -6.7,
    status: 'underspending',
  },
  {
    org_id: 11,
    org_name: 'بلدية الجبيل',
    total_budget: 60000000,
    consumed: 38000000,
    consumed_pct: 63.33,
    expected_pct: 66.7,
    variance: -3.37,
    status: 'on_track',
  },
  {
    org_id: 4,
    org_name: 'بلدية الأحساء',
    total_budget: 55000000,
    consumed: 40000000,
    consumed_pct: 72.73,
    expected_pct: 66.7,
    variance: 6.03,
    status: 'overspending',
  },
]

export const DEMO_MINISTRY_SUMMARY = {
  ministry_id: 1,
  ministry_name: 'وزارة الشؤون البلدية والقروية (المنطقة الشرقية)',
  total_entities: 12,
  avg_health: 78.2, // أقل من الهدف 85%
  healthy_count: 7,
  warning_count: 3,
  critical_count: 2,
  target_health: 85,
  budget_totals: {
    total: 520000000, // 520 مليون ريال
    consumed: 357000000, // 357 مليون (68.7%)
    expected_pct: 66.7,
    variance: 2.0, // 2% overspend overall
  },
}

// ============================================================
// MAP DATA (Boundaries & Coordinates)
// ============================================================

export const ALKHOBAR_BOUNDARY = [
  { lat: 26.338, lng: 50.168 },
  { lat: 26.338, lng: 50.248 },
  { lat: 26.258, lng: 50.248 },
  { lat: 26.258, lng: 50.168 },
]

export const ALKHOBAR_CENTER = { lat: 26.2885, lng: 50.208 }

export const EASTERN_PROVINCE_CENTER = { lat: 26.4207, lng: 50.0888 }

export const MUNICIPALITY_LOCATIONS = DEMO_MINISTRY_ENTITIES.map((entity) => {
  // Coordinates for each municipality (approximate)
  const coords: Record<number, { lat: number; lng: number }> = {
    1: { lat: 26.4207, lng: 50.0888 }, // Dammam
    2: { lat: 26.2885, lng: 50.208 }, // Al-Khobar
    3: { lat: 26.5667, lng: 50.0 }, // Qatif
    4: { lat: 25.4295, lng: 49.5677 }, // Al-Ahsa
    5: { lat: 26.3072, lng: 50.1546 }, // Dhahran
    6: { lat: 25.8333, lng: 49.7667 }, // Anak
    7: { lat: 26.6492, lng: 50.0861 }, // Ras Tanura
    8: { lat: 26.6525, lng: 49.9869 }, // Safwa
    9: { lat: 26.4896, lng: 49.9805 }, // Saihat
    10: { lat: 28.4394, lng: 48.5054 }, // Khafji
    11: { lat: 27.0104, lng: 49.5885 }, // Jubail
    12: { lat: 27.4926, lng: 48.5606 }, // Nairiyah
  }

  return {
    ...entity,
    coordinates: coords[entity.org_id] || { lat: 26.4207, lng: 50.0888 },
  }
})

// ============================================================
// DEMO USER CREDENTIALS
// ============================================================

export const DEMO_USERS = {
  mayor: {
    id: 101,
    username: 'mayor@alkhobar.gov.sa',
    password: 'Demo2026!',
    role: 'executive' as const,
    org_id: 2,
    org_name: 'بلدية الخبر',
    token: 'demo_token_executive_101',
  },
  ministry: {
    id: 201,
    username: 'ministry@moma.gov.sa',
    password: 'Demo2026!',
    role: 'ministry' as const,
    org_id: 1,
    org_name: 'وزارة الشؤون البلدية - المنطقة الشرقية',
    token: 'demo_token_ministry_201',
  },
}
