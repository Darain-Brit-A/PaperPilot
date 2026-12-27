/** @type {import('next').NextConfig} */
export default {
  poweredByHeader: false,
  async headers() {
    return [{
      source: "/:path*",
      headers: [
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "Content-Security-Policy", value: "frame-ancestors 'none'" },
        // Share links carry a token in the URL; never send it to another site.
        { key: "Referrer-Policy", value: "no-referrer" },
      ],
    }];
  },
  turbopack: { rules: { "*.css": { loaders: ["@tailwindcss/turbopack"] } } },
};
