// The browser only talks to Next.js (port 3000). Next forwards /api/* to FastAPI,
// so there are no CORS problems and the backend address lives in one place.
const BACKEND = process.env.BACKEND_URL || "http://localhost:8000";
module.exports = {
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${BACKEND}/api/:path*` }];
  },
};
