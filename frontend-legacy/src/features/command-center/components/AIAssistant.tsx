import React, { useState, useRef, useEffect } from 'react';
import { Brain, Zap, Sparkles, Loader2, AlertCircle, Activity, ShieldAlert, Target } from 'lucide-react';
import { brainV2API, BrainV2Response } from '@/lib/api';
import { useAuthStore } from '@/stores/authStore';

interface Message {
  id: string;
  role: 'user' | 'assistant' | 'error';
  text: string;
  meta?: {
    intent?: string;
    source?: string;
    count?: number;
    ms?: number;
    sql?: string;
  };
}

const QUICK_QUESTIONS = [
  { label: 'عدد الموظفين', q: 'كم عدد الموظفين؟' },
  { label: 'حالة المشاريع', q: 'ما حالة المشاريع النشطة؟' },
  { label: 'تنبيهات المخاطر', q: 'ما آخر تنبيهات المخاطر؟' },
  { label: 'ملخص اليوم', q: 'شن وضع المؤسسة اليوم؟' },
];

function IntentBadge({ intent }: { intent?: string }) {
  if (!intent) return null;
  const colors: Record<string, string> = {
    QUERY:   'bg-blue-500/20 text-blue-300 border-blue-500/30',
    ACTION:  'bg-orange-500/20 text-orange-300 border-orange-500/30',
    MONITOR: 'bg-yellow-500/20 text-yellow-300 border-yellow-500/30',
    ANALYZE: 'bg-purple-500/20 text-purple-300 border-purple-500/30',
    SUMMARY: 'bg-cyan-500/20 text-cyan-300 border-cyan-500/30',
    HEALTH:  'bg-green-500/20 text-green-300 border-green-500/30',
    GIS:     'bg-emerald-500/20 text-emerald-300 border-emerald-500/30',
  };
  return (
    <span className={`inline-block text-[10px] px-1.5 py-0.5 rounded border font-mono ${colors[intent] ?? 'bg-slate-700 text-slate-400 border-slate-600'}`}>
      {intent}
    </span>
  );
}

