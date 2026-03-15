'use client';

import React, { useState, useEffect } from 'react';
import { Activity, AlertTriangle, CheckCircle, XCircle, Clock, TrendingUp, Server, Database } from 'lucide-react';

interface SystemHealth {
  status: 'HEALTHY' | 'DEGRADED' | 'CRITICAL';
  uptime_hours: number;
  cpu_usage: number;
  memory_usage: number;
  disk_usage: number;
  active_connections: number;
  last_check: string;
}

interface Alert {
  alert_id: string;
  title: string;
  description: string;
  severity: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';
  category: string;
  source: string;
  created_at: string;
  resolved: boolean;
  estimated_impact?: string;
  recommended_action?: string;
}

interface MetricStat {
  metric_name: string;
  current_value: number;
  avg_value: number;
  min_value: number;
  max_value: number;
  unit: string;
  trend: 'UP' | 'DOWN' | 'STABLE';
}

export default function MonitoringPage() {
  const [activeTab, setActiveTab] = useState<'alerts' | 'health' | 'metrics'>('alerts');
  const [loading, setLoading] = useState(false);
  const [systemHealth, setSystemHealth] = useState<SystemHealth | null>(null);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [metrics, setMetrics] = useState<MetricStat[]>([]);

  // Fetch system health
  const fetchSystemHealth = async () => {
    try {
      const response = await fetch('/api/v1/monitoring/health');
      if (response.ok) {
        const data = await response.json();
        setSystemHealth(data);
      }
    } catch (error) {
      console.error('Failed to fetch system health:', error);
    }
  };

  // Fetch alerts
  const fetchAlerts = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/v1/alerts/early-warning?limit=50');
      if (response.ok) {
        const data = await response.json();
        setAlerts(data.alerts || []);
      }
    } catch (error) {
      console.error('Failed to fetch alerts:', error);
    } finally {
      setLoading(false);
    }
  };

  // Fetch metrics
  const fetchMetrics = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/v1/monitoring/metrics/stats');
      if (response.ok) {
        const data = await response.json();
        setMetrics(data.metrics || []);
      }
    } catch (error) {
      console.error('Failed to fetch metrics:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSystemHealth();
    fetchAlerts();
    fetchMetrics();

    // Auto-refresh every 30 seconds
    const interval = setInterval(() => {
      fetchSystemHealth();
      fetchAlerts();
    }, 30000);

    return () => clearInterval(interval);
  }, []);

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'CRITICAL':
        return 'text-red-400 border-red-500/50 bg-red-500/10';
      case 'HIGH':
        return 'text-orange-400 border-orange-500/50 bg-orange-500/10';
      case 'MEDIUM':
        return 'text-yellow-400 border-yellow-500/50 bg-yellow-500/10';
      case 'LOW':
        return 'text-blue-400 border-blue-500/50 bg-blue-500/10';
      default:
        return 'text-gray-400 border-gray-500/50 bg-gray-500/10';
    }
  };

  const getHealthColor = (status?: string) => {
    switch (status) {
      case 'HEALTHY':
        return 'text-emerald-400 bg-emerald-500/10 border-emerald-500/50';
      case 'DEGRADED':
        return 'text-yellow-400 bg-yellow-500/10 border-yellow-500/50';
      case 'CRITICAL':
        return 'text-red-400 bg-red-500/10 border-red-500/50';
      default:
        return 'text-gray-400 bg-gray-500/10 border-gray-500/50';
    }
  };

  const getTrendIcon = (trend: string) => {
    if (trend === 'UP') return <TrendingUp className="w-4 h-4 text-emerald-400" />;
    if (trend === 'DOWN') return <TrendingUp className="w-4 h-4 text-red-400 rotate-180" />;
    return <Activity className="w-4 h-4 text-slate-400" />;
  };

  const criticalAlerts = alerts.filter(a => a.severity === 'CRITICAL' && !a.resolved).length;
  const highAlerts = alerts.filter(a => a.severity === 'HIGH' && !a.resolved).length;
  const unresolvedAlerts = alerts.filter(a => !a.resolved).length;

  return (
    <div className="min-h-screen bg-slate-950 p-6 md:p-8">
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between bg-gradient-to-r from-rose-900/30 to-slate-900/50 p-6 rounded-2xl border border-rose-500/30">
          <div className="flex items-center gap-4">
            <div className="bg-slate-900/80 p-3 rounded-xl border border-rose-500/50">
              <Activity className="w-8 h-8 text-rose-400" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-slate-100">المراقبة والتنبيهات</h1>
              <p className="text-slate-300 mt-1">مراقبة النظام في الوقت الفعلي ونظام الإنذار المبكر</p>
            </div>
          </div>
          {systemHealth && (
            <div className={`px-4 py-2 rounded-lg border font-bold ${getHealthColor(systemHealth.status)}`}>
              {systemHealth.status === 'HEALTHY' && '✓ سليم'}
              {systemHealth.status === 'DEGRADED' && '⚠ متدهور'}
              {systemHealth.status === 'CRITICAL' && '✕ حرج'}
            </div>
          )}
        </div>

        {/* Summary Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-slate-900/50 p-6 rounded-xl border border-red-500/30">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-3xl font-bold text-red-400">{criticalAlerts}</div>
                <div className="text-slate-400 mt-1 text-sm">تنبيهات حرجة</div>
              </div>
              <AlertTriangle className="w-10 h-10 text-red-400/50" />
            </div>
          </div>
          
          <div className="bg-slate-900/50 p-6 rounded-xl border border-orange-500/30">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-3xl font-bold text-orange-400">{highAlerts}</div>
                <div className="text-slate-400 mt-1 text-sm">تنبيهات عالية</div>
              </div>
              <AlertTriangle className="w-10 h-10 text-orange-400/50" />
            </div>
          </div>
          
          <div className="bg-slate-900/50 p-6 rounded-xl border border-amber-500/30">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-3xl font-bold text-amber-400">{unresolvedAlerts}</div>
                <div className="text-slate-400 mt-1 text-sm">غير محلولة</div>
              </div>
              <Clock className="w-10 h-10 text-amber-400/50" />
            </div>
          </div>
          
          <div className="bg-slate-900/50 p-6 rounded-xl border border-emerald-500/30">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-3xl font-bold text-emerald-400">{systemHealth?.uptime_hours.toFixed(0) || 0}</div>
                <div className="text-slate-400 mt-1 text-sm">ساعة تشغيل</div>
              </div>
              <CheckCircle className="w-10 h-10 text-emerald-400/50" />
            </div>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="bg-slate-900/50 p-2 rounded-xl border border-slate-800 flex gap-2">
          <button
            onClick={() => setActiveTab('alerts')}
            className={`flex-1 py-3 px-4 rounded-lg font-bold transition-all ${
              activeTab === 'alerts'
                ? 'bg-slate-800 text-rose-400 border border-rose-500/50'
                : 'text-slate-400 hover:text-slate-300'
            }`}
          >
            التنبيهات النشطة
          </button>
          <button
            onClick={() => setActiveTab('health')}
            className={`flex-1 py-3 px-4 rounded-lg font-bold transition-all ${
              activeTab === 'health'
                ? 'bg-slate-800 text-rose-400 border border-rose-500/50'
                : 'text-slate-400 hover:text-slate-300'
            }`}
          >
            صحة النظام
          </button>
          <button
            onClick={() => setActiveTab('metrics')}
            className={`flex-1 py-3 px-4 rounded-lg font-bold transition-all ${
              activeTab === 'metrics'
                ? 'bg-slate-800 text-rose-400 border border-rose-500/50'
                : 'text-slate-400 hover:text-slate-300'
            }`}
          >
            المقاييس
          </button>
        </div>

        {/* Content */}
        <div className="space-y-4">
          {/* Alerts Tab */}
          {activeTab === 'alerts' && (
            alerts.length > 0 ? (
              alerts
                .sort((a, b) => {
                  const severityOrder = { CRITICAL: 0, HIGH: 1, MEDIUM: 2, LOW: 3 };
                  return severityOrder[a.severity as keyof typeof severityOrder] - severityOrder[b.severity as keyof typeof severityOrder];
                })
                .map((alert, index) => (
                  <div 
                    key={index} 
                    className={`bg-slate-900/50 p-6 rounded-xl border border-slate-800 ${alert.resolved ? 'opacity-60' : 'hover:border-rose-500/30'} transition-colors`}
                  >
                    <div className="flex items-start justify-between mb-3">
                      <div className="flex items-start gap-4 flex-1">
                        <div className="bg-slate-800 p-3 rounded-lg">
                          {alert.resolved ? (
                            <CheckCircle className="w-6 h-6 text-emerald-400" />
                          ) : (
                            <AlertTriangle className="w-6 h-6 text-rose-400" />
                          )}
                        </div>
                        <div className="flex-1">
                          <div className="flex items-center gap-3 mb-2">
                            <h3 className="text-lg font-bold text-slate-200">{alert.title}</h3>
                            {alert.resolved && (
                              <span className="text-xs bg-emerald-500/20 text-emerald-400 px-2 py-1 rounded-full border border-emerald-500/50">
                                محلول
                              </span>
                            )}
                          </div>
                          <p className="text-slate-400 text-sm">{alert.description}</p>
                        </div>
                      </div>
                      <span className={`px-3 py-1 rounded-full border text-sm font-bold ${getSeverityColor(alert.severity)}`}>
                        {alert.severity}
                      </span>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-4">
                      <div className="bg-slate-800/50 p-3 rounded-lg">
                        <div className="text-xs text-slate-400 mb-1">الفئة</div>
                        <div className="text-sm font-bold text-slate-200">{alert.category}</div>
                      </div>
                      <div className="bg-slate-800/50 p-3 rounded-lg">
                        <div className="text-xs text-slate-400 mb-1">المصدر</div>
                        <div className="text-sm font-bold text-slate-200">{alert.source}</div>
                      </div>
                      <div className="bg-slate-800/50 p-3 rounded-lg">
                        <div className="text-xs text-slate-400 mb-1">التاريخ</div>
                        <div className="text-sm font-bold text-slate-200">
                          {new Date(alert.created_at).toLocaleString('ar-SA')}
                        </div>
                      </div>
                    </div>

                    {alert.estimated_impact && (
                      <div className="mt-4 pt-4 border-t border-slate-800">
                        <div className="text-xs text-slate-400 mb-1">التأثير المقدر:</div>
                        <div className="text-sm text-slate-300">{alert.estimated_impact}</div>
                      </div>
                    )}

                    {alert.recommended_action && !alert.resolved && (
                      <div className="mt-3">
                        <div className="text-xs text-slate-400 mb-1">الإجراء الموصى به:</div>
                        <div className="text-sm text-indigo-400">{alert.recommended_action}</div>
                      </div>
                    )}
                  </div>
                ))
            ) : (
              <div className="text-center py-16 text-slate-400">
                <CheckCircle className="w-12 h-12 mx-auto mb-4 opacity-50" />
                <p>لا توجد تنبيهات نشطة</p>
              </div>
            )
          )}

          {/* System Health Tab */}
          {activeTab === 'health' && systemHealth && (
            <div className="space-y-4">
              <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
                <div className="flex items-center gap-4 mb-6">
                  <Server className="w-8 h-8 text-emerald-400" />
                  <div>
                    <h2 className="text-2xl font-bold text-slate-200">صحة الخوادم</h2>
                    <p className="text-slate-400 text-sm mt-1">آخر فحص: {new Date(systemHealth.last_check).toLocaleString('ar-SA')}</p>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {/* CPU Usage */}
                  <div className="bg-slate-800/50 p-6 rounded-lg">
                    <div className="flex items-center justify-between mb-4">
                      <div className="text-sm text-slate-400">استخدام المعالج (CPU)</div>
                      <div className="text-2xl font-bold text-indigo-400">{systemHealth.cpu_usage.toFixed(1)}%</div>
                    </div>
                    <div className="w-full bg-slate-700 rounded-full h-3 overflow-hidden">
                      <div 
                        className={`h-full transition-all ${
                          systemHealth.cpu_usage > 80 ? 'bg-red-500' :
                          systemHealth.cpu_usage > 60 ? 'bg-yellow-500' : 'bg-emerald-500'
                        }`}
                        style={{ width: `${systemHealth.cpu_usage}%` }}
                      />
                    </div>
                  </div>

                  {/* Memory Usage */}
                  <div className="bg-slate-800/50 p-6 rounded-lg">
                    <div className="flex items-center justify-between mb-4">
                      <div className="text-sm text-slate-400">استخدام الذاكرة (RAM)</div>
                      <div className="text-2xl font-bold text-purple-400">{systemHealth.memory_usage.toFixed(1)}%</div>
                    </div>
                    <div className="w-full bg-slate-700 rounded-full h-3 overflow-hidden">
                      <div 
                        className={`h-full transition-all ${
                          systemHealth.memory_usage > 80 ? 'bg-red-500' :
                          systemHealth.memory_usage > 60 ? 'bg-yellow-500' : 'bg-emerald-500'
                        }`}
                        style={{ width: `${systemHealth.memory_usage}%` }}
                      />
                    </div>
                  </div>

                  {/* Disk Usage */}
                  <div className="bg-slate-800/50 p-6 rounded-lg">
                    <div className="flex items-center justify-between mb-4">
                      <div className="text-sm text-slate-400">استخدام التخزين</div>
                      <div className="text-2xl font-bold text-cyan-400">{systemHealth.disk_usage.toFixed(1)}%</div>
                    </div>
                    <div className="w-full bg-slate-700 rounded-full h-3 overflow-hidden">
                      <div 
                        className={`h-full transition-all ${
                          systemHealth.disk_usage > 80 ? 'bg-red-500' :
                          systemHealth.disk_usage > 60 ? 'bg-yellow-500' : 'bg-emerald-500'
                        }`}
                        style={{ width: `${systemHealth.disk_usage}%` }}
                      />
                    </div>
                  </div>

                  {/* Active Connections */}
                  <div className="bg-slate-800/50 p-6 rounded-lg">
                    <div className="flex items-center justify-between">
                      <div className="text-sm text-slate-400">الاتصالات النشطة</div>
                      <div className="text-2xl font-bold text-emerald-400">{systemHealth.active_connections}</div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Metrics Tab */}
          {activeTab === 'metrics' && (
            metrics.length > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {metrics.map((metric, index) => (
                  <div key={index} className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
                    <div className="flex items-center justify-between mb-4">
                      <div className="flex items-center gap-3">
                        <Database className="w-6 h-6 text-indigo-400" />
                        <h3 className="text-lg font-bold text-slate-200">{metric.metric_name}</h3>
                      </div>
                      {getTrendIcon(metric.trend)}
                    </div>

                    <div className="grid grid-cols-4 gap-3">
                      <div className="bg-slate-800/50 p-3 rounded-lg">
                        <div className="text-xs text-slate-400 mb-1">الحالي</div>
                        <div className="text-lg font-bold text-indigo-400">{metric.current_value.toFixed(1)}</div>
                        <div className="text-xs text-slate-500 mt-1">{metric.unit}</div>
                      </div>
                      <div className="bg-slate-800/50 p-3 rounded-lg">
                        <div className="text-xs text-slate-400 mb-1">متوسط</div>
                        <div className="text-lg font-bold text-slate-300">{metric.avg_value.toFixed(1)}</div>
                        <div className="text-xs text-slate-500 mt-1">{metric.unit}</div>
                      </div>
                      <div className="bg-slate-800/50 p-3 rounded-lg">
                        <div className="text-xs text-slate-400 mb-1">أدنى</div>
                        <div className="text-lg font-bold text-emerald-400">{metric.min_value.toFixed(1)}</div>
                        <div className="text-xs text-slate-500 mt-1">{metric.unit}</div>
                      </div>
                      <div className="bg-slate-800/50 p-3 rounded-lg">
                        <div className="text-xs text-slate-400 mb-1">أعلى</div>
                        <div className="text-lg font-bold text-red-400">{metric.max_value.toFixed(1)}</div>
                        <div className="text-xs text-slate-500 mt-1">{metric.unit}</div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-16 text-slate-400">
                <Database className="w-12 h-12 mx-auto mb-4 opacity-50" />
                <p>لا توجد بيانات مقاييس متاحة</p>
              </div>
            )
          )}
        </div>
      </div>
    </div>
  );
}
