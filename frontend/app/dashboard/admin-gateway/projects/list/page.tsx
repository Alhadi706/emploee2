'use client';

import React, { useState, useEffect } from 'react';
import { FolderKanban, Plus, Search, ChevronLeft, Calendar, TrendingUp, Users, MapIcon, MapPin } from 'lucide-react';
import Link from 'next/link';
import { createProjectBoundary } from '@/lib/erpSpatialService';
import MapLocationPicker from '@/components/MapLocationPicker';
import { workspaceApi } from '@/store/apiService';

interface Project {
  id: string | number;  // Backend يعيد string، لكن Dashboard قد يستخدم number
  name?: string;  // Backend field
  project_name?: string;  // Dashboard field  
  description?: string;
  project_code?: string;
  status: string;
  priority?: string;
  start_date?: string;
  end_date?: string;
  deadline?: string;
  progress_percentage?: number;
  budget?: number;  // Backend field
  budget_allocated?: number;  // Dashboard field
  budget_spent?: number;
  project_manager?: string;
  department?: string;
  team_members?: number;
  created_at?: string;
}

export default function ProjectsListPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [editProject, setEditProject] = useState<Project | null>(null);
  const [showMapPicker, setShowMapPicker] = useState(false);
  const [formData, setFormData] = useState({
    project_name: '',
    description: '',
    project_code: '',
    status: 'planning',
    priority: 'normal',
    start_date: '',
    end_date: '',
    deadline: '',
    progress_percentage: '0',
    budget_allocated: '',
    project_manager: '',
    department: '',
    // حقول مكانية
    latitude: '',
    longitude: ''
  });

  useEffect(() => {
    fetchProjects();
  }, []);

  useEffect(() => {
    console.log('🗂️ [DEBUG] تحديث حالة projects:', projects.length, 'مشروع');
    console.log('🗂️ [DEBUG] محتوى projects:', projects);
  }, [projects]);

  // Helper: توحيد الحقول بين Backend و Dashboard
  const normalizeProject = (project: Project) => ({
    ...project,
    project_name: project.project_name || project.name || '',
    budget_allocated: project.budget_allocated || project.budget || 0,
    priority: project.priority || 'normal',
    progress_percentage: project.progress_percentage || 0
  });

  const fetchProjects = async () => {
    try {
      console.log('🔍 [DEBUG] بدء جلب المشاريع...');
      console.log('🔍 [DEBUG] API URL:', 'http://localhost:7860/api/v1/workspace/projects');
      
      const data = await workspaceApi.getProjects();
      
      console.log('📦 [DEBUG] Response من Backend:', data);
      console.log('📊 [DEBUG] نوع البيانات:', Array.isArray(data) ? 'Array' : typeof data);
      console.log('📊 [DEBUG] عدد المشاريع:', Array.isArray(data) ? data.length : 'N/A');
      
      // Backend يرجع مصفوفة مباشرة
      if (Array.isArray(data)) {
        setProjects(data);
        console.log('✅ [DEBUG] تم تحميل', data.length, 'مشروع');
      } else {
        console.error('❌ [DEBUG] البيانات ليست مصفوفة:', data);
        setProjects([]);
      }
    } catch (error) {
      console.error('❌ [ERROR] خطأ في جلب المشاريع:', error);
      setProjects([]);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const url = editProject 
        ? `/api/v1/projects/${editProject.id}`
        : '/api/v1/projects';
      const method = editProject ? 'PUT' : 'POST';
      
      const response = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData)
      });
      
      if (response.ok) {
        const savedProject = await response.json();
        
        // مزامنة مع قاعدة البيانات المكانية إذا كانت الإحداثيات موجودة
        if (formData.latitude && formData.longitude) {
          try {
            await createProjectBoundary({
              project_id: savedProject.project?.id || savedProject.id,
              project_name: formData.project_name,
              boundary_type: 'point',
              coordinates: [
                [parseFloat(formData.longitude), parseFloat(formData.latitude)]
              ],
              description: formData.description || ''
            });
            console.log('✅ تم مزامنة المشروع مع نظام GIS');
          } catch (spatialError) {
            console.error('⚠️ فشلت مزامنة GIS:', spatialError);
          }
        }
        
        fetchProjects();
        setShowForm(false);
        setEditProject(null);
        setFormData({
          project_name: '',
          description: '',
          project_code: '',
          status: 'planning',
          priority: 'normal',
          start_date: '',
          end_date: '',
          deadline: '',
          progress_percentage: '0',
          budget_allocated: '',
          project_manager: '',
          department: '',
          latitude: '',
          longitude: ''
        });
      }
    } catch (error) {
      console.error('Error saving project:', error);
    }
  };

  const handleEdit = (project: Project) => {
    setEditProject(project);
    setFormData({
      project_name: project.project_name,
      description: project.description || '',
      project_code: project.project_code || '',
      status: project.status,
      priority: project.priority,
      start_date: project.start_date || '',
      end_date: project.end_date || '',
      deadline: project.deadline || '',
      progress_percentage: project.progress_percentage.toString(),
      budget_allocated: project.budget_allocated?.toString() || '',
      project_manager: project.project_manager || '',
      department: project.department || '',
      latitude: '',
      longitude: ''
    });
    setShowForm(true);
  };

  const getStatusColor = (status: string) => {
    switch (status?.toLowerCase()) {
      case 'planning': return 'text-slate-400 bg-slate-500/10';
      case 'active': return 'text-emerald-400 bg-emerald-500/10';
      case 'on_hold': return 'text-amber-400 bg-amber-500/10';
      case 'completed': return 'text-blue-400 bg-blue-500/10';
      case 'cancelled': return 'text-rose-400 bg-rose-500/10';
      default: return 'text-slate-400 bg-slate-500/10';
    }
  };

  const getPriorityColor = (priority: string) => {
    switch (priority?.toLowerCase()) {
      case 'critical': return 'text-rose-400 bg-rose-500/10';
      case 'high': return 'text-amber-400 bg-amber-500/10';
      case 'normal': return 'text-blue-400 bg-blue-500/10';
      case 'low': return 'text-emerald-400 bg-emerald-500/10';
      default: return 'text-slate-400 bg-slate-500/10';
    }
  };

  const getProgressColor = (progress: number) => {
    if (progress >= 80) return 'bg-emerald-500';
    if (progress >= 50) return 'bg-blue-500';
    if (progress >= 25) return 'bg-amber-500';
    return 'bg-slate-500';
  };

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('ar-SA', {
      style: 'currency',
      currency: 'SAR',
      minimumFractionDigits: 0
    }).format(value);
  };

  const getDaysRemaining = (deadline: string) => {
    if (!deadline) return null;
    const today = new Date();
    const deadlineDate = new Date(deadline);
    const diffTime = deadlineDate.getTime() - today.getTime();
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
    return diffDays;
  };

  const filteredProjects = projects
    .map(normalizeProject)
    .filter(project =>
      project.project_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      project.project_code?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      project.description?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      project.project_manager?.toLowerCase().includes(searchTerm.toLowerCase())
    );

  console.log('🎯 [DEBUG] عدد المشاريع الكلي:', projects.length);
  console.log('🎯 [DEBUG] عدد المشاريع المفلترة:', filteredProjects.length);
  console.log('🎯 [DEBUG] حالة loading:', loading);

  const activeProjects = projects.filter(p => p.status === 'active').length;
  const completedProjects = projects.filter(p => p.status === 'completed').length;
  const avgProgress = projects.length > 0 
    ? projects.reduce((sum, p) => sum + p.progress_percentage, 0) / projects.length 
    : 0;
  const overdueProjects = projects.filter(p => {
    if (!p.deadline || p.status === 'completed') return false;
    const days = getDaysRemaining(p.deadline);
    return days !== null && days < 0;
  }).length;

  return (
    <div className="min-h-screen bg-slate-950 p-6 md:p-8">
      <div className="max-w-7xl mx-auto space-y-6">
        
        <div className="flex items-center gap-2 text-sm text-slate-400">
          <Link href="/dashboard/admin-gateway">بوابة النظام</Link>
          <ChevronLeft className="w-4 h-4" />
          <Link href="/dashboard/admin-gateway/projects">المشاريع</Link>
          <ChevronLeft className="w-4 h-4" />
          <span className="text-slate-200">قائمة المشاريع</span>
        </div>

        <div className="flex items-center justify-between bg-slate-900/50 p-6 rounded-2xl border border-slate-800">
          <div className="flex items-center gap-4">
            <div className="bg-violet-600/20 p-4 rounded-xl border border-violet-500/50">
              <FolderKanban className="w-8 h-8 text-violet-400" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-slate-100">قائمة المشاريع</h1>
              <p className="text-slate-400 mt-1">إدارة وتتبع جميع المشاريع</p>
            </div>
          </div>
          <button 
            onClick={() => setShowForm(true)}
            className="px-6 py-3 bg-violet-600 hover:bg-violet-500 text-white rounded-xl flex items-center gap-2 transition-colors"
          >
            <Plus className="w-5 h-5" />
            <span>مشروع جديد</span>
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">مشاريع نشطة</span>
              <FolderKanban className="w-5 h-5 text-emerald-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{activeProjects}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">مشاريع مكتملة</span>
              <TrendingUp className="w-5 h-5 text-blue-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{completedProjects}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">متوسط الإنجاز</span>
              <TrendingUp className="w-5 h-5 text-violet-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{avgProgress.toFixed(0)}%</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">متأخرة</span>
              <Calendar className="w-5 h-5 text-rose-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{overdueProjects}</div>
          </div>
        </div>

        <div className="relative">
          <Search className="absolute right-4 top-1/2 transform -translate-y-1/2 w-5 h-5 text-slate-400" />
          <input
            type="text"
            placeholder="بحث بالاسم، الكود، الوصف، أو المدير..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full bg-slate-900/50 border border-slate-800 rounded-xl px-4 py-3 pr-12 text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-violet-500"
          />
        </div>

        <div className="bg-slate-900/50 rounded-xl border border-slate-800 overflow-hidden">
          <div className="overflow-x-auto">
            {loading ? (
              <div className="p-12 text-center text-slate-400">جاري التحميل...</div>
            ) : filteredProjects.length === 0 ? (
              <div className="p-12 text-center">
                <FolderKanban className="w-16 h-16 text-slate-600 mx-auto mb-4" />
                <p className="text-slate-400 text-lg">
                  {searchTerm ? 'لا توجد نتائج' : 'لا توجد مشاريع مسجلة'}
                </p>
              </div>
            ) : (
              <table className="w-full">
                <thead className="bg-slate-800/50">
                  <tr>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">اسم المشروع</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">كود المشروع</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الحالة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الأولوية</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">نسبة الإنجاز</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الميزانية</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">المدير</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">النهاية المستهدفة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">إجراءات</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {filteredProjects.map((project) => {
                    const daysRemaining = getDaysRemaining(project.deadline || '');
                    
                    return (
                      <tr key={project.id} className="hover:bg-slate-800/30 transition-colors">
                        <td className="px-6 py-4">
                          <div>
                            <div className="text-sm text-slate-200 font-medium">{project.project_name}</div>
                            {project.description && (
                              <div className="text-xs text-slate-400 mt-1 truncate max-w-xs">
                                {project.description}
                              </div>
                            )}
                          </div>
                        </td>
                        <td className="px-6 py-4 text-sm text-slate-300 font-mono">
                          {project.project_code || 'PRJ-' + project.id}
                        </td>
                        <td className="px-6 py-4">
                          <span className={`px-3 py-1 rounded-full text-xs font-medium ${getStatusColor(project.status)}`}>
                            {project.status === 'planning' ? 'تخطيط' :
                             project.status === 'active' ? 'نشط' :
                             project.status === 'on_hold' ? 'متوقف' :
                             project.status === 'completed' ? 'مكتمل' : 'ملغي'}
                          </span>
                        </td>
                        <td className="px-6 py-4">
                          <span className={`px-3 py-1 rounded-full text-xs font-medium ${getPriorityColor(project.priority)}`}>
                            {project.priority === 'critical' ? 'حرج' :
                             project.priority === 'high' ? 'عالي' :
                             project.priority === 'normal' ? 'عادي' : 'منخفض'}
                          </span>
                        </td>
                        <td className="px-6 py-4">
                          <div className="space-y-1">
                            <div className="flex items-center justify-between text-xs">
                              <span className="text-slate-400">{project.progress_percentage}%</span>
                            </div>
                            <div className="w-full bg-slate-800 rounded-full h-2">
                              <div 
                                className={`h-2 rounded-full transition-all ${getProgressColor(project.progress_percentage)}`}
                                style={{ width: `${project.progress_percentage}%` }}
                              />
                            </div>
                          </div>
                        </td>
                        <td className="px-6 py-4 text-sm text-slate-300">
                          {project.budget_allocated ? formatCurrency(project.budget_allocated) : '-'}
                        </td>
                        <td className="px-6 py-4 text-sm text-slate-400">
                          {project.project_manager || '-'}
                        </td>
                        <td className="px-6 py-4">
                          {project.deadline ? (
                            <div>
                              <div className="text-sm text-slate-300">
                                {new Date(project.deadline).toLocaleDateString('ar-SA')}
                              </div>
                              {daysRemaining !== null && (
                                <div className={`text-xs mt-1 ${
                                  daysRemaining < 0 ? 'text-rose-400' :
                                  daysRemaining <= 7 ? 'text-amber-400' : 'text-emerald-400'
                                }`}>
                                  {daysRemaining < 0 ? `متأخر ${Math.abs(daysRemaining)} يوم` :
                                   daysRemaining === 0 ? 'اليوم' :
                                   `${daysRemaining} يوم متبقي`}
                                </div>
                              )}
                            </div>
                          ) : (
                            <span className="text-slate-500 text-sm">-</span>
                          )}
                        </td>
                        <td className="px-6 py-4">
                          <button 
                            onClick={() => handleEdit(project)}
                            className="px-3 py-1 bg-violet-600/20 text-violet-400 rounded-lg text-xs hover:bg-violet-600/30 transition-colors"
                          >
                            تعديل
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
          <div className="bg-slate-900 rounded-2xl border border-slate-800 max-w-4xl w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-slate-800">
              <h2 className="text-2xl font-bold text-slate-100">
                {editProject ? 'تعديل المشروع' : 'مشروع جديد'}
              </h2>
            </div>
            
            <form onSubmit={handleSubmit} className="p-6 space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">اسم المشروع *</label>
                  <input
                    type="text"
                    required
                    value={formData.project_name}
                    onChange={(e) => setFormData({...formData, project_name: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">كود المشروع</label>
                  <input
                    type="text"
                    value={formData.project_code}
                    onChange={(e) => setFormData({...formData, project_code: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    placeholder="PRJ-2025-001"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">الوصف</label>
                <textarea
                  value={formData.description}
                  onChange={(e) => setFormData({...formData, description: e.target.value})}
                  className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200 min-h-[80px]"
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الحالة *</label>
                  <select
                    required
                    value={formData.status}
                    onChange={(e) => setFormData({...formData, status: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  >
                    <option value="planning">تخطيط</option>
                    <option value="active">نشط</option>
                    <option value="on_hold">متوقف</option>
                    <option value="completed">مكتمل</option>
                    <option value="cancelled">ملغي</option>
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الأولوية *</label>
                  <select
                    required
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
              </div>

              <div className="grid grid-cols-3 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">تاريخ البدء</label>
                  <input
                    type="date"
                    value={formData.start_date}
                    onChange={(e) => setFormData({...formData, start_date: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">تاريخ الانتهاء</label>
                  <input
                    type="date"
                    value={formData.end_date}
                    onChange={(e) => setFormData({...formData, end_date: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الموعد النهائي</label>
                  <input
                    type="date"
                    value={formData.deadline}
                    onChange={(e) => setFormData({...formData, deadline: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">نسبة الإنجاز (%)</label>
                  <input
                    type="number"
                    value={formData.progress_percentage}
                    onChange={(e) => setFormData({...formData, progress_percentage: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    min="0"
                    max="100"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الميزانية المخصصة (ريال)</label>
                  <input
                    type="number"
                    value={formData.budget_allocated}
                    onChange={(e) => setFormData({...formData, budget_allocated: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    min="0"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">مدير المشروع</label>
                  <input
                    type="text"
                    value={formData.project_manager}
                    onChange={(e) => setFormData({...formData, project_manager: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">القسم/الإدارة</label>
                <input
                  type="text"
                  value={formData.department}
                  onChange={(e) => setFormData({...formData, department: e.target.value})}
                  className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                />
              </div>

              {/* حقول مكانية */}
              <div className="bg-slate-800/30 border border-slate-700 rounded-lg p-4">
                <div className="flex items-center gap-2 mb-3">
                  <MapIcon className="w-5 h-5 text-green-400" />
                  <h3 className="text-sm font-medium text-slate-200">الموقع المكاني (GIS)</h3>
                </div>
                <div className="space-y-3">
                  <button
                    type="button"
                    onClick={() => setShowMapPicker(true)}
                    className="w-full px-4 py-3 bg-green-600/20 hover:bg-green-600/30 border border-green-500/50 text-green-400 rounded-xl flex items-center justify-center gap-2 transition-colors"
                  >
                    <MapPin className="w-4 h-4" />
                    <span>{formData.latitude && formData.longitude ? 'تعديل الموقع على الخريطة' : 'اختر الموقع على الخريطة'}</span>
                  </button>
                  
                  {formData.latitude && formData.longitude && (
                    <div className="bg-slate-900/50 border border-slate-700 rounded-lg p-3 space-y-2">
                      <div className="flex items-center justify-between text-xs">
                        <span className="text-slate-500">خط العرض (Latitude):</span>
                        <span className="text-green-400 font-mono">{parseFloat(formData.latitude).toFixed(6)}</span>
                      </div>
                      <div className="flex items-center justify-between text-xs">
                        <span className="text-slate-500">خط الطول (Longitude):</span>
                        <span className="text-green-400 font-mono">{parseFloat(formData.longitude).toFixed(6)}</span>
                      </div>
                    </div>
                  )}
                </div>
                <p className="text-xs text-slate-500 mt-2">💡 انقر على الزر لتحديد موقع المشروع على الخريطة التفاعلية</p>
              </div>

              <div className="flex gap-3 pt-4">
                <button
                  type="submit"
                  className="flex-1 px-6 py-3 bg-violet-600 hover:bg-violet-500 text-white rounded-xl font-medium transition-colors"
                >
                  {editProject ? 'تحديث' : 'إنشاء'}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setShowForm(false);
                    setEditProject(null);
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

      {/* Map Location Picker */}
      <MapLocationPicker
        isOpen={showMapPicker}
        onClose={() => setShowMapPicker(false)}
        onLocationSelect={(lat, lng) => {
          setFormData({
            ...formData,
            latitude: lat.toString(),
            longitude: lng.toString()
          });
        }}
        initialLatitude={formData.latitude ? parseFloat(formData.latitude) : undefined}
        initialLongitude={formData.longitude ? parseFloat(formData.longitude) : undefined}
        title="اختر موقع المشروع"
      />
    </div>
  );
}
