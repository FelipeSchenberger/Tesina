import axios from "axios";

export function getApiErrorMessage(error: unknown) {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (error.code === "ERR_NETWORK") return "No se pudo conectar con la API. Revisá que el backend esté iniciado.";
  }
  return "Ocurrió un error. Intentá nuevamente.";
}
