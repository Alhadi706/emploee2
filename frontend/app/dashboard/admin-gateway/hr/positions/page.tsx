'use client';

import React, { useState, useEffect } from 'react';
import { Briefcase, Plus, Search, ChevronLeft } from 'lucide-react';
import Link from 'next/link';

interface Position {
  id: number;
  position_code?: string;
  title: string;
  title_ar?: string;
  department_id?: number;
  department?: { name: string; name_ar?: string };
  grade_id?: number;
  grade?: { name: string };
  description?: string;
  requirements?: string;
  responsibilities?: string;
  created_at?: string;
}

export default function PositionsPage() {
  const [positions, setPositions] = useState<Position[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [editPosition, setEditPosition] = useState<Position | null>(null);
  const [formData, setFormData] = useState({
    position_code: '',
    title: '',
    title_ar: '',
    department_id: '',
    grade_id: '',
    description: '',
    requirements: '',
    responsibilities: ''
  });

  useEffect(() => {
    fetchPositions();
  }, []);

  const fetchPositions = async () => {
    try {
      const response = await fetch('/api/v1/hr/positions');
      if (response.ok) {
        const data = await response.json();
        setPositions(data.positions || []);
      }
    } catch (error) {
      console.error('Error fetching positions:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const url = editPosition 
        ? `/api/v1/hr/positions/${editPosition.id}`
        : '/api/v1/hr/positions';
      
      const response = await fetch(url, {
        method: editPosition ? 'PUT' : 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData)
      });

      if (response.ok) {
        fetchPositions();
        setShowForm(false);
        resetForm();
      }
    } catch (error) {
      console.error('Error saving position:', error);
    }
  };

  const resetForm = () => {
    setFormData({
      position_code: '',
      title: '',
      title_ar: '',
      department_id: '',
      grade_id: '',
      description: '',
      requirements: '',
      responsibilities: ''
    });
    setEditPosition(null);
  };

  const handleEdit = (pos: Position) => {
    setEditPosition(pos);
    setFormData({
      position_code: pos.position_code || '',
      title: pos.title || '',
      title_ar: pos.title_ar || '',
      department_id: pos.department_id?.toString() || '',
      grade_id: pos.grade_id?.toString() || '',
      description: pos.description || '',
      requirements: pos.requirements || '',
      responsibilities: pos.responsibilities || ''
    });
    setShowForm(true);
  };

  const filteredPositions = positions.filter(pos =>
    pos.title?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    pos.title_ar?.includes(searchTerm) ||
    pos.position_code?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="min-h-screen bg-slate-950 p-6 md:p-8">
      <div className="max-w-7xl mx-auto space-y-6">
        
        {/* Breadcrumb */}
        <div className="flex items-center gap-2 text-sm text-slate-400">
          <Link href="/dashboard/admin-gateway" className="hover:text-slate-200 transition-colors">
            بوابة النظام
          </Link>
          <ChevronLeft className="w-4 h-4" />
          <Link href="/dashboard/admin-gateway/hr" className="hover:text-slate-200 transition-colors">
            الموارد البشرية
          </Link>
          <ChevronLeft className="w-4 h-4" />
          <span className="text-slate-200">الوظائف</span>
        </div>

        {/* Header */}
        <div className="flex items-center justify-between bg-slate-900/50 p-6 rounded-2xl border border-slate-800">
          <div className="flex items-center gap-4">
            <div className="bg-emerald-600/20 p-4 rounded-xl border border-emerald-500/50">
              <Briefcase className="w-8 h-8 text-emerald-400" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-slate-100">الوظائف والمسميات</h1>
              <p className="text-slate-400 mt-1">بطاقات الوصف الوظيفي والمتطلبات</p>
            </div>
          </div>
          <button 
            onClick={() => {
              resetForm();
              setShowForm(true);
            }}
            className="px-6 py-3 bg-emerald-600 hover:bg-emerald-500 text-white rounded-xl flex items-center gap-2 transition-colors"
          >
            <Plus className="w-5 h-5" />
            <span>وظيفة جديدة</span>
          </button>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">إجمالي الوظائف</span>
              <Briefcase className="w-5 h-5 text-emerald-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{positions.length}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">الإدارات المشمولة</span>
              <Briefcase className="w-5 h-5 text-blue-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">
              {new Set(positions.map(p => p.department_id)).size}
            </div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">الدرجات الوظيفية</span>
              <Briefcase className="w-5 h-5 text-violet-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">
              {new Set(positions.map(p => p.grade_id)).size}
            </div>
          </div>
        </div>

        {/* Search */}
        <div className="relative">
          <Search className="absolute right-4 top-1/2 transform -translate-y-1/2 w-5 h-5 text-slate-400" />
          <input
            type="text"
            placeholder="بحث بالمسمى أو الرمز..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full bg-slate-900/50 border border-slate-800 rounded-xl px-4 py-3 pr-12 text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-emerald-500"
          />
        </div>

        {/* Positions Table */}
        <div className="bg-slate-900/50 rounded-xl border border-slate-800 overflow-hidden">
          <div className="overflow-x-auto">
            {loading ? (
              <div className="p-12 text-center text-slate-400">جاري التحميل...</div>
            ) : filteredPositions.length === 0 ? (
              <div className="p-12 text-center">
                <Briefcase className="w-16 h-16 text-slate-600 mx-auto mb-4" />
                <p className="text-slate-400 text-lg">
                  {searchTerm ? 'لا توجد نتائج' : 'لا توجد وظائف بعد'}
                </p>
              </div>
            ) : (
              <table className="w-full">
                <thead className="bg-slate-800/50">
                  <tr>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">رمز الوظيفة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">المسمى</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الإدارة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الدرجة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الوصف</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">تاريخ الإنشاء</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">إجراءات</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {filteredPositions.map((position) => (
                    <tr key={position.id} className="hover:bg-slate-800/30 transition-colors">
                      <td className="px-6 py-4 text-sm text-slate-300 font-mono">
                        {position.position_code || position.id}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-200">
                        {position.title_ar || position.title}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-400">
                        {position.department?.name_ar || position.department?.name || '-'}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-400">
                        {position.grade?.name || '-'}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-400 max-w-xs truncate">
                        {position.description || '-'}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-400">
                        {position.created_at 
                          ? new Date(position.created_at).toLocaleDateString('ar-SA')
                          : '-'
                        }
                      </td>
                      <td className="px-6 py-4">
                        <button
                          onClick={() => handleEdit(position)}
                          className="px-3 py-1 bg-emerald-600/20 text-emerald-400 rounded-lg text-xs hover:bg-emerald-600/30 transition-colors"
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

      {/* Form Modal */}
      {showForm && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-slate-900 rounded-2xl border border-slate-800 max-w-3xl w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-slate-800">
              <h2 className="text-2xl font-bold text-slate-100">
                {editPosition ? 'تعديل وظيفة' : 'وظيفة جديدة'}
              </h2>
            </div>
            
            <form onSubmit={handleSubmit} className="p-6 space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">رمز الوظيفة</label>
                  <input
                    type="text"
                    value={formData.position_code}
                    onChange={(e) => setFormData({...formData, position_code: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    placeholder="POS-001"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الدرجة الوظيفية</label>
                  <input
                    type="number"
                    value={formData.grade_id}
                    onChange={(e) => setFormData({...formData, grade_id: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">المسمى (EN) *</label>
                  <input
                    type="text"
                    required
                    value={formData.title}
                    onChange={(e) => setFormData({...formData, title: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">المسمى (AR)</label>
                  <input
                    type="text"
                    value={formData.title_ar}
                    onChange={(e) => setFormData({...formData, title_ar: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">الوصف الوظيفي</label>
                <textarea
                  value={formData.description}
                  onChange={(e) => setFormData({...formData, description: e.target.value})}
                  className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  rows={3}
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">المتطلبات والمؤهلات</label>
                <textarea
                  value={formData.requirements}
                  onChange={(e) => setFormData({...formData, requirements: e.target.value})}
                  className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  rows={3}
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">المسؤوليات</label>
                <textarea
                  value={formData.responsibilities}
                  onChange={(e) => setFormData({...formData, responsibilities: e.target.value})}
                  className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  rows={3}
                />
              </div>

              <div className="flex gap-3 pt-4">
                <button
                  type="submit"
                  className="flex-1 px-6 py-3 bg-emerald-600 hover:bg-emerald-500 text-white rounded-xl font-medium transition-colors"
                >
                  {editPosition ? 'حفظ التعديلات' : 'إضافة وظيفة'}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setShowForm(false);
                    resetForm();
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
