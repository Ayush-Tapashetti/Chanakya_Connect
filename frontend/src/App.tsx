import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";

import { AppShell } from "./components/AppShell";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { ErrorState, LoadingState } from "./components/state";
import { StatusBanner } from "./components/StatusBanner";
import { Button } from "./components/ui/Button";
import { useAuth, useCurrentUser } from "./hooks/useAuth";
import AuthPage from "./pages/AuthPage";
import DiscoverPage from "./pages/DiscoverPage";
import FeedPage from "./pages/FeedPage";
import NetworkPage from "./pages/NetworkPage";
import ProfilePage from "./pages/ProfilePage";
import SearchPage from "./pages/SearchPage";

/** Everything inside requires a logged-in user and gets the app shell. */
function RequireAuth() {
  const { state, retry } = useAuth();
  const location = useLocation();
  if (state.status === "loading") return <LoadingState label="Starting" />;
  if (state.status === "error") {
    return <div className="mx-auto max-w-xl p-6"><ErrorState error={state.error} onRetry={retry} /></div>;
  }
  if (state.status === "anonymous") return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  return <AppShell />;
}

function MyProfileRedirect() {
  return <Navigate to={`/u/${useCurrentUser().user_id}`} replace />;
}

function NotFound() {
  return (
    <div className="mx-auto max-w-md p-10 text-center">
      <h1 className="text-2xl font-semibold">Page not found</h1>
      <p className="mt-2 text-muted">That address does not exist in Chanakya Connect.</p>
      <Link to="/"><Button className="mt-5">Go to your feed</Button></Link>
    </div>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <StatusBanner />
      <Routes>
        <Route path="/login" element={<AuthPage mode="login" />} />
        <Route path="/signup" element={<AuthPage mode="signup" />} />
        <Route element={<RequireAuth />}>
          <Route index element={<FeedPage />} />
          <Route path="network" element={<NetworkPage />} />
          <Route path="discover" element={<DiscoverPage />} />
          <Route path="search" element={<SearchPage />} />
          <Route path="u/:id" element={<ProfilePage />} />
          <Route path="me" element={<MyProfileRedirect />} />
        </Route>
        <Route path="*" element={<NotFound />} />
      </Routes>
    </ErrorBoundary>
  );
}
