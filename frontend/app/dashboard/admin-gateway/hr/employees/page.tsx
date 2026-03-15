'use client';

import React, { useState, useEffect } from 'react';
import { Users, Plus, Search, Filter, Mail, Phone, Calendar, ChevronLeft } from 'lucide-react';
import Link from 'next/link';

interface Employee {
  id: number;
  employee_id?: string;
  full_name: string;
  full_name_ar?: string;
  email?: string;
  phone?: string;
  department_id?: number;
  department?: { name: string; name_ar?: string };
  position_id?: number;
  position?: { title: string; title_ar?: string };
  grade_id?: number;
  grade?: { name: string };
  hire_date?: string;
  status: string;
  national_id?: string;
}

export default function EmployeesPage() {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [editEmployee, setEditEmployee] = useState<Employee | null>(null);
  const [formData, setFormData] = useState({
    employee_id: '',
    full_name: '',
    full_name_ar: '',
    email: '',
    phone: '',
    national_id: '',
    department_id: '',
    position_id: '',
    grade_id: '',
    hire_date: '',
    status: 'active'
  });

  useEffect(() => {
    fetchEmployees();
  }, []);

  const fetchEmployees = async () => {
    try {
      const response = await fetch('/api/v1/hr/employees');
      if (response.ok) {
        const data = await response.json();
        setEmployees(data.employees || []);
      }
    } catch (error) {
      console.error('Error fetching employees:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const url = editEmployee 
        ? `/api/v1/hr/employees/${editEmployee.id}`
        : '/api/v1/hr/employees';
      
      const response = await fetch(url, {
        method: editEmployee ? 'PUT' : 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData)
      });

      if (response.ok) {
        fetchEmployees();
        setShowForm(false);
        resetForm();
      }
    } catch (error) {
      console.error('Error saving employee:', error);
    }
  };

  const resetForm = () => {
    setFormData({
      employee_id: '',
      full_name: '',
      full_name_ar: '',
      email: '',
      phone: '',
      national_id: '',
      department_id: '',
      position_id: '',
      grade_id: '',
      hire_date: '',
      status: 'active'
    });
    setEditEmployee(null);
  };

  const handleEdit = (employee: Employee) => {
    setEditEmployee(employee);
    setFormData({
      employee_id: employee.employee_id || '',
      full_name: employee.full_name || '',
      full_name_ar: employee.full_name_ar || '',
      email: employee.email || '',
      phone: employee.phone || '',
      national_id: employee.national_id || '',
      department_id: employee.department_id?.toString() || '',
      position_id: employee.position_id?.toString() || '',
      grade_id: employee.grade_id?.toString() || '',
      hire_date: employee.hire_date || '',
      status: employee.status || 'active'
    });
    setShowForm(true);
  };

  const getStatusColor = (status: string) => {
    switch (status?.toLowerCase()) {
      case 'active': return 'text-emerald-400 bg-emerald-500/10';
      case 'on_leave': return 'text-amber-400 bg-amber-500/10';
      case 'terminated': return 'text-rose-400 bg-rose-500/10';
      case 'suspended': return 'text-orange-400 bg-orange-500/10';
      default: return 'text-slate-400 bg-slate-500/10';
    }
  };

  const filteredEmployees = employees.filter(emp =>
    emp.full_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    emp.full_name_ar?.includes(searchTerm) ||
    emp.email?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    emp.employee_id?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const activeCount = employees.filter(e => e.status === 'active').length;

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
          <span className="text-slate-200">الموظفون</span>
        </div>

        {/* Header */}
        <div className="flex items-center justify-between bg-slate-900/50 p-6 rounded-2xl border border-slate-800">
          <div className="flex items-center gap-4">
            <div className="bg-blue-600/20 p-4 rounded-xl border border-blue-500/50">
              <Users className="w-8 h-8 text-blue-400" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-slate-100">إدارة الموظفين</h1>
              <p className="text-slate-400 mt-1">قاعدة بيانات الموظفين الشاملة</p>
            </div>
          </div>
          <button 
            onClick={() => {
              resetForm();
              setShowForm(true);
            }}
            className="px-6 py-3 bg-blue-600 hover:bg-blue-500 text-white rounded-xl flex items-center gap-2 transition-colors"
          >
            <Plus className="w-5 h-5" />
            <span>موظف جديد</span>
          </button>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">إجمالي الموظفين</span>
              <Users className="w-5 h-5 text-blue-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{employees.length}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">موظفون نشطون</span>
              <Users className="w-5 h-5 text-emerald-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{activeCount}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">في إجازة</span>
              <Calendar className="w-5 h-5 text-amber-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">
              {employees.filter(e => e.status === 'on_leave').length}
            </div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">الإدارات</span>
              <Users className="w-5 h-5 text-violet-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">
              {new Set(employees.map(e => e.department_id)).size}
            </div>
          </div>
        </div>

        {/* Search */}
        <div className="flex gap-4">
          <div className="relative flex-1">
            <Search className="absolute right-4 top-1/2 transform -translate-y-1/2 w-5 h-5 text-slate-400" />
            <input
              type="text"
              placeholder="بحث بالاسم، البريد، أو رقم الموظف..."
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

        {/* Employees Table */}
        <div className="bg-slate-900/50 rounded-xl border border-slate-800 overflow-hidden">
          <div className="overflow-x-auto">
            {loading ? (
              <div className="p-12 text-center text-slate-400">جاري التحميل...</div>
            ) : filteredEmployees.length === 0 ? (
              <div className="p-12 text-center">
                <Users className="w-16 h-16 text-slate-600 mx-auto mb-4" />
                <p className="text-slate-400 text-lg">
                  {searchTerm ? 'لا توجد نتائج' : 'لا يوجد موظفون بعد'}
                </p>
              </div>
            ) : (
              <table className="w-full">
                <thead className="bg-slate-800/50">
                  <tr>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">رقم الموظف</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الاسم</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الإدارة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الوظيفة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">البريد الإلكتروني</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الهاتف</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">تاريخ التعيين</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الحالة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">إجراءات</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {filteredEmployees.map((employee) => (
                    <tr key={employee.id} className="hover:bg-slate-800/30 transition-colors">
                      <td className="px-6 py-4 text-sm text-slate-300 font-mono">
                        {employee.employee_id || employee.id}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-200">
                        {employee.full_name_ar || employee.full_name}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-400">
                        {employee.department?.name_ar || employee.department?.name || '-'}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-400">
                        {employee.position?.title_ar || employee.position?.title || '-'}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-400">
                        {employee.email ? (
                          <div className="flex items-center gap-1">
                            <Mail className="w-3 h-3" />
                            <span>{employee.email}</span>
                          </div>
                        ) : '-'}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-400">
                        {employee.phone ? (
                          <div className="flex items-center gap-1">
                            <Phone className="w-3 h-3" />
                            <span>{employee.phone}</span>
                          </div>
                        ) : '-'}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-400">
                        {employee.hire_date 
                          ? new Date(employee.hire_date).toLocaleDateString('ar-SA')
                          : '-'
                        }
                      </td>
                      <td className="px-6 py-4">
                        <span className={`px-3 py-1 rounded-full text-xs font-medium ${getStatusColor(employee.status)}`}>
                          {employee.status}
                        </span>
                      </td>
                      <td className="px-6 py-4">
                        <button
                          onClick={() => handleEdit(employee)}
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

      {/* Form Modal */}
      {showForm && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-slate-900 rounded-2xl border border-slate-800 max-w-2xl w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-slate-800">
              <h2 className="text-2xl font-bold text-slate-100">
                {editEmployee ? 'تعديل موظف' : 'موظف جديد'}
              </h2>
            </div>
            
            <form onSubmit={handleSubmit} className="p-6 space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">رقم الموظف</label>
                  <input
                    type="text"
                    value={formData.employee_id}
                    onChange={(e) => setFormData({...formData, employee_id: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    placeholder="EMP-001"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الرقم الوطني</label>
                  <input
                    type="text"
                    value={formData.national_id}
                    onChange={(e) => setFormData({...formData, national_id: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الاسم (EN) *</label>
                  <input
                    type="text"
                    required
                    value={formData.full_name}
                    onChange={(e) => setFormData({...formData, full_name: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الاسم (AR)</label>
                  <input
                    type="text"
                    value={formData.full_name_ar}
                    onChange={(e) => setFormData({...formData, full_name_ar: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">البريد الإلكتروني</label>
                  <input
                    type="email"
                    value={formData.email}
                    onChange={(e) => setFormData({...formData, email: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الهاتف</label>
                  <input
                    type="tel"
                    value={formData.phone}
                    onChange={(e) => setFormData({...formData, phone: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">تاريخ التعيين</label>
                  <input
                    type="date"
                    value={formData.hire_date}
                    onChange={(e) => setFormData({...formData, hire_date: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الحالة</label>
                  <select
                    value={formData.status}
                    onChange={(e) => setFormData({...formData, status: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  >
                    <option value="active">نشط</option>
                    <option value="on_leave">في إجازة</option>
                    <option value="suspended">موقوف</option>
                    <option value="terminated">منتهي الخدمة</option>
                  </select>
                </div>
              </div>

              <div className="flex gap-3 pt-4">
                <button
                  type="submit"
                  className="flex-1 px-6 py-3 bg-blue-600 hover:bg-blue-500 text-white rounded-xl font-medium transition-colors"
                >
                  {editEmployee ? 'حفظ التعديلات' : 'إضافة موظف'}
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
