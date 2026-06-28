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
  const isFormData = options.body instanceof FormData;
  const headers = {
    ...options.headers,
  };

  if (!isFormData) {
    headers["Content-Type"] = "application/json";
  }

  try {
    const response = await fetch(`${BASE_URL}${url}`, {
      ...options,
      signal: controller.signal,
      headers,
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

const toCamelSpot = (spot = {}) => ({
  ...spot,
  imageUrl: spot.imageUrl || spot.image_url || "",
  buyUrl: spot.buyUrl || spot.buy_url || "",
  openingHours: spot.openingHours || spot.opening_hours || "",
  intro: spot.intro || spot.description || "",
  tags: Array.isArray(spot.tags) ? spot.tags : [],
  rating: spot.rating ?? 0,
  reviews: spot.reviews ?? 0,
  price: spot.price ?? 0,
});

const normalizeResponse = (res) => ({
  ...res,
  success: res?.success ?? res?.code === 200,
});

const normalizeRecommendationResponse = (res) => {
  const normalized = normalizeResponse(res);
  const rawRecommendations =
    normalized.data?.recommendations || normalized.data?.results || [];
  const recommendations = Array.isArray(rawRecommendations) ? rawRecommendations : [];
  const nlpAnalysis =
    normalized.data?.nlp_analysis || normalized.data?.nlpAnalysis || {};
  const normalizedRecommendations = recommendations.map((item) =>
    toCamelSpot({
      ...item,
      matchReason: item.matchReason || item.match_reason || "",
      confidence: item.confidence ?? normalized.data?.confidence ?? 0,
    }),
  );

  return {
    ...normalized,
    data: {
      ...normalized.data,
      aiAnswer: normalized.data?.aiAnswer || normalized.data?.ai_answer || "",
      nlp_analysis: nlpAnalysis,
      nlpAnalysis,
      recommendations: normalizedRecommendations,
      results: normalizedRecommendations,
      total: normalized.data?.total ?? normalizedRecommendations.length,
    },
  };
};

const normalizeSpotDetailResponse = (res) => {
  const normalized = normalizeResponse(res);
  return {
    ...normalized,
    data: normalized.data ? toCamelSpot(normalized.data) : normalized.data,
  };
};

const normalizeSpotListResponse = (res) => {
  const normalized = normalizeResponse(res);
  const list = Array.isArray(normalized.data)
    ? normalized.data
    : normalized.data?.spots || normalized.data?.results || [];

  return {
    ...normalized,
    data: list.map(toCamelSpot),
  };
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
  const res = await request("/recommend/by-image", {
    method: "POST",
    body: formData,
  });
  return normalizeRecommendationResponse(res);
};

// ==================== 文本推荐接口 ====================
// 请求方式：POST
// 参数：{ query: string }
// 返回：推荐景点列表
export const recByText = async (query) => {
  if (USE_MOCK) {
    return mockRecByText(query);
  }
  const res = await request("/recommend/by-text", {
    method: "POST",
    body: JSON.stringify({ query }),
  });
  return normalizeRecommendationResponse(res);
};

// ==================== 智能文本推荐接口 ====================
// 请求方式：POST
// 参数：{ query: string }
// 返回：AI 总结 + NLP 分析 + 推荐景点列表
export const smartRecommend = async (query) => {
  if (USE_MOCK) {
    const res = await mockRecByText(query);
    return normalizeRecommendationResponse({
      ...res,
      data: {
        ...res.data,
        ai_answer: "已根据你的关键词完成本地模拟推荐。",
        nlp_analysis: {
          keywords: query ? [query] : [],
          intent: [],
          sentiment: "neutral",
        },
        recommendations: res.data?.results || [],
      },
    });
  }
  const res = await request("/recommend/smart", {
    method: "POST",
    body: JSON.stringify({ query }),
  });
  return normalizeRecommendationResponse(res);
};

// ==================== 景点详情接口 ====================
// 请求方式：GET
// 参数：景点ID
// 返回：景点详情（含 routes, foods, comments）
export const getSpotDetail = async (id) => {
  if (USE_MOCK) {
    return mockGetSpotDetail(id);
  }
  const res = await request(`/spot/${id}`, {
    method: "GET",
  });
  return normalizeSpotDetailResponse(res);
};

// ==================== 热门景点接口 ====================
// 请求方式：GET
// 返回：热门景点列表
export const getHotSpots = async () => {
  if (USE_MOCK) {
    return mockGetHotSpots();
  }
  const res = await request("/spots", {
    method: "GET",
  });
  return normalizeSpotListResponse(res);
};
