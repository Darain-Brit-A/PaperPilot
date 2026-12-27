/** @type {import('next').NextConfig} */
export default {
  turbopack: { rules: { "*.css": { loaders: ["@tailwindcss/turbopack"] } } },
};
