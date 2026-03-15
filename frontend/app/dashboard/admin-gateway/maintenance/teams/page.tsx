'use client';

import React, { useState, useEffect } from 'react';
import { Users, Plus, Search, UserCheck, ChevronLeft, Award } from 'lucide-react';
import Link from 'next/link';

interface MaintenanceTeam {
  id: number;
  team_name: string;
  team_code?: string;
  specialty: string;
  team_leader?: string;
  members_count?: number;
  status: string;
  active_tasks?: number;
  completed_tasks?: number;
  efficiency_rating?: number;
}

interface TeamMember {
  id: number;
  name: string;
  role: string;
  specialization: string;
  experience_years?: number;
}

export default function MaintenanceTeamsPage() {
  const [teams, setTeams] = useState<MaintenanceTeam[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [editTeam, setEditTeam] = useState<MaintenanceTeam | null>(null);
  const [formData, setFormData] = useState({
    team_name: '',
    team_code: '',
    specialty: '',
    team_leader: '',
    members_count: '',
    status: 'active'
  });

  useEffect(() => {
    fetchTeams();
  }, []);

  const fetchTeams = async () => {
    try {
      const response = await fetch('/api/v1/maintenance/teams');
      if (response.ok) {
        const data = await response.json();
        setTeams(data.teams || []);
      }
    } catch (error) {
      console.error('Error fetching teams:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const url = editTeam 
        ? `/api/v1/maintenance/teams/${editTeam.id}`
        : '/api/v1/maintenance/teams';
      const method = editTeam ? 'PUT' : 'POST';
      
      const response = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData)
      });
      
      if (response.ok) {
        fetchTeams();
        setShowForm(false);
        setEditTeam(null);
        setFormData({
          team_name: '',
          team_code: '',
          specialty: '',
          team_leader: '',
          members_count: '',
          status: 'active'
        });
      }
    } catch (error) {
      console.error('Error saving team:', error);
    }
  };

  const handleEdit = (team: MaintenanceTeam) => {
    setEditTeam(team);
    setFormData({
      team_name: team.team_name,
      team_code: team.team_code || '',
      specialty: team.specialty,
      team_leader: team.team_leader || '',
      members_count: team.members_count?.toString() || '',
      status: team.status
    });
    setShowForm(true);
  };

  const getStatusColor = (status: string) => {
    switch (status?.toLowerCase()) {
      case 'active': return 'text-emerald-400 bg-emerald-500/10';
      case 'on_break': return 'text-amber-400 bg-amber-500/10';
      case 'unavailable': return 'text-slate-400 bg-slate-500/10';
      case 'training': return 'text-blue-400 bg-blue-500/10';
      default: return 'text-slate-400 bg-slate-500/10';
    }
  };

  const getSpecialtyColor = (specialty: string) => {
    switch (specialty?.toLowerCase()) {
      case 'electrical': return 'text-amber-400 bg-amber-500/10';
      case 'mechanical': return 'text-blue-400 bg-blue-500/10';
      case 'plumbing': return 'text-cyan-400 bg-cyan-500/10';
      case 'hvac': return 'text-violet-400 bg-violet-500/10';
      case 'general': return 'text-slate-400 bg-slate-500/10';
      default: return 'text-emerald-400 bg-emerald-500/10';
    }
  };

  const filteredTeams = teams.filter(team =>
    team.team_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    team.team_code?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    team.specialty?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    team.team_leader?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const activeTeams = teams.filter(t => t.status === 'active').length;
  const totalMembers = teams.reduce((sum, t) => sum + (t.members_count || 0), 0);
  const avgEfficiency = teams.length > 0 
    ? Math.round(teams.reduce((sum, t) => sum + (t.efficiency_rating || 0), 0) / teams.length)
    : 0;
  const totalActiveTasks = teams.reduce((sum, t) => sum + (t.active_tasks || 0), 0);

  return (
    <div className="min-h-screen bg-slate-950 p-6 md:p-8">
      <div className="max-w-7xl mx-auto space-y-6">
        
        <div className="flex items-center gap-2 text-sm text-slate-400">
          <Link href="/dashboard/admin-gateway">بوابة النظام</Link>
          <ChevronLeft className="w-4 h-4" />
          <Link href="/dashboard/admin-gateway/maintenance">الصيانة</Link>
          <ChevronLeft className="w-4 h-4" />
          <span className="text-slate-200">فرق الصيانة</span>
        </div>

        <div className="flex items-center justify-between bg-slate-900/50 p-6 rounded-2xl border border-slate-800">
          <div className="flex items-center gap-4">
            <div className="bg-violet-600/20 p-4 rounded-xl border border-violet-500/50">
              <Users className="w-8 h-8 text-violet-400" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-slate-100">فرق الصيانة</h1>
              <p className="text-slate-400 mt-1">إدارة الفرق والمهارات</p>
            </div>
          </div>
          <button 
            onClick={() => setShowForm(true)}
            className="px-6 py-3 bg-violet-600 hover:bg-violet-500 text-white rounded-xl flex items-center gap-2 transition-colors"
          >
            <Plus className="w-5 h-5" />
            <span>فريق جديد</span>
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">الفرق النشطة</span>
              <Users className="w-5 h-5 text-emerald-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{activeTeams}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">إجمالي الأعضاء</span>
              <UserCheck className="w-5 h-5 text-blue-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{totalMembers}</div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">متوسط الكفاءة</span>
              <Award className="w-5 h-5 text-amber-400" />
            </div>
            <div className="flex items-baseline gap-1">
              <span className="text-2xl font-bold text-slate-100">{avgEfficiency}</span>
              <span className="text-sm text-slate-400">%</span>
            </div>
          </div>

          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <div className="flex items-center justify-between mb-2">
              <span className="text-slate-400 text-sm">المهام النشطة</span>
              <Users className="w-5 h-5 text-violet-400" />
            </div>
            <div className="text-2xl font-bold text-slate-100">{totalActiveTasks}</div>
          </div>
        </div>

        <div className="relative">
          <Search className="absolute right-4 top-1/2 transform -translate-y-1/2 w-5 h-5 text-slate-400" />
          <input
            type="text"
            placeholder="بحث بالاسم، الرمز، التخصص، أو القائد..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full bg-slate-900/50 border border-slate-800 rounded-xl px-4 py-3 pr-12 text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-violet-500"
          />
        </div>

        <div className="bg-slate-900/50 rounded-xl border border-slate-800 overflow-hidden">
          <div className="overflow-x-auto">
            {loading ? (
              <div className="p-12 text-center text-slate-400">جاري التحميل...</div>
            ) : filteredTeams.length === 0 ? (
              <div className="p-12 text-center">
                <Users className="w-16 h-16 text-slate-600 mx-auto mb-4" />
                <p className="text-slate-400 text-lg">
                  {searchTerm ? 'لا توجد نتائج' : 'لا توجد فرق صيانة مسجلة'}
                </p>
              </div>
            ) : (
              <table className="w-full">
                <thead className="bg-slate-800/50">
                  <tr>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الرمز</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">اسم الفريق</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">التخصص</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">قائد الفريق</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">عدد الأعضاء</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">المهام النشطة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">المكتملة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الكفاءة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">الحالة</th>
                    <th className="px-6 py-4 text-right text-sm font-medium text-slate-300">إجراءات</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {filteredTeams.map((team) => (
                    <tr key={team.id} className="hover:bg-slate-800/30 transition-colors">
                      <td className="px-6 py-4 text-sm text-slate-300 font-mono">
                        {team.team_code || '-'}
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-200 font-medium">
                        {team.team_name}
                      </td>
                      <td className="px-6 py-4">
                        <span className={`px-3 py-1 rounded-full text-xs font-medium ${getSpecialtyColor(team.specialty)}`}>
                          {team.specialty}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-400">
                        <div className="flex items-center gap-1">
                          <UserCheck className="w-3 h-3" />
                          {team.team_leader || '-'}
                        </div>
                      </td>
                      <td className="px-6 py-4 text-sm text-slate-300 text-center">
                        {team.members_count || 0}
                      </td>
                      <td className="px-6 py-4 text-sm text-blue-400 text-center font-medium">
                        {team.active_tasks || 0}
                      </td>
                      <td className="px-6 py-4 text-sm text-emerald-400 text-center">
                        {team.completed_tasks || 0}
                      </td>
                      <td className="px-6 py-4">
                        {team.efficiency_rating !== undefined ? (
                          <div className="flex items-center gap-2">
                            <div className="flex-1 bg-slate-800 rounded-full h-2 w-16">
                              <div 
                                className={`h-2 rounded-full ${
                                  team.efficiency_rating >= 80 ? 'bg-emerald-500' :
                                  team.efficiency_rating >= 60 ? 'bg-blue-500' :
                                  team.efficiency_rating >= 40 ? 'bg-amber-500' :
                                  'bg-rose-500'
                                }`}
                                style={{ width: `${team.efficiency_rating}%` }}
                              />
                            </div>
                            <span className="text-xs text-slate-400">{team.efficiency_rating}%</span>
                          </div>
                        ) : '-'}
                      </td>
                      <td className="px-6 py-4">
                        <span className={`px-3 py-1 rounded-full text-xs font-medium ${getStatusColor(team.status)}`}>
                          {team.status}
                        </span>
                      </td>
                      <td className="px-6 py-4">
                        <button 
                          onClick={() => handleEdit(team)}
                          className="px-3 py-1 bg-violet-600/20 text-violet-400 rounded-lg text-xs hover:bg-violet-600/30 transition-colors"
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
                {editTeam ? 'تعديل الفريق' : 'فريق صيانة جديد'}
              </h2>
            </div>
            
            <form onSubmit={handleSubmit} className="p-6 space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">اسم الفريق *</label>
                  <input
                    type="text"
                    required
                    value={formData.team_name}
                    onChange={(e) => setFormData({...formData, team_name: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    placeholder="فريق الكهرباء، فريق الميكانيكا..."
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">رمز الفريق</label>
                  <input
                    type="text"
                    value={formData.team_code}
                    onChange={(e) => setFormData({...formData, team_code: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    placeholder="TEAM-001"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">التخصص *</label>
                  <select
                    required
                    value={formData.specialty}
                    onChange={(e) => setFormData({...formData, specialty: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  >
                    <option value="">اختر التخصص</option>
                    <option value="electrical">كهرباء</option>
                    <option value="mechanical">ميكانيكا</option>
                    <option value="plumbing">سباكة</option>
                    <option value="hvac">تكييف وتبريد</option>
                    <option value="carpentry">نجارة</option>
                    <option value="painting">دهان</option>
                    <option value="general">عام</option>
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">قائد الفريق</label>
                  <input
                    type="text"
                    value={formData.team_leader}
                    onChange={(e) => setFormData({...formData, team_leader: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">عدد الأعضاء</label>
                  <input
                    type="number"
                    value={formData.members_count}
                    onChange={(e) => setFormData({...formData, members_count: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                    min="1"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-2">الحالة</label>
                  <select
                    value={formData.status}
                    onChange={(e) => setFormData({...formData, status: e.target.value})}
                    className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2 text-slate-200"
                  >
                    <option value="active">نشط</option>
                    <option value="on_break">في استراحة</option>
                    <option value="training">تدريب</option>
                    <option value="unavailable">غير متاح</option>
                  </select>
                </div>
              </div>

              <div className="flex gap-3 pt-4">
                <button
                  type="submit"
                  className="flex-1 px-6 py-3 bg-violet-600 hover:bg-violet-500 text-white rounded-xl font-medium transition-colors"
                >
                  {editTeam ? 'تحديث' : 'إنشاء'}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setShowForm(false);
                    setEditTeam(null);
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
