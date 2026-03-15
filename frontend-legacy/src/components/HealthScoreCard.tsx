import { AlertTriangle, TrendingUp, TrendingDown, Minus } from 'lucide-react'
import { formatPercentage, getHealthColor } from '../lib/utils'

interface HealthScoreCardProps {
  title: string
  score: number
  subtitle?: string
  trend?: 'up' | 'down' | 'stable'
  trendValue?: number
  size?: 'sm' | 'md' | 'lg'
}

export function HealthScoreCard({
  title,
  score,
  subtitle,
  trend,
  trendValue,
  size = 'md',
}: HealthScoreCardProps) {
  const sizeClasses = {
    sm: 'w-32 h-32',
    md: 'w-40 h-40',
    lg: 'w-48 h-48',
  }

  const textSizeClasses = {
    sm: 'text-2xl',
    md: 'text-3xl',
    lg: 'text-4xl',
  }

  const strokeWidth = size === 'lg' ? 8 : 6
  const radius = size === 'lg' ? 70 : size === 'md' ? 60 : 50
  const circumference = 2 * Math.PI * radius
  const strokeDashoffset = circumference - (score / 100) * circumference

  const getStatusIcon = () => {
    if (score >= 85) return null
    if (score >= 70) return <AlertTriangle className="w-5 h-5 text-yellow-500" />
    return <AlertTriangle className="w-5 h-5 text-red-500" />
  }

  const getTrendIcon = () => {
    if (!trend) return null
    if (trend === 'up')
      return <TrendingUp className="w-4 h-4 text-green-500" />
    if (trend === 'down')
      return <TrendingDown className="w-4 h-4 text-red-500" />
    return <Minus className="w-4 h-4 text-gray-400" />
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
      <div className="flex items-start justify-between mb-4">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">{title}</h3>
          {subtitle && <p className="text-sm text-gray-500 mt-1">{subtitle}</p>}
        </div>
        {getStatusIcon()}
      </div>

      <div className="flex items-center justify-center">
        <div className="relative">
          {/* SVG Circular Progress */}
          <svg className={sizeClasses[size]} viewBox="0 0 180 180">
            {/* Background Circle */}
            <circle
              cx="90"
              cy="90"
              r={radius}
              fill="none"
              stroke="#E5E7EB"
              strokeWidth={strokeWidth}
            />
            {/* Progress Circle */}
            <circle
              cx="90"
              cy="90"
              r={radius}
              fill="none"
              stroke="currentColor"
              strokeWidth={strokeWidth}
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={strokeDashoffset}
              transform="rotate(-90 90 90)"
              className={`transition-all duration-1000 ${getHealthColor(score)}`}
            />
          </svg>

          {/* Center Text */}
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className={`${textSizeClasses[size]} font-bold ${getHealthColor(score)}`}>
              {formatPercentage(score)}
            </span>
          </div>
        </div>
      </div>

      {/* Trend Indicator */}
      {trend && (
        <div className="flex items-center justify-center gap-2 mt-4 text-sm">
          {getTrendIcon()}
          <span className="text-gray-600">
            {trendValue ? `${trendValue > 0 ? '+' : ''}${trendValue}%` : ''}
            <span className="text-gray-400 mr-1">من الأسبوع الماضي</span>
          </span>
        </div>
      )}
    </div>
  )
}
