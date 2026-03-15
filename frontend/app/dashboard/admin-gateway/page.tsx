'use client';

import React from 'react';
import { Shield, Users, Database, Wallet, Wrench, Briefcase, FileText, Brain } from 'lucide-react';
import Link from 'next/link';

export default function AdminGateway() {
  const modules = [
    {
      title: 'منصة الذكاء الرقمي',
      icon: <Brain className="w-8 h-8 text-fuchsia-400" />,
      color: 'bg-fuchsia-600/20 border-fuchsia-500/50',
      description: 'الذكاء الاصطناعي، التحليلات، المراقبة والمحاكاة',
      href: '/dashboard/admin-gateway/platform-intelligence'
    },
    {
      title: 'إدارة الموارد البشرية (HR)',
      icon: <Users className="w-8 h-8 text-blue-400" />,
      color: 'bg-blue-600/20 border-blue-500/50',
      description: 'إدارة الموظفين والرواتب والحضور والانصراف',
      href: '/dashboard/admin-gateway/hr/employees'
    },
    {
      title: 'إدارة الأصول',
      icon: <Database className="w-8 h-8 text-emerald-400" />,
      color: 'bg-emerald-600/20 border-emerald-500/50',
      description: 'جرد وإدارة وتتبع الأصول والمعدات',
      href: '/dashboard/admin-gateway/assets/registry'
    },
    {
      title: 'الإدارة المالية',
      icon: <Wallet className="w-8 h-8 text-amber-400" />,
      color: 'bg-amber-600/20 border-amber-500/50',
      description: 'الميزانية النفقات والإيرادات والمشتريات',
      href: '/dashboard/admin-gateway/finance/budgets'
    },
    {
      title: 'الصيانة والتشغيل',
      icon: <Wrench className="w-8 h-8 text-rose-400" />,
      color: 'bg-rose-600/20 border-rose-500/50',
      description: 'أوامر العمل وجدولة الصيانة الوقائية',
      href: '/dashboard/admin-gateway/maintenance/work-orders'
    },
    {
      title: 'إدارة المشاريع',
      icon: <Briefcase className="w-8 h-8 text-purple-400" />,
      color: 'bg-purple-600/20 border-purple-500/50',
      description: 'متابعة مراحل وميزانيات المشاريع',
      href: '/dashboard/admin-gateway/projects/list'
    },
    {
      title: 'الاتصالات الإدارية',
      icon: <FileText className="w-8 h-8 text-cyan-400" />,
      color: 'bg-cyan-600/20 border-cyan-500/50',
      description: 'إدارة الصادر والوارد والمعاملات',
      href: '/dashboard/admin-gateway/correspondence/incoming'
    }
  ];

  return (
    <div className="min-h-screen bg-slate-950 p-6 md:p-8">
      <div className="max-w-7xl mx-auto space-y-8">
        {/* Header */}
        <div className="flex items-center gap-4 bg-slate-900/50 p-6 rounded-2xl border border-slate-800">
          <div className="bg-slate-800 p-4 rounded-xl">
            <Shield className="w-10 h-10 text-indigo-400" />
          </div>
          <div>
            <h1 className="text-3xl font-bold text-slate-100">بوابة الإدارة المركزية (ERP)</h1>
            <p className="text-slate-400 mt-2 text-lg">النظام الإداري الشامل للهيئة الرقمية</p>
          </div>
        </div>

        {/* Modules Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {modules.map((module, index) => (
            <Link 
              key={index} 
              href={module.href}
              className={`block p-6 rounded-2xl border ${module.color} bg-slate-900/40 hover:bg-slate-800/80 transition-all duration-300 hover:scale-[1.02] hover:shadow-xl hover:shadow-black/50 group`}
            >
              <div className="flex flex-col h-full gap-4">
                <div className="bg-slate-900/50 w-16 h-16 rounded-xl flex items-center justify-center border border-slate-700/50 group-hover:border-slate-600 transition-colors">
                  {module.icon}
                </div>
                <div>
                  <h3 className="text-xl font-bold text-slate-200 mb-2">{module.title}</h3>
                  <p className="text-slate-400 leading-relaxed">{module.description}</p>
                </div>
              </div>
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
