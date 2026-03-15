'use client';

import React, { useState, useEffect } from 'react';
import { Building2, Plus, Search, Filter, MapPin, ChevronLeft, Calendar, MapIcon } from 'lucide-react';
import Link from 'next/link';
import AssetMapPanel from '@/components/AssetMapPanel';
import MapLocationPicker from '@/components/MapLocationPicker';
import { useMapNavigation, useAssetSpatial } from '@/hooks/useErpSpatial';

interface Asset {
  id: number;
  asset_id?: string;
  asset_name: string;
  asset_type: string;
  location?: string;
  status: string;
  acquisition_date?: string;
  acquisition_value?: number;
  current_value?: number;
  condition?: string;
  responsible_person?: string;
  last_maintenance?: string;
}

export default function AssetRegistryPage() {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [editAsset, setEditAsset] = useState<Asset | null>(null);
  const [showMapPicker, setShowMapPicker] = useState(false);
  
  // تكامل مكاني
  const { showMapPanel, selectedAssetId, showAssetOnMap, closeMapPanel } = useMapNavigation();
  const { syncAssetToMap, isLoading: isSyncing } = useAssetSpatial();
  
  const [formData, setFormData] = useState({
    asset_name: '',
    asset_type: '',
    location: '',
    status: 'active',
    acquisition_date: '',
    acquisition_value: '',
    condition: 'good',
    responsible_person: '',
    // حقول مكانية
    latitude: '',
    longitude: '',
    health_score: '100'
  });

  useEffect(() => {
    fetchAssets();
  }, []);

  const fetchAssets = async () => {
    try {
      const response = await fetch('/api/v1/workspace/assets');
      if (response.ok) {
        const data = await response.json();
        setAssets(data.assets || []);
      }
    } catch (error) {
      console.error('Error fetching assets:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const url = editAsset 
        ? `/api/v1/workspace/assets/${editAsset.id}`
        : '/api/v1/workspace/assets';
      const method = editAsset ? 'PUT' : 'POST';
      
      const response = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData)
      });
      
      if (response.ok) {
        const savedAsset = await response.json();
        
        // مزامنة مع قاعدة البيانات المكانية
        if (formData.latitude && formData.longitude) {
          await syncAssetToMap({
            asset_id: savedAsset.asset?.id || savedAsset.id,
            asset_name: formData.asset_name,
            asset_type: formData.asset_type,
            latitude: parseFloat(formData.latitude),
            longitude: parseFloat(formData.longitude),
            status: formData.status,
            health_score: parseFloat(formData.health_score),
            location: formData.location
          });
        }
        
        fetchAssets();
        setShowForm(false);
        setEditAsset(null);
        setFormData({
          asset_name: '',
          asset_type: '',
          location: '',
          status: 'active',
          acquisition_date: '',
          acquisition_value: '',
          condition: 'good',
          responsible_person: '',
          latitude: '',
          longitude: '',
          health_score: '100'
        });
      }
    } catch (error) {
      console.error('Error saving asset:', error);
    }
  };

  const handleEdit = (asset: Asset) => {
    setEditAsset(asset);
    setFormData({
      asset_name: asset.asset_name,
      asset_type: asset.asset_type,
      location: asset.location || '',
      status: asset.status,
      acquisition_date: asset.acquisition_date || '',
      acquisition_value: asset.acquisition_value?.toString() || '',
      condition: asset.condition || 'good',
      responsible_person: asset.responsible_person || '',
      latitude: '',
      longitude: '',
      health_score: '100'
    });
    setShowForm(true);
  };

  const getStatusColor = (status: string) => {
    switch (status?.toLowerCase()) {
      case 'active': return 'text-emerald-400 bg-emerald-500/10';
      case 'inactive': return 'text-slate-400 bg-slate-500/10';
      case 'maintenance': return 'text-amber-400 bg-amber-500/10';
      case 'retired': return 'text-rose-400 bg-rose-500/10';
      case 'disposed': return 'text-red-400 bg-red-500/10';
      default: return 'text-slate-400 bg-slate-500/10';
    }
  };

  const getConditionColor = (condition: string) => {
    switch (condition?.toLowerCase()) {
      case 'excellent': return 'text-emerald-400 bg-emerald-500/10';
      case 'good': return 'text-blue-400 bg-blue-500/10';
      case 'fair': return 'text-amber-400 bg-amber-500/10';
      case 'poor': return 'text-orange-400 bg-orange-500/10';
      case 'critical': return 'text-rose-400 bg-rose-500/10';
      default: return 'text-slate-400 bg-slate-500/10';
    }
  };

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('ar-SA', {
      style: 'currency',
      currency: 'SAR',
      minimumFractionDigits: 0
    }).format(value);
  };

  const filteredAssets = assets.filter(asset =>
    asset.asset_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    asset.asset_type?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    asset.location?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    asset.asset_id?.includes(searchTerm)
  );

  const activeCount = assets.filter(a => a.status === 'active').length;
  const maintenanceCount = assets.filter(a => a.status === 'maintenance').length;
  const totalValue = assets.reduce((sum, a) => sum + (a.current_value || a.acquisition_value || 0), 0);

  return (
    <div className="min-h-screen bg-slate-950 p-6 md:p-8">
      <div className="max-w-7xl mx-auto space-y-6">
        
        <div className="flex items-center gap-2 text-sm text-slate-400">
          <Link href="/dashboard/admin-gateway">بوابة النظام</Link>
          <ChevronLeft className="w-4 h-4" />
          <Link href="/dashboard/admin-gateway/assets">الأصول</Link>
          <ChevronLeft className="w-4 h-4" />
          <span className="text-slate-200">سجل الأصول</span>
        </div>

        <div className="flex items-center justify-between bg-slate-900/50 p-6 rounded-2xl border border-slate-800">
          <div className="flex items-center gap-4">
            <div className="bg-blue-600/20 p-4 rounded-xl border border-blue-500/50">
              <Building2 className="w-8 h-8 text-blue-400" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-slate-100">سجل الأصول</h1>
              <p className="text-slate-400 mt-1">إدارة قاعدة بيانات الأصول المؤسسية</p>
            </div>
          </div>
          <button 
            onClick={() => setShowForm(true)}
            className="px-6 py-3 bg-blue-600 hover:bg-blue-500 text-white rounded-xl flex items-center gap-2 transition-colors"
          >
            <Plus className="w-5 h-5" />
            <span>أصل جديد</span>
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">إجمالي الأصول</span>
              <Building2 className="w-5 h-5 text-blue-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{assets.length}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">نشط</span>
              <Building2 className="w-5 h-5 text-emerald-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{activeCount}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">قيد الصيانة</span>
              <Building2 className="w-5 h-5 text-amber-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{maintenanceCount}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">القيمة الإجمالية</span>
              <Building2 className="w-5 h-5 text-violet-400" />
            </div>
            <div className="text-lg font-bold text-slate-100">{formatCurrency(totalValue)}</div>
          </div>
        </div>

        <div className="flex gap-4">
          <div className="relative flex-1">
            <Search className="absolute right-4 top-1/2 transform -translate-y-1/2 w-5 h-5 text-slate-400" />
            <input
              type="text"
              placeholder="بحث بالاسم، النوع، أو الموقع..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full bg-slate-900/50 border border-slate-800 rounded-xl px-4 py-3 pr-12 text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <button className="px-6 py-3 bg-slate-900/50 border border-slate-800 rounded-xl text-slate-300 hover:bg-slate-800/50 flex items-center gap-2">
            <Filter className="w-5 h-5" />
            <span>تصفية</span>
          </button>
        </div>

        <div className="bg-slate-900/50 rounded-xl border border-slate-800 overflow-hidden">
          <div className="overflow-x-auto">
            {loading ? (
              <div className="p-12 text-center text-slate-400">جاري التحميل...</div>
            ) : filteredAssets.length === 0 ? (
              <div className="p-12 text-center">
                <Building2 className="w-16 h-16 text-slate-600 mx-auto mb-4" />
                <p className="text-slate-400 text-lg">
                  {searchTerm ? 'لا توجد نتائج' : 'لا توجد أصول مسجلة بعد'}
                </p>
              </div>
            ) : (
              <table className="w-full">
                <thead className="bg-slate-800/50">
                  <tr>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">معرف الأصل</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">اسم الأصل</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">النوع</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الموقع</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الحالة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الوضع</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">القيمة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">GIS</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">المسؤول</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">إجراءات</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {filteredAssets.map((asset) => (
                    <tr key={asset.id} className="hover:bg-slate-800/30 transition-colors">
                      <td className="px-6 py-4 text-sm text-slate-300 font-mono">
                        {asset.asset_id || `AST-${asset.id}`}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-200 font-medium">
                        {asset.asset_name}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-400">
                        {asset.asset_type}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-400">
                        <div className="flex items-center gap-1">
                          <MapPin className="w-3 h-3" />
                          {asset.location || '-'}
                        </div>
                      </td>
                      <td className="px-6 py-4">
                        <span className={`px-3 py-1 rounded-full text-xs font-medium ${getStatusColor(asset.status)}`}>
                          {asset.status}
                        </span>
                      </td>
                      <td className="px-6 py-4">
                        {asset.condition ? (
                          <span className={`px-3 py-1 rounded-full text-xs font-medium ${getConditionColor(asset.condition)}`}>
                            {asset.condition}
                          </span>
                        ) : '-'}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-300">
                        {asset.current_value || asset.acquisition_value 
                          ? formatCurrency(asset.current_value || asset.acquisition_value || 0)
                          : '-'}
                      </td>
                      
                      {/* عمود GIS */}
                      <td className="px-6 py-4">
                        <button
                          onClick={() => showAssetOnMap(asset.id)}
                          className="p-2 bg-green-600/20 hover:bg-green-600/30 text-green-400 rounded-lg transition-colors group"
                          title="عرض على الخريطة"
                        >
                          <MapIcon className="w-4 h-4 group-hover:scale-110 transition-transform" />
                        </button>
                      </td>
                      
                      <td className="px-6 py-4 text-sm text-slate-400">
                        {asset.responsible_person || '-'}
                      </td>
                      <td className="px-6 py-4">
                        <button 
                          onClick={() => handleEdit(asset)}
                          className="px-3 py-1 bg-blue-600/20 text-blue-400 rounded-lg text-xs hover:bg-blue-600/30 transition-colors"
                        >
                          تعديل
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      </div>

      {showForm && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-slate-900 rounded-2xl border border-slate-800 max-w-3xl w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-slate-800">
              <h2 className="text-2xl font-bold text-slate-100">
                {editAsset ? 'تعديل الأصل' : 'أصل جديد'}
              </h2>
            </div>
            
            <form onSubmit={handleSubmit} className="p-6 space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">اسم الأصل *</label>
                  <input
                    type="text"
                    required
                    value={formData.asset_name}
                    onChange={(e) => setFormData({...formData, asset_name: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">نوع الأصل *</label>
                  <input
                    type="text"
                    required
                    value={formData.asset_type}
                    onChange={(e) => setFormData({...formData, asset_type: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    placeholder="مبنى، معدات، مركبة..."
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الموقع</label>
                  <input
                    type="text"
                    value={formData.location}
                    onChange={(e) => setFormData({...formData, location: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">المسؤول</label>
                  <input
                    type="text"
                    value={formData.responsible_person}
                    onChange={(e) => setFormData({...formData, responsible_person: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الحالة</label>
                  <select
                    value={formData.status}
                    onChange={(e) => setFormData({...formData, status: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  >
                    <option value="active">نشط</option>
                    <option value="inactive">غير نشط</option>
                    <option value="maintenance">صيانة</option>
                    <option value="retired">متقاعد</option>
                    <option value="disposed">مستبعد</option>
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الوضع</label>
                  <select
                    value={formData.condition}
                    onChange={(e) => setFormData({...formData, condition: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  >
                    <option value="excellent">ممتاز</option>
                    <option value="good">جيد</option>
                    <option value="fair">مقبول</option>
                    <option value="poor">ضعيف</option>
                    <option value="critical">حرج</option>
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">
                    <div className="flex items-center gap-1">
                      <Calendar className="w-3 h-3" />
                      تاريخ الاقتناء
                    </div>
                  </label>
                  <input
                    type="date"
                    value={formData.acquisition_date}
                    onChange={(e) => setFormData({...formData, acquisition_date: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">قيمة الاقتناء (ريال)</label>
                <input
                  type="number"
                  value={formData.acquisition_value}
                  onChange={(e) => setFormData({...formData, acquisition_value: e.target.value})}
                  className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  min="0"
                  step="0.01"
                />
              </div>

              {/* حقول مكانية */}
              <div className="bg-slate-800/30 border border-slate-700 rounded-lg p-4">
                <div className="flex items-center gap-2 mb-3">
                  <MapIcon className="w-5 h-5 text-green-400" />
                  <h3 className="text-sm font-medium text-slate-200">الإحداثيات المكانية (GIS)</h3>
                </div>
                <div className="space-y-3">
                  <button
                    type="button"
                    onClick={() => setShowMapPicker(true)}
                    className="w-full px-4 py-3 bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/50 text-emerald-400 rounded-xl flex items-center justify-center gap-2 transition-colors"
                  >
                    <MapPin className="w-4 h-4" />
                    <span>{formData.latitude && formData.longitude ? 'تعديل الموقع على الخريطة' : 'اختر الموقع على الخريطة'}</span>
                  </button>
                  
                  {formData.latitude && formData.longitude && (
                    <div className="bg-slate-900/50 border border-slate-700 rounded-lg p-3 space-y-2">
                      <div className="flex items-center justify-between text-xs">
                        <span className="text-slate-500">خط العرض (Latitude):</span>
                        <span className="text-emerald-400 font-mono">{parseFloat(formData.latitude).toFixed(6)}</span>
                      </div>
                      <div className="flex items-center justify-between text-xs">
                        <span className="text-slate-500">خط الطول (Longitude):</span>
                        <span className="text-emerald-400 font-mono">{parseFloat(formData.longitude).toFixed(6)}</span>
                      </div>
                      <div className="pt-2 border-t border-slate-700">
                        <label className="block text-xs font-medium text-slate-400 mb-1">حالة الصحة (Health %)</label>
                        <input
                          type="number"
                          min="0"
                          max="100"
                          value={formData.health_score}
                          onChange={(e) => setFormData({...formData, health_score: e.target.value})}
                          className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 text-sm"
                          placeholder="100"
                        />
                      </div>
                    </div>
                  )}
                </div>
                <p className="text-xs text-slate-500 mt-2">💡 انقر على الزر لتحديد الموقع على الخريطة التفاعلية</p>
              </div>

              <div className="flex gap-3 pt-4">
                <button
                  type="submit"
                  disabled={isSyncing}
                  className="flex-1 px-6 py-3 bg-blue-600 hover:bg-blue-500 disabled:bg-slate-700 disabled:text-slate-500 text-white rounded-xl font-medium transition-colors"
                >
                  {isSyncing ? 'جاري المزامنة...' : (editAsset ? 'تحديث' : 'حفظ')}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setShowForm(false);
                    setEditAsset(null);
                  }}
                  className="px-6 py-3 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl font-medium transition-colors"
                >
                  إلغاء
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
      
      {/* لوحة الخريطة العائمة */}
      {showMapPanel && selectedAssetId && (
        <AssetMapPanel
          assetId={selectedAssetId}
          assetName={assets.find(a => a.id === selectedAssetId)?.asset_name}
          onClose={closeMapPanel}
        />
      )}

      {/* محدد الموقع على الخريطة */}
      <MapLocationPicker
        isOpen={showMapPicker}
        onClose={() => setShowMapPicker(false)}
        onLocationSelect={(lat, lng) => {
          setFormData({
            ...formData,
            latitude: lat.toString(),
            longitude: lng.toString()
          });
        }}
        initialLatitude={formData.latitude ? parseFloat(formData.latitude) : undefined}
        initialLongitude={formData.longitude ? parseFloat(formData.longitude) : undefined}
        title="اختر موقع الأصل على الخريطة"
      />
    </div>
  );
}
