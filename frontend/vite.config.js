import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
import { resolve } from "path";

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      "@": resolve(__dirname, "src"),
    },
  },
  server: {
    open: true, // 自动打开浏览器
    port: 5173, // 前端端口
   proxy: {
     "/api": {
        target: "http://localhost:8000",
       changeOrigin: true,
        rewrite: (path) => path
     }
   }
  }
});
