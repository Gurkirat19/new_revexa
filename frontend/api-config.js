/* Revexa API endpoint configuration.
   Local development uses FastAPI on port 8000.
   Production uses an empty (same-origin) base URL: Vercel rewrites
   /api/:path* to the Render backend (see frontend/vercel.json), so the
   browser only ever talks to the Vercel domain. This keeps session and
   OAuth state cookies first-party on the frontend domain and avoids
   sending users directly to the Render hostname.
*/
(() => {
  const host = window.location.hostname;
  const isLocal = host === "localhost" || host === "127.0.0.1" || host === "";
  const configuredProductionUrl = "";
  window.REVEXA_API_BASE_URL =
    typeof window.REVEXA_API_BASE_URL === "string"
      ? window.REVEXA_API_BASE_URL
      : (isLocal ? "http://127.0.0.1:8000" : configuredProductionUrl);
})();
