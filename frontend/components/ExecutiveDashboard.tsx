// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
// Executive Command Center - Full Platform Intelligence Dashboard
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

'use client';

import React, { useState, useEffect } from 'react';
import { 
  Activity, TrendingUp, AlertTriangle, CheckCircle, Clock, 
  Briefcase, Package, Wrench, Users, DollarSign, MapPin,
  BarChart3, PieChart, TrendingDown, Shield, Zap
} from 'lucide-react';

interface DashboardData {
  projects: {
    total_projects: number;
    active_projects: number;
    avg_completion: number;
    total_budget: number;
  };
  assets: {
    total_assets: number;
    avg_health: number;
    critical_count: number;
  };
  maintenance: {
    total_work_orders: number;
    pending: number;
    urgent: number;
  };
  financial: {
    budget: number;
    expenses: number;
  };
  hr: {
    total_employees: number;
    active_employees: number;
  };
  risk_score: number;
  risk_level: string;
}

export default function ExecutiveDashboard() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDashboardData();
    // Refresh every 30 seconds
    const interval = setInterval(fetchDashboardData, 30000);
    return () => clearInterval(interval);
  }, []);

  const fetchDashboardData = async () => {
    try {
      const response = await fetch('/api/v1/intelligence/executive-dashboard');
      if (response.ok) {
        const result = await response.json();
        setData(result);
      }
    } catch (error) {
      console.error('Failed to fetch dashboard data:', error);
    } finally {
      setLoading(false);
    }
  };

  const getRiskColor = (level: string) => {
    switch (level) {
      case 'high': return 'text-rose-400 bg-rose-500/10 border-rose-500/50';
      case 'medium': return 'text-amber-400 bg-amber-500/10 border-amber-500/50';
      case 'low': return 'text-emerald-400 bg-emerald-500/10 border-emerald-500/50';
      default: return 'text-slate-400 bg-slate-500/10 border-slate-500/50';
    }
  };

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('ar-SA', {
      style: 'currency',
      currency: 'SAR',
      notation: 'compact',
      maximumFractionDigits: 1
    }).format(amount || 0);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-cyan-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-slate-400">جاري تحميل لوحة القيادة...</p>
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center">
        <p className="text-slate-400">فشل تحميل البيانات</p>
      </div>
    );
  }

  const budget_remaining = (data.financial?.budget || 0) - (data.financial?.expenses || 0);
  const budget_percentage = data.financial?.budget 
    ? ((data.financial.expenses || 0) / data.financial.budget * 100).toFixed(1)
    : 0;

  return (
    <div className="min-h-screen bg-slate-950 p-6 md:p-8">
      <div className="max-w-[1600px] mx-auto space-y-6">
        
        {/* Header */}
        <div className="bg-gradient-to-r from-cyan-900/30 via-slate-900/50 to-purple-900/30 p-8 rounded-2xl border border-slate-700/50">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-4xl font-bold text-white mb-2">مركز القيادة التنفيذي</h1>
              <p className="text-slate-300">نظرة شاملة على حالة المنصة والعمليات</p>
            </div>
            <div className={`px-6 py-3 rounded-xl border-2 ${getRiskColor(data.risk_level)}`}>
              <div className="flex items-center gap-3">
                <Shield className="w-6 h-6" />
                <div>
                  <div className="text-xs opacity-70">مؤشر المخاطر</div>
                  <div className="text-2xl font-bold">{data.risk_score}/100</div>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Key Metrics Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
          
          {/* Projects */}
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800 hover:border-purple-500/50 transition-colors">
            <div className="flex items-center justify-between mb-4">
              <Briefcase className="w-8 h-8 text-purple-400" />
              <span className="text-xs text-slate-500">PROJECTS</span>
            </div>
            <div className="text-3xl font-bold text-white mb-1">
              {data.projects?.total_projects || 0}
            </div>
            <div className="text-sm text-slate-400">
              {data.projects?.active_projects || 0} نشط
            </div>
            <div className="mt-3 h-2 bg-slate-800 rounded-full overflow-hidden">
              <div 
                className="h-full bg-purple-500"
                style={{ width: `${data.projects?.avg_completion || 0}%` }}
              />
            </div>
            <div className="text-xs text-slate-500 mt-1">
              متوسط الإنجاز: {(data.projects?.avg_completion || 0).toFixed(1)}%
            </div>
          </div>

          {/* Assets */}
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800 hover:border-emerald-500/50 transition-colors">
            <div className="flex items-center justify-between mb-4">
              <Package className="w-8 h-8 text-emerald-400" />
              <span className="text-xs text-slate-500">ASSETS</span>
            </div>
            <div className="text-3xl font-bold text-white mb-1">
              {data.assets?.total_assets || 0}
            </div>
            <div className="text-sm text-slate-400">
              {data.assets?.critical_count || 0} حرج
            </div>
            <div className="mt-3 flex items-center gap-2">
              <Activity className="w-4 h-4 text-emerald-400" />
              <span className="text-sm text-emerald-400">
                صحة: {(data.assets?.avg_health || 0).toFixed(1)}%
              </span>
            </div>
          </div>

          {/* Maintenance */}
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800 hover:border-rose-500/50 transition-colors">
            <div className="flex items-center justify-between mb-4">
              <Wrench className="w-8 h-8 text-rose-400" />
              <span className="text-xs text-slate-500">MAINTENANCE</span>
            </div>
            <div className="text-3xl font-bold text-white mb-1">
              {data.maintenance?.total_work_orders || 0}
            </div>
            <div className="text-sm text-slate-400">
              {data.maintenance?.pending || 0} معلق
            </div>
            {(data.maintenance?.urgent || 0) > 0 && (
              <div className="mt-3 flex items-center gap-2 bg-rose-500/10 rounded-lg px-3 py-2">
                <AlertTriangle className="w-4 h-4 text-rose-400" />
                <span className="text-sm text-rose-400">
                  {data.maintenance.urgent} عاجل
                </span>
              </div>
            )}
          </div>

          {/* Financial */}
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800 hover:border-blue-500/50 transition-colors">
            <div className="flex items-center justify-between mb-4">
              <DollarSign className="w-8 h-8 text-blue-400" />
              <span className="text-xs text-slate-500">FINANCIAL</span>
            </div>
            <div className="text-2xl font-bold text-white mb-1">
              {formatCurrency(data.financial?.budget || 0)}
            </div>
            <div className="text-xs text-slate-400 mb-2">
              مصروف: {formatCurrency(data.financial?.expenses || 0)}
            </div>
            <div className="h-2 bg-slate-800 rounded-full overflow-hidden">
              <div 
                className="h-full bg-blue-500"
                style={{ width: `${budget_percentage}%` }}
              />
            </div>
            <div className="text-xs text-slate-500 mt-1">
              متبقي: {formatCurrency(budget_remaining)}
            </div>
          </div>

          {/* HR */}
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800 hover:border-cyan-500/50 transition-colors">
            <div className="flex items-center justify-between mb-4">
              <Users className="w-8 h-8 text-cyan-400" />
              <span className="text-xs text-slate-500">EMPLOYEES</span>
            </div>
            <div className="text-3xl font-bold text-white mb-1">
              {data.hr?.total_employees || 0}
            </div>
            <div className="text-sm text-slate-400">
              {data.hr?.active_employees || 0} نشط
            </div>
            <div className="mt-3 flex items-center gap-2">
              <CheckCircle className="w-4 h-4 text-cyan-400" />
              <span className="text-sm text-cyan-400">
                {(((data.hr?.active_employees || 0) / (data.hr?.total_employees || 1)) * 100).toFixed(0)}% معدل التفعيل
              </span>
            </div>
          </div>
        </div>

        {/* Risk Analysis & Alerts Row */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          
          {/* Risk Breakdown */}
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
              <Shield className="w-5 h-5 text-rose-400" />
              تحليل المخاطر
            </h3>
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-slate-400">أصول حرجة</span>
                <span className={`font-bold ${(data.assets?.critical_count || 0) > 10 ? 'text-rose-400' : 'text-emerald-400'}`}>
                  {data.assets?.critical_count || 0}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-400">صيانة عاجلة</span>
                <span className={`font-bold ${(data.maintenance?.urgent || 0) > 20 ? 'text-rose-400' : 'text-amber-400'}`}>
                  {data.maintenance?.urgent || 0}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-400">متوسط صحة الأصول</span>
                <span className={`font-bold ${(data.assets?.avg_health || 0) < 70 ? 'text-amber-400' : 'text-emerald-400'}`}>
                  {(data.assets?.avg_health || 0).toFixed(1)}%
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-400">أوامر معلقة</span>
                <span className={`font-bold ${(data.maintenance?.pending || 0) > 50 ? 'text-amber-400' : 'text-slate-400'}`}>
                  {data.maintenance?.pending || 0}
                </span>
              </div>
            </div>
          </div>

          {/* Quick Actions */}
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
              <Zap className="w-5 h-5 text-amber-400" />
              إجراءات سريعة
            </h3>
            <div className="space-y-2">
              <button className="w-full px-4 py-3 bg-rose-600/20 hover:bg-rose-600/30 text-rose-400 rounded-lg text-sm font-medium transition-colors text-right">
                عرض الأصول الحرجة ({data.assets?.critical_count || 0})
              </button>
              <button className="w-full px-4 py-3 bg-amber-600/20 hover:bg-amber-600/30 text-amber-400 rounded-lg text-sm font-medium transition-colors text-right">
                مراجعة أوامر العمل العاجلة ({data.maintenance?.urgent || 0})
              </button>
              <button className="w-full px-4 py-3 bg-blue-600/20 hover:bg-blue-600/30 text-blue-400 rounded-lg text-sm font-medium transition-colors text-right">
                تتبع المشاريع النشطة ({data.projects?.active_projects || 0})
              </button>
            </div>
          </div>

          {/* System Status */}
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
              <Activity className="w-5 h-5 text-emerald-400" />
              حالة النظام
            </h3>
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-slate-400">قاعدة البيانات</span>
                <span className="flex items-center gap-2 text-emerald-400">
                  <CheckCircle className="w-4 h-4" />
                  متصل
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-400">محرك GIS</span>
                <span className="flex items-center gap-2 text-emerald-400">
                  <CheckCircle className="w-4 h-4" />
                  نشط
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-400">المساعد الذكي</span>
                <span className="flex items-center gap-2 text-emerald-400">
                  <CheckCircle className="w-4 h-4" />
                  جاهز
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-400">وحدة التحليل</span>
                <span className="flex items-center gap-2 text-emerald-400">
                  <CheckCircle className="w-4 h-4" />
                  يعمل
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Footer Info */}
        <div className="text-center text-slate-500 text-sm">
          <Clock className="w-4 h-4 inline-block mr-2" />
          آخر تحديث: {new Date().toLocaleString('ar-SA')}
        </div>
      </div>
    </div>
  );
}
