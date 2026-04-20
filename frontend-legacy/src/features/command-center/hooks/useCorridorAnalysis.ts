/**
 * useCorridorAnalysis — MNT-S13.8
 * ================================
 * React hook that drives the full corridor intelligence pipeline:
 *   submit job → poll every 4 s → deliver candidates + heatmap data
 *
 * Usage:
 *   const { run, reset, status, progress, candidates, error } = useCorridorAnalysis()
 *   await run([[lon1,lat1],[lon2,lat2]], { bufferM: 500, yearFrom: 2019, yearTo: 2024 })
 */
import { useState, useRef, useCallback } from 'react'
import { corridorAPI, CorridorRefineJob, LeakCandidate } from '../../../lib/api'

export type AnalysisStatus = 'idle' | 'submitting' | 'running' | 'completed' | 'failed'

export interface CorridorAnalysisState {
  status:      AnalysisStatus
  jobId:       string | null
  phase:       string
  messageAr:   string
  progress:    number           // 0–1
  currentPatch: number
  totalPatches: number
  candidates:  LeakCandidate[]
  error:       string | null
}

const POLL_INTERVAL_MS = 4000

const INITIAL_STATE: CorridorAnalysisState = {
  status:       'idle',
  jobId:        null,
  phase:        '',
  messageAr:    '',
  progress:     0,
  currentPatch: 0,
  totalPatches: 0,
  candidates:   [],
  error:        null,
}

export function useCorridorAnalysis() {
  const [state, setState] = useState<CorridorAnalysisState>(INITIAL_STATE)
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const stopPolling = useCallback(() => {
    if (pollRef.current !== null) {
      clearInterval(pollRef.current)
      pollRef.current = null
    }
  }, [])

  const applyJobUpdate = useCallback((job: CorridorRefineJob) => {
    const isTerminal = job.phase === 'refine_complete' || job.phase === 'completed' || job.status === 'completed' || job.status === 'failed'
    const candidates = job.candidates?.length
      ? job.candidates
      : job.partial_candidates ?? []

    setState(prev => ({
      ...prev,
      phase:        job.phase || job.status,
      messageAr:    job.message_ar || '',
      progress:     job.progress_ratio ?? prev.progress,
      currentPatch: job.current_patch ?? prev.currentPatch,
      totalPatches: job.total_patches ?? prev.totalPatches,
      candidates,
      status:       isTerminal
        ? (job.status === 'failed' ? 'failed' : 'completed')
        : 'running',
      error:        job.status === 'failed' ? (job.message_ar || 'فشل التحليل') : null,
    }))

    if (isTerminal) stopPolling()
  }, [stopPolling])

  const run = useCallback(async (
    geometry:  [number, number][],
    opts: {
      bufferM?:    number
      yearFrom?:   number
      yearTo?:     number
      corridorId?: string
    } = {}
  ) => {
    stopPolling()
    setState({ ...INITIAL_STATE, status: 'submitting', messageAr: 'جارٍ إرسال طلب التحليل…' })

    try {
      const { job_id } = await corridorAPI.submitJob(
        geometry,
        opts.bufferM   ?? 500,
        opts.yearFrom  ?? 2019,
        opts.yearTo    ?? 2024,
        opts.corridorId ?? '',
      )

      setState(prev => ({ ...prev, jobId: job_id, status: 'running', messageAr: 'تم إرسال الطلب — جارٍ التحليل…' }))

      // Start polling
      pollRef.current = setInterval(async () => {
        try {
          const job = await corridorAPI.pollJob(job_id)
          applyJobUpdate(job)
        } catch (pollErr) {
          console.error('[CIE poll error]', pollErr)
        }
      }, POLL_INTERVAL_MS)

    } catch (err: any) {
      const msg = err?.response?.data?.detail || err?.message || 'خطأ في الاتصال بالخادم'
      setState(prev => ({ ...prev, status: 'failed', error: msg, messageAr: msg }))
    }
  }, [stopPolling, applyJobUpdate])

  const reset = useCallback(() => {
    stopPolling()
    setState(INITIAL_STATE)
  }, [stopPolling])

  return { ...state, run, reset }
}
