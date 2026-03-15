'use client';

import React, { useState, useEffect } from 'react';
import { Calendar, Plus, Search, Clock, CheckCircle, ChevronLeft, AlertCircle } from 'lucide-react';
import Link from 'next/link';

interface PreventiveMaintenance {
  id: number;
  schedule_name: string;
  asset_id?: number;
  asset_name?: string;
  frequency: string;
  frequency_value?: number;
  frequency_unit?: string;
  last_performed?: string;
  next_due: string;
  estimated_duration?: number;
  assigned_team?: string;
  checklist?: string[];
  status: string;
  recurring: boolean;
}

export default function PreventiveMaintenancePage() {
  const [schedules, setSchedules] = useState<PreventiveMaintenance[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState({
    schedule_name: '',
    asset_name: '',
    frequency: 'monthly',
    frequency_value: '1',
    frequency_unit: 'month',
    next_due: '',
    estimated_duration: '',
    assigned_team: '',
    recurring: true
  });

  useEffect(() => {
    fetchSchedules();
  }, []);

  const fetchSchedules = async () => {
    try {
      const response = await fetch('/api/v1/maintenance/schedules');
      if (response.ok) {
        const data = await response.json();
        setSchedules(data.schedules || []);
      }
    } catch (error) {
      console.error('Error fetching schedules:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const response = await fetch('/api/v1/maintenance/schedules', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData)
      });
      
      if (response.ok) {
        fetchSchedules();
        setShowForm(false);
        setFormData({
          schedule_name: '',
          asset_name: '',
          frequency: 'monthly',
          frequency_value: '1',
          frequency_unit: 'month',
          next_due: '',
          estimated_duration: '',
          assigned_team: '',
          recurring: true
        });
      }
    } catch (error) {
      console.error('Error creating schedule:', error);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status?.toLowerCase()) {
      case 'due': return 'text-rose-400 bg-rose-500/10';
      case 'upcoming': return 'text-amber-400 bg-amber-500/10';
      case 'completed': return 'text-emerald-400 bg-emerald-500/10';
      case 'overdue': return 'text-red-400 bg-red-500/10';
      case 'scheduled': return 'text-blue-400 bg-blue-500/10';
      default: return 'text-slate-400 bg-slate-500/10';
    }
  };

  const getFrequencyBadge = (schedule: PreventiveMaintenance) => {
    if (schedule.frequency_value && schedule.frequency_unit) {
      return `كل ${schedule.frequency_value} ${schedule.frequency_unit}`;
    }
    return schedule.frequency;
  };

  const getDaysUntilDue = (dueDate: string) => {
    const due = new Date(dueDate);
    const today = new Date();
    const diffTime = due.getTime() - today.getTime();
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
    return diffDays;
  };

  const getStatusFromDueDate = (dueDate: string) => {
    const days = getDaysUntilDue(dueDate);
    if (days < 0) return { status: 'overdue', color: 'text-red-400' };
    if (days === 0) return { status: 'due', color: 'text-rose-400' };
    if (days <= 7) return { status: 'upcoming', color: 'text-amber-400' };
    return { status: 'scheduled', color: 'text-blue-400' };
  };

  const filteredSchedules = schedules.filter(schedule =>
    schedule.schedule_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    schedule.asset_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    schedule.assigned_team?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const dueCount = schedules.filter(s => {
    const days = getDaysUntilDue(s.next_due);
    return days <= 0;
  }).length;

  const upcomingCount = schedules.filter(s => {
    const days = getDaysUntilDue(s.next_due);
    return days > 0 && days <= 7;
  }).length;

  const completedThisMonth = schedules.filter(s => {
    if (!s.last_performed) return false;
    const lastDate = new Date(s.last_performed);
    const now = new Date();
    return lastDate.getMonth() === now.getMonth() && lastDate.getFullYear() === now.getFullYear();
  }).length;

  return (
    <div className="min-h-screen bg-slate-950 p-6 md:p-8">
      <div className="max-w-7xl mx-auto space-y-6">
        
        <div className="flex items-center gap-2 text-sm text-slate-400">
          <Link href="/dashboard/admin-gateway">بوابة النظام</Link>
          <ChevronLeft className="w-4 h-4" />
          <Link href="/dashboard/admin-gateway/maintenance">الصيانة</Link>
          <ChevronLeft className="w-4 h-4" />
          <span className="text-slate-200">الصيانة الوقائية</span>
        </div>

        <div className="flex items-center justify-between bg-slate-900/50 p-6 rounded-2xl border border-slate-800">
          <div className="flex items-center gap-4">
            <div className="bg-emerald-600/20 p-4 rounded-xl border border-emerald-500/50">
              <Calendar className="w-8 h-8 text-emerald-400" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-slate-100">الصيانة الوقائية</h1>
              <p className="text-slate-400 mt-1">جدولة وإدارة الصيانة الدورية</p>
            </div>
          </div>
          <button 
            onClick={() => setShowForm(true)}
            className="px-6 py-3 bg-emerald-600 hover:bg-emerald-500 text-white rounded-xl flex items-center gap-2 transition-colors"
          >
            <Plus className="w-5 h-5" />
            <span>جدول جديد</span>
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">إجمالي الجداول</span>
              <Calendar className="w-5 h-5 text-emerald-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{schedules.length}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">مستحق</span>
              <AlertCircle className="w-5 h-5 text-rose-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{dueCount}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">قريب (7 أيام)</span>
              <Clock className="w-5 h-5 text-amber-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{upcomingCount}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">مكتمل هذا الشهر</span>
              <CheckCircle className="w-5 h-5 text-emerald-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{completedThisMonth}</div>
          </div>
        </div>

        <div className="relative">
          <Search className="absolute right-4 top-1/2 transform -translate-y-1/2 w-5 h-5 text-slate-400" />
          <input
            type="text"
            placeholder="بحث بالاسم، الأصل، أو الفريق..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full bg-slate-900/50 border border-slate-800 rounded-xl px-4 py-3 pr-12 text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-emerald-500"
          />
        </div>

        <div className="bg-slate-900/50 rounded-xl border border-slate-800 overflow-hidden">
          <div className="overflow-x-auto">
            {loading ? (
              <div className="p-12 text-center text-slate-400">جاري التحميل...</div>
            ) : filteredSchedules.length === 0 ? (
              <div className="p-12 text-center">
                <Calendar className="w-16 h-16 text-slate-600 mx-auto mb-4" />
                <p className="text-slate-400 text-lg">
                  {searchTerm ? 'لا توجد نتائج' : 'لا توجد جداول صيانة وقائية'}
                </p>
              </div>
            ) : (
              <table className="w-full">
                <thead className="bg-slate-800/50">
                  <tr>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">اسم الجدول</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الأصل</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">التكرار</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">آخر تنفيذ</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الموعد القادم</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">المدة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الفريق</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الحالة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">إجراءات</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {filteredSchedules.map((schedule) => {
                    const statusInfo = getStatusFromDueDate(schedule.next_due);
                    const daysUntil = getDaysUntilDue(schedule.next_due);
                    
                    return (
                      <tr key={schedule.id} className="hover:bg-slate-800/30 transition-colors">
                        <td className="px-6 py-4 text-sm text-slate-200 font-medium">
                          {schedule.schedule_name}
                        </td>
                        <td className="px-6 py-4 text-sm text-slate-400">
                          {schedule.asset_name || '-'}
                        </td>
                        <td className="px-6 py-4">
                          <span className="px-3 py-1 rounded-full text-xs font-medium text-violet-400 bg-violet-500/10">
                            {getFrequencyBadge(schedule)}
                          </span>
                        </td>
                        <td className="px-6 py-4 text-sm text-slate-400">
                          {schedule.last_performed 
                            ? new Date(schedule.last_performed).toLocaleDateString('ar-SA')
                            : 'لم يتم بعد'}
                        </td>
                        <td className="px-6 py-4">
                          <div className="flex items-center gap-2">
                            <span className="text-sm text-slate-300">
                              {new Date(schedule.next_due).toLocaleDateString('ar-SA')}
                            </span>
                            <span className={`text-xs ${statusInfo.color}`}>
                              ({daysUntil > 0 ? `بعد ${daysUntil} يوم` : daysUntil === 0 ? 'اليوم' : `متأخر ${Math.abs(daysUntil)} يوم`})
                            </span>
                          </div>
                        </td>
                        <td className="px-6 py-4 text-sm text-slate-400">
                          {schedule.estimated_duration 
                            ? `${schedule.estimated_duration} ساعة`
                            : '-'}
                        </td>
                        <td className="px-6 py-4 text-sm text-slate-400">
                          {schedule.assigned_team || '-'}
                        </td>
                        <td className="px-6 py-4">
                          <span className={`px-3 py-1 rounded-full text-xs font-medium ${getStatusColor(statusInfo.status)}`}>
                            {statusInfo.status}
                          </span>
                        </td>
                        <td className="px-6 py-4">
                          <button className="px-3 py-1 bg-emerald-600/20 text-emerald-400 rounded-lg text-xs hover:bg-emerald-600/30 transition-colors">
                            تنفيذ
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            )}
          </div>
        </div>
      </div>

      {showForm && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-slate-900 rounded-2xl border border-slate-800 max-w-3xl w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-slate-800">
              <h2 className="text-2xl font-bold text-slate-100">جدول صيانة وقائية جديد</h2>
            </div>
            
            <form onSubmit={handleSubmit} className="p-6 space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">اسم الجدول *</label>
                  <input
                    type="text"
                    required
                    value={formData.schedule_name}
                    onChange={(e) => setFormData({...formData, schedule_name: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    placeholder="فحص شهري، صيانة ربع سنوية..."
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الأصل</label>
                  <input
                    type="text"
                    value={formData.asset_name}
                    onChange={(e) => setFormData({...formData, asset_name: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">نوع التكرار</label>
                  <select
                    value={formData.frequency}
                    onChange={(e) => setFormData({...formData, frequency: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  >
                    <option value="daily">يومي</option>
                    <option value="weekly">أسبوعي</option>
                    <option value="monthly">شهري</option>
                    <option value="quarterly">ربع سنوي</option>
                    <option value="yearly">سنوي</option>
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">كل (عدد)</label>
                  <input
                    type="number"
                    value={formData.frequency_value}
                    onChange={(e) => setFormData({...formData, frequency_value: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    min="1"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الوحدة</label>
                  <select
                    value={formData.frequency_unit}
                    onChange={(e) => setFormData({...formData, frequency_unit: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  >
                    <option value="day">يوم</option>
                    <option value="week">أسبوع</option>
                    <option value="month">شهر</option>
                    <option value="year">سنة</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الموعد القادم *</label>
                  <input
                    type="date"
                    required
                    value={formData.next_due}
                    onChange={(e) => setFormData({...formData, next_due: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">المدة المتوقعة (ساعات)</label>
                  <input
                    type="number"
                    value={formData.estimated_duration}
                    onChange={(e) => setFormData({...formData, estimated_duration: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    min="0"
                    step="0.5"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">الفريق المكلف</label>
                <input
                  type="text"
                  value={formData.assigned_team}
                  onChange={(e) => setFormData({...formData, assigned_team: e.target.value})}
                  className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                />
              </div>

              <div className="flex items-center gap-2">
                <input
                  type="checkbox"
                  id="recurring"
                  checked={formData.recurring}
                  onChange={(e) => setFormData({...formData, recurring: e.target.checked})}
                  className="w-4 h-4 text-emerald-600 bg-slate-800 border-slate-700 rounded focus:ring-emerald-500"
                />
                <label htmlFor="recurring" className="text-sm text-slate-300">
                  جدول متكرر (يتم إنشاء مواعيد تلقائياً)
                </label>
              </div>

              <div className="flex gap-3 pt-4">
                <button
                  type="submit"
                  className="flex-1 px-6 py-3 bg-emerald-600 hover:bg-emerald-500 text-white rounded-xl font-medium transition-colors"
                >
                  إنشاء الجدول
                </button>
                <button
                  type="button"
                  onClick={() => setShowForm(false)}
                  className="px-6 py-3 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl font-medium transition-colors"
                >
                  إلغاء
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
