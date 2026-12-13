"use client";

import React, { createContext, useContext, useEffect, useState, useCallback } from "react";
import { User } from "@/lib/types";
import { api } from "@/lib/api";

export const DEFAULT_USER_ID = "704ff98d-3d04-4a05-9f74-fa9b8a82a214";

interface AuthContextType {
  currentUser: User | null;
  users: User[];
  loading: boolean;
  login: (userId: string) => void;
  signup: (name: string, email: string) => Promise<User>;
  logout: () => void;
  refreshUsers: () => Promise<void>;
  isAuthModalOpen: boolean;
  authModalTab: "signin" | "signup";
  openAuthModal: (tab?: "signin" | "signup") => void;
  closeAuthModal: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

const STORAGE_KEY = "huntra_active_user_id";

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [currentUser, setCurrentUser] = useState<User | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [isAuthModalOpen, setIsAuthModalOpen] = useState(false);
  const [authModalTab, setAuthModalTab] = useState<"signin" | "signup">("signin");

  const refreshUsers = useCallback(async () => {
    try {
      const list = await api.getUsers();
      setUsers(list);

      // Determine active user ID from localStorage or fallback to Ans
      const savedId = typeof window !== "undefined" ? localStorage.getItem(STORAGE_KEY) : null;
      const targetId = savedId || DEFAULT_USER_ID;

      const found = list.find((u) => u.id === targetId) || list[0] || null;
      setCurrentUser(found);
      if (found && typeof window !== "undefined") {
        localStorage.setItem(STORAGE_KEY, found.id);
      }
    } catch (err) {
      console.error("Failed to load users:", err);
      // Fallback user Ans
      const fallback: User = {
        id: DEFAULT_USER_ID,
        name: "Ans",
        email: "ans@huntra.ai",
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      };
      setUsers([fallback]);
      setCurrentUser(fallback);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUsers();
  }, [refreshUsers]);

  const login = useCallback(
    (userId: string) => {
      const user = users.find((u) => u.id === userId);
      if (user) {
        setCurrentUser(user);
        if (typeof window !== "undefined") {
          localStorage.setItem(STORAGE_KEY, user.id);
        }
      }
    },
    [users]
  );

  const signup = useCallback(
    async (name: string, email: string): Promise<User> => {
      const newUser = await api.createUser({ name, email });
      await refreshUsers();
      setCurrentUser(newUser);
      if (typeof window !== "undefined") {
        localStorage.setItem(STORAGE_KEY, newUser.id);
      }
      return newUser;
    },
    [refreshUsers]
  );

  const logout = useCallback(() => {
    setCurrentUser(null);
    if (typeof window !== "undefined") {
      localStorage.removeItem(STORAGE_KEY);
    }
  }, []);

  const openAuthModal = useCallback((tab: "signin" | "signup" = "signin") => {
    setAuthModalTab(tab);
    setIsAuthModalOpen(true);
  }, []);

  const closeAuthModal = useCallback(() => {
    setIsAuthModalOpen(false);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        currentUser,
        users,
        loading,
        login,
        signup,
        logout,
        refreshUsers,
        isAuthModalOpen,
        authModalTab,
        openAuthModal,
        closeAuthModal,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}

