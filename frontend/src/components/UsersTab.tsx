import { useEffect, useState } from "react";
import { ShieldAlert, Users } from "lucide-react";
import { api, ApiError } from "../api";
import type { User } from "../types";

export function UsersTab() {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ status: number; message: string } | null>(
    null
  );

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    api
      .getUsers()
      .then((data) => {
        if (active) setUsers(data);
      })
      .catch((err) => {
        if (!active) return;
        if (err instanceof ApiError) {
          setError({ status: err.status, message: err.message });
        } else {
          setError({ status: 0, message: "Ошибка загрузки списка пользователей" });
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return <div className="card empty-state">Загрузка пользователей...</div>;
  }

  if (error) {
    return (
      <div className="card empty-state">
        <ShieldAlert size={28} className="danger-icon" />
        <h3>Доступ ограничен (HTTP {error.status})</h3>
        <p>{error.message}</p>
        <span className="muted">
          Эндпоинт <code>GET /users</code> защищён зависимостью <code>require_admin</code>.
        </span>
      </div>
    );
  }

  return (
    <div className="card table-wrap">
      <div className="card-header pad">
        <h3>
          <Users size={17} /> Пользователи ({users.length})
        </h3>
      </div>
      <table className="table">
        <thead>
          <tr>
            <th>ID</th>
            <th>Email</th>
            <th>Роль</th>
            <th>Статус</th>
            <th>Создан</th>
          </tr>
        </thead>
        <tbody>
          {users.map((u) => (
            <tr key={u.id}>
              <td className="num">#{u.id}</td>
              <td>{u.email}</td>
              <td>
                <span className={`chip ${u.role === "admin" ? "purple" : ""}`}>
                  {u.role}
                </span>
              </td>
              <td>
                <span className={`chip ${u.is_active ? "ok" : "danger"}`}>
                  {u.is_active ? "Активен" : "Отключён"}
                </span>
              </td>
              <td className="muted num">
                {new Date(u.created_at).toLocaleString("ru-RU")}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
