import { useEffect, useState } from "react";
import { Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import type { User } from "./api/types";
import { getMe, refreshSession, setAccessToken, signout } from "./api/client";
import Navbar from "./components/layout/Navbar";
import Footer from "./components/layout/Footer";
import OfflineBanner from "./components/common/OfflineBanner";
import Home from "./pages/Home";
import Analyze from "./pages/Analyze";
import History from "./pages/History";
import About from "./pages/About";
import Auth from "./pages/Auth";
import NotFound from "./pages/NotFound";

export default function App() {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    let active = true;
    async function restoreSession() {
      try {
        const result = await getMe();
        if (active) setUser(result.user);
      } catch {
        const refreshed = await refreshSession();
        if (active && refreshed) setUser(refreshed.user);
        else setAccessToken(null);
      } finally {
        if (active) setReady(true);
      }
    }
    void restoreSession();
    return () => { active = false; };
  }, []);

  async function logout() {
    await signout();
    setUser(null);
    navigate("/");
  }

  function authenticated(current: User) {
    setUser(current);
    navigate(location.state?.from?.pathname ?? "/analyze");
  }

  return (
    <div className="app-frame">
      <Navbar user={user} onLogout={logout} />
      <OfflineBanner />
      <main id="main-content">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/analyze" element={<Analyze user={user} ready={ready} />} />
          <Route path="/history" element={<History user={user} ready={ready} />} />
          <Route path="/about" element={<About />} />
          <Route path="/signin" element={<Auth mode="signin" onAuthenticated={authenticated} />} />
          <Route path="/signup" element={<Auth mode="signup" onAuthenticated={authenticated} />} />
          <Route path="/not-found" element={<NotFound />} />
          <Route path="*" element={<Navigate to="/not-found" replace />} />
        </Routes>
      </main>
      <Footer />
    </div>
  );
}