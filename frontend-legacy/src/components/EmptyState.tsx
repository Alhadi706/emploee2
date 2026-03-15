import { LucideIcon, Inbox, AlertCircle, Search, Database } from 'lucide-react'

interface EmptyStateProps {
  icon?: LucideIcon
  title: string
  description?: string
  action?: {
    label: string
    onClick: () => void
  }
  variant?: 'default' | 'error' | 'search'
}

export function EmptyState({
  icon: Icon = Inbox,
  title,
  description,
  action,
  variant = 'default',
}: EmptyStateProps) {
  const variantStyles = {
    default: {
      iconBg: 'bg-gray-100',
      iconColor: 'text-gray-400',
      titleColor: 'text-gray-900',
    },
    error: {
      iconBg: 'bg-red-100',
      iconColor: 'text-red-600',
      titleColor: 'text-red-900',
    },
    search: {
      iconBg: 'bg-blue-100',
      iconColor: 'text-blue-600',
      titleColor: 'text-blue-900',
    },
  }

  const styles = variantStyles[variant]

  return (
    <div className="flex flex-col items-center justify-center py-12 px-4" dir="rtl">
      {/* Icon */}
      <div className={`w-16 h-16 ${styles.iconBg} rounded-full flex items-center justify-center mb-4`}>
        <Icon className={`w-8 h-8 ${styles.iconColor}`} />
      </div>

      {/* Title */}
      <h3 className={`text-lg font-semibold ${styles.titleColor} mb-2 text-center`}>
        {title}
      </h3>

      {/* Description */}
      {description && (
        <p className="text-gray-600 text-center max-w-md mb-6">{description}</p>
      )}

      {/* Action Button */}
      {action && (
        <button
          onClick={action.onClick}
          className="px-4 py-2 bg-primary-600 text-white rounded-lg font-semibold hover:bg-primary-700 transition-colors"
        >
          {action.label}
        </button>
      )}
    </div>
  )
}

// Pre-configured Empty States
export function NoDataFound() {
  return (
    <EmptyState
      icon={Database}
      title="لا توجد بيانات"
      description="لم يتم العثور على أي بيانات لعرضها في الوقت الحالي."
    />
  )
}

export function NoSearchResults() {
  return (
    <EmptyState
      icon={Search}
      title="لا توجد نتائج"
      description="لم نتمكن من العثور على نتائج تطابق بحثك. جرب كلمات مفتاحية مختلفة."
      variant="search"
    />
  )
}

export function NoAlertsFound() {
  return (
    <EmptyState
      icon={AlertCircle}
      title="لا توجد تنبيهات نشطة"
      description="رائع! لا توجد تنبيهات تحتاج إلى انتباهك في الوقت الحالي."
    />
  )
}

export function ErrorLoadingData({ onRetry }: { onRetry?: () => void }) {
  return (
    <EmptyState
      icon={AlertCircle}
      title="فشل تحميل البيانات"
      description="حدث خطأ أثناء تحميل البيانات. يرجى المحاولة مرة أخرى."
      variant="error"
      action={
        onRetry
          ? {
              label: 'إعادة المحاولة',
              onClick: onRetry,
            }
          : undefined
      }
    />
  )
}
