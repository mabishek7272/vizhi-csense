import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import Login from './pages/Login';
import Layout from './components/Layout';
import Monitoring from './pages/Monitoring';
import Registration from './pages/Registration';
import Alerts from './pages/Alerts';

const ProtectedRoute = ({ children }: { children: React.ReactNode }) => {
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
            <Route index element={<Monitoring />} />
            <Route path="suspects" element={<Registration />} />
            <Route path="alerts" element={<Alerts />} />
          </Route>
        </Routes>
      </AuthProvider>
    </Router>
  );
}

export default App;
