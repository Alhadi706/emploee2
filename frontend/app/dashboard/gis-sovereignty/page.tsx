'use client';

import React from 'react';
import { Satellite, Map as MapIcon, ShieldAlert, MonitorPlay, Database, Activity } from 'lucide-react';
import Link from 'next/link';

export default function GISHub() {
  const modules = [
    {
      id: 'command-center',
      title: 'Command Center',
      titleAr: 'مركز القيادة',
      description: 'مراقبة حية، لوحات تحكم للمؤشرات الجغرافية الحيوية، ورصد التحركات',
      icon: <MonitorPlay className="w-12 h-12 text-blue-500" />,
      color: 'border-blue-500/30 hover:border-blue-500',
      href: '/dashboard/gis-sovereignty/command-center'
    },
    {
      id: 'engineering-workspace',
      title: 'Engineering Workspace',
      titleAr: 'مساحة العمل الهندسية',
      description: 'بيئة رسم وتعديل احترافية للخرائط، إدارة الطبقات، وتحديث قواعد البيانات المكانية',
      icon: <MapIcon className="w-12 h-12 text-emerald-500" />,
      color: 'border-emerald-500/30 hover:border-emerald-500',
      href: '/dashboard/gis-sovereignty/engineering-workspace'
    },
    {
      id: 'spatial-analytics',
      title: 'Spatial Analytics',
      titleAr: 'التحليل المكاني',
      description: 'تحليل التضاريس، كشف التوسع العمراني، استعلامات متقدمة',
      icon: <Activity className="w-12 h-12 text-purple-500" />,
      color: 'border-purple-500/30 hover:border-purple-500',
      href: '/dashboard/gis-sovereignty/spatial-analytics'
    },
    {
      id: 'satellite-monitor',
      title: 'Satellite Monitoring',
      titleAr: 'مراقبة الأقمار الصناعية',
      description: 'استقبال البيانات الفضائية الحية، تحليل التغير البيئي، صور Sentinel/Landsat',
      icon: <Satellite className="w-12 h-12 text-amber-500" />,
      color: 'border-amber-500/30 hover:border-amber-500',
      href: '/dashboard/gis-sovereignty/satellite-monitor'
    },
  ];

  return (
    <div className="min-h-[calc(100vh-80px)] bg-slate-950 flex flex-col items-center justify-center p-8 bg-[url('/grid-bg.svg')] bg-fixed relative overflow-hidden">
      
      {/* Background glow */}
      <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[400px] bg-blue-900/20 blur-[120px] rounded-full pointer-events-none"></div>

      {/* Header */}
      <div className="text-center mb-16 space-y-4 relative z-10">
        <div className="inline-flex items-center justify-center w-20 h-20 rounded-full bg-slate-900 border border-slate-700 mb-6 shadow-2xl">
          <ShieldAlert className="w-10 h-10 text-slate-300" />
        </div>
        <h1 className="text-5xl font-bold text-white drop-shadow-lg">
          السيادة الجغرافية
        </h1>
        <p className="text-slate-400 text-lg font-light tracking-wide uppercase">
          Geospatial Sovereignty Subsystem
        </p>
      </div>

      {/* Card Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-8 max-w-5xl w-full relative z-10">
        {modules.map((module) => (
          <Link 
            key={module.id}
            href={module.href}
            className={`
              relative group bg-slate-900/50 backdrop-blur-sm border ${module.color}
              rounded-2xl p-8 transition-all duration-300 hover:scale-105 hover:bg-slate-800/80 hover:shadow-2xl
              flex items-start gap-6 cursor-pointer
            `}
          >
            <div className="shrink-0 bg-slate-950/50 p-4 rounded-xl border border-slate-800 group-hover:scale-110 transition-transform duration-300 shadow-xl">
              {module.icon}
            </div>
            <div className="flex flex-col text-right w-full">
              <h3 className="text-2xl font-bold text-slate-100 mb-1 group-hover:text-white transition-colors">
                {module.titleAr}
              </h3>
              <span className="text-xs text-slate-500 font-mono tracking-wider mb-4 uppercase">{module.title}</span>
              <p className="text-sm text-slate-400 leading-relaxed font-light">
                {module.description}
              </p>
            </div>
            {/* Hover Glow Effect */}
            <div className={`absolute inset-0 rounded-2xl opacity-0 group-hover:opacity-10 transition-opacity bg-gradient-to-br from-white/5 to-transparent pointer-events-none`}></div>
          </Link>
        ))}
      </div>
    </div>
  );
}
