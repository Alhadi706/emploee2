'use client';

import React, { useState, useEffect } from 'react';
import { Award, Plus, Search, ChevronLeft } from 'lucide-react';
import Link from 'next/link';

interface Grade {
  id: number;
  grade_code?: string;
  name: string;
  level?: number;
  min_salary?: number;
  max_salary?: number;
  description?: string;
  created_at?: string;
}

export default function GradesPage() {
  const [grades, setGrades] = useState<Grade[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [editGrade, setEditGrade] = useState<Grade | null>(null);
  const [formData, setFormData] = useState({
    grade_code: '',
    name: '',
    level: '',
    min_salary: '',
    max_salary: '',
    description: ''
  });

  useEffect(() => {
    fetchGrades();
  }, []);

  const fetchGrades = async () => {
    try {
      const response = await fetch('/api/v1/hr/grades');
      if (response.ok) {
        const data = await response.json();
        setGrades(data.grades || []);
      }
    } catch (error) {
      console.error('Error fetching grades:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const url = editGrade 
        ? `/api/v1/hr/grades/${editGrade.id}`
        : '/api/v1/hr/grades';
      
      const response = await fetch(url, {
        method: editGrade ? 'PUT' : 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData)
      });

      if (response.ok) {
        fetchGrades();
        setShowForm(false);
        resetForm();
      }
    } catch (error) {
      console.error('Error saving grade:', error);
    }
  };

  const resetForm = () => {
    setFormData({
      grade_code: '',
      name: '',
      level: '',
      min_salary: '',
      max_salary: '',
      description: ''
    });
    setEditGrade(null);
  };

  const handleEdit = (grade: Grade) => {
    setEditGrade(grade);
    setFormData({
      grade_code: grade.grade_code || '',
      name: grade.name || '',
      level: grade.level?.toString() || '',
      min_salary: grade.min_salary?.toString() || '',
      max_salary: grade.max_salary?.toString() || '',
      description: grade.description || ''
    });
    setShowForm(true);
  };

  const formatCurrency = (amount?: number) => {
    if (!amount) return '-';
    return new Intl.NumberFormat('ar-SA', {
      style: 'currency',
      currency: 'SAR',
      notation: 'compact'
    }).format(amount);
  };

  const filteredGrades = grades.filter(grade =>
    grade.name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    grade.grade_code?.toLowerCase().includes(searchTerm.toLowerCase())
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
          <span className="text-slate-200">الدرجات الوظيفية</span>
        </div>

        {/* Header */}
        <div className="flex items-center justify-between bg-slate-900/50 p-6 rounded-2xl border border-slate-800">
          <div className="flex items-center gap-4">
            <div className="bg-amber-600/20 p-4 rounded-xl border border-amber-500/50">
              <Award className="w-8 h-8 text-amber-400" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-slate-100">الدرجات الوظيفية</h1>
              <p className="text-slate-400 mt-1">السلم الوظيفي ونطاقات الرواتب</p>
            </div>
          </div>
          <button 
            onClick={() => {
              resetForm();
              setShowForm(true);
            }}
            className="px-6 py-3 bg-amber-600 hover:bg-amber-500 text-white rounded-xl flex items-center gap-2 transition-colors"
          >
            <Plus className="w-5 h-5" />
            <span>درجة جديدة</span>
          </button>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">إجمالي الدرجات</span>
              <Award className="w-5 h-5 text-amber-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{grades.length}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">أعلى مستوى</span>
              <Award className="w-5 h-5 text-emerald-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">
              {Math.max(...grades.map(g => g.level || 0))}
            </div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">متوسط الراتب الأدنى</span>
              <Award className="w-5 h-5 text-blue-400" />
            </div>
            <div className="text-lg font-bold text-slate-100">
              {formatCurrency(
                grades.reduce((sum, g) => sum + (g.min_salary || 0), 0) / (grades.length || 1)
              )}
            </div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">متوسط الراتب الأعلى</span>
              <Award className="w-5 h-5 text-violet-400" />
            </div>
            <div className="text-lg font-bold text-slate-100">
              {formatCurrency(
                grades.reduce((sum, g) => sum + (g.max_salary || 0), 0) / (grades.length || 1)
              )}
            </div>
          </div>
        </div>

        {/* Search */}
        <div className="relative">
          <Search className="absolute right-4 top-1/2 transform -translate-y-1/2 w-5 h-5 text-slate-400" />
          <input
            type="text"
            placeholder="بحث بالاسم أو الرمز..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full bg-slate-900/50 border border-slate-800 rounded-xl px-4 py-3 pr-12 text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-amber-500"
          />
        </div>

        {/* Grades Table */}
        <div className="bg-slate-900/50 rounded-xl border border-slate-800 overflow-hidden">
          <div className="overflow-x-auto">
            {loading ? (
              <div className="p-12 text-center text-slate-400">جاري التحميل...</div>
            ) : filteredGrades.length === 0 ? (
              <div className="p-12 text-center">
                <Award className="w-16 h-16 text-slate-600 mx-auto mb-4" />
                <p className="text-slate-400 text-lg">
                  {searchTerm ? 'لا توجد نتائج' : 'لا توجد درجات بعد'}
                </p>
              </div>
            ) : (
              <table className="w-full">
                <thead className="bg-slate-800/50">
                  <tr>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">رمز الدرجة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الاسم</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">المستوى</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الراتب الأدنى</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الراتب الأعلى</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">النطاق</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الوصف</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">إجراءات</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {filteredGrades.map((grade) => (
                    <tr key={grade.id} className="hover:bg-slate-800/30 transition-colors">
                      <td className="px-6 py-4 text-sm text-slate-300 font-mono">
                        {grade.grade_code || grade.id}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-200">
                        {grade.name}
                      </td>
                      <td className="px-6 py-4 text-sm">
                        <span className="px-3 py-1 rounded-full text-xs font-medium bg-amber-500/10 text-amber-400">
                          Level {grade.level || 0}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-300">
                        {formatCurrency(grade.min_salary)}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-300">
                        {formatCurrency(grade.max_salary)}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-400">
                        {grade.min_salary && grade.max_salary 
                          ? formatCurrency(grade.max_salary - grade.min_salary)
                          : '-'
                        }
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-400 max-w-xs truncate">
                        {grade.description || '-'}
                      </td>
                      <td className="px-6 py-4">
                        <button
                          onClick={() => handleEdit(grade)}
                          className="px-3 py-1 bg-amber-600/20 text-amber-400 rounded-lg text-xs hover:bg-amber-600/30 transition-colors"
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
          <div className="bg-slate-900 rounded-2xl border border-slate-800 max-w-2xl w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-slate-800">
              <h2 className="text-2xl font-bold text-slate-100">
                {editGrade ? 'تعديل درجة' : 'درجة جديدة'}
              </h2>
            </div>
            
            <form onSubmit={handleSubmit} className="p-6 space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">رمز الدرجة</label>
                  <input
                    type="text"
                    value={formData.grade_code}
                    onChange={(e) => setFormData({...formData, grade_code: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    placeholder="GRADE-001"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">المستوى *</label>
                  <input
                    type="number"
                    required
                    value={formData.level}
                    onChange={(e) => setFormData({...formData, level: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">الاسم *</label>
                <input
                  type="text"
                  required
                  value={formData.name}
                  onChange={(e) => setFormData({...formData, name: e.target.value})}
                  className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الراتب الأدنى</label>
                  <input
                    type="number"
                    value={formData.min_salary}
                    onChange={(e) => setFormData({...formData, min_salary: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    placeholder="5000"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الراتب الأعلى</label>
                  <input
                    type="number"
                    value={formData.max_salary}
                    onChange={(e) => setFormData({...formData, max_salary: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    placeholder="15000"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">الوصف</label>
                <textarea
                  value={formData.description}
                  onChange={(e) => setFormData({...formData, description: e.target.value})}
                  className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  rows={3}
                />
              </div>

              <div className="flex gap-3 pt-4">
                <button
                  type="submit"
                  className="flex-1 px-6 py-3 bg-amber-600 hover:bg-amber-500 text-white rounded-xl font-medium transition-colors"
                >
                  {editGrade ? 'حفظ التعديلات' : 'إضافة درجة'}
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
