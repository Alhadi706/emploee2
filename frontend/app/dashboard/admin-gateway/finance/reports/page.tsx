'use client';

import React, { useState, useEffect } from 'react';
import { BarChart3, AlertTriangle, TrendingUp, FileText, Download } from 'lucide-react';
import Link from 'next/link';

interface OverspendingAlert {
  budget_id: number;
  budget_code: string;
  budget_name: string;
  total_amount: number;
  consumed_amount: number;
  available_amount: number;
  consumption_rate: number;
  overspending_amount?: number;
}

export default function FinancialReportsPage() {
  const [overspendingAlerts, setOverspendingAlerts] = useState<OverspendingAlert[]>([]);
  const [loading, setLoading] = useState(true);
  const [isGeneratingReport, setIsGeneratingReport] = useState(false);

  useEffect(() => {
    fetchOverspendingAlerts();
  }, []);

  const fetchOverspendingAlerts = async () => {
    try {
      const response = await fetch('/api/v1/finance/reports/overspending-alerts');
      if (response.ok) {
        const data = await response.json();
        setOverspendingAlerts(data.alerts || []);
      }
    } catch (error) {
      console.error('Error fetching overspending alerts:', error);
    } finally {
      setLoading(false);
    }
  };

  const generateFullReport = async () => {
    setIsGeneratingReport(true);
    try {
      // Fetch comprehensive financial data
      const [budgetsRes, expensesRes, assetsRes] = await Promise.all([
        fetch('/api/v1/finance/budgets'),
        fetch('/api/v1/finance/expenses'),
        fetch('/api/v1/finance/asset-valuations')
      ]);

      const budgets = budgetsRes.ok ? (await budgetsRes.json()).budgets || [] : [];
      const expenses = expensesRes.ok ? (await expensesRes.json()).expenses || [] : [];
      const valuations = assetsRes.ok ? (await assetsRes.json()).valuations || [] : [];

      // Generate CSV content
      let csvContent = "التقرير المالي الشامل\n\n";
      
      // Budget consumption
      csvContent += "=== استهلاك الميزانيات ===\n";
      csvContent += "رمز الميزانية,اسم الميزانية,إجمالي الميزانية,المنصرف,المتبقي,نسبة الاستهلاك\n";
      budgets.forEach((b: any) => {
        csvContent += `${b.budget_code},${b.budget_name},${b.total_amount},${b.consumed_amount},${b.available_amount},${((b.consumed_amount/b.total_amount)*100).toFixed(1)}%\n`;
      });

      // Expense breakdown
      csvContent += "\n=== تفصيل النفقات ===\n";
      csvContent += "رقم المصروف,الفئة,المبلغ,التاريخ,الحالة\n";
      expenses.forEach((e: any) => {
        csvContent += `${e.expense_number || e.id},${e.category || '-'},${e.amount},${e.expense_date},${e.status}\n`;
      });

      // Asset valuations
      csvContent += "\n=== تقييمات الأصول ===\n";
      csvContent += "الأصل,تاريخ التقييم,القيمة,الطريقة\n";
      valuations.forEach((v: any) => {
        csvContent += `${v.asset_name || v.asset_id},${v.valuation_date},${v.valuation_amount},${v.valuation_method}\n`;
      });

      // Overspending alerts
      csvContent += "\n=== تنبيهات التجاوز ===\n";
      overspendingAlerts.forEach((alert) => {
        csvContent += `⚠️ ${alert.budget_name}: ${alert.consumption_rate.toFixed(1)}% استهلاك\n`;
      });

      // Download CSV
      const blob = new Blob(["\ufeff" + csvContent], { type: 'text/csv;charset=utf-8;' });
      const link = document.createElement('a');
      link.href = URL.createObjectURL(blob);
      link.download = `financial_report_${new Date().toISOString().split('T')[0]}.csv`;
      link.click();
    } catch (error) {
      console.error('Error generating report:', error);
      alert('فشل إنشاء التقرير');
    } finally {
      setIsGeneratingReport(false);
    }
  };

  const generateBudgetReport = async () => {
    setIsGeneratingReport(true);
    try {
      const response = await fetch('/api/v1/finance/budgets');
      if (response.ok) {
        const data = await response.json();
        const budgets = data.budgets || [];
        
        let csvContent = "تقرير الميزانيات الشامل\n\n";
        csvContent += "رمز الميزانية,اسم الميزانية,النوع,السنة,إجمالي الميزانية,المنصرف,المتبقي,نسبة الاستهلاك,الحالة\n";
        
        budgets.forEach((b: any) => {
          const rate = b.total_amount > 0 ? ((b.consumed_amount / b.total_amount) * 100).toFixed(1) : '0.0';
          csvContent += `${b.budget_code},${b.budget_name},${b.budget_type},${b.budget_year},${b.total_amount},${b.consumed_amount},${b.available_amount},${rate}%,${b.status}\n`;
        });

        const blob = new Blob(["\ufeff" + csvContent], { type: 'text/csv;charset=utf-8;' });
        const link = document.createElement('a');
        link.href = URL.createObjectURL(blob);
        link.download = `budget_report_${new Date().toISOString().split('T')[0]}.csv`;
        link.click();
      }
    } catch (error) {
      console.error('Error generating budget report:', error);
    } finally {
      setIsGeneratingReport(false);
    }
  };

  const generateExpenseReport = async () => {
    setIsGeneratingReport(true);
    try {
      const response = await fetch('/api/v1/finance/expenses');
      if (response.ok) {
        const data = await response.json();
        const expenses = data.expenses || [];
        
        let csvContent = "تحليل النفقات\n\n";
        csvContent += "رقم المصروف,الفئة,المبلغ,التاريخ,الميزانية,القسم,الحالة,ملاحظات\n";
        
        expenses.forEach((e: any) => {
          csvContent += `${e.expense_number || e.id},${e.category || '-'},${e.amount},${e.expense_date},${e.budget_code || '-'},${e.department || '-'},${e.status},${e.description || '-'}\n`;
        });

        const blob = new Blob(["\ufeff" + csvContent], { type: 'text/csv;charset=utf-8;' });
        const link = document.createElement('a');
        link.href = URL.createObjectURL(blob);
        link.download = `expense_analysis_${new Date().toISOString().split('T')[0]}.csv`;
        link.click();
      }
    } catch (error) {
      console.error('Error generating expense report:', error);
    } finally {
      setIsGeneratingReport(false);
    }
  };

  const criticalAlerts = overspendingAlerts.filter(a => a.consumption_rate >= 100 || a.overspending_amount);
  const warningAlerts = overspendingAlerts.filter(a => a.consumption_rate >= 90 && a.consumption_rate < 100);
  const watchAlerts = overspendingAlerts.filter(a => a.consumption_rate >= 70 && a.consumption_rate < 90);

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('ar-SA', {
      style: 'currency',
      currency: 'SAR',
      minimumFractionDigits: 2
    }).format(amount);
  };

  const getSeverityColor = (consumptionRate: number) => {
    if (consumptionRate >= 100) return 'text-rose-400 bg-rose-500/10 border-rose-500/50';
    if (consumptionRate >= 90) return 'text-amber-400 bg-amber-500/10 border-amber-500/50';
    if (consumptionRate >= 70) return 'text-blue-400 bg-blue-500/10 border-blue-500/50';
    return 'text-emerald-400 bg-emerald-500/10 border-emerald-500/50';
  };

  const getSeverityLabel = (consumptionRate: number) => {
    if (consumptionRate >= 100) return 'تجاوز';
    if (consumptionRate >= 90) return 'تحذير';
    if (consumptionRate >= 70) return 'مراقبة';
    return 'عادي';
  };

  return (
    <div className="min-h-screen bg-slate-950 p-6 md:p-8">
      <div className="max-w-7xl mx-auto space-y-6">
        
        {/* Breadcrumb */}
        <div className="flex items-center gap-2 text-sm">
          <Link href="/dashboard/admin-gateway" className="text-slate-400 hover:text-slate-300 transition-colors">
            البوابة الرئيسية
          </Link>
          <span className="text-slate-600">/</span>
          <Link href="/dashboard/admin-gateway/finance" className="text-slate-400 hover:text-slate-300 transition-colors">
            الإدارة المالية
          </Link>
          <span className="text-slate-600">/</span>
          <span className="text-slate-200">التقارير المالية</span>
        </div>

        {/* Header */}
        <div className="flex items-center justify-between bg-slate-900/50 p-6 rounded-2xl border border-slate-800">
          <div className="flex items-center gap-4">
            <div className="bg-cyan-600/20 p-4 rounded-xl border border-cyan-500/50">
              <BarChart3 className="w-8 h-8 text-cyan-400" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-slate-100">التقارير المالية</h1>
              <p className="text-slate-400 mt-1">تنبيهات تجاوز الميزانية والتقارير التحليلية</p>
            </div>
          </div>
          <div className="flex flex-col items-end gap-2">
            <button
              onClick={generateFullReport}
              disabled={loading || overspendingAlerts.length === 0 || isGeneratingReport}
              className="px-6 py-3 bg-cyan-600 hover:bg-cyan-500 text-white rounded-xl flex items-center gap-2 transition-colors disabled:bg-slate-700 disabled:text-slate-500 disabled:cursor-not-allowed"
            >
              <Download className="w-5 h-5" />
              <span>{isGeneratingReport ? 'جاري الإنشاء...' : 'تصدير التقرير'}</span>
            </button>
            {overspendingAlerts.length === 0 && !loading && (
              <span className="text-xs text-slate-500">لا توجد بيانات لإنشاء التقرير</span>
            )}
          </div>
        </div>

        {/* No Data Message */}
        {!loading && overspendingAlerts.length === 0 && (
          <div className="bg-amber-900/20 border border-amber-500/50 rounded-xl p-4 flex items-center gap-3">
            <AlertTriangle className="w-5 h-5 text-amber-400 flex-shrink-0" />
            <p className="text-amber-200 text-sm">
              لا توجد بيانات لإنشاء التقرير. يرجى التأكد من وجود ميزانيات ونفقات في النظام.
            </p>
          </div>
        )}

        {/* Summary Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">إجمالي التنبيهات</span>
              <AlertTriangle className="w-5 h-5 text-cyan-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{overspendingAlerts.length}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">حرجة</span>
              <AlertTriangle className="w-5 h-5 text-rose-400" />
            </div>
            <div className="text-2xl font-bold text-rose-400">{criticalAlerts.length}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">تحذيرات</span>
              <AlertTriangle className="w-5 h-5 text-amber-400" />
            </div>
            <div className="text-2xl font-bold text-amber-400">{warningAlerts.length}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">مراقبة</span>
              <AlertTriangle className="w-5 h-5 text-blue-400" />
            </div>
            <div className="text-2xl font-bold text-blue-400">{watchAlerts.length}</div>
          </div>
        </div>

        {/* Overspending Alerts */}
        <div className="bg-slate-900/50 rounded-xl border border-slate-800 overflow-hidden">
          <div className="p-6 border-b border-slate-800">
            <h2 className="text-xl font-bold text-slate-100 flex items-center gap-2">
              <AlertTriangle className="w-5 h-5 text-amber-400" />
              تنبيهات تجاوز الميزانية
            </h2>
            <p className="text-slate-400 text-sm mt-1">الميزانيات التي تجاوزت 70% من الاستهلاك</p>
          </div>
          
          <div className="overflow-x-auto">
            {loading ? (
              <div className="p-12 text-center text-slate-400">
                جاري التحميل...
              </div>
            ) : overspendingAlerts.length === 0 ? (
              <div className="p-12 text-center">
                <BarChart3 className="w-16 h-16 text-slate-600 mx-auto mb-4" />
                <p className="text-slate-400 text-lg">لا توجد تنبيهات</p>
                <p className="text-slate-500 text-sm mt-2">جميع الميزانيات ضمن الحدود الآمنة</p>
              </div>
            ) : (
              <table className="w-full">
                <thead className="bg-slate-800/50">
                  <tr>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">رمز الميزانية</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">اسم الميزانية</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">إجمالي الميزانية</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">المستهلك</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">المتبقي</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">نسبة الاستهلاك</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">مستوى التنبيه</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {overspendingAlerts.map((alert) => (
                    <tr key={alert.budget_id} className="hover:bg-slate-800/30 transition-colors">
                      <td className="px-6 py-4 text-sm text-slate-300 font-mono">{alert.budget_code}</td>
                      <td className="px-6 py-4 text-sm text-slate-200">{alert.budget_name}</td>
                      <td className="px-6 py-4 text-sm text-slate-200 font-medium">
                        {formatCurrency(alert.total_amount)}
                      </td>
                      <td className="px-6 py-4 text-sm text-rose-400">
                        {formatCurrency(alert.consumed_amount)}
                      </td>
                      <td className="px-6 py-4 text-sm">
                        <span className={alert.available_amount < 0 ? 'text-rose-400' : 'text-emerald-400'}>
                          {formatCurrency(Math.abs(alert.available_amount))}
                          {alert.available_amount < 0 && ' (تجاوز)'}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-sm">
                        <div className="flex items-center gap-2">
                          <div className="flex-1 bg-slate-700 rounded-full h-2 max-w-[120px]">
                            <div 
                              className={`h-2 rounded-full ${
                                alert.consumption_rate >= 100 ? 'bg-rose-500' :
                                alert.consumption_rate >= 90 ? 'bg-amber-500' :
                                alert.consumption_rate >= 70 ? 'bg-blue-500' :
                                'bg-emerald-500'
                              }`}
                              style={{ width: `${Math.min(alert.consumption_rate, 100)}%` }}
                            />
                          </div>
                          <span className="text-slate-300 text-xs font-medium min-w-[50px]">
                            {alert.consumption_rate.toFixed(1)}%
                          </span>
                        </div>
                      </td>
                      <td className="px-6 py-4">
                        <span className={`px-3 py-1 rounded-lg text-xs font-medium border ${getSeverityColor(alert.consumption_rate)}`}>
                          {getSeverityLabel(alert.consumption_rate)}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>

        {/* Additional Reports Section */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <button
            onClick={generateBudgetReport}
            disabled={isGeneratingReport}
            className="bg-slate-900/50 p-6 rounded-xl border border-slate-800 hover:border-cyan-500/50 transition-colors text-right disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <FileText className="w-8 h-8 text-cyan-400 mb-4" />
            <h3 className="text-lg font-bold text-slate-100 mb-2">تقرير الميزانيات الشامل</h3>
            <p className="text-slate-400 text-sm">عرض شامل لجميع الميزانيات والاستهلاك</p>
          </button>

          <button
            onClick={generateExpenseReport}
            disabled={isGeneratingReport}
            className="bg-slate-900/50 p-6 rounded-xl border border-slate-800 hover:border-cyan-500/50 transition-colors text-right disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <TrendingUp className="w-8 h-8 text-cyan-400 mb-4" />
            <h3 className="text-lg font-bold text-slate-100 mb-2">تحليل النفقات</h3>
            <p className="text-slate-400 text-sm">تحليل النفقات حسب الفئات والفترات</p>
          </button>

          <button
            onClick={generateFullReport}
            disabled={isGeneratingReport}
            className="bg-slate-900/50 p-6 rounded-xl border border-slate-800 hover:border-cyan-500/50 transition-colors text-right disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <BarChart3 className="w-8 h-8 text-cyan-400 mb-4" />
            <h3 className="text-lg font-bold text-slate-100 mb-2">التقرير السنوي</h3>
            <p className="text-slate-400 text-sm">ملخص الأداء المالي للسنة المالية</p>
          </button>
        </div>
      </div>
    </div>
  );
}
