import { useCallback, useEffect, useState } from "react";
import {
  LogOut,
  Package,
  Printer,
  Radio,
  RefreshCw,
  Shield,
  Tag,
  Users,
} from "lucide-react";
import { api } from "./api";
import { AuthView } from "./components/AuthView";
import { PriceTagsWorkspace } from "./components/PriceTagsWorkspace";
import { ProductsTab } from "./components/ProductsTab";
import { PublicProductPage } from "./components/PublicProductPage";
import { TariffsTab } from "./components/TariffsTab";
import { UsersTab } from "./components/UsersTab";
import type {
  PriceTagTemplate,
  Product,
  ProductTariffOffer,
  Tariff,
  User,
} from "./types";

type TabId = "tags" | "products" | "tariffs" | "users";

function getPublicSlugFromPath(): string | null {
  const match = window.location.pathname.match(/^\/p\/([^/]+)\/?$/);
  return match ? decodeURIComponent(match[1]) : null;
}

export default function App() {
  const publicSlug = getPublicSlugFromPath();
  if (publicSlug) {
    return <PublicProductPage slug={publicSlug} />;
  }

  return <AdminApp />;
}

function AdminApp() {
  const [user, setUser] = useState<User | null>(null);
  const [authChecking, setAuthChecking] = useState(true);
  const [tab, setTab] = useState<TabId>("tags");

  const [activeOnly, setActiveOnly] = useState(true);
  const [products, setProducts] = useState<Product[]>([]);
  const [tariffs, setTariffs] = useState<Tariff[]>([]);
  const [offers, setOffers] = useState<ProductTariffOffer[]>([]);
  const [templates, setTemplates] = useState<PriceTagTemplate[]>([]);
  const [loadingData, setLoadingData] = useState(false);

  const loadCatalog = useCallback(async () => {
    setLoadingData(true);
    try {
      const [p, t, o, tpl] = await Promise.all([
        api.getProducts(activeOnly),
        api.getTariffs(activeOnly),
        api.getOffers(activeOnly),
        api.getTemplates(true),
      ]);
      setProducts(p);
      setTariffs(t);
      setOffers(o);
      setTemplates(tpl);
    } finally {
      setLoadingData(false);
    }
  }, [activeOnly]);

  useEffect(() => {
    api
      .getMe()
      .then((me) => setUser(me))
      .catch(() => setUser(null))
      .finally(() => setAuthChecking(false));
  }, []);

  useEffect(() => {
    if (user) {
      loadCatalog();
    }
  }, [user, loadCatalog]);

  async function handleLogout() {
    try {
      await api.logout();
    } finally {
      setUser(null);
      setProducts([]);
      setTariffs([]);
      setOffers([]);
      setTemplates([]);
    }
  }

  if (authChecking) {
    return (
      <div className="auth-shell">
        <div className="muted">Проверка сессии...</div>
      </div>
    );
  }

  if (!user) {
    return <AuthView onAuthenticated={setUser} />;
  }

  const isAdmin = user.role === "admin";

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-brand">
          <div className="brand-mark small">
            <Tag size={18} />
          </div>
          <div>
            <strong>Price Tags</strong>
            <span className="muted"> · превью, QR и A4 PDF</span>
          </div>
        </div>

        <nav className="tabs">
          <button
            type="button"
            className={tab === "tags" ? "active" : ""}
            onClick={() => setTab("tags")}
          >
            <Printer size={15} /> Ценники и PDF ({offers.length})
          </button>
          <button
            type="button"
            className={tab === "products" ? "active" : ""}
            onClick={() => setTab("products")}
          >
            <Package size={15} /> Товары ({products.length})
          </button>
          <button
            type="button"
            className={tab === "tariffs" ? "active" : ""}
            onClick={() => setTab("tariffs")}
          >
            <Radio size={15} /> Тарифы ({tariffs.length})
          </button>
          <button
            type="button"
            className={tab === "users" ? "active" : ""}
            onClick={() => setTab("users")}
          >
            <Users size={15} /> Пользователи
          </button>
        </nav>

        <div className="topbar-user">
          <button
            type="button"
            className="btn small ghost"
            onClick={() => loadCatalog()}
            disabled={loadingData}
            title="Обновить данные"
          >
            <RefreshCw size={14} className={loadingData ? "spin" : ""} />
          </button>
          <div className="user-pill">
            <Shield size={14} />
            <span>{user.email}</span>
            <span className={`chip ${isAdmin ? "purple" : ""}`}>{user.role}</span>
          </div>
          <button type="button" className="btn small ghost" onClick={handleLogout}>
            <LogOut size={14} /> Выйти
          </button>
        </div>
      </header>

      <main className="main-content">
        {!isAdmin && tab !== "users" && tab !== "tags" && (
          <div className="alert info">
            Вы вошли с ролью <strong>user</strong> — каталог доступен на чтение,
            превью и генерация PDF/QR доступны полностью.
          </div>
        )}

        {tab === "tags" && (
          <PriceTagsWorkspace
            templates={templates}
            offers={offers}
            products={products}
            tariffs={tariffs}
            isAdmin={isAdmin}
            activeOnly={activeOnly}
            onToggleActiveOnly={setActiveOnly}
            onChanged={loadCatalog}
          />
        )}
        {tab === "products" && (
          <ProductsTab
            products={products}
            offers={offers}
            isAdmin={isAdmin}
            activeOnly={activeOnly}
            onToggleActiveOnly={setActiveOnly}
            onChanged={loadCatalog}
          />
        )}
        {tab === "tariffs" && (
          <TariffsTab
            tariffs={tariffs}
            isAdmin={isAdmin}
            activeOnly={activeOnly}
            onToggleActiveOnly={setActiveOnly}
            onChanged={loadCatalog}
          />
        )}
        {tab === "users" && <UsersTab />}
      </main>
    </div>
  );
}
