import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';
import Sidebar from '@/components/Sidebar';
import Header from '@/components/Header';

const inter = Inter({ subsets: ['latin'] });

export const metadata: Metadata = {
  title: 'Digital Employees Dashboard',
  description: 'AI-Powered Workforce Management',
};


export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ar" dir="rtl">
      <body className={`${inter.className} bg-slate-900 text-white min-h-screen flex flex-row bg-gradient-radial from-slate-900 via-slate-950 to-black`}>
        {/* Sidebar */}
        <Sidebar className="hidden md:flex" />

        {/* Main Content */}
        <main className="flex-1 flex flex-col min-h-screen relative z-10">
          <Header />
          <div className="flex-1 overflow-y-auto">
            {children}
          </div>
        </main>
      </body>
    </html>
  );
}
