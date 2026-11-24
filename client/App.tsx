import { useEffect } from 'react';
import { Link, Route, Routes, useLocation } from 'react-router-dom';
import { ArrowRight, Check, GitCompareArrows, X } from 'lucide-react';
import { useStore } from './store';
import { Header, Footer, AuthModal, EmptyState } from './components';
import Discover, { About, ProviderIntro } from './Discover';
import { PropertyDetail, SavedHomes, CompareHomes, Inquiries } from './PropertyPages';
import Dashboard from './Dashboard';

export default function App() {
  const { authOpen, toast, compare, clearCompare } = useStore();
  const location = useLocation();
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'instant' });
  }, [location.pathname]);
  return (
    <>
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <Header />
      <main id="main">
        <Routes>
          <Route path="/" element={<Discover />} />
          <Route path="/properties/:id" element={<PropertyDetail />} />
          <Route path="/saved" element={<SavedHomes />} />
          <Route path="/compare" element={<CompareHomes />} />
          <Route path="/inquiries" element={<Inquiries />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/list-property" element={<ProviderIntro />} />
          <Route path="/about" element={<About />} />
          <Route
            path="*"
            element={
              <section className="page-width">
                <EmptyState
                  title="A little off the beaten path."
                  text="This page doesn’t exist. Let’s find you somewhere better."
                  action={
                    <Link to="/" className="button">
                      Back to discovering
                      <ArrowRight size={17} />
                    </Link>
                  }
                />
              </section>
            }
          />
        </Routes>
      </main>
      <Footer />
      {authOpen && <AuthModal />}
      {toast && (
        <div role="status" className="toast">
          <Check size={18} />
          {toast}
        </div>
      )}
      {compare.length > 0 && location.pathname !== '/compare' && (
        <div className="compare-tray">
          <GitCompareArrows size={20} />
          <span>
            {compare.length} {compare.length === 1 ? 'place' : 'places'} on your shortlist
          </span>
          <Link to="/compare">
            Compare
            <ArrowRight size={16} />
          </Link>
          <button className="icon-button" aria-label="Clear comparison" onClick={clearCompare}>
            <X size={17} />
          </button>
        </div>
      )}
    </>
  );
}
