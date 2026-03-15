/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: 'http://127.0.0.1:8001/api/:path*', // Proxy to FastAPI backend (port 8001)
      },
    ]
  },
}

module.exports = nextConfig
