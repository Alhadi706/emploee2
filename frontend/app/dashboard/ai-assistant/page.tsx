'use client';

import React, { useState, useRef, useEffect } from 'react';
import { Send, Bot, Sparkles, Loader2, Settings, ChevronDown, CheckCircle2, AlertCircle } from 'lucide-react';
import { 
  ContextMode, 
  detectContextFromRoute, 
  getContextGreeting, 
  buildContextPayload,
  saveContext,
  loadContext
} from '@/lib/aiContext';
import { aiAPI } from '@/lib/aiAPI';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  mode?: string;
  confidence?: number;
}

interface AIResponse {
  answer: string;
  mode: string;
  confidence: number;
  metadata: {
    has_context: boolean;
    user_id: string;
    employee_type: string;
  };
  suggestions?: string[];
}

export default function AIAssistantPage() {
  // Initialize context from session or route
  const initialMode = typeof window !== 'undefined' 
    ? detectContextFromRoute(window.location.pathname)
    : 'generic';

  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [contextMode, setContextMode] = useState<ContextMode>(initialMode);
  const [showSettings, setShowSettings] = useState(false);
  const [backendStatus, setBackendStatus] = useState<'connected' | 'disconnected' | 'checking'>('checking');
  const [panelCollapsed, setPanelCollapsed] = useState(false); // New: Panel collapse state
  
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Initialize: Load context and check backend
  useEffect(() => {
    const savedContext = loadContext();
    if (savedContext) {
      setContextMode(savedContext.mode);
    }

    // Add welcome message
    const welcomeMessage: Message = {
      id: Date.now().toString(),
      role: 'assistant',
      content: getContextGreeting(savedContext?.mode || initialMode),
      timestamp: new Date(),
      mode: 'system',
      confidence: 1.0
    };
    setMessages([welcomeMessage]);

    // Check backend health
    checkBackendHealth();
  }, []);

  // Save context when mode changes
  useEffect(() => {
    saveContext({
      mode: contextMode,
      page: window.location.pathname
    });
  }, [contextMode]);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Check Backend Health
  const checkBackendHealth = async () => {
    try {
      await aiAPI.intelligenceHealth();
      setBackendStatus('connected');
    } catch (error) {
      console.error('Backend health check failed:', error);
      setBackendStatus('disconnected');
    }
  };

  // Auto-resize textarea
  useEffect(() => {
    if (inputRef.current) {
      inputRef.current.style.height = 'auto';
      inputRef.current.style.height = inputRef.current.scrollHeight + 'px';
    }
  }, [inputValue]);

  const handleSendMessage = async () => {
    if (!inputValue.trim() || isLoading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: inputValue,
      timestamp: new Date()
    };

    setMessages(prev => [...prev, userMessage]);
    setInputValue('');
    setIsLoading(true);

    try {
      // Call AI Assistant API via Next.js proxy (routes to backend /ask)
      const data = await aiAPI.ask({
        question: inputValue,
        user_id: 'web_user',
        employee_type: 'generic',
        context: contextMode ? buildContextPayload(contextMode) : {}
      });

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: data.answer,
        timestamp: new Date(),
        mode: data.mode || 'general',
        confidence: data.confidence || 0.9
      };

      setMessages(prev => [...prev, assistantMessage]);

      // ✅ Clean UI: Removed suggestions and metadata debug info

    } catch (error) {
      console.error('Error sending message:', error);
      
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: `❌ عذراً، حدث خطأ في الاتصال بالنظام:\n${error instanceof Error ? error.message : 'خطأ غير معروف'}\n\nتحقق من حالة الاتصال بالـ Intelligence API`,
        timestamp: new Date(),
        mode: 'error',
        confidence: 0
      };
      
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const getModeIcon = (mode: ContextMode) => {
    const icons = {
      generic: '🤖',
      gis: '🗺️',
      satellite: '🛰️',
      terrain: '⛰️',
      admin: '👔',
      finance: '💰'
    };
    return icons[mode] || '🤖';
  };

  const getModeLabel = (mode: ContextMode) => {
    const labels = {
      generic: 'عام',
      gis: 'نظم المعلومات الجغرافية',
      satellite: 'صور الأقمار الصناعية',
      terrain: 'التضاريس والخرائط',
      admin: 'الإدارة والموارد البشرية',
      finance: 'المالية والمحاسبة'
    };
    return labels[mode] || 'عام';
  };

  return (
    <div className="h-screen flex">
      {/* ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ */}
      {/* LEFT SIDE: AI COMMAND PANEL */}
      {/* ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ */}
      <div 
        className={`flex flex-col bg-white border-r border-slate-200 transition-all duration-300 ${
          panelCollapsed ? 'w-16' : 'w-96'
        }`}
      >
        {/* Panel Header */}
        <div className="bg-slate-50 border-b border-slate-200 p-4">
          {!panelCollapsed ? (
            <>
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-blue-600 rounded-xl flex items-center justify-center shadow-sm">
                    <Bot className="w-5 h-5 text-white" />
                  </div>
                  <div>
                    <h2 className="text-lg font-bold text-slate-800 flex items-center gap-2">
                      مساعد AI
                    </h2>
                    <p className="text-xs text-slate-500">Digital Assistant</p>
                  </div>
                </div>
                
                {/* Collapse button */}
                <button
                  onClick={() => setPanelCollapsed(true)}
                  className="p-2 hover:bg-slate-100 rounded-lg transition-colors"
                  title="إخفاء اللوحة"
                >
                  <ChevronDown className="w-4 h-4 text-slate-400 rotate-90" />
                </button>
              </div>

              {/* Status Indicator */}
              <div className="flex items-center gap-2 text-xs">
                <div className={`flex items-center gap-2 px-2 py-1 rounded-md flex-1 ${
                  backendStatus === 'connected' 
                    ? 'bg-green-50 border border-green-200' 
                    : backendStatus === 'disconnected'
                    ? 'bg-red-50 border border-red-200'
                    : 'bg-yellow-50 border border-yellow-200'
                }`}>
                  {backendStatus === 'connected' ? (
                    <>
                      <CheckCircle2 className="w-3 h-3 text-green-600" />
                      <span className="text-green-700">متصل</span>
                    </>
                  ) : backendStatus === 'disconnected' ? (
                    <>
                      <AlertCircle className="w-3 h-3 text-red-600" />
                      <span className="text-red-700">غير متصل</span>
                    </>
                  ) : (
                    <>
                      <Loader2 className="w-3 h-3 text-yellow-600 animate-spin" />
                      <span className="text-yellow-700">تحقق...</span>
                    </>
                  )}
                </div>
              </div>
            </>
          ) : (
            /* Collapsed state */
            <button
              onClick={() => setPanelCollapsed(false)}
              className="w-full flex items-center justify-center p-2 hover:bg-slate-100 rounded-lg transition-colors"
              title="إظهار اللوحة"
            >
              <Bot className="w-5 h-5 text-blue-600" />
            </button>
          )}
        </div>

        {/* Messages Container */}
        {!panelCollapsed && (
          <>
            <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-slate-50">
              {messages.map((message) => (
                <div
                  key={message.id}
                  className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  <div
                    className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm shadow-sm ${
                      message.role === 'user'
                        ? 'bg-blue-600 text-white'
                        : message.mode === 'error'
                        ? 'bg-red-50 border border-red-200 text-red-800'
                        : 'bg-white border border-slate-200 text-slate-800'
                    }`}
                  >
                    <div className="whitespace-pre-wrap leading-relaxed">
                      {message.content}
                    </div>
                  </div>
                </div>
              ))}

              {isLoading && (
                <div className="flex justify-start">
                  <div className="bg-white border border-slate-200 rounded-2xl px-4 py-3 shadow-sm">
                    <div className="flex items-center gap-2 text-slate-600 text-sm">
                      <Loader2 className="w-4 h-4 animate-spin" />
                      <span>جاري الكتابة...</span>
                    </div>
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>

            {/* Input Area */}
            <div className="bg-white border-t border-slate-200 p-4">
              <div className="flex items-end gap-2">
                <textarea
                  ref={inputRef}
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  onKeyPress={handleKeyPress}
                  placeholder="اكتب رسالتك..."
                  className="flex-1 bg-slate-50 border border-slate-300 rounded-xl px-4 py-3 text-slate-800 text-sm placeholder-slate-400 focus:outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 resize-none min-h-[50px] max-h-[150px]"
                  rows={1}
                  disabled={isLoading}
                />
                
                <button
                  onClick={handleSendMessage}
                  disabled={!inputValue.trim() || isLoading}
                  className="px-4 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-xl transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
                >
                  {isLoading ? (
                    <Loader2 className="w-5 h-5 animate-spin" />
                  ) : (
                    <Send className="w-5 h-5" />
                  )}
                </button>
              </div>
            </div>
          </>
        )}
      </div>

      {/* ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ */}
      {/* RIGHT SIDE: MAIN VISUALIZATION AREA */}
      {/* ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ */}
      <div className="flex-1 bg-slate-50 p-6">
        <div className="h-full flex items-center justify-center">
          <div className="text-center max-w-2xl">
            <h1 className="text-4xl font-bold text-slate-800 mb-4">
              مساحة التصور الذكي
            </h1>
            <p className="text-lg text-slate-600 mb-8">
              يمكن للمساعد الذكي التحكم بالعناصر المعروضة في هذه المنطقة
            </p>
            
            <div className="grid grid-cols-2 gap-4 mt-8">
              <div className="p-6 bg-white border border-slate-200 rounded-xl shadow-sm">
                <Settings className="w-8 h-8 text-blue-600 mx-auto mb-3" />
                <h3 className="text-slate-800 font-semibold mb-2">التحكم الصوتي</h3>
                <p className="text-sm text-slate-600">المساعد يعمل بالأوامر الطبيعية</p>
              </div>
              
              <div className="p-6 bg-white border border-slate-200 rounded-xl shadow-sm">
                <Sparkles className="w-8 h-8 text-amber-500 mx-auto mb-3" />
                <h3 className="text-slate-800 font-semibold mb-2">ذكاء LLM</h3>
                <p className="text-sm text-slate-600">Groq/OpenAI مدمج</p>
              </div>
            </div>
            
            <div className="mt-8 p-4 bg-blue-50 border border-blue-200 rounded-lg">
              <p className="text-blue-700 text-sm">
                💡 <strong>تلميح:</strong> استخدم لوحة الأوامر على اليسار للتفاعل مع النظام
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );

  // ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  // TOOL HANDLERS
  // ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  
  async function handleKMZUpload(file: File) {
    try {
      setIsLoading(true);
      
      const formData = new FormData();
      formData.append('file', file);
      formData.append('project_id', 'demo_tenant');
      
      const response = await fetch('/api/v1/tools/upload-kmz', {
        method: 'POST',
        body: formData,
      });
      
      if (!response.ok) {
        throw new Error('Upload failed');
      }
      
      const result = await response.json();
      
      // Add success message to chat
      const successMessage: Message = {
        id: Date.now().toString(),
        role: 'assistant',
        content: `✅ **تم رفع الملف بنجاح!**\n\n` +
                 `📁 الملف: ${result.filename}\n` +
                 `📊 عدد العناصر: ${result.features_count}\n` +
                 `🗺️ الطبقات: ${result.layers.join(', ')}\n\n` +
                 `تم تحليل وتخزين البيانات الجغرافية في قاعدة البيانات.`,
        timestamp: new Date(),
        mode: 'tool_success'
      };
      
      setMessages(prev => [...prev, successMessage]);
    } catch (error) {
      const errorMessage: Message = {
        id: Date.now().toString(),
        role: 'assistant',
        content: `❌ حدث خطأ أثناء رفع الملف: ${error}`,
        timestamp: new Date(),
        mode: 'tool_error'
      };
      
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  }
  
  async function handleReportGeneration() {
    try {
      setIsLoading(true);
      
      // Add "generating" message
      const generatingMessage: Message = {
        id: Date.now().toString(),
        role: 'assistant',
        content: '📄 جاري إنشاء التقرير...',
        timestamp: new Date(),
        mode: 'tool_progress'
      };
      setMessages(prev => [...prev, generatingMessage]);
      
      const response = await fetch('/api/v1/tools/generate-report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          report_type: 'intelligence_summary',
          project_id: 'demo_tenant'
        }),
      });
      
      if (!response.ok) {
        throw new Error('Report generation failed');
      }
      
      const result = await response.json();
      
      // Replace progress message with success + download link
      const successMessage: Message = {
        id: Date.now().toString(),
        role: 'assistant',
        content: `✅ **تم إنشاء التقرير بنجاح!**\n\n` +
                 `📄 معرف التقرير: ${result.report_id}\n` +
                 `💾 الحجم: ${result.file_size_kb} كيلوبايت\n\n` +
                 `[⬇️ تحميل التقرير](${result.download_url})`,
        timestamp: new Date(),
        mode: 'tool_success'
      };
      
      setMessages(prev => [...prev.slice(0, -1), successMessage]);
    } catch (error) {
      const errorMessage: Message = {
        id: Date.now().toString(),
        role: 'assistant',
        content: `❌ حدث خطأ أثناء إنشاء التقرير: ${error}`,
        timestamp: new Date(),
        mode: 'tool_error'
      };
      
      setMessages(prev => [...prev.slice(0, -1), errorMessage]);
    } finally {
      setIsLoading(false);
    }
  }
  
  async function handleSystemAnalysis() {
    try {
      setIsLoading(true);
      
      // Add "analyzing" message
      const analyzingMessage: Message = {
        id: Date.now().toString(),
        role: 'assistant',
        content: '🔍 جاري تحليل النظام...',
        timestamp: new Date(),
        mode: 'tool_progress'
      };
      setMessages(prev => [...prev, analyzingMessage]);
      
      const response = await fetch('/api/v1/tools/run-system-analysis', {
        method: 'POST',
      });
      
      if (!response.ok) {
        throw new Error('Analysis failed');
      }
      
      const result = await response.json();
      
      // Replace progress with results
      const successMessage: Message = {
        id: Date.now().toString(),
        role: 'assistant',
        content: `🔍 **نتائج التحليل الذكي:**\n\n` +
                 `${result.summary}\n\n` +
                 `📊 إجمالي التنبيهات: ${result.total_insights}\n` +
                 `🔴 حرجة: ${result.critical_count}\n` +
                 `🟠 عالية: ${result.high_count}\n\n` +
                 `**إجراءات عاجلة:**\n${result.urgent_actions.slice(0, 3).map((a: string, i: number) => `${i+1}. ${a}`).join('\n')}`,
        timestamp: new Date(),
        mode: 'tool_success'
      };
      
      setMessages(prev => [...prev.slice(0, -1), successMessage]);
    } catch (error) {
      const errorMessage: Message = {
        id: Date.now().toString(),
        role: 'assistant',
        content: `❌ حدث خطأ أثناء التحليل: ${error}`,
        timestamp: new Date(),
        mode: 'tool_error'
      };
      
      setMessages(prev => [...prev.slice(0, -1), errorMessage]);
    } finally {
      setIsLoading(false);
    }
  }
}