export default function AIAssistant() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'welcome',
      role: 'assistant',
      text: 'مرحباً! أنا Brain V2. اسألني عن الموظفين، المشاريع، الأصول، أوامر الصيانة، أو أي بيانات في النظام.',
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const { user } = useAuthStore();

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const sendQuestion = async (question: string) => {
    if (!question.trim() || loading) return;
    const q = question.trim();
    setInput('');

    const userMsg: Message = { id: Date.now().toString(), role: 'user', text: q };
    setMessages((m) => [...m, userMsg]);
    setLoading(true);

    try {
      const data: BrainV2Response = await brainV2API.ask(q, {
        role: user?.role ?? undefined,
        userId: user?.id ? String(user.id) : undefined,
      });

      const ms = data.metadata?.total_ms ?? data.metadata?.processing_ms;
      setMessages((m) => [
        ...m,
        {
          id: Date.now().toString() + '_r',
          role: 'assistant',
          text: data.answer || '(لا توجد إجابة)',
          meta: {
            intent: data.intent,
            source: data.source,
            count:  data.count,
            ms,
            sql:    data.sql,
          },
        },
      ]);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      setMessages((m) => [
        ...m,
        { id: Date.now().toString() + '_e', role: 'error', text: `خطأ: ${msg}` },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendQuestion(input);
    }
  };

  return (
    <aside className="w-80 bg-slate-900/90 backdrop-blur-md border-l border-slate-800 flex flex-col z-30 shrink-0 h-full">
      {/* Header */}
      <div className="p-4 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="p-1.5 bg-purple-500/20 rounded border border-purple-500/30">
            <Brain className="w-4 h-4 text-purple-400" />
          </div>
          <div>
            <h2 className="font-semibold text-sm tracking-wide text-white">BRAIN V2</h2>
            <p className="text-[10px] text-purple-400/80">AI Assistant (Live)</p>
          </div>
        </div>
        <span className="flex h-2 w-2 rounded-full bg-green-500 shadow-[0_0_8px_#22c55e]" title="متصل بقاعدة البيانات" />
      </div>

      {/* Quick Actions */}
      <div className="p-3 border-b border-slate-800 bg-slate-950/30">
        <span className="text-[10px] font-semibold text-slate-500 uppercase tracking-widest mb-2 block">أسئلة سريعة</span>
        <div className="flex flex-wrap gap-1.5">
          {QUICK_QUESTIONS.map(({ label, q }) => (
            <button
              key={q}
              disabled={loading}
              onClick={() => sendQuestion(q)}
              className="flex items-center gap-1 px-2 py-1 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded text-xs text-slate-300 transition-colors disabled:opacity-40"
            >
              {label === 'عدد الموظفين' && <Activity className="w-3 h-3 text-cyan-400" />}
              {label === 'حالة المشاريع' && <Target className="w-3 h-3 text-purple-400" />}
              {label === 'تنبيهات المخاطر' && <ShieldAlert className="w-3 h-3 text-orange-400" />}
              {label === 'ملخص اليوم' && <Sparkles className="w-3 h-3 text-yellow-400" />}
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {messages.map((msg) => (
          <div key={msg.id} className={`flex items-start gap-2 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            {msg.role !== 'user' && (
              <div className="w-6 h-6 rounded bg-purple-500/20 border border-purple-500/30 flex items-center justify-center shrink-0 mt-0.5">
                {msg.role === 'error'
                  ? <AlertCircle className="w-3 h-3 text-red-400" />
                  : <Sparkles className="w-3 h-3 text-purple-400" />
                }
              </div>
            )}

            <div className={`max-w-[85%] ${
              msg.role === 'user'
                ? 'bg-slate-800 border border-slate-700 text-slate-200'
                : msg.role === 'error'
                ? 'bg-red-950/40 border border-red-800/50 text-red-300'
                : 'bg-slate-900 border border-purple-500/20 text-slate-300'
            } p-3 rounded-lg text-sm whitespace-pre-wrap`}>
              {msg.text}

              {/* Meta badges */}
              {msg.meta && (
                <div className="mt-2 pt-2 border-t border-slate-800/50 flex flex-wrap items-center gap-1.5">
                  <IntentBadge intent={msg.meta.intent} />
                  {msg.meta.source && (
                    <span className="text-[10px] text-slate-500 font-mono">src:{msg.meta.source}</span>
                  )}
                  {msg.meta.count !== undefined && msg.meta.count > 0 && (
                    <span className="text-[10px] text-slate-500 font-mono">n={msg.meta.count}</span>
                  )}
                  {msg.meta.ms !== undefined && (
                    <span className="text-[10px] text-slate-600 font-mono">{msg.meta.ms}ms</span>
                  )}
                </div>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex items-center gap-2 text-purple-400">
            <Loader2 className="w-4 h-4 animate-spin" />
            <span className="text-xs">يعالج Brain V2…</span>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="p-4 border-t border-slate-800 bg-slate-950 relative">
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={loading}
          placeholder="اسألني عن الموظفين، الأصول، المشاريع… (Enter للإرسال)"
          className="w-full bg-slate-900 border border-slate-800 rounded-lg pl-3 pr-10 py-3 text-sm focus:outline-none focus:border-purple-500 focus:ring-1 focus:ring-purple-500 text-white resize-none scrollbar-hide disabled:opacity-50"
          rows={2}
          dir="auto"
        />
        <button
          onClick={() => sendQuestion(input)}
          disabled={loading || !input.trim()}
          className="absolute right-6 bottom-6 text-purple-500 hover:text-purple-400 transition-colors bg-purple-500/10 p-1.5 rounded disabled:opacity-40"
        >
          {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Zap className="w-4 h-4" />}
        </button>
      </div>
    </aside>
  );
}
