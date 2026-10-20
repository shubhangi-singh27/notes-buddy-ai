import {BrowserRouter, Routes, Route} from "react-router-dom";
import { AuthProvider } from "./auth/AuthContext";
import ProtectedRoute from "./auth/ProtectedRoute";
import LoginPage from "./pages/LoginPage";
import Dashboard from "./pages/Dashboard";
import Ask from "./pages/Ask";
import DocumentDetail from "./pages/DocumentDetail";
import DebugPage from "./pages/DebugQuery";
import Layout from "./components/Layout";

function App(){
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route 
            path = "/ask" 
            element = {
              <ProtectedRoute>
                <Layout>
                  <Ask />
                </Layout>
              </ProtectedRoute>
            } 
          />
          <Route path="/login" element={<LoginPage />} />
          <Route 
            path = "/"
            element = {
              <ProtectedRoute>
                <Layout>
                  <Dashboard />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path = "/documents/:id"
            element = {
              <ProtectedRoute>
                <Layout>
                  <DocumentDetail />
                </Layout>
              </ProtectedRoute>
            }
          />
          <Route
            path = "/debug"
            element = {
              <ProtectedRoute>
                <Layout>
                  <DebugPage />
                </Layout>
              </ProtectedRoute>
            }
          />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}

export default App;