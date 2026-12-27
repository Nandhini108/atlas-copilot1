import createClient from "openapi-fetch";
import type { paths } from "./schema";

export const apiBaseUrl = (
  import.meta.env.VITE_API_URL || "/api"
).replace(/\/$/, "");

export const api = createClient<paths>({
  baseUrl: apiBaseUrl,
});

export type ApiClient = typeof api;
