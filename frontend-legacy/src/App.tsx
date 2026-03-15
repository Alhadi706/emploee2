import SovereignGateway from "./features/auth/SovereignGateway";
import PlatformHub from "./features/hub/PlatformHub";
import ProjectCommandCenter from "./features/command-center/ProjectCommandCenter";
import EngineeringWorkspace from "./features/engineering-workspace/EngineeringWorkspace";
import AnalyticsDashboard from "./features/analytics/AnalyticsDashboard";
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { useAuthStore } from './stores/authStore'
import { ExecutiveDashboardPage } from './pages/ExecutiveDashboardPage'
import { Layout } from './components/Layout'
import { NetworkStatus } from './components/NetworkStatus'
import { DemoControls } from './components/DemoControls'

function App() {
  const { isAuthenticated } = useAuthStore()

  const handleScenarioChange = (scenario: string) => {
    console.log('Scenario changed:', scenario)
  }

  const handleModeChange = (mode: string) => {
    console.log('Mode changed:', mode)
  }

  const handleReset = () => {
    console.log('Demo reset triggered')
    localStorage.removeItem('demo-state')
  }

  return (
    <BrowserRouter>
      {/* Global Components */}
      <NetworkStatus />
      
      {/* Demo Controls (only in development or when enabled) */}
      {(import.meta.env.DEV || localStorage.getItem('enable-demo-controls') === 'true') && (
        <DemoControls
          onScenarioChange={handleScenarioChange}
          onModeChange={handleModeChange}
          onReset={handleReset}
        />
      )}

      <Routes>
        <Route path="/login" element={<SovereignGateway />} />
        
        {/* Hub */}
        <Route path="/hub" element={<PlatformHub />} />
        
        {/* Core Paths (using the parameterised routes for Project context) */}
        <Route path="/command-center" element={<Navigate to="/projects/1/command-center" replace />} />
        <Route path="/projects/:projectId/command-center" element={<ProjectCommandCenter />} />
        <Route path="/projects/:projectId/workspace" element={<EngineeringWorkspace />} />
        <Route path="/projects/:projectId/analytics" element={<AnalyticsDashboard />} />

        {isAuthenticated ? (
          <Route path="/" element={<Layout />}>
            <Route index element={<Navigate to="/hub" replace />} />
            <Route path="executive" element={<ExecutiveDashboardPage />} />
            <Route path="*" element={<Navigate to="/hub" replace />} />
          </Route>
        ) : (
          <Route path="*" element={<Navigate to="/login" replace />} />
        )}
      </Routes>
    </BrowserRouter>
  )
}

export default App
