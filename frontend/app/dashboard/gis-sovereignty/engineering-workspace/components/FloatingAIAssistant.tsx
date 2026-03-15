'use client';

import React, { useState } from 'react';
import { Bot, X, Send, Sparkles, MapPin } from 'lucide-react';

export default function FloatingAIAssistant() {
  const [isOpen, setIsOpen] = useState(false);
  const [mode, setMode] = useState<'chat' | 'geo'>('chat');

  if (!isOpen) {
    return (
      <button 
        onClick={() => setIsOpen(true)}
        className="absolute bottom-12 left-6 z-[100] bg-gradient-to-r from-purple-600 to-indigo-600 p-4 rounded-full shadow-2xl hover:scale-110 transition-transform group border border-purple-400/30"
        title="استشر المساعد الذكي"
      >
        <Bot className="text-white w-7 h-7 group-hover:animate-pulse" />
        <span className="absolute -top-1 -right-1 w-3.5 h-3.5 bg-emerald-500 rounded-full border-2 border-slate-900"></span>
      </button>
    );
  }

  return (
    <div className="absolute bottom-12 left-6 z-[100] w-96 h-[550px] bg-slate-900 border border-slate-700 rounded-2xl shadow-2xl flex flex-col overflow-hidden shadow-purple-900/20">
      {/* Header */}
      <div className="h-16 bg-slate-950 border-b border-slate-800 flex items-center justify-between px-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-full bg-purple-500/20 flex items-center justify-center border border-purple-500/30">
            <Bot className="text-purple-400 w-5 h-5" />
          </div>
          <div>
            <h3 className="font-bold text-slate-200 text-sm">المساعد الجغرافي (AI)</h3>
            <p className="text-xs text-emerald-400 flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 inline-block"></span>
              متصل وقيد الاستماع
            </p>
          </div>
        </div>
        <button 
          onClick={() => setIsOpen(false)}
          className="text-slate-400 hover:text-white p-2 rounded-lg hover:bg-slate-800 transition-colors"
        >
          <X size={18} />
        </button>
      </div>

      {/* Mode Switches */}
      <div className="flex border-b border-slate-800 bg-slate-900/50">
        <button 
          onClick={() => setMode('chat')}
          className={`flex-1 py-2 text-xs font-medium border-b-2 transition-colors ${mode === 'chat' ? 'border-purple-500 text-purple-400' : 'border-transparent text-slate-500 hover:text-slate-300'}`}
        >
          محادثة عامة
        </button>
        <button 
          onClick={() => setMode('geo')}
          className={`flex-1 flex items-center justify-center gap-1 py-2 text-xs font-medium border-b-2 transition-colors ${mode === 'geo' ? 'border-emerald-500 text-emerald-400' : 'border-transparent text-slate-500 hover:text-slate-300'}`}
        >
          <MapPin size={12} /> تحليل الخريطة
        </button>
      </div>

      {/* Chat History Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        <div className="flex items-start gap-3">
          <div className="w-8 h-8 rounded-full bg-purple-500/20 flex-shrink-0 flex items-center justify-center mt-1">
            <Bot className="w-4 h-4 text-purple-400" />
          </div>
          <div className="bg-slate-800 p-3 rounded-2xl rounded-tr-sm text-sm text-slate-300 leading-relaxed border border-slate-700/50 shadow-sm">
            مرحباً! أنا المساعد الذكي الخاص بنظام <strong>السيادة الجغرافية</strong>. كيف يمكنني مساعدتك اليوم؟ 
            <br/><br/>
            يمكنني تحليل الطبقات، البحث عن الإحداثيات، أو مساعدتك في أدوات الرسم.
          </div>
        </div>
      </div>

      {/* Input Area */}
      <div className="p-3 bg-slate-950 border-t border-slate-800">
        <div className="flex items-center gap-2 bg-slate-900 border border-slate-700 rounded-xl p-2 focus-within:border-purple-500/50 focus-within:ring-1 focus-within:ring-purple-500/20 transition-all">
          <button className="text-slate-400 hover:text-purple-400 p-1.5 transition-colors">
            <Sparkles size={18} />
          </button>
          <input 
            type="text" 
            placeholder="اقترح تحليل المنطقة المحددة..." 
            className="flex-1 bg-transparent border-none text-sm text-slate-200 focus:outline-none placeholder-slate-600"
          />
          <button className="bg-purple-600 hover:bg-purple-500 text-white p-2 rounded-lg transition-colors">
            <Send size={16} className="rotate-180" />
          </button>
        </div>
      </div>
    </div>
  );
}
