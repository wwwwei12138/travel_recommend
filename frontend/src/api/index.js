// src/api/index.js

// ==================== 接口配置 ====================
// 是否使用 Mock 数据（开发完成后改为 false）
const USE_MOCK = false;

// 后端接口基础地址
// Docker 部署时通过 Nginx 反向代理 /api/ 到后端，所以使用空字符串（相对路径）
// 本地开发时需改为 http://localhost:8000
const API_PREFIX = "/api/v1";

// 请求超时时间（毫秒）- 图片识别需要更长时间
const TIMEOUT = 30000;

// ==================== 通用请求方法 ====================

const request = async (url, options = {}) => {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), TIMEOUT);

  // 自动添加Authorization头
  const headers = { ...options.headers };
  if (!(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }
  // 从 localStorage 获取 token（与 user store 保持一致）
  const token = localStorage.getItem("token");
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  try {
    const response = await fetch(`${API_PREFIX}${url}`, {
      ...options,
      signal: controller.signal,
      headers,
    });
    clearTimeout(timeoutId);

    const data = await response.json();
    if (data && typeof data.code === 'number') {
      data.success = data.code === 200;
    }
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
  mockAIChat,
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

  // 规范化响应数据
  if (res.code === 200 && res.data) {
    const items = res.data.recommendations || res.data.results || [];
    const results = items.map((item) => ({
      id: item.id || 0,
      name: item.name || "未知景点",
      imageUrl: item.imageUrl || item.image_url || "",
      intro: item.intro || item.description || "暂无描述",
      description: item.description || item.intro || "暂无描述",
      tags: Array.isArray(item.tags) ? item.tags : (item.tags ? String(item.tags).split(",") : ["景点"]),
      match_reason: item.matchReason || item.match_reason || "",
      confidence: res.data.matched === true ? 1.0 : 0,
      rating: item.rating ?? 0,
      price: item.price ?? 0,
      reviews: item.reviews ?? 0,
      matched: res.data.matched === true,
    }));
    return {
      ...res,
      data: {
        ...res.data,
        matched: res.data.matched === true,
        recommendations: results,
        results: results,
      }
    };
  }
  return res;
};

// ==================== 文本推荐接口 ====================
// 请求方式：POST
// 参数：{ query: string }（注意字段名是 query，不是 keyword）
// 返回：推荐景点列表
export const recByText = async (keyword) => {
  if (USE_MOCK) {
    return mockRecByText(keyword);
  }
  return request("/recommend/by-text", {
    method: "POST",
    body: JSON.stringify({ query: keyword }),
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
  return request("/spots", {
    method: "GET",
  });
};

// ==================== 用户注册接口 ====================
// 请求方式：POST
// 参数：{ username, password, nickname?, email? }
// 返回：注册结果
export const register = async (userData) => {
  if (USE_MOCK) {
    // Mock 注册响应
    return new Promise((resolve) => {
      setTimeout(() => {
        const users = JSON.parse(
          localStorage.getItem("registeredUsers") || "[]",
        );
        if (users.some((u) => u.username === userData.username)) {
          resolve({ code: 400, success: false, message: "用户名已存在" });
        } else {
          resolve({ code: 200, success: true, message: "注册成功" });
        }
      }, 500);
    });
  }
  return request("/user/register", {
    method: "POST",
    body: JSON.stringify(userData),
  });
};

// ==================== 用户登录接口 ====================
// 请求方式：POST
// 参数：{ username, password }
// 返回：用户信息及token
export const login = async (credentials) => {
  if (USE_MOCK) {
    // Mock 登录响应
    return new Promise((resolve) => {
      setTimeout(() => {
        const users = JSON.parse(
          localStorage.getItem("registeredUsers") || "[]",
        );
        const user = users.find(
          (u) =>
            u.username === credentials.username &&
            u.password === credentials.password,
        );
        if (user) {
          const { password, ...userInfo } = user;
          resolve({
            code: 200,
            success: true,
            data: { user: userInfo, token: "mock-token-" + Date.now() },
            message: "登录成功",
          });
        } else if (
          credentials.username === "test" &&
          credentials.password === "123456"
        ) {
          resolve({
            code: 200,
            success: true,
            data: {
              user: {
                id: 1,
                username: "test",
                nickname: "旅行爱好者",
                avatar: "https://picsum.photos/seed/login_avatar/100/100",
                email: "test@example.com",
                joinDate: "2024-01-01",
              },
              token: "mock-token-123456",
            },
            message: "登录成功",
          });
        } else {
          resolve({ code: 401, success: false, message: "用户名或密码错误" });
        }
      }, 500);
    });
  }
  return request("/user/login", {
    method: "POST",
    body: JSON.stringify(credentials),
  });
};
// ==================== 用户信息接口 ====================
// 获取当前用户信息
export const getUserInfo = async () => {
  if (USE_MOCK) {
    const userInfo = JSON.parse(localStorage.getItem("userInfo") || "null");
    return { code: 200, success: true, data: userInfo };
  }
  return request("/user/info", { method: "GET" });
};

// 更新用户信息
export const updateUserInfo = async (userData) => {
  if (USE_MOCK) {
    // 延迟导入避免循环依赖
    const { useUserStore } = await import("@/stores/user");
    const userStore = useUserStore();
    userStore.updateUserInfo(userData);
    return { code: 200, success: true, message: "更新成功" };
  }
  return request("/user/update", {
    method: "POST",
    body: JSON.stringify(userData),
  });
};

// 注销账号
export const deleteAccount = async (userId) => {
  if (USE_MOCK) {
    return { code: 200, success: true, message: "账号已注销" };
  }
  return request("/user/delete", {
    method: "POST",
    body: JSON.stringify({ id: userId, user_id: userId }),
  });
};

// 上传头像
export const uploadAvatar = async (file, userId) => {
  if (USE_MOCK) {
    return new Promise((resolve) => {
      const reader = new FileReader();
      reader.onload = (e) => {
        resolve({ code: 200, success: true, data: { avatar: e.target.result }, message: "上传成功" });
      };
      reader.readAsDataURL(file);
    });
  }
  const formData = new FormData();
  formData.append("file", file);
  formData.append("user_id", userId);
  return request("/user/upload-avatar", { method: "POST", body: formData });
};

// 获取用户统计
export const getUserStats = async (userId) => {
  if (USE_MOCK) {
    return { code: 200, success: true, data: { comments_count: 5, history_count: 12, favorites_count: 3, level: 2 } };
  }
  return request(`/user/stats/${userId}`, { method: "GET" });
};
// ==================== 收藏接口 ====================
// 获取收藏列表
export const getFavorites = async () => {
  if (USE_MOCK) {
    const collects = JSON.parse(localStorage.getItem("collectedSpots") || "[]");
    return { code: 200, success: true, data: collects };
  }
  return request("/favorites", { method: "GET" });
};

// 添加收藏
export const addFavorite = async (spotId) => {
  if (USE_MOCK) {
    return { code: 200, success: true, message: "收藏成功" };
  }
  return request("/favorites", {
    method: "POST",
    body: JSON.stringify({ spotId }),
  });
};

// 取消收藏
export const removeFavorite = async (spotId) => {
  if (USE_MOCK) {
    return { code: 200, success: true, message: "取消收藏成功" };
  }
  return request(`/favorites/${spotId}`, { method: "DELETE" });
};

// ==================== 评论接口 ====================
// 获取景点评论
export const getComments = async (spotId, page = 1, pageSize = 20) => {
  if (USE_MOCK) {
    // 从 Detail.vue 的 getDefaultComments 或本地存储获取
    return { code: 200, success: true, data: [] };
  }
  return request(`/spot/${spotId}/comments?page=${page}&size=${pageSize}`, {
    method: "GET",
  });
};

// 发表评论
export const addComment = async (spotId, content, rating, images = []) => {
  if (USE_MOCK) {
    return { code: 200, success: true, message: "评论成功" };
  }
  return request(`/spot/${spotId}/comment`, {
    method: "POST",
    body: JSON.stringify({ content, rating, images }),
  });
};

// 点赞评论
export const likeComment = async (commentId) => {
  if (USE_MOCK) {
    return { code: 200, success: true, message: "点赞成功" };
  }
  return request(`/comment/${commentId}/like`, { method: "POST" });
};

// 回复评论
export const replyComment = async (commentId, content) => {
  if (USE_MOCK) {
    return { code: 200, success: true, message: "回复成功" };
  }
  return request(`/comment/${commentId}/reply`, {
    method: "POST",
    body: JSON.stringify({ reply: content }),
  });
};

// ==================== 浏览历史接口 ====================
// 获取浏览历史
export const getViewHistory = async () => {
  if (USE_MOCK) {
    const history = JSON.parse(localStorage.getItem("viewHistory") || "[]");
    return { code: 200, success: true, data: history };
  }
  return request("/history/view", { method: "GET" });
};

// 保存浏览历史
export const saveViewHistory = async (spotId) => {
  if (USE_MOCK) {
    return { code: 200, success: true };
  }
  return request("/history/view", {
    method: "POST",
    body: JSON.stringify({ spotId }),
  });
};

// ==================== 搜索历史接口 ====================
// 获取搜索历史
export const getSearchHistory = async () => {
  if (USE_MOCK) {
    const history = JSON.parse(localStorage.getItem("searchHistory") || "[]");
    return { code: 200, success: true, data: history };
  }
  return request("/history/search", { method: "GET" });
};

// 保存搜索历史
export const saveSearchHistory = async (keyword) => {
  if (USE_MOCK) {
    return { code: 200, success: true };
  }
  return request("/history/search", {
    method: "POST",
    body: JSON.stringify({ keyword }),
  });
};

// 清空搜索历史
export const clearSearchHistory = async () => {
  if (USE_MOCK) {
    localStorage.removeItem("searchHistory");
    return { code: 200, success: true };
  }
  return request("/history/search/clear", {
    method: "DELETE",
  });
};

// ==================== 图片识别历史接口 ====================
// 获取图片识别历史
export const getImageHistory = async () => {
  if (USE_MOCK) {
    const history = JSON.parse(localStorage.getItem("imageHistory") || "[]");
    return { code: 200, success: true, data: history };
  }
  return request("/history/image", { method: "GET" });
};

// 保存图片识别历史
export const saveImageHistory = async (result) => {
  if (USE_MOCK) {
    return { code: 200, success: true };
  }
  return request("/history/image", {
    method: "POST",
    body: JSON.stringify(result),
  });
};

// ==================== UGC 内容接口 ====================
// 添加自定义路线
export const addRoute = async (spotId, routeData) => {
  if (USE_MOCK) {
    return { code: 200, success: true, message: "添加成功" };
  }
  return request(`/spot/${spotId}/routes`, {
    method: "POST",
    body: JSON.stringify(routeData),
  });
};

// 添加美食推荐
export const addFood = async (spotId, foodData) => {
  if (USE_MOCK) {
    return { code: 200, success: true, message: "添加成功" };
  }
  return request(`/spot/${spotId}/foods`, {
    method: "POST",
    body: JSON.stringify(foodData),
  });
};
// ==================== AI 智能问答接口 ====================
// 请求方式：POST
// 参数：{ query: string }
// 返回：{ reply: string, spots?: Array }
export const aiChat = async (query) => {
  if (USE_MOCK) {
    try {
      return await mockAIChat(query);
    } catch (e) {
      return { code: 200, success: true, data: { reply: "（Mock）抱歉，AI 暂时无法回答", spots: [] } };
    }
  }
  return request("/chat", {
    method: "POST",
    body: JSON.stringify({ query }),
  });
};