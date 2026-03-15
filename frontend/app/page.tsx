import Link from 'next/link';
import { Bot, Globe2, Building2, Brain } from 'lucide-react';

export default function Home() {
  return (
    <div className="flex flex-col items-center justify-center min-h-[80vh] gap-12">
      
      {/* Hero Section */}
      <div className="text-center space-y-4">
        <div className="text-6xl mb-4">⚡</div>
        <h1 className="text-4xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-white to-slate-400">
          المركز التنفيذي
        </h1>
        <p className="text-slate-400 text-lg">بوابة القيادة والتحكم الشامل</p>
        
        <div className="flex items-center justify-center gap-2 text-sm bg-slate-800/50 py-2 px-4 rounded-full border border-slate-700/50 w-fit mx-auto">
          <span>مرحباً Administrator</span>
          <span className="text-yellow-400">👋</span>
        </div>
      </div>

      {/* Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8 max-w-7xl w-full px-4">
        
        {/* Card 1: Smart Assistant */}
        <Link href="/dashboard/ai-assistant" 
          className="group relative bg-slate-800/40 hover:bg-slate-800/60 border border-slate-700 hover:border-purple-500/50 rounded-2xl p-8 transition-all duration-300 hover:transform hover:-translate-y-1">
          <div className="absolute inset-0 bg-gradient-to-br from-purple-500/5 to-pink-500/5 rounded-2xl opacity-0 group-hover:opacity-100 transition-opacity"></div>
          <div className="flex flex-col items-center text-center gap-6 relative z-10">
            <div className="w-20 h-20 bg-purple-500/10 rounded-2xl flex items-center justify-center border border-purple-500/20 group-hover:bg-purple-500/20 transition-colors">
              <Bot className="w-10 h-10 text-purple-400" />
            </div>
            <div>
              <h3 className="text-xl font-bold text-white mb-2">المساعد الذكي</h3>
              <p className="text-slate-400 text-sm leading-relaxed">
                القوة العاملة الذكية - موظفون رقميون بقدرات معالجة لغوية متقدمة
              </p>
            </div>
          </div>
        </Link>
        
        {/* Card 2: GIS Sovereignty */}
        <Link href="/dashboard/gis-sovereignty"
          className="group relative bg-slate-800/40 hover:bg-slate-800/60 border border-slate-700 hover:border-emerald-500/50 rounded-2xl p-8 transition-all duration-300 hover:transform hover:-translate-y-1">
          <div className="absolute inset-0 bg-gradient-to-br from-emerald-500/5 to-teal-500/5 rounded-2xl opacity-0 group-hover:opacity-100 transition-opacity"></div>
          <div className="flex flex-col items-center text-center gap-6 relative z-10">
            <div className="w-20 h-20 bg-emerald-500/10 rounded-2xl flex items-center justify-center border border-emerald-500/20 group-hover:bg-emerald-500/20 transition-colors">
              <Globe2 className="w-10 h-10 text-emerald-400" />
            </div>
            <div>
              <h3 className="text-xl font-bold text-white mb-2">السيادة الجغرافية</h3>
              <p className="text-slate-400 text-sm leading-relaxed">
                منصة التحليل الجغرافي المتقدم والخرائط التفاعلية الذكية
              </p>
            </div>
          </div>
        </Link>
        
        {/* Card 3: Admin & Finance */}
        <Link href="/dashboard/admin-gateway"
          className="group relative bg-slate-800/40 hover:bg-slate-800/60 border border-slate-700 hover:border-blue-500/50 rounded-2xl p-8 transition-all duration-300 hover:transform hover:-translate-y-1">
          <div className="absolute inset-0 bg-gradient-to-br from-blue-500/5 to-indigo-500/5 rounded-2xl opacity-0 group-hover:opacity-100 transition-opacity"></div>
          <div className="flex flex-col items-center text-center gap-6 relative z-10">
            <div className="w-20 h-20 bg-blue-500/10 rounded-2xl flex items-center justify-center border border-blue-500/20 group-hover:bg-blue-500/20 transition-colors">
              <Building2 className="w-10 h-10 text-blue-400" />
            </div>
            <div>
              <h3 className="text-xl font-bold text-white mb-2">النظام الإداري والمالي</h3>
              <p className="text-slate-400 text-sm leading-relaxed">
                البوابة الشاملة لإدارة الموارد البشرية، المالية، الأصول، والمشتريات
              </p>
            </div>
          </div>
        </Link>

        {/* Card 4: Platform Intelligence */}
        <Link href="/dashboard/admin-gateway/platform-intelligence"
          className="group relative bg-slate-800/40 hover:bg-slate-800/60 border border-slate-700 hover:border-fuchsia-500/50 rounded-2xl p-8 transition-all duration-300 hover:transform hover:-translate-y-1">
          <div className="absolute inset-0 bg-gradient-to-br from-fuchsia-500/5 to-purple-500/5 rounded-2xl opacity-0 group-hover:opacity-100 transition-opacity"></div>
          <div className="flex flex-col items-center text-center gap-6 relative z-10">
            <div className="w-20 h-20 bg-fuchsia-500/10 rounded-2xl flex items-center justify-center border border-fuchsia-500/20 group-hover:bg-fuchsia-500/20 transition-colors">
              <Brain className="w-10 h-10 text-fuchsia-400" />
            </div>
            <div>
              <h3 className="text-xl font-bold text-white mb-2">منصة الذكاء الرقمي</h3>
              <p className="text-slate-400 text-sm leading-relaxed">
                الذكاء الاصطناعي، التحليلات التنبؤية، المراقبة، ومحاكاة السيناريوهات
              </p>
            </div>
          </div>
        </Link>
        
      </div>

    </div>
  );
}
