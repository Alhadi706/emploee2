import React from 'react';
import { Menu, Search, Bell, ChevronRight, User, Globe, LayoutDashboard, Map as MapIcon, BarChart3 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { NavLink, useParams } from 'react-router-dom';

export default function TopBar() {
  const { t, i18n } = useTranslation();
  const { projectId = '1' } = useParams();

  const toggleLanguage = () => {
    const newLang = i18n.language === 'ar' ? 'en' : 'ar';
    i18n.changeLanguage(newLang);
  };

  return (
    <header className="h-14 border-b border-slate-800 bg-slate-900/90 backdrop-blur-md flex items-center justify-between px-4 z-40 shrink-0">
      <div className="flex items-center gap-4">
        <Menu className="w-5 h-5 text-slate-400 cursor-pointer hover:text-cyan-400 transition-colors" />
        
        {/* Project Breadcrumb / Selector */}
        <div className="flex items-center gap-2 text-sm">
          <span className="font-semibold text-cyan-500 cursor-pointer hover:text-cyan-400">{t('topbar.libya')}</span>
          <ChevronRight className="w-4 h-4 text-slate-600 rtl:rotate-180" />
          <span className="text-slate-300 font-medium cursor-pointer hover:text-white">{t('topbar.gmmra')}</span>
          <ChevronRight className="w-4 h-4 text-slate-600 rtl:rotate-180" />
          <select className="bg-slate-950 border border-slate-700 text-white text-sm rounded px-3 py-1 outline-none focus:border-cyan-500 appearance-none cursor-pointer">
            <option>{t('topbar.system1')}</option>
            <option>{t('topbar.system2')}</option>
            <option>{t('topbar.system3')}</option>
            <option>{t('topbar.system4')}</option>
          </select>
        </div>
      </div>
      
      {/* Module Navigation */}
      <div className="flex items-center gap-1 bg-slate-950 p-1 rounded-lg border border-slate-800 absolute left-1/2 -translate-x-1/2">
        <NavLink 
          to="/command-center" 
          className={({isActive}) => `flex items-center gap-2 px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${isActive ? 'bg-cyan-500/20 text-cyan-400' : 'text-slate-400 hover:text-white hover:bg-slate-800'}`}
        >
          <LayoutDashboard className="w-4 h-4" />
          Command Center
        </NavLink>
        <NavLink 
          to={`/projects/${projectId}/workspace`} 
          className={({isActive}) => `flex items-center gap-2 px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${isActive ? 'bg-cyan-500/20 text-cyan-400' : 'text-slate-400 hover:text-white hover:bg-slate-800'}`}
        >
          <MapIcon className="w-4 h-4" />
          Engineering Workspace
        </NavLink>
        <NavLink 
          to={`/projects/${projectId}/analytics`} 
          className={({isActive}) => `flex items-center gap-2 px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${isActive ? 'bg-cyan-500/20 text-cyan-400' : 'text-slate-400 hover:text-white hover:bg-slate-800'}`}
        >
          <BarChart3 className="w-4 h-4" />
          Analytics
        </NavLink>
      </div>

      <div className="flex items-center gap-6">
        {/* Global Search */}
        <div className="relative group hidden lg:block">
          <Search className="w-4 h-4 absolute ltr:left-3 rtl:right-3 top-1.5 text-slate-500 group-focus-within:text-cyan-500 transition-colors" />
          <input 
            type="text" 
            placeholder={t('topbar.search')} 
            className="bg-slate-950 border border-slate-800 rounded-full ltr:pl-9 ltr:pr-4 rtl:pr-9 rtl:pl-4 py-1 text-sm focus:outline-none focus:border-cyan-500 focus:ring-1 focus:ring-cyan-500 w-64 text-white transition-all placeholder:text-slate-600"
          />
        </div>

        {/* Action Icons */}
        <div className="flex items-center gap-4 ltr:border-l rtl:border-r border-slate-800 ltr:pl-6 rtl:pr-6">
          <button onClick={toggleLanguage} className="flex items-center gap-1 text-slate-400 hover:text-white transition-colors">
            <Globe className="w-4 h-4" />
            <span className="text-xs uppercase font-bold">{i18n.language === 'ar' ? 'EN' : 'عربي'}</span>
          </button>

          <div className="relative cursor-pointer group">
            <Bell className="w-5 h-5 text-slate-400 group-hover:text-white transition-colors" />
            <span className="absolute -top-1 -right-1 flex h-3 w-3">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-orange-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-3 w-3 bg-orange-500 border-2 border-slate-900"></span>
            </span>
          </div>
          
          <div className="flex items-center gap-2 cursor-pointer group">
            <div className="w-8 h-8 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center group-hover:border-cyan-500 transition-colors">
              <User className="w-4 h-4 text-slate-400 group-hover:text-cyan-400" />
            </div>
            <div className="flex flex-col hidden md:flex">
              <span className="text-xs font-semibold text-white">Eng. Ahmed</span>
              <span className="text-[10px] text-slate-500">{t('topbar.role')}</span>
            </div>
          </div>
        </div>
      </div>
    </header>
  );
}
