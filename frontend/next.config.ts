import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: 'standalone',
  basePath: '/test',
  async redirects() {
    return [
      {
        source: '/',
        destination: '/test',
        permanent: true,
        basePath: false,
      },
    ];
  },
};

export default nextConfig;
