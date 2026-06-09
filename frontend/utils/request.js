// src/utils/request.js
import axios from "axios";

const USE_MOCK = true;
const BASE_URL = "http://your-backend-server.com/api";
const TIMEOUT = 10000; // 10秒超时

// 创建 axios 实例
const service = axios.create({
  baseURL: USE_MOCK ? "" : BASE_URL,
  timeout: TIMEOUT,
  headers: { "Content-Type": "application/json" },
});

// 请求拦截器
service.interceptors.request.use(
  (config) => {
    // 断网检测
    if (!navigator.onLine) {
      alert("网络连接失败，请检查网络后重试");
      return Promise.reject(new Error("网络连接失败"));
    }

    const token = localStorage.getItem("token");
    if (token) config.headers["Authorization"] = `Bearer ${token}`;
    if (config.data instanceof FormData) delete config.headers["Content-Type"];
    return config;
  },
  (error) => Promise.reject(error),
);

// 错误提示函数
const showErrorMsg = (message) => {
  alert(message);
};

// 响应拦截器
service.interceptors.response.use(
  (response) => {
    const res = response.data;
    if (res.code !== undefined && res.code !== 200) {
      if (res.code === 401) {
        localStorage.clear();
        window.location.href = "/login";
      }
      showErrorMsg(res.message || "请求失败");
      return Promise.reject(new Error(res.message || "请求失败"));
    }
    return res;
  },
  (error) => {
    // 超时处理
    if (error.code === "ECONNABORTED" || error.message.includes("timeout")) {
      showErrorMsg("请求超时，请稍后重试");
      return Promise.reject(new Error("请求超时"));
    }

    // 断网处理
    if (!navigator.onLine) {
      showErrorMsg("网络连接失败，请检查网络");
      return Promise.reject(new Error("网络连接失败"));
    }

    // HTTP 状态码错误处理
    if (error.response) {
      const status = error.response.status;
      if (status === 400) showErrorMsg("请求参数错误");
      else if (status === 401) {
        showErrorMsg("未授权，请重新登录");
        localStorage.clear();
        window.location.href = "/login";
      } else if (status === 403) showErrorMsg("拒绝访问");
      else if (status === 404) showErrorMsg("请求的资源不存在");
      else if (status === 500) showErrorMsg("服务器内部错误");
      else showErrorMsg(`请求失败: ${status}`);
    } else if (error.request) {
      showErrorMsg("服务器无响应，请稍后重试");
    } else {
      showErrorMsg("请求配置错误");
    }
    return Promise.reject(error);
  },
);

export const get = (url, params = {}) =>
  service({ method: "GET", url, params });
export const post = (url, data = {}, options = {}) =>
  service({ method: "POST", url, data, ...options });
export default service;
