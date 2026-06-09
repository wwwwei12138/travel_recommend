// src/api/index.js

// ==================== 接口配置 ====================
// 是否使用 Mock 数据（开发完成后改为 false）
const USE_MOCK = false;

// 后端接口基础地址（根据实际后端地址修改）
const BASE_URL = "http://localhost:8000/api/v1";

// 请求超时时间（毫秒）
const TIMEOUT = 10000;

// ==================== 通用请求方法 ====================
const request = async (url, options = {}) => {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), TIMEOUT);

  try {
    const response = await fetch(`${BASE_URL}${url}`, {
      ...options,
      signal: controller.signal,
      headers: {
        ...options.headers,
        "Content-Type":
          options.body instanceof FormData ? undefined : "application/json",
      },
    });
    clearTimeout(timeoutId);

    const data = await response.json();
    return data;
  } catch (error) {
    if (error.name === "AbortError") {
      return { code: 408, success: false, message: "请求超时，请重试" };
    }
    if (!navigator.onLine) {
      return { code: 0, success: false, message: "网络连接失败，请检查网络" };
    }
    return { code: 500, success: false, message: error.message || "请求失败" };
  }
};

// ==================== 导入 Mock 数据（用于开发阶段） ====================
import {
  mockRecByImage,
  mockRecByText,
  mockGetSpotDetail,
  mockGetHotSpots,
} from "./mockApi.js";

// ==================== 图片识别接口 ====================
// 请求方式：POST
// 参数：FormData，包含 image 文件
// 返回：识别结果列表
export const recByImage = async (formData) => {
  if (USE_MOCK) {
    return mockRecByImage(formData);
  }
  return request("/rec_by_image", {
    method: "POST",
    body: formData,
  });
};

// ==================== 文本推荐接口 ====================
// 请求方式：POST
// 参数：{ keyword: string }
// 返回：推荐景点列表
export const recByText = async (keyword) => {
  if (USE_MOCK) {
    return mockRecByText(keyword);
  }
  return request("/rec_by_text", {
    method: "POST",
    body: JSON.stringify({ keyword }),
  });
};

// ==================== 景点详情接口 ====================
// 请求方式：GET
// 参数：景点ID
// 返回：景点详情（含 routes, foods, comments）
export const getSpotDetail = async (id) => {
  if (USE_MOCK) {
    return mockGetSpotDetail(id);
  }
  return request(`/spot/${id}`, {
    method: "GET",
  });
};

// ==================== 热门景点接口 ====================
// 请求方式：GET
// 返回：热门景点列表
export const getHotSpots = async () => {
  if (USE_MOCK) {
    return mockGetHotSpots();
  }
  return request("/hot_spots", {
    method: "GET",
  });
};
