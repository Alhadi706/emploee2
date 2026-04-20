/**
 * IntelligenceReportPanel — MNT-S13.8
 * =====================================
 * Right-side panel that slides in after corridor analysis completes.
 * Displays:
 *  - Unified Arabic intelligence report
 *  - Candidate list with color-coded severity
 *  - Per-candidate: emission points, valve proximity, longitudinal score,
 *    sub-pixel water fraction
 *  - Leak subtype icon (valve_chamber vs pipe_body)
 */
import React, { useState } from 'react'
import {
  X, Droplets, AlertTriangle, CheckCircle, Navigation,
  Waves, Gauge, MapPin, Info, ChevronDown, ChevronUp,
  Activity, Zap
} from 'lucide-react'
import type { LeakCandidate, EmissionPoint } from '../../../lib/api'

// ─────────────────────────────────────────────────────────────
// Helpers
// ─────────────────────────────────────────────────────────────

const COLOR_CODE_CLASSES: Record<string, string> = {
  'critical-red':    'bg-red-600 text-white',
  'high-orange':     'bg-orange-500 text-white',
  'medium-yellow':   'bg-yellow-400 text-black',
  'flow-blue':       'bg-sky-500 text-white',
}

const COLOR_CODE_LABELS: Record<string, string> = {
  'critical-red':  'مصدر حرج',
  'high-orange':   'تسرب عالٍ',
  'medium-yellow': 'متوسط',
  'flow-blue':     'مجرى تدفق',
}

const CONFIDENCE_STYLE: Record<string, string> = {
  high:     'border-red-500 bg-red-500/10',
  moderate: 'border-orange-400 bg-orange-400/10',
  weak:     'border-slate-600 bg-slate-800/50',
}

const CONFIDENCE_LABEL: Record<string, string> = {
  high:     'ثقة عالية',
  moderate: 'ثقة متوسطة',
  weak:     'ثقة منخفضة',
}

const PATTERN_AR: Record<string, string> = {
  longitudinal:  'طولي — يتبع محور الممر',
  point_source:  'مصدر نقطي',
  diffuse:       'منتشر',
  multi_source:  'متعدد المصادر',
  unknown:       'غير محدد',
}

function SubtypeIcon({ subtype }: { subtype: string }) {
  if (subtype === 'valve_chamber_leak') {
    return (
      <span className="flex items-center gap-1 text-amber-400 text-xs font-semibold">
        <Zap className="w-3.5 h-3.5" /> غرفة صمام
      </span>
    )
  }
  if (subtype === 'pipe_body_leak') {
    return (
      <span className="flex items-center gap-1 text-red-400 text-xs font-semibold">
        <Activity className="w-3.5 h-3.5" /> جسم الأنبوب
      </span>
    )
  }
  return (
    <span className="flex items-center gap-1 text-slate-500 text-xs">
      <Info className="w-3.5 h-3.5" /> غير محدد
    </span>
  )
}

// ─────────────────────────────────────────────────────────────
// EmissionPointRow
// ─────────────────────────────────────────────────────────────

