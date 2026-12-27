import axios from "axios";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://127.0.0.1:8000",
  timeout: 120000
});

export async function uploadFile<T>(path: string, form: FormData): Promise<T> {
  const response = await api.post<T>(path, form);
  return response.data;
}