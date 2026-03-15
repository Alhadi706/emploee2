import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '../stores/authStore'
import { AlertCircle } from 'lucide-react'
import { DEMO_USERS } from '../data/demoData'

export function LoginPage() {
  const navigate = useNavigate()
  const { login } = useAuthStore()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)

    // Demo authentication (hardcoded)
    const demoUser = Object.values(DEMO_USERS).find(
      (u) => u.username === username && u.password === password
    )

    if (demoUser) {
      // Simulate API delay
      await new Promise((resolve) => setTimeout(resolve, 500))

      login(
        {
          id: demoUser.id,
          username: demoUser.username,
          role: demoUser.role,
          org_id: demoUser.org_id,
          org_name: demoUser.org_name,
        },
        demoUser.token
      )

      // Navigate based on role
      if (demoUser.role === 'ministry') {
        navigate('/ministry')
      } else {
        navigate('/executive')
      }
    } else {
      setError('اسم المستخدم أو كلمة المرور غير صحيحة')
    }

    setLoading(false)
  }

  const quickLogin = (type: 'mayor' | 'ministry') => {
    const user = DEMO_USERS[type]
    setUsername(user.username)
    setPassword(user.password)
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-primary-50 via-white to-primary-50 flex items-center justify-center p-4" dir="rtl">
      <div className="w-full max-w-md">
        {/* Logo & Title */}
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold text-primary-600 mb-2">الموظفون الرقميون</h1>
          <p className="text-gray-600">نظام الذكاء البلدي المدعوم بالذكاء الاصطناعي</p>
        </div>

        {/* Login Card */}
        <div className="bg-white rounded-2xl shadow-xl p-8">
          <h2 className="text-2xl font-bold text-gray-900 mb-6">تسجيل الدخول</h2>

          <form onSubmit={handleLogin} className="space-y-4">
            {/* Username */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                اسم المستخدم
              </label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all"
                placeholder="البريد الإلكتروني"
                required
              />
            </div>

            {/* Password */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                كلمة المرور
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all"
                placeholder="••••••••"
                required
              />
            </div>

            {/* Error Message */}
            {error && (
              <div className="flex items-center gap-2 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
                <AlertCircle className="w-4 h-4" />
                <span>{error}</span>
              </div>
            )}

            {/* Submit Button */}
            <button
              type="submit"
              disabled={loading}
              className="w-full bg-primary-600 text-white py-3 rounded-lg font-semibold hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
            >
              {loading ? 'جاري تسجيل الدخول...' : 'تسجيل الدخول'}
            </button>
          </form>

          {/* Demo Credentials */}
          <div className="mt-6 pt-6 border-t border-gray-200">
            <p className="text-sm text-gray-600 mb-3">
              🎭 <strong>وضع العرض التوضيحي:</strong>
            </p>
            <div className="space-y-2">
              <button
                onClick={() => quickLogin('mayor')}
                className="w-full px-4 py-2 bg-blue-50 text-blue-700 rounded-lg text-sm hover:bg-blue-100 transition-colors text-right"
              >
                👤 <strong>رئيس البلدية:</strong> mayor@alkhobar.gov.sa
              </button>
              <button
                onClick={() => quickLogin('ministry')}
                className="w-full px-4 py-2 bg-purple-50 text-purple-700 rounded-lg text-sm hover:bg-purple-100 transition-colors text-right"
              >
                🏛️ <strong>الوزارة:</strong> ministry@moma.gov.sa
              </button>
            </div>
            <p className="text-xs text-gray-500 mt-3">
              كلمة المرور: <code className="bg-gray-100 px-2 py-1 rounded">Demo2026!</code>
            </p>
          </div>
        </div>

        {/* Footer */}
        <p className="text-center text-sm text-gray-500 mt-6">
          النسخة التجريبية | Phase 22 Frontend MVP
        </p>
      </div>
    </div>
  )
}
