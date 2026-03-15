'use client';

import React, { useState, useEffect } from 'react';
import { Package, Plus, Search, AlertTriangle, TrendingDown, ChevronLeft, Box } from 'lucide-react';
import Link from 'next/link';

interface SparePart {
  id: number;
  part_number?: string;
  part_name: string;
  category: string;
  manufacturer?: string;
  quantity_in_stock: number;
  minimum_stock_level: number;
  unit_price?: number;
  location?: string;
  compatible_assets?: string[];
  last_restocked?: string;
  status: string;
}

export default function SparePartsPage() {
  const [parts, setParts] = useState<SparePart[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [editPart, setEditPart] = useState<SparePart | null>(null);
  const [formData, setFormData] = useState({
    part_name: '',
    part_number: '',
    category: '',
    manufacturer: '',
    quantity_in_stock: '',
    minimum_stock_level: '',
    unit_price: '',
    location: ''
  });

  useEffect(() => {
    fetchSpareParts();
  }, []);

  const fetchSpareParts = async () => {
    try {
      const response = await fetch('/api/v1/maintenance/inventory');
      if (response.ok) {
        const data = await response.json();
        setParts(data.spare_parts || []);
      }
    } catch (error) {
      console.error('Error fetching spare parts:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const url = editPart 
        ? `/api/v1/maintenance/inventory/${editPart.id}`
        : '/api/v1/maintenance/inventory';
      const method = editPart ? 'PUT' : 'POST';
      
      const response = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData)
      });
      
      if (response.ok) {
        fetchSpareParts();
        setShowForm(false);
        setEditPart(null);
        setFormData({
          part_name: '',
          part_number: '',
          category: '',
          manufacturer: '',
          quantity_in_stock: '',
          minimum_stock_level: '',
          unit_price: '',
          location: ''
        });
      }
    } catch (error) {
      console.error('Error saving spare part:', error);
    }
  };

  const handleEdit = (part: SparePart) => {
    setEditPart(part);
    setFormData({
      part_name: part.part_name,
      part_number: part.part_number || '',
      category: part.category,
      manufacturer: part.manufacturer || '',
      quantity_in_stock: part.quantity_in_stock.toString(),
      minimum_stock_level: part.minimum_stock_level.toString(),
      unit_price: part.unit_price?.toString() || '',
      location: part.location || ''
    });
    setShowForm(true);
  };

  const getStockStatus = (part: SparePart) => {
    if (part.quantity_in_stock === 0) return { status: 'out_of_stock', color: 'text-rose-400 bg-rose-500/10' };
    if (part.quantity_in_stock <= part.minimum_stock_level) return { status: 'low', color: 'text-amber-400 bg-amber-500/10' };
    if (part.quantity_in_stock <= part.minimum_stock_level * 1.5) return { status: 'medium', color: 'text-blue-400 bg-blue-500/10' };
    return { status: 'good', color: 'text-emerald-400 bg-emerald-500/10' };
  };

  const getCategoryColor = (category: string) => {
    switch (category?.toLowerCase()) {
      case 'electrical': return 'text-amber-400 bg-amber-500/10';
      case 'mechanical': return 'text-blue-400 bg-blue-500/10';
      case 'hydraulic': return 'text-cyan-400 bg-cyan-500/10';
      case 'filters': return 'text-emerald-400 bg-emerald-500/10';
      case 'bearings': return 'text-violet-400 bg-violet-500/10';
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

  const filteredParts = parts.filter(part =>
    part.part_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    part.part_number?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    part.category?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    part.manufacturer?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const lowStockCount = parts.filter(p => 
    p.quantity_in_stock > 0 && p.quantity_in_stock <= p.minimum_stock_level
  ).length;
  
  const outOfStockCount = parts.filter(p => p.quantity_in_stock === 0).length;
  
  const totalValue = parts.reduce((sum, p) => 
    sum + (p.quantity_in_stock * (p.unit_price || 0)), 0
  );

  return (
    <div className="min-h-screen bg-slate-950 p-6 md:p-8">
      <div className="max-w-7xl mx-auto space-y-6">
        
        <div className="flex items-center gap-2 text-sm text-slate-400">
          <Link href="/dashboard/admin-gateway">بوابة النظام</Link>
          <ChevronLeft className="w-4 h-4" />
          <Link href="/dashboard/admin-gateway/maintenance">الصيانة</Link>
          <ChevronLeft className="w-4 h-4" />
          <span className="text-slate-200">قطع الغيار</span>
        </div>

        <div className="flex items-center justify-between bg-slate-900/50 p-6 rounded-2xl border border-slate-800">
          <div className="flex items-center gap-4">
            <div className="bg-amber-600/20 p-4 rounded-xl border border-amber-500/50">
              <Package className="w-8 h-8 text-amber-400" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-slate-100">قطع الغيار</h1>
              <p className="text-slate-400 mt-1">إدارة مخزون قطع الغيار والمستهلكات</p>
            </div>
          </div>
          <button 
            onClick={() => setShowForm(true)}
            className="px-6 py-3 bg-amber-600 hover:bg-amber-500 text-white rounded-xl flex items-center gap-2 transition-colors"
          >
            <Plus className="w-5 h-5" />
            <span>قطعة جديدة</span>
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">إجمالي الأصناف</span>
              <Box className="w-5 h-5 text-amber-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{parts.length}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">مخزون منخفض</span>
              <AlertTriangle className="w-5 h-5 text-amber-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{lowStockCount}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">نفذ المخزون</span>
              <TrendingDown className="w-5 h-5 text-rose-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{outOfStockCount}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">قيمة المخزون</span>
              <Package className="w-5 h-5 text-emerald-400" />
            </div>
            <div className="text-lg font-bold text-slate-100">{formatCurrency(totalValue)}</div>
          </div>
        </div>

        <div className="relative">
          <Search className="absolute right-4 top-1/2 transform -translate-y-1/2 w-5 h-5 text-slate-400" />
          <input
            type="text"
            placeholder="بحث بالاسم، الرقم، الفئة، أو المصنع..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full bg-slate-900/50 border border-slate-800 rounded-xl px-4 py-3 pr-12 text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-amber-500"
          />
        </div>

        <div className="bg-slate-900/50 rounded-xl border border-slate-800 overflow-hidden">
          <div className="overflow-x-auto">
            {loading ? (
              <div className="p-12 text-center text-slate-400">جاري التحميل...</div>
            ) : filteredParts.length === 0 ? (
              <div className="p-12 text-center">
                <Package className="w-16 h-16 text-slate-600 mx-auto mb-4" />
                <p className="text-slate-400 text-lg">
                  {searchTerm ? 'لا توجد نتائج' : 'لا توجد قطع غيار مسجلة'}
                </p>
              </div>
            ) : (
              <table className="w-full">
                <thead className="bg-slate-800/50">
                  <tr>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">رقم القطعة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">اسم القطعة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الفئة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">المصنع</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الكمية</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الحد الأدنى</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">حالة المخزون</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">سعر الوحدة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الموقع</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">إجراءات</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {filteredParts.map((part) => {
                    const stockStatus = getStockStatus(part);
                    
                    return (
                      <tr key={part.id} className="hover:bg-slate-800/30 transition-colors">
                        <td className="px-6 py-4 text-sm text-slate-300 font-mono">
                          {part.part_number || '-'}
                        </td>
                        <td className="px-6 py-4 text-sm text-slate-200 font-medium">
                          {part.part_name}
                        </td>
                        <td className="px-6 py-4">
                          <span className={`px-3 py-1 rounded-full text-xs font-medium ${getCategoryColor(part.category)}`}>
                            {part.category}
                          </span>
                        </td>
                        <td className="px-6 py-4 text-sm text-slate-400">
                          {part.manufacturer || '-'}
                        </td>
                        <td className="px-6 py-4 text-sm text-center">
                          <span className={`font-medium ${
                            part.quantity_in_stock === 0 ? 'text-rose-400' :
                            part.quantity_in_stock <= part.minimum_stock_level ? 'text-amber-400' :
                            'text-slate-300'
                          }`}>
                            {part.quantity_in_stock}
                          </span>
                        </td>
                        <td className="px-6 py-4 text-sm text-slate-400 text-center">
                          {part.minimum_stock_level}
                        </td>
                        <td className="px-6 py-4">
                          <span className={`px-3 py-1 rounded-full text-xs font-medium ${stockStatus.color}`}>
                            {stockStatus.status === 'out_of_stock' ? 'نفذ' :
                             stockStatus.status === 'low' ? 'منخفض' :
                             stockStatus.status === 'medium' ? 'متوسط' : 'جيد'}
                          </span>
                        </td>
                        <td className="px-6 py-4 text-sm text-slate-300">
                          {part.unit_price ? formatCurrency(part.unit_price) : '-'}
                        </td>
                        <td className="px-6 py-4 text-sm text-slate-400">
                          {part.location || '-'}
                        </td>
                        <td className="px-6 py-4">
                          <button 
                            onClick={() => handleEdit(part)}
                            className="px-3 py-1 bg-amber-600/20 text-amber-400 rounded-lg text-xs hover:bg-amber-600/30 transition-colors"
                          >
                            تعديل
                          </button>
                        </td>
                      </tr>
                    );
                  })}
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
                {editPart ? 'تعديل قطعة الغيار' : 'قطعة غيار جديدة'}
              </h2>
            </div>
            
            <form onSubmit={handleSubmit} className="p-6 space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">اسم القطعة *</label>
                  <input
                    type="text"
                    required
                    value={formData.part_name}
                    onChange={(e) => setFormData({...formData, part_name: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">رقم القطعة</label>
                  <input
                    type="text"
                    value={formData.part_number}
                    onChange={(e) => setFormData({...formData, part_number: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    placeholder="PART-001"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الفئة *</label>
                  <select
                    required
                    value={formData.category}
                    onChange={(e) => setFormData({...formData, category: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  >
                    <option value="">اختر الفئة</option>
                    <option value="electrical">كهربائي</option>
                    <option value="mechanical">ميكانيكي</option>
                    <option value="hydraulic">هيدروليكي</option>
                    <option value="filters">فلاتر</option>
                    <option value="bearings">محامل</option>
                    <option value="seals">أختام</option>
                    <option value="belts">أحزمة</option>
                    <option value="other">أخرى</option>
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الشركة المصنعة</label>
                  <input
                    type="text"
                    value={formData.manufacturer}
                    onChange={(e) => setFormData({...formData, manufacturer: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
              </div>

              <div className="grid grid-cols-3 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الكمية في المخزون *</label>
                  <input
                    type="number"
                    required
                    value={formData.quantity_in_stock}
                    onChange={(e) => setFormData({...formData, quantity_in_stock: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    min="0"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الحد الأدنى *</label>
                  <input
                    type="number"
                    required
                    value={formData.minimum_stock_level}
                    onChange={(e) => setFormData({...formData, minimum_stock_level: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    min="0"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">سعر الوحدة (ريال)</label>
                  <input
                    type="number"
                    value={formData.unit_price}
                    onChange={(e) => setFormData({...formData, unit_price: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    min="0"
                    step="0.01"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-300 mb-2">موقع التخزين</label>
                <input
                  type="text"
                  value={formData.location}
                  onChange={(e) => setFormData({...formData, location: e.target.value})}
                  className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  placeholder="رف A1، مخزن B..."
                />
              </div>

              <div className="flex gap-3 pt-4">
                <button
                  type="submit"
                  className="flex-1 px-6 py-3 bg-amber-600 hover:bg-amber-500 text-white rounded-xl font-medium transition-colors"
                >
                  {editPart ? 'تحديث' : 'إضافة'}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setShowForm(false);
                    setEditPart(null);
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
    </div>
  );
}
