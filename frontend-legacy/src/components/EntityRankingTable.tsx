import { ArrowUpRight, ArrowDownRight, TrendingUp } from 'lucide-react'
import { formatPercentage, getHealthBadgeColor } from '../lib/utils'
import type { OrganizationSummary } from '../types'

interface EntityRankingTableProps {
  entities: OrganizationSummary[]
  onSelectEntity?: (orgId: number) => void
}

export function EntityRankingTable({ entities, onSelectEntity }: EntityRankingTableProps) {
  const getStatusBadge = (status: string) => {
    const badges = {
      healthy: { label: 'صحي', class: 'bg-green-100 text-green-800' },
      warning: { label: 'تحذير', class: 'bg-yellow-100 text-yellow-800' },
      critical: { label: 'حرج', class: 'bg-orange-100 text-orange-800' },
      emergency: { label: 'طوارئ', class: 'bg-red-100 text-red-800' },
    }
    const badge = badges[status as keyof typeof badges] || badges.healthy
    return (
      <span className={`px-3 py-1 rounded-full text-xs font-semibold ${badge.class}`}>
        {badge.label}
      </span>
    )
  }

  const getRankChange = (rank: number) => {
    // Simulated rank change (في تطبيق حقيقي، سيأتي من API)
    if (rank <= 3) return { change: 0, icon: null }
    if (rank === 4) return { change: 1, icon: ArrowUpRight, color: 'text-green-500' }
    if (rank === 11) return { change: -2, icon: ArrowDownRight, color: 'text-red-500' }
    if (rank === 12) return { change: -3, icon: ArrowDownRight, color: 'text-red-500' }
    return { change: 0, icon: null }
  }

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
      {/* Header */}
      <div className="bg-gray-50 border-b border-gray-200 px-6 py-4">
        <h3 className="text-lg font-semibold text-gray-900">تصنيف الجهات</h3>
        <p className="text-sm text-gray-500 mt-1">
          مرتبة حسب الصحة الإجمالية (المتوسط المرجح)
        </p>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>
              <th className="px-6 py-3 text-right text-xs font-semibold text-gray-600 uppercase">
                الترتيب
              </th>
              <th className="px-6 py-3 text-right text-xs font-semibold text-gray-600 uppercase">
                الجهة
              </th>
              <th className="px-6 py-3 text-center text-xs font-semibold text-gray-600 uppercase">
                الصحة التشغيلية
              </th>
              <th className="px-6 py-3 text-center text-xs font-semibold text-gray-600 uppercase">
                الصحة المالية
              </th>
              <th className="px-6 py-3 text-center text-xs font-semibold text-gray-600 uppercase">
                التعرض للمخاطر
              </th>
              <th className="px-6 py-3 text-center text-xs font-semibold text-gray-600 uppercase">
                الصحة الإجمالية
              </th>
              <th className="px-6 py-3 text-center text-xs font-semibold text-gray-600 uppercase">
                الحالة
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200">
            {entities.map((entity) => {
              const rankChange = getRankChange(entity.rank || 0)
              return (
                <tr
                  key={entity.org_id}
                  onClick={() => onSelectEntity?.(entity.org_id)}
                  className="hover:bg-gray-50 cursor-pointer transition-colors"
                >
                  {/* Rank */}
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="flex items-center gap-2">
                      <span
                        className={`text-lg font-bold ${
                          entity.rank && entity.rank <= 3
                            ? 'text-primary-600'
                            : entity.rank && entity.rank >= 11
                            ? 'text-red-600'
                            : 'text-gray-900'
                        }`}
                      >
                        #{entity.rank}
                      </span>
                      {rankChange.icon && (
                        <rankChange.icon className={`w-4 h-4 ${rankChange.color}`} />
                      )}
                    </div>
                  </td>

                  {/* Entity Name */}
                  <td className="px-6 py-4 whitespace-nowrap">
                    <span className="font-medium text-gray-900">{entity.org_name}</span>
                  </td>

                  {/* Operational Health */}
                  <td className="px-6 py-4 whitespace-nowrap text-center">
                    <span
                      className={`inline-block px-3 py-1 rounded-full text-sm font-semibold ${getHealthBadgeColor(
                        entity.health_scores.operational
                      )}`}
                    >
                      {formatPercentage(entity.health_scores.operational)}
                    </span>
                  </td>

                  {/* Financial Health */}
                  <td className="px-6 py-4 whitespace-nowrap text-center">
                    <span
                      className={`inline-block px-3 py-1 rounded-full text-sm font-semibold ${getHealthBadgeColor(
                        entity.health_scores.financial
                      )}`}
                    >
                      {formatPercentage(entity.health_scores.financial)}
                    </span>
                  </td>

                  {/* Risk Exposure */}
                  <td className="px-6 py-4 whitespace-nowrap text-center">
                    <span
                      className={`inline-block px-3 py-1 rounded-full text-sm font-semibold ${getHealthBadgeColor(
                        entity.health_scores.risk
                      )}`}
                    >
                      {formatPercentage(entity.health_scores.risk)}
                    </span>
                  </td>

                  {/* Overall Health */}
                  <td className="px-6 py-4 whitespace-nowrap text-center">
                    <div className="flex items-center justify-center gap-2">
                      <span className="text-lg font-bold text-gray-900">
                        {formatPercentage(entity.health_scores.overall, 1)}
                      </span>
                      {entity.health_scores.overall >= 85 && (
                        <TrendingUp className="w-4 h-4 text-green-500" />
                      )}
                    </div>
                  </td>

                  {/* Status Badge */}
                  <td className="px-6 py-4 whitespace-nowrap text-center">
                    {getStatusBadge(entity.status)}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>

      {/* Summary Footer */}
      <div className="bg-gray-50 border-t border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between text-sm">
          <span className="text-gray-600">
            إجمالي الجهات: <span className="font-semibold">{entities.length}</span>
          </span>
          <div className="flex items-center gap-6">
            <span className="text-green-600">
              ✅ صحي: {entities.filter((e) => e.status === 'healthy').length}
            </span>
            <span className="text-yellow-600">
              ⚠️ تحذير: {entities.filter((e) => e.status === 'warning').length}
            </span>
            <span className="text-red-600">
              🔴 حرج: {entities.filter((e) => e.status === 'critical').length}
            </span>
          </div>
        </div>
      </div>
    </div>
  )
}
