'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { Home, Bot, Globe2, Building2, ChevronRight, ChevronLeft } from 'lucide-react';
import { usePathname } from 'next/navigation';

export default function Sidebar({ className }: { className?: string }) {
  const [isCollapsed, setIsCollapsed] = useState(true); // Collapsed by default to save space
  const pathname = usePathname();

  return (
    <aside className={`${isCollapsed ? 'w-20' : 'w-64'} bg-slate-950 border-l border-slate-800 flex flex-col h-screen transition-all duration-300 z-50 shrink-0 ${className || ''}`}>
      <div className={`p-4 border-b border-slate-800 flex items-center ${isCollapsed ? 'justify-center' : 'justify-between'} h-20`}>
        {!isCollapsed && (
          <div>
            <h1 className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-cyan-300">
              D-Me.ly
            </h1>
            <p className="text-[10px] text-slate-500 mt-1 whitespace-nowrap">Digital Employees as a Service</p>
          </div>
        )}
        {isCollapsed && (
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-blue-600 to-cyan-500 flex items-center justify-center font-bold text-white shadow-lg text-lg">
            D
          </div>
        )}
      </div>

      {/* Collapse Toggle Button */}
      <button 
        onClick={() => setIsCollapsed(!isCollapsed)}
        className="absolute left-[-16px] top-6 w-8 h-8 bg-slate-800 border border-slate-700 rounded-full flex items-center justify-center text-slate-400 hover:text-white hover:bg-slate-700 z-50 shadow-md transition-colors"
      >
        {isCollapsed ? <ChevronRight size={18} /> : <ChevronLeft size={18} />}
      </button>
      
      <nav className="flex-1 p-3 space-y-2 overflow-y-auto overflow-x-hidden mt-4">
        <NavItem href="/" icon={<Home className="w-5 h-5 shrink-0" />} label="الرئيسية" isCollapsed={isCollapsed} active={pathname === '/'} />
        <NavItem href="/dashboard/ai-assistant" icon={<Bot className="w-5 h-5 shrink-0" />} label="المساعد الذكي" isCollapsed={isCollapsed} active={pathname === '/dashboard/ai-assistant'} />
        <NavItem href="/dashboard/gis-sovereignty/engineering-workspace" icon={<Globe2 className="w-5 h-5 shrink-0" />} label="السيادة الجغرافية" isCollapsed={isCollapsed} active={pathname?.includes('/gis-sovereignty')} />
        <NavItem href="/dashboard/admin-gateway" icon={<Building2 className="w-5 h-5 shrink-0" />} label="النظام الإداري" isCollapsed={isCollapsed} active={pathname?.includes('/admin-gateway')} />
      </nav>
      
      <div className="p-4 border-t border-slate-800 mt-auto flex justify-center">
        <div className={`flex items-center ${isCollapsed ? 'justify-center' : 'gap-3 w-full'}`}>
          <div className="w-9 h-9 rounded-full bg-blue-600 flex items-center justify-center text-sm font-bold shrink-0 shadow-inner">A</div>
          {!isCollapsed && (
            <div className="overflow-hidden">
              <p className="text-sm font-medium text-slate-200 truncate">Administrator</p>
              <p className="text-xs text-slate-500 truncate">admin@d-me.ly</p>
            </div>
          )}
        </div>
      </div>
    </aside>
  );
}

function NavItem({ href, icon, label, active, isCollapsed }: { href: string; icon: React.ReactNode; label: string; active?: boolean; isCollapsed: boolean }) {
  return (
    <Link 
      href={href} 
      title={isCollapsed ? label : undefined}
      className={`flex items-center gap-3 px-3 py-3 rounded-xl transition-all duration-200 group relative
        ${active ? 'bg-blue-600/20 text-blue-400 border border-blue-500/30' : 'hover:bg-slate-800 text-slate-400 hover:text-slate-200 hover:border-slate-700/50 border border-transparent'}`}
    >
      <div className={`${active ? 'text-blue-400' : 'text-slate-500 group-hover:text-cyan-400 transition-colors'}`}>
        {icon}
      </div>
      
      {!isCollapsed && (
        <>
          <span className="font-medium text-sm whitespace-nowrap">{label}</span>
          {active && <span className="mr-auto w-1.5 h-1.5 rounded-full bg-blue-400 shadow-[0_0_8px_rgba(96,165,250,0.8)]"></span>}
        </>
      )}
    </Link>
  );
}
