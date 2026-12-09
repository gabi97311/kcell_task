import { useState } from "react";
import { Lock, Mail, ShieldCheck, Tag, UserPlus } from "lucide-react";
import { api, ApiError } from "../api";
import type { User } from "../types";

interface AuthViewProps {
  onAuthenticated: (user: User) => void;
}

export function AuthView({ onAuthenticated }: AuthViewProps) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("admin@example.com");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const checks = {
    len: password.length >= 8 && password.length <= 128,
    upper: /[A-ZА-Я]/.test(password),
    lower: /[a-zа-я]/.test(password),
    digit: /\d/.test(password),
  };

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setLoading(true);

    try {
      if (mode === "register") {
        await api.register(email, password);
        await api.login(email, password);
      } else {
        await api.login(email, password);
      }
      const me = await api.getMe();
      onAuthenticated(me);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Не удалось подключиться к backend (проверь, что FastAPI запущен на :8000).");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-shell">
      <div className="auth-card">
        <div className="auth-brand">
          <div className="brand-mark">
            <Tag size={22} />
          </div>
          <div>
            <h1>Price Tags</h1>
            <p>Конструктор ценников и каталог тарифов</p>
          </div>
        </div>

        <div className="segmented">
          <button
            type="button"
            className={mode === "login" ? "active" : ""}
            onClick={() => {
              setMode("login");
              setError(null);
              setNotice(null);
            }}
          >
            Вход
          </button>
          <button
            type="button"
            className={mode === "register" ? "active" : ""}
            onClick={() => {
              setMode("register");
              setEmail("");
              setPassword("");
              setError(null);
              setNotice(null);
            }}
          >
            Регистрация
          </button>
        </div>

        <form onSubmit={handleSubmit} className="stack">
          <label className="field">
            <span>Email</span>
            <div className="input-icon">
              <Mail size={16} />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="user@example.com"
                autoComplete="email"
              />
            </div>
          </label>

          <label className="field">
            <span>Пароль</span>
            <div className="input-icon">
              <Lock size={16} />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                autoComplete={mode === "login" ? "current-password" : "new-password"}
              />
            </div>
          </label>

          {mode === "register" && (
            <div className="password-rules">
              <span className={checks.len ? "ok" : ""}>8–128 символов</span>
              <span className={checks.upper ? "ok" : ""}>Заглавная буква</span>
              <span className={checks.lower ? "ok" : ""}>Строчная буква</span>
              <span className={checks.digit ? "ok" : ""}>Цифра</span>
            </div>
          )}

          {error && <div className="alert error">{error}</div>}
          {notice && <div className="alert success">{notice}</div>}

          <button type="submit" className="btn primary full" disabled={loading}>
            {mode === "login" ? <ShieldCheck size={17} /> : <UserPlus size={17} />}
            {loading
              ? "Подождите..."
              : mode === "login"
                ? "Войти (httpOnly cookie)"
                : "Зарегистрироваться и войти"}
          </button>
        </form>

        {mode === "login" && (
          <div className="auth-hint">
            <span>Сид-админ из <code>.env</code>:</span>
            <code>admin@example.com</code> / <code>ChangeMeAdmin123!</code>
          </div>
        )}
      </div>
    </div>
  );
}
