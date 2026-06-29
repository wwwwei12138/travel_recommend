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
      // 代理配置：将以 /api 开头的请求转发到后端
      "/api": {
        target: "http://localhost:8080",  // 后端地址
        changeOrigin: true,
        rewrite: (path) => path  // 保持路径不变
      }
    }
  }
});
