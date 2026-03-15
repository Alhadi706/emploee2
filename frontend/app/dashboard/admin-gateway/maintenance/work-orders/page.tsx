'use client';

import React, { useState, useEffect } from 'react';
import { Wrench, Plus, Search, Filter, AlertCircle, ChevronLeft, User } from 'lucide-react';
import Link from 'next/link';
import { linkWorkOrderSpatial } from '@/lib/erpSpatialService';

interface WorkOrder {
  id: number;
  wo_number?: string;
  title: string;
  description?: string;
  asset_id?: number;
  asset_name?: string;
  priority: string;
  status: string;
  wo_type: string;
  requested_by?: string;
  assigned_to?: string;
  created_date: string;
  scheduled_date?: string;
  completed_date?: string;
  estimated_cost?: number;
  actual_cost?: number;
}

export default function WorkOrdersPage() {
  const [workOrders, setWorkOrders] = useState<WorkOrder[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [editWorkOrder, setEditWorkOrder] = useState<WorkOrder | null>(null);
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    asset_name: '',
    asset_id: '', // معرف الأصل للربط المكاني
    priority: 'normal',
    wo_type: 'corrective',
    requested_by: '',
    assigned_to: '',
    scheduled_date: '',
    estimated_cost: ''
  });

  useEffect(() => {
    fetchWorkOrders();
  }, []);

  const fetchWorkOrders = async () => {
    try {
      const response = await fetch('/api/v1/workspace/work-orders');
      if (response.ok) {
        const data = await response.json();
        setWorkOrders(data.work_orders || []);
      }
    } catch (error) {
      console.error('Error fetching work orders:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const url = editWorkOrder 
        ? `/api/v1/workspace/work-orders/${editWorkOrder.id}`
        : '/api/v1/workspace/work-orders';
      const method = editWorkOrder ? 'PUT' : 'POST';
      
      const response = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData)
      });
      
      if (response.ok) {
        const savedWorkOrder = await response.json();
        
        // ربط أمر العمل بالأصل مكانياً
        if (formData.asset_id) {
          try {
            await linkWorkOrderSpatial({
              work_order_id: savedWorkOrder.work_order?.id || savedWorkOrder.id,
              asset_id: parseInt(formData.asset_id),
              work_order_type: formData.wo_type,
              priority: formData.priority,
              status: 'pending'
            });
            console.log('✅ تم ربط أمر العمل مع نظام GIS');
          } catch (spatialError) {
            console.error('⚠️ فشل الربط المكاني:', spatialError);
          }
        }
        
        fetchWorkOrders();
        setShowForm(false);
        setEditWorkOrder(null);
        setFormData({
          title: '',
          description: '',
          asset_name: '',
          asset_id: '',
          priority: 'normal',
          wo_type: 'corrective',
          requested_by: '',
          assigned_to: '',
          scheduled_date: '',
          estimated_cost: ''
        });
      }
    } catch (error) {
      console.error('Error saving work order:', error);
    }
  };

  const handleEdit = (wo: WorkOrder) => {
    setEditWorkOrder(wo);
    setFormData({
      title: wo.title,
      description: wo.description || '',
      asset_name: wo.asset_name || '',
      asset_id: wo.asset_id?.toString() || '',
      priority: wo.priority,
      wo_type: wo.wo_type,
      requested_by: wo.requested_by || '',
      assigned_to: wo.assigned_to || '',
      scheduled_date: wo.scheduled_date || '',
      estimated_cost: wo.estimated_cost?.toString() || ''
    });
    setShowForm(true);
  };

  const getStatusColor = (status: string) => {
    switch (status?.toLowerCase()) {
      case 'pending': return 'text-amber-400 bg-amber-500/10';
      case 'in_progress': return 'text-blue-400 bg-blue-500/10';
      case 'on_hold': return 'text-orange-400 bg-orange-500/10';
      case 'completed': return 'text-emerald-400 bg-emerald-500/10';
      case 'cancelled': return 'text-rose-400 bg-rose-500/10';
      default: return 'text-slate-400 bg-slate-500/10';
    }
  };

  const getPriorityColor = (priority: string) => {
    switch (priority?.toLowerCase()) {
      case 'critical': return 'text-rose-400 bg-rose-500/10';
      case 'high': return 'text-orange-400 bg-orange-500/10';
      case 'normal': return 'text-blue-400 bg-blue-500/10';
      case 'low': return 'text-slate-400 bg-slate-500/10';
      default: return 'text-slate-400 bg-slate-500/10';
    }
  };

  const getTypeColor = (type: string) => {
    switch (type?.toLowerCase()) {
      case 'corrective': return 'text-rose-400 bg-rose-500/10';
      case 'preventive': return 'text-emerald-400 bg-emerald-500/10';
      case 'predictive': return 'text-violet-400 bg-violet-500/10';
      case 'emergency': return 'text-red-400 bg-red-500/10';
      default: return 'text-slate-400 bg-slate-500/10';
    }
  };

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('ar-SA', {
      style: 'currency',
      currency: 'SAR',
      minimumFractionDigits: 0
    }).format(value);
  };

  const filteredWorkOrders = workOrders.filter(wo =>
    wo.title?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    wo.wo_number?.includes(searchTerm) ||
    wo.asset_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    wo.assigned_to?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const pendingCount = workOrders.filter(w => w.status === 'pending').length;
  const inProgressCount = workOrders.filter(w => w.status === 'in_progress').length;
  const completedCount = workOrders.filter(w => w.status === 'completed').length;
  const criticalCount = workOrders.filter(w => w.priority === 'critical' || w.priority === 'high').length;

  return (
    <div className="min-h-screen bg-slate-950 p-6 md:p-8">
      <div className="max-w-7xl mx-auto space-y-6">
        
        <div className="flex items-center gap-2 text-sm text-slate-400">
          <Link href="/dashboard/admin-gateway">بوابة النظام</Link>
          <ChevronLeft className="w-4 h-4" />
          <Link href="/dashboard/admin-gateway/maintenance">الصيانة</Link>
          <ChevronLeft className="w-4 h-4" />
          <span className="text-slate-200">أوامر العمل</span>
        </div>

        <div className="flex items-center justify-between bg-slate-900/50 p-6 rounded-2xl border border-slate-800">
          <div className="flex items-center gap-4">
            <div className="bg-blue-600/20 p-4 rounded-xl border border-blue-500/50">
              <Wrench className="w-8 h-8 text-blue-400" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-slate-100">أوامر العمل</h1>
              <p className="text-slate-400 mt-1">إدارة طلبات ومهام الصيانة</p>
            </div>
          </div>
          <button 
            onClick={() => setShowForm(true)}
            className="px-6 py-3 bg-blue-600 hover:bg-blue-500 text-white rounded-xl flex items-center gap-2 transition-colors"
          >
            <Plus className="w-5 h-5" />
            <span>أمر عمل جديد</span>
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">معلق</span>
              <Wrench className="w-5 h-5 text-amber-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{pendingCount}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">قيد التنفيذ</span>
              <Wrench className="w-5 h-5 text-blue-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{inProgressCount}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">مكتمل</span>
              <Wrench className="w-5 h-5 text-emerald-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{completedCount}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">عالي/حرج</span>
              <AlertCircle className="w-5 h-5 text-rose-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{criticalCount}</div>
          </div>
        </div>

        <div className="flex gap-4">
          <div className="relative flex-1">
            <Search className="absolute right-4 top-1/2 transform -translate-y-1/2 w-5 h-5 text-slate-400" />
            <input
              type="text"
              placeholder="بحث بالعنوان، الرقم، أو الأصل..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full bg-slate-900/50 border border-slate-800 rounded-xl px-4 py-3 pr-12 text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <button className="px-6 py-3 bg-slate-900/50 border border-slate-800 rounded-xl text-slate-300 hover:bg-slate-800/50 flex items-center gap-2">
            <Filter className="w-5 h-5" />
            <span>تصفية</span>
          </button>
        </div>

        <div className="bg-slate-900/50 rounded-xl border border-slate-800 overflow-hidden">
          <div className="overflow-x-auto">
            {loading ? (
              <div className="p-12 text-center text-slate-400">جاري التحميل...</div>
            ) : filteredWorkOrders.length === 0 ? (
              <div className="p-12 text-center">
                <Wrench className="w-16 h-16 text-slate-600 mx-auto mb-4" />
                <p className="text-slate-400 text-lg">
                  {searchTerm ? 'لا توجد نتائج' : 'لا توجد أوامر عمل بعد'}
                </p>
              </div>
            ) : (
              <table className="w-full">
                <thead className="bg-slate-800/50">
                  <tr>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">رقم الأمر</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">العنوان</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الأصل</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">النوع</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الأولوية</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الحالة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">المكلف</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الموعد</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">التكلفة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">إجراءات</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {filteredWorkOrders.map((wo) => (
                    <tr key={wo.id} className="hover:bg-slate-800/30 transition-colors">
                      <td className="px-6 py-4 text-sm text-slate-300 font-mono">
                        {wo.wo_number || `WO-${wo.id}`}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-200 font-medium max-w-xs truncate">
                        {wo.title}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-400">
                        {wo.asset_name || '-'}
                      </td>
                      <td className="px-6 py-4">
                        <span className={`px-3 py-1 rounded-full text-xs font-medium ${getTypeColor(wo.wo_type)}`}>
                          {wo.wo_type}
                        </span>
                      </td>
                      <td className="px-6 py-4">
                        <span className={`px-3 py-1 rounded-full text-xs font-medium ${getPriorityColor(wo.priority)}`}>
                          {wo.priority}
                        </span>
                      </td>
                      <td className="px-6 py-4">
                        <span className={`px-3 py-1 rounded-full text-xs font-medium ${getStatusColor(wo.status)}`}>
                          {wo.status}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-400">
                        {wo.assigned_to ? (
                          <div className="flex items-center gap-1">
                            <User className="w-3 h-3" />
                            {wo.assigned_to}
                          </div>
                        ) : '-'}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-400">
                        {wo.scheduled_date 
                          ? new Date(wo.scheduled_date).toLocaleDateString('ar-SA')
                          : '-'}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-300">
                        {wo.actual_cost || wo.estimated_cost 
                          ? formatCurrency(wo.actual_cost || wo.estimated_cost || 0)
                          : '-'}
                      </td>
                      <td className="px-6 py-4">
                        <button 
                          onClick={() => handleEdit(wo)}
                          className="px-3 py-1 bg-blue-600/20 text-blue-400 rounded-lg text-xs hover:bg-blue-600/30 transition-colors"
                        >
                          تعديل
                        </button>
                      </td>
                    </tr>
                  ))}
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
              <h2 className="text-2xl font-bold text-slate-100">
                {editWorkOrder ? 'تعديل أمر العمل' : 'أمر عمل جديد'}
              </h2>
            </div>
            
            <form onSubmit={handleSubmit} className="p-6 space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">العنوان *</label>
                <input
                  type="text"
                  required
                  value={formData.title}
                  onChange={(e) => setFormData({...formData, title: e.target.value})}
                  className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  placeholder="إصلاح، صيانة، فحص..."
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">الوصف</label>
                <textarea
                  value={formData.description}
                  onChange={(e) => setFormData({...formData, description: e.target.value})}
                  className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  rows={3}
                  placeholder="تفاصيل المهمة..."
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">اسم الأصل</label>
                  <input
                    type="text"
                    value={formData.asset_name}
                    onChange={(e) => setFormData({...formData, asset_name: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    placeholder="اسم الأصل المرتبط"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">معرف الأصل (ID)</label>
                  <input
                    type="number"
                    value={formData.asset_id}
                    onChange={(e) => setFormData({...formData, asset_id: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    placeholder="معرف الأصل للربط المكاني"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">نوع الصيانة</label>
                  <select
                    value={formData.wo_type}
                    onChange={(e) => setFormData({...formData, wo_type: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  >
                    <option value="corrective">تصحيحية</option>
                    <option value="preventive">وقائية</option>
                    <option value="predictive">تنبؤية</option>
                    <option value="emergency">طارئة</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الأولوية</label>
                  <select
                    value={formData.priority}
                    onChange={(e) => setFormData({...formData, priority: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  >
                    <option value="low">منخفض</option>
                    <option value="normal">عادي</option>
                    <option value="high">عالي</option>
                    <option value="critical">حرج</option>
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">المطلوب بواسطة</label>
                  <input
                    type="text"
                    value={formData.requested_by}
                    onChange={(e) => setFormData({...formData, requested_by: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">المكلف</label>
                  <input
                    type="text"
                    value={formData.assigned_to}
                    onChange={(e) => setFormData({...formData, assigned_to: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الموعد المجدول</label>
                  <input
                    type="date"
                    value={formData.scheduled_date}
                    onChange={(e) => setFormData({...formData, scheduled_date: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">التكلفة المتوقعة (ريال)</label>
                  <input
                    type="number"
                    value={formData.estimated_cost}
                    onChange={(e) => setFormData({...formData, estimated_cost: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    min="0"
                    step="0.01"
                  />
                </div>
              </div>

              <div className="flex gap-3 pt-4">
                <button
                  type="submit"
                  className="flex-1 px-6 py-3 bg-blue-600 hover:bg-blue-500 text-white rounded-xl font-medium transition-colors"
                >
                  {editWorkOrder ? 'تحديث' : 'إنشاء'}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setShowForm(false);
                    setEditWorkOrder(null);
                  }}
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
