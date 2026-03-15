'use client';

import React from 'react';
import { Brain, Activity, TrendingUp, AlertTriangle, Layers, MapPin, Zap, LineChart } from 'lucide-react';
import Link from 'next/link';

export default function PlatformIntelligence() {
  const modules = [
    {
      title: 'مركز ذكاء الأصول',
      icon: <Layers className="w-8 h-8 text-indigo-400" />,
      color: 'bg-indigo-600/20 border-indigo-500/50',
      description: 'الأصول عالية المخاطر، مناطق التدهور، الصيانة التنبؤية',
      href: '/dashboard/admin-gateway/platform-intelligence/asset-intelligence',
      badge: 'ذكاء اصطناعي'
    },
    {
      title: 'المراقبة والتنبيهات',
      icon: <Activity className="w-8 h-8 text-rose-400" />,
      color: 'bg-rose-600/20 border-rose-500/50',
      description: 'مراقبة النظام، صحة البنية التحتية، نظام الإنذار المبكر',
      href: '/dashboard/admin-gateway/platform-intelligence/monitoring',
      badge: 'حي'
    },
    {
      title: 'التحليلات والرؤى',
      icon: <TrendingUp className="w-8 h-8 text-emerald-400" />,
      color: 'bg-emerald-600/20 border-emerald-500/50',
      description: 'أداء المدينة، استخدام البنية التحتية، فجوات الخدمة',
      href: '/dashboard/admin-gateway/platform-intelligence/analytics',
      badge: 'تحليلي'
    },
    {
      title: 'إدارة المخاطر',
      icon: <AlertTriangle className="w-8 h-8 text-amber-400" />,
      color: 'bg-amber-600/20 border-amber-500/50',
      description: 'مناطق المخاطر، تحليل المرونة، خطط التخفيف',
      href: '/dashboard/admin-gateway/platform-intelligence/risk-management',
      badge: 'حرج'
    },
    {
      title: 'محاكاة السيناريوهات',
      icon: <Zap className="w-8 h-8 text-purple-400" />,
      color: 'bg-purple-600/20 border-purple-500/50',
      description: 'التخطيط العمراني، تأثير الحركة، تخصيص الميزانية',
      href: '/dashboard/admin-gateway/platform-intelligence/scenario-simulation',
      badge: 'محاكاة'
    },
    {
      title: 'الذكاء المكاني',
      icon: <MapPin className="w-8 h-8 text-cyan-400" />,
      color: 'bg-cyan-600/20 border-cyan-500/50',
      description: 'التحليل المكاني، كشف التعارضات، ملاءمة المواقع',
      href: '/dashboard/admin-gateway/platform-intelligence/spatial-intelligence',
      badge: 'GIS'
    },
    {
      title: 'التحليلات التنبؤية',
      icon: <LineChart className="w-8 h-8 text-teal-400" />,
      color: 'bg-teal-600/20 border-teal-500/50',
      description: 'توقع الفشل، التنبؤ بالميزانية، تحليل الاتجاهات',
      href: '/dashboard/admin-gateway/platform-intelligence/predictive-analytics',
      badge: 'تنبؤي'
    }
  ];

  return (
    <div className="min-h-screen bg-slate-950 p-6 md:p-8">
      <div className="max-w-7xl mx-auto space-y-8">
        {/* Header */}
        <div className="flex items-center justify-between bg-gradient-to-br from-fuchsia-900/30 via-slate-900/50 to-indigo-900/30 p-6 md:p-8 rounded-2xl border border-fuchsia-500/30">
          <div className="flex items-center gap-4">
            <div className="bg-slate-900/80 p-4 rounded-xl border border-fuchsia-500/50 shadow-lg shadow-fuchsia-500/20">
              <Brain className="w-10 h-10 text-fuchsia-400" />
            </div>
            <div>
              <h1 className="text-3xl md:text-4xl font-bold text-slate-100">منصة الذكاء الرقمي</h1>
              <p className="text-slate-300 mt-2 text-lg">الذكاء الاصطناعي والتحليلات المتقدمة لإدارة البنية التحتية</p>
            </div>
          </div>
        </div>

        {/* AI Platform Description */}
        <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
          <div className="flex items-start gap-4">
            <div className="bg-fuchsia-500/10 p-3 rounded-lg">
              <Zap className="w-6 h-6 text-fuchsia-400" />
            </div>
            <div className="flex-1">
              <h2 className="text-xl font-bold text-slate-200 mb-2">قدرات النظام الذكي</h2>
              <p className="text-slate-400 leading-relaxed">
                هذه المنصة تكشف عن قدرات 68+ وحدة ذكية مخفية في النظام الخلفي. تتضمن الذكاء الاصطناعي،
                التحليلات التنبؤية، المراقبة في الوقت الفعلي، محاكاة السيناريوهات، إدارة المخاطر،
                والتحليل المكاني المتقدم للبنية التحتية الحضرية.
              </p>
            </div>
          </div>
        </div>

        {/* Modules Grid */}
        <div>
          <h2 className="text-2xl font-bold text-slate-200 mb-6">الوحدات الذكية</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {modules.map((module, index) => (
              <Link 
                key={index} 
                href={module.href}
                className={`block p-6 rounded-2xl border ${module.color} bg-slate-900/40 hover:bg-slate-800/80 transition-all duration-300 hover:scale-[1.02] hover:shadow-xl hover:shadow-black/50 group relative overflow-hidden`}
              >
                {/* Badge */}
                <div className="absolute top-4 left-4 bg-slate-800/80 px-3 py-1 rounded-full border border-slate-700/50">
                  <span className="text-xs font-bold text-slate-300">{module.badge}</span>
                </div>
                
                <div className="flex flex-col h-full gap-4 mt-8">
                  <div className="bg-slate-900/50 w-16 h-16 rounded-xl flex items-center justify-center border border-slate-700/50 group-hover:border-slate-600 transition-colors">
                    {module.icon}
                  </div>
                  <div>
                    <h3 className="text-xl font-bold text-slate-200 mb-2">{module.title}</h3>
                    <p className="text-slate-400 leading-relaxed text-sm">{module.description}</p>
                  </div>
                </div>
              </Link>
            ))}
          </div>
        </div>

        {/* Backend Integration Info */}
        <div className="bg-gradient-to-r from-slate-900/50 to-slate-800/50 p-6 rounded-xl border border-slate-700">
          <div className="flex items-center gap-3 mb-4">
            <Activity className="w-6 h-6 text-emerald-400" />
            <h3 className="text-lg font-bold text-slate-200">حالة الاتصال الخلفي</h3>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="bg-slate-900/50 p-4 rounded-lg border border-emerald-500/30">
              <div className="text-2xl font-bold text-emerald-400">68+</div>
              <div className="text-sm text-slate-400 mt-1">وحدات خلفية نشطة</div>
            </div>
            <div className="bg-slate-900/50 p-4 rounded-lg border border-blue-500/30">
              <div className="text-2xl font-bold text-blue-400">15+</div>
              <div className="text-sm text-slate-400 mt-1">واجهات API متاحة</div>
            </div>
            <div className="bg-slate-900/50 p-4 rounded-lg border border-purple-500/30">
              <div className="text-2xl font-bold text-purple-400">7</div>
              <div className="text-sm text-slate-400 mt-1">فئات ذكية رئيسية</div>
            </div>
            <div className="bg-slate-900/50 p-4 rounded-lg border border-amber-500/30">
              <div className="text-2xl font-bold text-amber-400">متصل</div>
              <div className="text-sm text-slate-400 mt-1">FastAPI Backend</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