function EmissionPointRow({ ep }: { ep: EmissionPoint }) {
  return (
    <div className="flex items-center gap-2 py-1 text-xs border-b border-slate-800 last:border-0">
      <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${COLOR_CODE_CLASSES[ep.color_code] || 'bg-slate-700 text-white'}`}>
        {COLOR_CODE_LABELS[ep.color_code] || ep.color_code}
      </span>
      <span className="text-slate-300 font-mono">{ep.lat.toFixed(4)}°, {ep.lon.toFixed(4)}°</span>
      <span className="text-slate-400 ml-auto">
        شذوذ: <strong className="text-white">{(ep.anomaly_score * 100).toFixed(0)}%</strong>
      </span>
      <span className="text-slate-400">
        ماء: <strong className="text-cyan-400">{(ep.unmixed_water_frac * 100).toFixed(0)}%</strong>
      </span>
      {ep.is_longitudinal && (
        <span className="text-cyan-300 text-[10px]">↔ طولي</span>
      )}
    </div>
  )
}

// ─────────────────────────────────────────────────────────────
// CandidateCard
// ─────────────────────────────────────────────────────────────

function CandidateCard({
  cand,
  onSelect,
  selected,
}: {
  cand:     LeakCandidate
  onSelect: (id: string) => void
  selected: boolean
}) {
  const [expanded, setExpanded] = useState(false)

  return (
    <div
      className={`rounded-lg border mb-3 transition-all ${CONFIDENCE_STYLE[cand.confidence] || 'border-slate-700'} ${selected ? 'ring-1 ring-cyan-400' : ''}`}
      dir="rtl"
    >
      {/* Header row */}
      <div
        className="flex items-start gap-2 p-3 cursor-pointer"
        onClick={() => { onSelect(cand.candidate_id); setExpanded(!expanded) }}
      >
        {/* Score badge */}
        <div className="flex flex-col items-center min-w-[44px]">
          <span className="text-lg font-bold text-white leading-tight">{cand.score.toFixed(1)}</span>
          <span className="text-[10px] text-slate-500">نقطة</span>
        </div>

        <div className="flex-1 min-w-0">
          <p className="text-sm text-white font-semibold leading-snug truncate">{cand.label_ar}</p>
          <div className="flex items-center gap-2 mt-1 flex-wrap">
            <span className={`text-[10px] px-1.5 py-0.5 rounded font-semibold
              ${cand.confidence === 'high' ? 'bg-red-600/80 text-white' :
                cand.confidence === 'moderate' ? 'bg-orange-500/70 text-white' :
                'bg-slate-700 text-slate-300'}`}>
              {CONFIDENCE_LABEL[cand.confidence]}
            </span>
            <SubtypeIcon subtype={cand.leak_subtype} />
            {cand.heatmap_pattern && cand.heatmap_pattern !== 'unknown' && (
              <span className="text-[10px] text-cyan-400">{PATTERN_AR[cand.heatmap_pattern] || cand.heatmap_pattern}</span>
            )}
          </div>
        </div>

        {expanded
          ? <ChevronUp className="w-4 h-4 text-slate-500 shrink-0 mt-0.5" />
          : <ChevronDown className="w-4 h-4 text-slate-500 shrink-0 mt-0.5" />
        }
      </div>

      {/* Expanded detail */}
      {expanded && (
        <div className="px-3 pb-3 space-y-3 border-t border-slate-700/60">

          {/* Key metrics row */}
          <div className="grid grid-cols-3 gap-2 pt-2 text-center">
            <div className="bg-slate-900 rounded p-2">
              <div className="text-xs text-slate-400">شذوذ صحراوي</div>
              <div className="text-sm font-bold text-amber-400">
                {(cand.desert_anomaly_score * 100).toFixed(0)}%
              </div>
            </div>
            <div className="bg-slate-900 rounded p-2">
              <div className="text-xs text-slate-400">توافق محوري</div>
              <div className="text-sm font-bold text-cyan-400">
                {(cand.longitudinal_score * 100).toFixed(0)}%
              </div>
            </div>
            <div className="bg-slate-900 rounded p-2">
              <div className="text-xs text-slate-400">بؤر التسرب</div>
              <div className="text-sm font-bold text-red-400">
                {cand.heatmap_peak_count}
              </div>
            </div>
          </div>

          {/* Valve proximity */}
          {cand.valve_proximity_m >= 0 && (
            <div className={`flex items-center gap-2 text-xs rounded p-2
              ${cand.valve_proximity_m <= 300
                ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                : 'bg-slate-900 text-slate-400'}`}>
              <MapPin className="w-3.5 h-3.5 shrink-0" />
              <span>
                أقرب صمام: <strong>{cand.nearest_valve_id || '—'}</strong> على بعد{' '}
                <strong>{cand.valve_proximity_m.toFixed(0)} م</strong>
                {cand.valve_proximity_m <= 300 && ' ← ضمن نطاق غرفة الصمام!'}
              </span>
            </div>
          )}

          {/* Topo row */}
          {cand.slope_deg > 0 && (
            <div className="flex items-center gap-2 text-xs text-slate-400 bg-slate-900 rounded p-2">
              <Navigation className="w-3.5 h-3.5 shrink-0" />
              <span>
                انحدار <strong className="text-white">{cand.slope_deg.toFixed(1)}°</strong>
                {' '}— TWI <strong className="text-white">{cand.twi_value.toFixed(2)}</strong>
                {cand.flow_direction_ar ? ` — التدفق نحو ${cand.flow_direction_ar}` : ''}
              </span>
            </div>
          )}

          {/* Emission points */}
          {cand.emission_points.length > 0 && (
            <div>
              <p className="text-[11px] text-slate-400 mb-1 font-semibold">بؤر الانبعاث ({cand.emission_points.length})</p>
              <div className="bg-slate-900 rounded p-2">
                {cand.emission_points.slice(0, 5).map(ep => (
                  <EmissionPointRow key={ep.point_id} ep={ep} />
                ))}
              </div>
            </div>
          )}

          {/* Intelligence report */}
          {cand.intelligence_report_ar && (
            <details className="text-xs">
              <summary className="cursor-pointer text-cyan-400 hover:text-cyan-300 flex items-center gap-1">
                <Info className="w-3.5 h-3.5" /> التقرير التفصيلي
              </summary>
              <pre className="mt-2 bg-slate-900 rounded p-2 text-slate-300 whitespace-pre-wrap leading-relaxed font-sans text-[11px] overflow-auto max-h-48">
                {cand.intelligence_report_ar}
              </pre>
            </details>
          )}

          {/* Honest note */}
          <p className="text-[10px] text-slate-500 leading-relaxed">{cand.honest_note}</p>
        </div>
      )}
    </div>
  )
}

// ─────────────────────────────────────────────────────────────
// IntelligenceReportPanel — Main Export
// ─────────────────────────────────────────────────────────────

interface Props {
  candidates:      LeakCandidate[]
  messageAr:       string
  progress:        number
  phase:           string
  totalPatches:    number
  currentPatch:    number
  onClose:         () => void
  onSelectCandidate: (id: string, candidate: LeakCandidate) => void
}

export default function IntelligenceReportPanel({
  candidates, messageAr, progress, phase, totalPatches, currentPatch,
  onClose, onSelectCandidate,
}: Props) {
  const [selectedId, setSelectedId] = useState<string | null>(null)

  const isRunning  = phase !== 'refine_complete' && phase !== 'completed' && phase !== 'failed' && phase !== ''
  const isDone     = phase === 'refine_complete' || phase === 'completed'
  const hasCandidates = candidates.length > 0

  const highCount   = candidates.filter(c => c.confidence === 'high').length
  const totalEmissions = candidates.reduce((s, c) => s + c.emission_points.length, 0)
  const maxAnomaly  = candidates.reduce((m, c) => Math.max(m, c.desert_anomaly_score), 0)

  const handleSelect = (id: string) => {
    setSelectedId(id)
    const cand = candidates.find(c => c.candidate_id === id)
    if (cand) onSelectCandidate(id, cand)
  }

  return (
    <aside
      className="w-96 bg-slate-900/95 backdrop-blur-md border-r border-slate-800 flex flex-col z-40 shrink-0 h-full overflow-hidden"
      style={{ direction: 'rtl' }}
    >
      {/* ── Header ── */}
      <div className="p-4 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Waves className="w-5 h-5 text-cyan-400" />
          <h2 className="font-bold text-sm text-white">تقرير الذكاء الموحد للممر</h2>
        </div>
        <button
          onClick={onClose}
          className="text-slate-500 hover:text-white transition-colors p-1 rounded"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      {/* ── Progress bar (while running) ── */}
      {isRunning && (
        <div className="px-4 pt-3 pb-1">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
            <span>{messageAr || 'جارٍ التحليل…'}</span>
            <span>{currentPatch}/{totalPatches}</span>
          </div>
          <div className="h-1.5 bg-slate-800 rounded-full overflow-hidden">
            <div
              className="h-full bg-cyan-500 rounded-full transition-all duration-700"
              style={{ width: `${Math.round(progress * 100)}%` }}
            />
          </div>
        </div>
      )}

      {/* ── Summary stats (once done) ── */}
      {isDone && hasCandidates && (
        <div className="grid grid-cols-3 gap-px bg-slate-800 border-b border-slate-800">
          {[
            { label: 'مرشّحون', value: candidates.length, icon: <Droplets className="w-3.5 h-3.5" />, color: 'text-cyan-400' },
            { label: 'ثقة عالية', value: highCount, icon: <AlertTriangle className="w-3.5 h-3.5" />, color: 'text-red-400' },
            { label: 'بؤر انبعاث', value: totalEmissions, icon: <Gauge className="w-3.5 h-3.5" />, color: 'text-amber-400' },
          ].map(s => (
            <div key={s.label} className="bg-slate-900 px-3 py-2 flex flex-col items-center">
              <span className={`${s.color}`}>{s.icon}</span>
              <span className="text-lg font-bold text-white">{s.value}</span>
              <span className="text-[10px] text-slate-500">{s.label}</span>
            </div>
          ))}
        </div>
      )}

      {/* ── Max anomaly banner ── */}
      {isDone && maxAnomaly > 0.3 && (
        <div className="mx-3 mt-3 flex items-center gap-2 bg-red-600/20 border border-red-500/40 rounded px-3 py-2 text-xs text-red-300">
          <AlertTriangle className="w-4 h-4 shrink-0 text-red-400" />
          <span>أقصى شذوذ صحراوي: <strong className="text-white">{(maxAnomaly * 100).toFixed(0)}%</strong> — يستدعي فحصاً ميدانياً عاجلاً</span>
        </div>
      )}

      {/* ── Candidate list ── */}
      <div className="flex-1 overflow-y-auto p-3 scrollbar-thin scrollbar-thumb-slate-700">
        {!hasCandidates && !isRunning && (
          <div className="flex flex-col items-center justify-center h-40 text-slate-500 text-sm gap-2">
            <CheckCircle className="w-8 h-8 text-slate-700" />
            <span>لا توجد مناطق مرشّحة في هذا الممر</span>
          </div>
        )}

        {candidates.map(cand => (
          <CandidateCard
            key={cand.candidate_id}
            cand={cand}
            selected={selectedId === cand.candidate_id}
            onSelect={handleSelect}
          />
        ))}
      </div>

      {/* ── Footer ── */}
      <div className="p-3 border-t border-slate-800 text-[10px] text-slate-600 text-center">
        MNT-S13.8 · معالجة محلية سيادية · لا تُرسَل إحداثيات لخوادم خارجية
      </div>
    </aside>
  )
}
