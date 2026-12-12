/** Llamadas HTTP de administración del catálogo: `/api/products`, `/api/variants` y `/api/categories`. */

import { httpClient } from '../../../shared/lib/httpClient'
import type {
  Category,
  Product,
  ProductCreateRequest,
  ProductUpdateRequest,
  VariantAdmin,
  VariantCreateRequest,
  VariantUpdateRequest,
} from '../types'

export const catalogAdminService = {
  /** Productos activos con sus variantes, ordenados por nombre. */
  listProducts: () => httpClient.get<Product[]>('/products'),

  /** Categorías activas, ordenadas por nombre. */
  listCategories: () => httpClient.get<Category[]>('/categories'),

  /** Alta de un producto con sus variantes (admin). */
  createProduct: (body: ProductCreateRequest) => httpClient.post<Product>('/products', body),

  /** Edita nombre y categoría del producto (admin). */
  updateProduct: (productId: number, body: ProductUpdateRequest) =>
    httpClient.put<Product>(`/products/${productId}`, body),

  /** Baja lógica del producto y de todas sus variantes (admin). */
  deleteProduct: (productId: number) => httpClient.delete<void>(`/products/${productId}`),

  /** Agrega una variante a un producto existente (admin). */
  addVariant: (productId: number, body: VariantCreateRequest) =>
    httpClient.post<VariantAdmin>(`/products/${productId}/variants`, body),

  /** Edita una variante, sin tocar el stock (admin). */
  updateVariant: (variantId: number, body: VariantUpdateRequest) =>
    httpClient.put<VariantAdmin>(`/variants/${variantId}`, body),

  /** Baja lógica de una variante (admin). */
  deleteVariant: (variantId: number) => httpClient.delete<void>(`/variants/${variantId}`),
}
