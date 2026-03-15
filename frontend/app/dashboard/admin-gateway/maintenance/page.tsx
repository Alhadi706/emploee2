'use client';

import React from 'react';
import Link from 'next/link';
import { Wrench, FileText, Calendar, Users, ChevronLeft } from 'lucide-react';

const submodules = [
  {
    title: 'أوامر العمل (Work Orders)',
    href: '/dashboard/admin-gateway/maintenance/work-orders',
    icon: FileText,
    description: 'إدارة أوامر الصيانة والإصلاح',
    features: ['إنشاء أمر عمل', 'التعيين', 'المتابعة', 'الإغلاق'],
    color: 'rose'
  },
  {
    title: 'الصيانة الوقائية (Preventive Maintenance)',
    href: '/dashboard/admin-gateway/maintenance/preventive',
    icon: Calendar,
    description: 'جدولة وتخطيط الصيانة الدورية',
    features: ['جدولة', 'تذكيرات', 'خطط الصيانة', 'التقارير'],
    color: 'blue'
  },
  {
    title: 'فرق الصيانة (Maintenance Teams)',
    href: '/dashboard/admin-gateway/maintenance/teams',
    icon: Users,
    description: 'إدارة فرق العمل والفنيين',
    features: ['الفرق', 'المهارات', 'التوزيع', 'الأداء'],
    color: 'emerald'
  },
  {
    title: 'قطع الغيار (Spare Parts)',
    href: '/dashboard/admin-gateway/maintenance/spare-parts',
    icon: Wrench,
    description: 'متابعة مخزون قطع الغيار',
    features: ['المخزون', 'الطلب', 'الاستهلاك', 'التنبيهات'],
    color: 'amber'
  }
];

const getColorClasses = (color: string) => {
  const colors: Record<string, { bg: string; border: string; icon: string; text: string }> = {
    rose: {
      bg: 'bg-rose-600/20',
      border: 'border-rose-500/50',
      icon: 'text-rose-400',
      text: 'text-rose-400'
    },
    blue: {
      bg: 'bg-blue-600/20',
      border: 'border-blue-500/50',
      icon: 'text-blue-400',
      text: 'text-blue-400'
    },
    emerald: {
      bg: 'bg-emerald-600/20',
      border: 'border-emerald-500/50',
      icon: 'text-emerald-400',
      text: 'text-emerald-400'
    },
    amber: {
      bg: 'bg-amber-600/20',
      border: 'border-amber-500/50',
      icon: 'text-amber-400',
      text: 'text-amber-400'
    }
  };
  return colors[color] || colors.rose;
};

export default function MaintenancePage() {
  return (
    <div className="min-h-screen bg-slate-950 p-6 md:p-8">
      <div className="max-w-7xl mx-auto space-y-6">
        
        {/* Breadcrumb */}
        <div className="flex items-center gap-2 text-sm text-slate-400">
          <Link href="/dashboard/admin-gateway" className="hover:text-slate-200 transition-colors">
            بوابة النظام
          </Link>
          <ChevronLeft className="w-4 h-4" />
          <span className="text-slate-200">الصيانة والتشغيل</span>
        </div>

        {/* Header */}
        <div className="bg-slate-900/50 p-6 rounded-2xl border border-slate-800">
          <div className="flex items-center gap-4">
            <div className="bg-rose-600/20 p-4 rounded-xl border border-rose-500/50">
              <Wrench className="w-8 h-8 text-rose-400" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-slate-100">الصيانة والتشغيل</h1>
              <p className="text-slate-400 mt-1">أوامر العمل وجدولة الصيانة الوقائية</p>
            </div>
          </div>
        </div>

        {/* Submodules Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {submodules.map((submodule, index) => {
            const Icon = submodule.icon;
            const colors = getColorClasses(submodule.color);
            return (
              <Link
                key={index}
                href={submodule.href}
                className="bg-slate-900/50 border border-slate-800 rounded-xl p-6 hover:bg-slate-800/50 transition-all group"
              >
                <div className="flex items-start gap-4">
                  <div className={`${colors.bg} p-3 rounded-lg border ${colors.border}`}>
                    <Icon className={`w-6 h-6 ${colors.icon}`} />
                  </div>
                  <div className="flex-1">
                    <h3 className="text-lg font-semibold text-slate-100 group-hover:text-rose-400 transition-colors mb-1">
                      {submodule.title}
                    </h3>
                    <p className="text-slate-400 text-sm mb-3">{submodule.description}</p>
                    <div className="flex flex-wrap gap-2">
                      {submodule.features.map((feature, i) => (
                        <span
                          key={i}
                          className="px-2 py-1 bg-slate-800/50 text-slate-400 rounded text-xs"
                        >
                          {feature}
                        </span>
                      ))}
                    </div>
                  </div>
                  <ChevronLeft className="w-5 h-5 text-slate-600 group-hover:text-rose-400 transition-colors" />
                </div>
              </Link>
            );
          })}
        </div>
      </div>
    </div>
  );
}
