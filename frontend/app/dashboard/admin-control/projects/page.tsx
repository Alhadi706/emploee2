"use client";
import React, { useState, useEffect } from 'react';

export default function ProjectsAdminPage() {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchProjects = async () => {
      try {
        const response = await fetch('/api/admin-control/projects', {
          headers: {
            'X-Tenant-ID': 'demo_tenant'
          }
        });
        const data = await response.json();
        if (data.success && data.projects) {
          setProjects(data.projects);
        }
      } catch (error) {
        console.error('Failed to fetch projects', error);
      } finally {
        setLoading(false);
      }
    };
    fetchProjects();
  }, []);

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6" dir="rtl">
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-3xl font-bold text-slate-800">إدارة المشاريع الأساسية</h1>
          <p className="text-slate-500 mt-2">إدارة المشاريع على مستوى النظام (للمشرفين العامين فقط)</p>
        </div>
      </div>

      <div className="bg-white rounded-lg shadow border border-slate-200">
        <div className="p-6 border-b border-slate-200">
          <h2 className="text-xl font-semibold">قائمة المشاريع</h2>
        </div>
        <div className="p-6">
          {loading ? (
            <div className="text-slate-500">جاري تحميل المشاريع...</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-right">
                <thead className="text-xs text-slate-500 uppercase bg-slate-50">
                  <tr>
                    <th className="px-6 py-3">المعرف</th>
                    <th className="px-6 py-3">اسم المشروع</th>
                    <th className="px-6 py-3">الكود</th>
                    <th className="px-6 py-3">المشرف الأساسي</th>
                    <th className="px-6 py-3">الحالة</th>
                  </tr>
                </thead>
                <tbody>
                  {projects.map((project: any) => (
                    <tr key={project.id} className="bg-white border-b hover:bg-slate-50">
                      <td className="px-6 py-4">{project.id}</td>
                      <td className="px-6 py-4 font-semibold text-slate-900">{project.name}</td>
                      <td className="px-6 py-4 text-slate-600">{project.code}</td>
                      <td className="px-6 py-4 text-slate-600">{project.primary_admin_user_id}</td>
                      <td className="px-6 py-4">
                        <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${project.status === 'ACTIVE' ? 'bg-green-100 text-green-800' : 'bg-slate-100 text-slate-800'}`}>
                          {project.status === 'ACTIVE' ? 'نشط' : 'غير نشط'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
