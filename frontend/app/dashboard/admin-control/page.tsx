import React from 'react';
import Link from 'next/link';

export default function AdminControlIndex() {
  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6" dir="rtl">
      <div>
        <h1 className="text-3xl font-bold text-slate-800">النظام الإداري</h1>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mt-8">
        <Link href="/dashboard/admin-control/projects">
          <div className="bg-white p-6 rounded-lg shadow-sm border border-slate-200 hover:shadow-md transition-shadow cursor-pointer">
            <h2 className="text-xl font-semibold mb-2">إدارة المشاريع</h2>
            <p className="text-slate-500">إدارة المشاريع الأساسية في النظام</p>
          </div>
        </Link>
      </div>
    </div>
  );
}
