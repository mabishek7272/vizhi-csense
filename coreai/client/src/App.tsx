import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import LiveMonitor from './pages/LiveMonitor';
import Suspects from './pages/Suspects';
import CameraSetup from './pages/CameraSetup';
import Forensics from './pages/Forensics';
import Layout from './components/Layout';

const ProtectedRoute = ({ children }: { children: JSX.Element }) => {
  const { isAuthenticated } = useAuth();
  return isAuthenticated ? children : <Navigate to="/login" />;
};

function App() {
  return (
    <Router>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<Login />} />

          <Route path="/" element={
            <ProtectedRoute>
              <Layout />
            </ProtectedRoute>
          }>
            <Route index element={<Dashboard />} />
            <Route path="monitor" element={<LiveMonitor />} />
            <Route path="suspects" element={<Suspects />} />
            <Route path="setup" element={<CameraSetup />} />
            <Route path="forensics" element={<Forensics />} />
          </Route>
        </Routes>
      </AuthProvider>
    </Router>
  );
}

export default App;
