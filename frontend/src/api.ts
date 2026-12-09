import type {
  GeneratePdfPayload,
  PriceTagTemplate,
  Product,
  ProductCreatePayload,
  ProductTariffCreatePayload,
  ProductTariffOffer,
  ProductTariffUpdatePayload,
  ProductUpdatePayload,
  PublicProductPageData,
  Tariff,
  TariffCreatePayload,
  TariffUpdatePayload,
  User,
} from "./types";

const API_BASE = "/api";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
    credentials: "include",
  });

  if (!response.ok) {
    let message = `Ошибка ${response.status}`;
    try {
      const payload = await response.json();
      if (typeof payload?.detail === "string") {
        message = payload.detail;
      } else if (Array.isArray(payload?.detail) && payload.detail.length > 0) {
        message = payload.detail
          .map((item: { loc?: string[]; msg?: string }) => {
            const field = item.loc?.slice(1).join(".");
            return field ? `${field}: ${item.msg}` : item.msg;
          })
          .join("; ");
      }
    } catch {
      // keep fallback message
    }
    throw new ApiError(response.status, message);
  }

  return (await response.json()) as T;
}

export const api = {
  // Auth
  register(email: string, password: string) {
    return request<User>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  },
  login(email: string, password: string) {
    return request<{ message: string }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  },
  logout() {
    return request<{ message: string }>("/auth/logout", {
      method: "POST",
    });
  },

  // Users
  getMe() {
    return request<User>("/users/me");
  },
  getUsers() {
    return request<User[]>("/users");
  },

  // Tariffs
  getTariffs(activeOnly: boolean) {
    return request<Tariff[]>(`/tariffs?active_only=${activeOnly}`);
  },
  createTariff(data: TariffCreatePayload) {
    return request<Tariff>("/tariffs", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },
  updateTariff(id: number, data: TariffUpdatePayload) {
    return request<Tariff>(`/tariffs/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  },
  deactivateTariff(id: number) {
    return request<Tariff>(`/tariffs/${id}`, {
      method: "DELETE",
    });
  },

  // Products
  getProducts(activeOnly: boolean) {
    return request<Product[]>(`/products?active_only=${activeOnly}`);
  },
  createProduct(data: ProductCreatePayload) {
    return request<Product>("/products", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },
  updateProduct(id: number, data: ProductUpdatePayload) {
    return request<Product>(`/products/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  },
  deactivateProduct(id: number) {
    return request<Product>(`/products/${id}`, {
      method: "DELETE",
    });
  },

  // Product-Tariff Offers
  getOffers(activeOnly: boolean, productId?: number | null) {
    const params = new URLSearchParams({ active_only: String(activeOnly) });
    if (productId) {
      params.set("product_id", String(productId));
    }
    return request<ProductTariffOffer[]>(`/product-tariffs?${params.toString()}`);
  },
  createOffer(data: ProductTariffCreatePayload) {
    return request<ProductTariffOffer>("/product-tariffs", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },
  updateOffer(id: number, data: ProductTariffUpdatePayload) {
    return request<ProductTariffOffer>(`/product-tariffs/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  },
  deleteOffer(id: number) {
    return request<ProductTariffOffer>(`/product-tariffs/${id}`, {
      method: "DELETE",
    });
  },
  getPublicProduct(slug: string) {
    return request<PublicProductPageData>(
      `/public/products/${encodeURIComponent(slug)}`
    );
  },

  // Templates & PDF / QR
  getTemplates(activeOnly: boolean) {
    return request<PriceTagTemplate[]>(`/templates?active_only=${activeOnly}`);
  },
  async generatePdf(payload: GeneratePdfPayload): Promise<Blob> {
    const response = await fetch(`${API_BASE}/price-tags/pdf`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify(payload),
    });
    if (!response.ok) {
      let message = `Ошибка ${response.status}`;
      try {
        const data = await response.json();
        if (typeof data?.detail === "string") message = data.detail;
      } catch {
        // ignore
      }
      throw new ApiError(response.status, message);
    }
    return await response.blob();
  },
  getQrUrl(data: string) {
    return `${API_BASE}/price-tags/qr?data=${encodeURIComponent(data)}`;
  },
};
