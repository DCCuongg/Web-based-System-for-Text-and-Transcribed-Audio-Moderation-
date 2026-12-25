import { create } from 'zustand';
import { BACKEND_CONFIG } from '@/config/backend.config';
import { registerUnauthorizedHandler } from '@/api/http';
import { userApi } from '@/api/user.api';
import type { AuthUser } from '@/types/domain';

interface AuthState {
  token: string | null;
  user: AuthUser | null;
  isHydrated: boolean;
  isLoading: boolean;
  error: string | null;
  hydrate: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  refreshMe: () => Promise<void>;
  logout: () => Promise<void>;
  clearSession: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  token: null,
  user: null,
  isHydrated: false,
  isLoading: false,
  error: null,

  clearSession: () => {
    localStorage.removeItem(BACKEND_CONFIG.authTokenStorageKey);
    localStorage.removeItem(BACKEND_CONFIG.authUserStorageKey);
    set({ token: null, user: null, error: null, isHydrated: true });
  },

  hydrate: async () => {
    const token = localStorage.getItem(BACKEND_CONFIG.authTokenStorageKey);
    if (!token) {
      set({ isHydrated: true, token: null, user: null });
      return;
    }

    try {
      const user = await userApi.getMe();
      localStorage.setItem(BACKEND_CONFIG.authUserStorageKey, JSON.stringify(user));
      set({ token, user, isHydrated: true, error: null });
    } catch {
      localStorage.removeItem(BACKEND_CONFIG.authTokenStorageKey);
      localStorage.removeItem(BACKEND_CONFIG.authUserStorageKey);
      set({ token: null, user: null, isHydrated: true });
    }
  },

  login: async (email, password) => {
    set({ isLoading: true, error: null });
    try {
      const { accessToken, user } = await userApi.login(email, password);
      localStorage.setItem(BACKEND_CONFIG.authTokenStorageKey, accessToken);
      localStorage.setItem(BACKEND_CONFIG.authUserStorageKey, JSON.stringify(user));
      set({ token: accessToken, user, isLoading: false, isHydrated: true, error: null });
    } catch (err) {
      set({
        isLoading: false,
        error: err instanceof Error ? err.message : 'Đăng nhập thất bại.',
      });
      throw err;
    }
  },

  refreshMe: async () => {
    try {
      const user = await userApi.getMe();
      localStorage.setItem(BACKEND_CONFIG.authUserStorageKey, JSON.stringify(user));
      set({ user });
    } catch {
      // 401 đã được xử lý tự động bởi registerUnauthorizedHandler
    }
  },

  logout: async () => {
    await userApi.logout();
    localStorage.removeItem(BACKEND_CONFIG.authTokenStorageKey);
    localStorage.removeItem(BACKEND_CONFIG.authUserStorageKey);
    set({ token: null, user: null, error: null, isHydrated: true });
  },
}));

registerUnauthorizedHandler(() => {
  useAuthStore.getState().clearSession();
});
