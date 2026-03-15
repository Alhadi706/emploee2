import { useState } from 'react'
import { Settings, RefreshCw, Clock, Database, Play, Pause } from 'lucide-react'
import { useToast } from './Toast'

type DemoScenario = 'normal' | 'fire' | 'crisis'
type DemoMode = 'demo' | 'live'

interface DemoControlsProps {
  onScenarioChange?: (scenario: DemoScenario) => void
  onModeChange?: (mode: DemoMode) => void
  onReset?: () => void
}

export function DemoControls({ onScenarioChange, onModeChange, onReset }: DemoControlsProps) {
  const [isOpen, setIsOpen] = useState(false)
  const [currentScenario, setCurrentScenario] = useState<DemoScenario>('fire')
  const [currentMode, setCurrentMode] = useState<DemoMode>('demo')
  const [simulatedTime, setSimulatedTime] = useState('2026-02-27T15:45:00')
  const { showToast } = useToast()

  const scenarios = [
    {
      id: 'normal' as DemoScenario,
      name: 'يوم عادي',
      description: 'لا توجد طوارئ، عمليات روتينية',
      icon: '✅',
    },
    {
      id: 'fire' as DemoScenario,
      name: 'حريق الخبر',
      description: 'سيناريو الحريق - 27 فبراير 3:45 مساءً',
      icon: '🔥',
    },
    {
      id: 'crisis' as DemoScenario,
      name: 'أزمة متعددة',
      description: '3 طوارئ متزامنة (حريق + فيضان + انقطاع كهرباء)',
      icon: '⚠️',
    },
  ]

  const handleScenarioChange = (scenario: DemoScenario) => {
    setCurrentScenario(scenario)
    onScenarioChange?.(scenario)
    
    showToast({
      type: 'info',
      message: `تم تبديل السيناريو`,
      description: scenarios.find((s) => s.id === scenario)?.name,
    })

    // Auto-close panel
    setTimeout(() => setIsOpen(false), 500)
  }

  const handleModeToggle = () => {
    const newMode = currentMode === 'demo' ? 'live' : 'demo'
    setCurrentMode(newMode)
    onModeChange?.(newMode)

    showToast({
      type: newMode === 'live' ? 'warning' : 'success',
      message: `تم التبديل إلى وضع ${newMode === 'live' ? 'البيانات الحية' : 'العرض التوضيحي'}`,
      description: newMode === 'live' 
        ? 'يتم الآن جلب البيانات من الخادم الحقيقي' 
        : 'يتم الآن استخدام بيانات العرض التوضيحي الثابتة',
    })
  }

  const handleReset = () => {
    onReset?.()
    
    showToast({
      type: 'success',
      message: 'تم إعادة تعيين العرض التوضيحي',
      description: 'تمت استعادة البيانات إلى الحالة الأولية',
    })

    setTimeout(() => {
      window.location.reload()
    }, 1000)
  }

  const handleTimeTravel = () => {
    showToast({
      type: 'info',
      message: 'تم تغيير الوقت المحاكى',
      description: new Date(simulatedTime).toLocaleString('ar-SA'),
    })
  }

  return (
    <>
      {/* Toggle Button (Fixed bottom-left) */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="fixed bottom-6 left-6 z-[9998] w-14 h-14 bg-purple-600 text-white rounded-full shadow-lg hover:bg-purple-700 transition-all hover:scale-110 flex items-center justify-center"
        title="Demo Controls"
      >
        <Settings className={`w-6 h-6 ${isOpen ? 'animate-spin' : ''}`} />
      </button>

      {/* Control Panel (Slide-in from bottom) */}
      {isOpen && (
        <>
          {/* Backdrop */}
          <div
            className="fixed inset-0 bg-black/50 z-[9997] backdrop-blur-sm"
            onClick={() => setIsOpen(false)}
          />

          {/* Panel */}
          <div
            className="fixed bottom-0 left-0 right-0 z-[9999] bg-white rounded-t-2xl shadow-2xl border-t-4 border-purple-600 max-h-[80vh] overflow-y-auto animate-slide-up"
            dir="rtl"
          >
            <div className="p-6">
              {/* Header */}
              <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-purple-100 rounded-full flex items-center justify-center">
                    <Settings className="w-5 h-5 text-purple-600" />
                  </div>
                  <div>
                    <h2 className="text-xl font-bold text-gray-900">🎭 Demo Controls</h2>
                    <p className="text-sm text-gray-500">إعدادات العرض التوضيحي</p>
                  </div>
                </div>
                <button
                  onClick={() => setIsOpen(false)}
                  className="text-gray-400 hover:text-gray-600 transition-colors"
                >
                  ✕
                </button>
              </div>

              {/* Mode Toggle */}
              <div className="mb-6 p-4 bg-gradient-to-l from-purple-50 to-purple-100 rounded-xl border border-purple-200">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    {currentMode === 'demo' ? (
                      <Database className="w-5 h-5 text-purple-600" />
                    ) : (
                      <Play className="w-5 h-5 text-green-600" />
                    )}
                    <span className="font-semibold text-gray-900">
                      الوضع الحالي: {currentMode === 'demo' ? 'عرض توضيحي 🎬' : 'بيانات حية 📡'}
                    </span>
                  </div>
                  <button
                    onClick={handleModeToggle}
                    className={`px-4 py-2 rounded-lg font-semibold transition-colors ${
                      currentMode === 'demo'
                        ? 'bg-purple-600 text-white hover:bg-purple-700'
                        : 'bg-green-600 text-white hover:bg-green-700'
                    }`}
                  >
                    {currentMode === 'demo' ? 'التبديل للبيانات الحية' : 'العودة للعرض التوضيحي'}
                  </button>
                </div>
                <p className="text-sm text-gray-600">
                  {currentMode === 'demo'
                    ? '• يتم استخدام بيانات ثابتة (سيناريو الخبر)'
                    : '• يتم جلب البيانات من API الحقيقي (localhost:8000)'}
                </p>
              </div>

              {/* Scenario Selector */}
              <div className="mb-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-3 flex items-center gap-2">
                  <span>📋</span>
                  <span>اختيار السيناريو</span>
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  {scenarios.map((scenario) => (
                    <button
                      key={scenario.id}
                      onClick={() => handleScenarioChange(scenario.id)}
                      className={`p-4 rounded-lg border-2 transition-all hover:scale-105 ${
                        currentScenario === scenario.id
                          ? 'border-purple-600 bg-purple-50'
                          : 'border-gray-200 bg-white hover:border-purple-300'
                      }`}
                    >
                      <div className="text-3xl mb-2">{scenario.icon}</div>
                      <h4 className="font-semibold text-gray-900 mb-1">{scenario.name}</h4>
                      <p className="text-xs text-gray-600">{scenario.description}</p>
                      {currentScenario === scenario.id && (
                        <div className="mt-2 text-xs text-purple-600 font-semibold">✓ نشط الآن</div>
                      )}
                    </button>
                  ))}
                </div>
              </div>

              {/* Time Travel */}
              <div className="mb-6 p-4 bg-blue-50 rounded-xl border border-blue-200">
                <h3 className="text-sm font-semibold text-gray-900 mb-3 flex items-center gap-2">
                  <Clock className="w-4 h-4 text-blue-600" />
                  <span>السفر عبر الزمن (محاكاة)</span>
                </h3>
                <div className="flex gap-2">
                  <input
                    type="datetime-local"
                    value={simulatedTime}
                    onChange={(e) => setSimulatedTime(e.target.value)}
                    className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm"
                  />
                  <button
                    onClick={handleTimeTravel}
                    className="px-4 py-2 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 transition-colors text-sm"
                  >
                    تطبيق
                  </button>
                </div>
                <p className="text-xs text-gray-600 mt-2">
                  💡 يحاكي النظام كأنه في الوقت المحدد (لعرض بيانات تاريخية/مستقبلية)
                </p>
              </div>

              {/* Reset Demo */}
              <div className="p-4 bg-red-50 rounded-xl border border-red-200">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="text-sm font-semibold text-red-900 mb-1">
                      إعادة تعيين العرض التوضيحي
                    </h3>
                    <p className="text-xs text-red-700">
                      استعادة جميع البيانات إلى الحالة الأولية (سيتم تحديث الصفحة)
                    </p>
                  </div>
                  <button
                    onClick={handleReset}
                    className="flex items-center gap-2 px-4 py-2 bg-red-600 text-white rounded-lg font-semibold hover:bg-red-700 transition-colors"
                  >
                    <RefreshCw className="w-4 h-4" />
                    <span>إعادة تعيين</span>
                  </button>
                </div>
              </div>

              {/* Quick Stats */}
              <div className="mt-6 pt-6 border-t border-gray-200 grid grid-cols-3 gap-4 text-center">
                <div>
                  <p className="text-2xl font-bold text-purple-600">27</p>
                  <p className="text-xs text-gray-600">عدد الصفحات المعروضة</p>
                </div>
                <div>
                  <p className="text-2xl font-bold text-blue-600">3</p>
                  <p className="text-xs text-gray-600">السيناريوهات المتاحة</p>
                </div>
                <div>
                  <p className="text-2xl font-bold text-green-600">15</p>
                  <p className="text-xs text-gray-600">دقيقة (مدة العرض)</p>
                </div>
              </div>

              {/* Footer Note */}
              <p className="text-xs text-center text-gray-500 mt-4">
                🎬 هذه اللوحة متاحة فقط في وضع Development
              </p>
            </div>
          </div>
        </>
      )}
    </>
  )
}

// Hook to use demo controls in pages
export function useDemoMode() {
  const [mode, setMode] = useState<DemoMode>('demo')
  const [scenario, setScenario] = useState<DemoScenario>('fire')

  return {
    mode,
    scenario,
    setMode,
    setScenario,
    isDemoMode: mode === 'demo',
    isLiveMode: mode === 'live',
  }
}
