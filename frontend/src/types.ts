export type UserRole = "user" | "admin";

export interface User {
  id: number;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Tariff {
  id: number;
  name: string;
  minutes_to_other_networks: number;
  internet_gb: number;
  price_surcharge: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface TariffCreatePayload {
  name: string;
  minutes_to_other_networks: number;
  internet_gb: number;
  price_surcharge?: number;
}

export interface TariffUpdatePayload {
  name?: string;
  minutes_to_other_networks?: number;
  internet_gb?: number;
  price_surcharge?: number;
  is_active?: boolean;
}

export interface Product {
  id: number;
  slug: string;
  name: string;
  currency: string;
  price_without_tariff: number;
  qr_data: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ProductCreatePayload {
  slug: string;
  name: string;
  currency: string;
  price_without_tariff: number;
  qr_data?: string | null;
}

export interface ProductUpdatePayload {
  slug?: string;
  name?: string;
  currency?: string;
  price_without_tariff?: number;
  qr_data?: string | null;
  is_active?: boolean;
}

export interface InstallmentInfo {
  monthly_payment: number;
  months: number;
}

export interface ProductTariffOffer {
  id: number;
  product_id: number;
  tariff_id: number;
  is_active: boolean;
  product: Product;
  tariff: Tariff;
  price_without_tariff: number;
  price_with_tariff: number;
  installment: InstallmentInfo | null;
  created_at: string;
  updated_at: string;
}

export interface PublicProductPageData {
  product: Product;
  offers: ProductTariffOffer[];
}

export interface ProductTariffCreatePayload {
  product_id: number;
  tariff_id: number;
  price_with_tariff?: number | null;
  installment_months?: number | null;
}

export interface ProductTariffUpdatePayload {
  price_with_tariff?: number | null;
  installment_months?: number | null;
  is_active?: boolean;
}

export interface RectElement {
  type: "rect";
  x_mm: number;
  y_mm: number;
  width_mm: number;
  height_mm: number;
  fill_color: string;
  stroke_color: string | null;
  radius_mm: number;
}

export interface TextElement {
  type: "text";
  x_mm: number;
  y_mm: number;
  width_mm: number;
  height_mm: number;
  template: string;
  font_size: number;
  color: string;
  align: "left" | "center" | "right";
  bold: boolean;
  hide_if_empty: boolean;
}

export interface QrElement {
  type: "qr";
  x_mm: number;
  y_mm: number;
  size_mm: number;
  field: string;
}

export type TemplateElement = RectElement | TextElement | QrElement;

export interface PriceTagTemplate {
  id: number;
  name: string;
  description: string | null;
  width_mm: number;
  height_mm: number;
  margin_mm: number;
  gap_mm: number;
  background_color: string;
  border_color: string;
  elements: TemplateElement[];
  is_active: boolean;
}

export interface PriceTagPrintItemPayload {
  offer_id?: number | null;
  product_id?: number | null;
  tariff_id?: number | null;
  price_with_tariff?: number | null;
  installment_months?: number | null;
  qr_data?: string | null;
  copies: number;
}

export interface GeneratePdfPayload {
  template_id: number;
  items: PriceTagPrintItemPayload[];
}
