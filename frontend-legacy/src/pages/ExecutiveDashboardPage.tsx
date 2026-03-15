import { useState, useEffect } from 'react'
import { FileText, TrendingUp, AlertCircle } from 'lucide-react'
import { HealthScoreCard } from '../components/HealthScoreCard'
import { ActionCard } from '../components/ActionCard'
import { useToast } from '../components/Toast'
import { SkeletonCard } from '../components/LoadingSpinner'
import {
  DEMO_HEALTH_SCORES,
  DEMO_TOP_ACTIONS,
  DEMO_YESTERDAY_SUMMARY,
} from '../data/demoData'

export function ExecutiveDashboardPage() {
  const { showToast } = useToast()
  const [approving, setApproving] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  
  // Simulate loading health scores
  useEffect(() => {
    const timer = setTimeout(() => setIsLoading(false), 600)
    return () => clearTimeout(timer)
  }, [])

  const handleApprove = async (actionId: string, option: string) => {
    setApproving(actionId)

    // Simulate API call
    await new Promise((resolve) => setTimeout(resolve, 1000))

    // Show success toast instead of alert
    showToast({
      type: 'success',
      message: '✅ تم تنفيذ الإجراء بنجاح',
      description: `خيار: ${option}● معرف الإجراء: ${actionId}● سيتم التنفيذ فوراً`
    })

    setApproving(null)
  }
  
  const handleGenerateReport = () => {
    showToast({
      type: 'info',
      message: 'جاري إنشاء التقرير',
      description: 'سيتم تحميل PDF في غضون ثواني',
      duration: 3000
    })
  }

  return (
    <div className="p-6 space-y-6" dir="rtl">
      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">لوحة التحكم التنفيذية</h1>
          <p className="text-gray-600 mt-1">بلدية الخبر - المنطقة الشرقية</p>
        </div>
        <div className="flex gap-3">
          <button 
            onClick={handleGenerateReport}
            className="flex items-center gap-2 px-4 py-2 bg-white border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition-colors"
          >
            <FileText className="w-4 h-4" />
            <span>إنشاء تقرير PDF</span>
          </button>
          <button className="flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors">
            <TrendingUp className="w-4 h-4" />
            <span>التحليلات الكاملة</span>
          </button>
        </div>
      </div>

      {/* Health Scores Section */}
      <section>
        <h2 className="text-lg font-semibold text-gray-900 mb-4">مؤشرات الصحة الرئيسية</h2>
        
        {isLoading ? (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <SkeletonCard />
            <SkeletonCard />
            <SkeletonCard />
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <HealthScoreCard
              title="الصحة التشغيلية"
              subtitle="كفاءة العمليات والخدمات"
              score={DEMO_HEALTH_SCORES.operational}
              trend="down"
              trendValue={-5}
              size="lg"
            />
            <HealthScoreCard
              title="الصحة المالية"
              subtitle="الميزانية والإيرادات"
              score={DEMO_HEALTH_SCORES.financial}
              trend="stable"
              size="lg"
            />
            <HealthScoreCard
              title="التعرض للمخاطر"
              subtitle="المخاطر المحتملة والحالية"
              score={DEMO_HEALTH_SCORES.risk}
              trend="down"
              trendValue={-5}
              size="lg"
            />
          </div>
        )}

        {/* Overall Score Summary */}
        <div className="mt-4 bg-gradient-to-l from-primary-50 to-primary-100 border border-primary-200 rounded-xl p-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 bg-primary-600 rounded-full flex items-center justify-center">
                <TrendingUp className="w-6 h-6 text-white" />
              </div>
              <div>
                <h3 className="text-lg font-bold text-gray-900">
                  الصحة الإجمالية: {DEMO_HEALTH_SCORES.overall.toFixed(1)}%
                </h3>
                <p className="text-sm text-gray-600">
                  الحالة: <span className="font-semibold text-yellow-600">تحذير</span> (انخفاض
                  بسبب الطوارئ الحالية)
                </p>
              </div>
            </div>
            <div className="text-left">
              <p className="text-sm text-gray-600">الهدف المطلوب</p>
              <p className="text-2xl font-bold text-gray-900">85%</p>
            </div>
          </div>
        </div>
      </section>

      {/* Top Actions Section */}
      <section>
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-5 h-5 text-orange-500" />
            <h2 className="text-lg font-semibold text-gray-900">
              أهم 3 إجراءات تحتاج موافقة فورية
            </h2>
          </div>
          <span className="text-sm text-gray-500">
            {DEMO_TOP_ACTIONS.filter((a) => a.priority === 'critical').length} إجراء عاجل
          </span>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {DEMO_TOP_ACTIONS.map((action) => (
            <ActionCard
              key={action.id}
              action={action}
              onApprove={handleApprove}
            />
          ))}
        </div>
      </section>

      {/* Yesterday Summary Section */}
      <section>
        <h2 className="text-lg font-semibold text-gray-900 mb-4">ملخص يوم أمس</h2>
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Highlights */}
            <div>
              <h3 className="font-semibold text-gray-900 mb-3">أبرز النقاط</h3>
              <ul className="space-y-2">
                {DEMO_YESTERDAY_SUMMARY.highlights.map((highlight, idx) => (
                  <li key={idx} className="text-sm text-gray-700">
                    {highlight}
                  </li>
                ))}
              </ul>
            </div>

            {/* Metrics */}
            <div>
              <h3 className="font-semibold text-gray-900 mb-3">المؤشرات الرئيسية</h3>
              <div className="grid grid-cols-2 gap-4">
                <div className="bg-green-50 rounded-lg p-3">
                  <p className="text-sm text-gray-600">أوامر العمل المكتملة</p>
                  <p className="text-2xl font-bold text-green-600">
                    {DEMO_YESTERDAY_SUMMARY.metrics.work_orders_completed}
                  </p>
                </div>
                <div className="bg-blue-50 rounded-lg p-3">
                  <p className="text-sm text-gray-600">الإيرادات المحصلة</p>
                  <p className="text-xl font-bold text-blue-600">
                    {(DEMO_YESTERDAY_SUMMARY.metrics.revenue_collected / 1000).toFixed(0)}K
                  </p>
                </div>
                <div className="bg-orange-50 rounded-lg p-3">
                  <p className="text-sm text-gray-600">المشاريع المتأخرة</p>
                  <p className="text-2xl font-bold text-orange-600">
                    {DEMO_YESTERDAY_SUMMARY.metrics.delayed_projects}
                  </p>
                </div>
                <div className="bg-yellow-50 rounded-lg p-3">
                  <p className="text-sm text-gray-600">الشكاوى المعلقة</p>
                  <p className="text-2xl font-bold text-yellow-600">
                    {DEMO_YESTERDAY_SUMMARY.metrics.pending_complaints}
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Info Banner */}
      <div className="bg-blue-50 border border-blue-200 rounded-xl p-4 flex items-start gap-3">
        <AlertCircle className="w-5 h-5 text-blue-600 mt-0.5" />
        <div className="flex-1">
          <h3 className="font-semibold text-blue-900 mb-1">
            💡 نصيحة: استخدم التحليلات التنبؤية
          </h3>
          <p className="text-sm text-blue-800">
            نظام الذكاء الاصطناعي يوصي بالموافقة على الخيارات المميزة بـ (موصى به) - معدل
            الدقة 94% في القرارات السابقة.
          </p>
        </div>
      </div>
    </div>
  )
}
