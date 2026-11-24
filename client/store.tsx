import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { api, json } from './api';
import type { User, Property } from './types';

type Store = {
  user: User | null;
  ready: boolean;
  setUser: (u: User | null) => void;
  authOpen: boolean;
  openAuth: () => void;
  closeAuth: () => void;
  favourites: Property[];
  toggleSave: (p: Property) => Promise<void>;
  compare: number[];
  toggleCompare: (id: number) => void;
  clearCompare: () => void;
  toast: string;
  notify: (s: string) => void;
  logout: () => Promise<void>;
};
const Context = createContext<Store | null>(null);
export function StoreProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);
  const [authOpen, setAuthOpen] = useState(false);
  const [favourites, setFavourites] = useState<Property[]>([]);
  const [toast, notify] = useState('');
  const [compare, setCompare] = useState<number[]>(() => {
    try {
      const ids: unknown = JSON.parse(localStorage.getItem('estatehub-compare') || '[]');
      return Array.isArray(ids) ? ids.filter((v) => Number.isInteger(v) && v > 0).slice(0, 3) : [];
    } catch {
      return [];
    }
  });
  useEffect(() => {
    api<{ user: User | null }>('/auth/me')
      .then((d) => setUser(d.user))
      .catch((e) => notify(e.message))
      .finally(() => setReady(true));
  }, []);
  useEffect(() => {
    let ignore = false;
    if (user?.role === 'seeker')
      api<{ properties: Property[] }>('/favourites')
        .then((d) => {
          if (!ignore) setFavourites(d.properties);
        })
        .catch((e) => notify(e.message));
    else setFavourites([]);
    return () => {
      ignore = true;
    };
  }, [user]);
  useEffect(() => {
    if (toast) {
      const timer = setTimeout(() => notify(''), 4500);
      return () => clearTimeout(timer);
    }
  }, [toast]);
  useEffect(() => {
    try {
      localStorage.setItem('estatehub-compare', JSON.stringify(compare));
    } catch {
      /* Comparison still works in memory. */
    }
  }, [compare]);
  async function toggleSave(p: Property) {
    if (!user) {
      setAuthOpen(true);
      return;
    }
    if (user.role !== 'seeker') {
      notify('Saved homes are available with a seeker account.');
      return;
    }
    const saved = favourites.some((f) => f.id === p.id);
    try {
      await api(`/favourites/${p.id}`, json(saved ? 'DELETE' : 'POST'));
      setFavourites((previous) =>
        saved
          ? previous.filter((f) => f.id !== p.id)
          : [...previous.filter((f) => f.id !== p.id), p],
      );
      notify(saved ? 'Removed from your saved homes.' : 'A good find. Added to your saved homes.');
    } catch (e) {
      notify((e as Error).message);
    }
  }
  function toggleCompare(id: number) {
    if (compare.includes(id)) setCompare(compare.filter((v) => v !== id));
    else if (compare.length === 3) notify('Compare up to 3 properties. Remove one to add another.');
    else {
      setCompare([...compare, id]);
      notify('Added to comparison.');
    }
  }
  async function logout() {
    try {
      await api('/auth/logout', json('POST'));
      setUser(null);
      notify('You have been signed out.');
    } catch (e) {
      notify((e as Error).message);
    }
  }
  return (
    <Context.Provider
      value={{
        user,
        ready,
        setUser,
        authOpen,
        openAuth: () => setAuthOpen(true),
        closeAuth: () => setAuthOpen(false),
        favourites,
        toggleSave,
        compare,
        toggleCompare,
        clearCompare: () => setCompare([]),
        toast,
        notify,
        logout,
      }}
    >
      {children}
    </Context.Provider>
  );
}
export function useStore() {
  const store = useContext(Context);
  if (!store) throw new Error('StoreProvider is required');
  return store;
}
