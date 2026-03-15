'use client';

import React, { useState, useRef, useEffect } from 'react';
import { X, Layers, MessageSquare, Info, Upload, Save, FileText, ChevronRight, Activity, Cpu } from 'lucide-react';
import { useWorkspaceStore } from '@/store/workspaceStore';
import { useChatStore } from '@/store/chatStore';

export default function RightPanel() {
  const { messages, isOpen, setIsOpen, addMessage } = useChatStore();
  const [activeTab, setActiveTab] = useState<'chat' | 'properties'>('chat');
  const [inputText, setInputText] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const selectedFeatureId = useWorkspaceStore((state) => state.selectedFeatureId);
  const features = useWorkspaceStore((state) => state.features);
  const updateFeatureProperties = useWorkspaceStore((state) => state.updateFeatureProperties);

  const selectedFeature = features.find(f => f.id === selectedFeatureId);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  if (!isOpen) {
    return (
      <button
        onClick={() => setIsOpen(true)}
        className="fixed bottom-6 left-6 z-50 bg-indigo-600 hover:bg-indigo-700 text-white rounded-full p-4 shadow-xl transition-transform hover:scale-105"
      >
        <MessageSquare className="w-6 h-6" />
      </button>
    );
  }

  const handleSendMessage = () => {
    if (!inputText.trim()) return;

    addMessage({ sender: 'user', text: inputText });
    setInputText('');
    setIsTyping(true);

    // Mock AI Response
    setTimeout(() => {
      setIsTyping(false);
      addMessage({
        sender: 'ai',
        text: 'تم استلام طلبك. يتم التجهيز للمعالجة وفق النظام المعتمد.'
      });
    }, 1500);
  };

  const handlePropertyChange = (field: string, value: string | number) => {
    if (!selectedFeature) return;
    updateFeatureProperties(selectedFeature.id, { [field]: value });
  };

  return (
    <div className="w-96 bg-gray-900 border-r border-gray-800 flex flex-col h-full shadow-2xl">
      {/* Header Tabs */}
      <div className="flex border-b border-gray-800">
        <button
          className={`flex-1 flex items-center justify-center gap-2 py-4 ${activeTab === 'chat' ? 'border-b-2 border-indigo-500 text-indigo-400' : 'text-gray-400 hover:text-gray-300'}`}
          onClick={() => setActiveTab('chat')}
        >
          <Cpu className="w-4 h-4" />
          <span className="font-semibold text-sm">المساعد الذكي</span>
        </button>
        <button
          className={`flex-1 flex items-center justify-center gap-2 py-4 ${activeTab === 'properties' ? 'border-b-2 border-indigo-500 text-indigo-400' : 'text-gray-400 hover:text-gray-300'}`}
          onClick={() => setActiveTab('properties')}
        >
          <Info className="w-4 h-4" />
          <span className="font-semibold text-sm">الخصائص</span>
        </button>
        <button
          onClick={() => setIsOpen(false)}
          className="px-4 text-gray-400 hover:text-white border-l border-gray-800"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {activeTab === 'chat' && (
        <>
          <div className="flex-1 overflow-y-auto p-4 space-y-4 custom-scrollbar">
            {messages.map((message) => (
              <div
                key={message.id}
                className={`flex ${message.sender === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[85%] rounded-2xl p-4 ${
                    message.sender === 'user'
                      ? 'bg-indigo-600 text-white rounded-tl-none'
                      : 'bg-gray-800 text-gray-200 border border-gray-700 rounded-tr-none'
                  }`}
                >
                  <p className="text-sm whitespace-pre-wrap leading-relaxed">{message.text}</p>
                </div>
              </div>
            ))}
            {isTyping && (
              <div className="flex justify-start">
                <div className="bg-gray-800 border border-gray-700 rounded-2xl p-4 rounded-tr-none">
                  <div className="flex space-x-1 space-x-reverse">
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce delay-100"></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce delay-200"></div>
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <div className="p-4 border-t border-gray-800 bg-gray-900">
            <div className="flex gap-2">
              <input
                type="text"
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && handleSendMessage()}
                placeholder="اسأل المساعد الذكي عن الخريطة..."
                className="flex-1 bg-gray-800 border border-gray-700 text-white rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
                dir="rtl"
              />
              <button
                onClick={handleSendMessage}
                className="bg-indigo-600 hover:bg-indigo-700 text-white p-3 rounded-xl transition-colors"
                disabled={!inputText.trim()}
              >
                <MessageSquare className="w-5 h-5" />
              </button>
            </div>
          </div>
        </>
      )}

      {activeTab === 'properties' && (
        <div className="flex-1 overflow-y-auto p-4 space-y-4 custom-scrollbar">
          {!selectedFeature ? (
            <div className="text-center text-gray-500 mt-10">
              <Info className="w-12 h-12 mx-auto mb-4 opacity-50" />
              <p>قم بتحديد أصل مكاني من الخريطة لعرض وإدارة خصائصه.</p>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
                <h3 className="font-semibold text-lg text-white mb-4">بيانات الأصل المكاني</h3>
                <div className="space-y-3">
                  <div>
                    <label className="block text-xs text-gray-400 mb-1">المعرف (ID)</label>
                    <input type="text" readOnly value={selectedFeature.id} className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm text-gray-400 cursor-not-allowed" />
                  </div>
                  <div>
                    <label className="block text-xs text-gray-400 mb-1">اسم الأصل</label>
                    <input type="text" value={selectedFeature.properties.asset_name || ''} onChange={(e) => handlePropertyChange('asset_name', e.target.value)} className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm text-white" />
                  </div>
                  <div>
                    <label className="block text-xs text-gray-400 mb-1">نوع الأصل</label>
                    <select value={selectedFeature.properties.asset_type || ''} onChange={(e) => handlePropertyChange('asset_type', e.target.value)} className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm text-white">
                      <option value="Pipeline">Pipeline (أنبوب)</option>
                      <option value="Pump Station">Pump Station (محطة ضخ)</option>
                      <option value="Valve">Valve (صمام)</option>
                      <option value="Sensor">Sensor (حساس)</option>
                      <option value="Reservoir">Reservoir (خزان)</option>
                      <option value="Electrical Node">Electrical Node (نقطة كهربائية)</option>
                      <option value="Communication Node">Communication Node (نقطة اتصال)</option>
                      <option value="Well">Well (بئر)</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs text-gray-400 mb-1">الحالة التشغيلية</label>
                    <select value={selectedFeature.properties.status || 'Active'} onChange={(e) => handlePropertyChange('status', e.target.value)} className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm text-white">
                      <option value="Active">Active</option>
                      <option value="Inactive">Inactive</option>
                      <option value="Maintenance">Maintenance</option>
                      <option value="Planned">Planned</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs text-gray-400 mb-1">نقاط الصحة</label>
                    <input type="number" min="0" max="100" value={selectedFeature.properties.health_score || 100} onChange={(e) => handlePropertyChange('health_score', parseInt(e.target.value))} className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm text-white" />
                  </div>
                  <div>
                    <label className="block text-xs text-gray-400 mb-1">تاريخ التركيب</label>
                    <input type="date" value={selectedFeature.properties.installation_date || ''} onChange={(e) => handlePropertyChange('installation_date', e.target.value)} className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm text-white" />
                  </div>
                  <div>
                    <label className="block text-xs text-gray-400 mb-1">القسم المالك</label>
                    <input type="text" value={selectedFeature.properties.department_owner || ''} onChange={(e) => handlePropertyChange('department_owner', e.target.value)} className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm text-white" />
                  </div>
                  <div>
                    <label className="block text-xs text-gray-400 mb-1">الحالة التشغيلية</label>
                    <select value={selectedFeature.properties.status || 'Active'} onChange={(e) => handlePropertyChange('status', e.target.value)} className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm text-white">
                      <option value="Active">نشط (Active)</option>
                      <option value="Inactive">غير نشط (Inactive)</option>
                      <option value="Maintenance">صيانة (Maintenance)</option>
                      <option value="Planned">مخطط (Planned)</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs text-gray-400 mb-1">مؤشر الصحة (Health Score)</label>
                    <input type="number" min="0" max="100" value={selectedFeature.properties.health_score || 0} onChange={(e) => handlePropertyChange('health_score', parseInt(e.target.value))} className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm text-white" />
                  </div>
                  <div>
                    <label className="block text-xs text-gray-400 mb-1">تاريخ التركيب</label>
                    <input type="date" value={selectedFeature.properties.installation_date || ''} onChange={(e) => handlePropertyChange('installation_date', e.target.value)} className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm text-white [&::-webkit-calendar-picker-indicator]:filter [&::-webkit-calendar-picker-indicator]:invert" />
                  </div>
                  <div>
                    <label className="block text-xs text-gray-400 mb-1">الجهة المالكة (Department Owner)</label>
                    <input type="text" value={selectedFeature.properties.department_owner || ''} onChange={(e) => handlePropertyChange('department_owner', e.target.value)} className="w-full bg-gray-900 border border-gray-700 rounded px-3 py-2 text-sm text-white" />
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
