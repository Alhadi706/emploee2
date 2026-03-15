import { AlertCircle, Clock, ChevronLeft } from 'lucide-react'
import { formatRelativeTime, formatCurrency } from '../lib/utils'
import type { TopAction } from '../types'

interface ActionCardProps {
  action: TopAction
  onApprove?: (actionId: string, option: string) => void
}

export function ActionCard({ action, onApprove }: ActionCardProps) {
  const priorityColors = {
    critical: 'border-red-300 bg-red-50',
    high: 'border-orange-300 bg-orange-50',
    medium: 'border-yellow-300 bg-yellow-50',
    low: 'border-blue-300 bg-blue-50',
  }

  const priorityTextColors = {
    critical: 'text-red-800',
    high: 'text-orange-800',
    medium: 'text-yellow-800',
    low: 'text-blue-800',
  }

  const priorityLabels = {
    critical: 'عاجل جداً',
    high: 'عاجل',
    medium: 'متوسط',
    low: 'منخفض',
  }

  return (
    <div
      className={`border-2 rounded-xl p-6 transition-all hover:shadow-md ${priorityColors[action.priority]}`}
    >
      {/* Header */}
      <div className="flex items-start justify-between mb-4">
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-2">
            <AlertCircle className={`w-5 h-5 ${priorityTextColors[action.priority]}`} />
            <span
              className={`text-sm font-semibold ${priorityTextColors[action.priority]}`}
            >
              {priorityLabels[action.priority]}
            </span>
          </div>
          <h3 className="text-lg font-bold text-gray-900">{action.title}</h3>
        </div>
        {action.cost && (
          <div className="text-left">
            <p className="text-xs text-gray-500">التكلفة المطلوبة</p>
            <p className="text-lg font-bold text-gray-900">
              {formatCurrency(action.cost)}
            </p>
          </div>
        )}
      </div>

      {/* Description */}
      <p className="text-gray-700 mb-4 leading-relaxed">{action.description}</p>

      {/* Deadline */}
      <div className="flex items-center gap-2 mb-4 text-sm text-gray-600">
        <Clock className="w-4 h-4" />
        <span>الموعد النهائي: {formatRelativeTime(action.deadline)}</span>
      </div>

      {/* Options */}
      <div className="space-y-2">
        {action.options.map((option) => (
          <button
            key={option.value}
            onClick={() => onApprove?.(action.id, option.value)}
            className={`w-full flex items-center justify-between px-4 py-3 rounded-lg transition-all hover:scale-[1.02] ${
              option.recommended
                ? 'bg-primary-600 text-white hover:bg-primary-700 font-semibold'
                : 'bg-white text-gray-700 hover:bg-gray-50 border border-gray-300'
            }`}
          >
            <span>{option.label}</span>
            <ChevronLeft className="w-4 h-4" />
          </button>
        ))}
      </div>

      {/* Recommended Badge */}
      {action.options.some((o) => o.recommended) && (
        <p className="text-xs text-gray-500 mt-3 text-center">
          ⭐ الخيار الموصى به محدد تلقائياً بناءً على تحليل الذكاء الاصطناعي
        </p>
      )}
    </div>
  )
}
