// src/api/mockApi.js

import { mockSpots, searchSpotsByText, getSpotById } from "@/mock/index.js";

// 模拟网络延迟
const delay = (ms = 500) => new Promise((resolve) => setTimeout(resolve, ms));

// 模拟随机失败（用于测试）
const shouldFail = (rate = 0) => Math.random() < rate;

// 统一响应格式
const createResponse = (success, data, message = "") => ({
  code: success ? 200 : 500,
  success,
  data,
  message,
});

// ==================== 图片识别接口 Mock ====================
export const mockRecByImage = async (formData) => {
  await delay(800);

  if (shouldFail(0.05)) {
    return createResponse(false, null, "图片识别失败，请重试");
  }

  // 随机返回 2-4 个景点
  const shuffled = [...mockSpots];
  for (let i = shuffled.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
  }

  const results = shuffled.slice(0, Math.floor(Math.random() * 3) + 2);

  const resultsWithConfidence = results.map((spot) => ({
    ...spot,
    confidence: (Math.random() * 0.3 + 0.6).toFixed(2),
  }));

  return createResponse(true, {
    recognized: results.length > 0,
    results: resultsWithConfidence,
    message: "识别成功",
  });
};

// ==================== 文本推荐接口 Mock ====================
export const mockRecByText = async (keyword) => {
  await delay(500);

  if (!keyword || keyword.trim() === "") {
    return createResponse(true, {
      results: [],
      total: 0,
      message: "请输入搜索关键词",
    });
  }

  if (shouldFail(0.03)) {
    return createResponse(false, null, "搜索失败，请重试");
  }

  const results = searchSpotsByText(keyword);

  const sortedResults = results.sort((a, b) => {
    const aScore = a.name.includes(keyword) ? 1 : 0;
    const bScore = b.name.includes(keyword) ? 1 : 0;
    return bScore - aScore;
  });

  return createResponse(true, {
    keyword,
    results: sortedResults,
    total: sortedResults.length,
    message: sortedResults.length > 0 ? "搜索成功" : "未找到相关景点",
  });
};

// ==================== 景点详情接口 Mock ====================
export const mockGetSpotDetail = async (id) => {
  await delay(300);

  const spot = getSpotById(id);

  if (!spot) {
    return createResponse(false, null, "景点不存在");
  }

  // 构建完整详情（含路线、美食、评论）
  const detail = {
    ...spot,
    routes: [
      {
        icon: "🚶",
        title: "经典半日游",
        desc: "南门→太和殿→珍宝馆→御花园→神武门",
        duration: "约3-4小时",
        imageUrl: spot.imageUrl?.replace("/400/300", "/200/150"),
      },
      {
        icon: "🚗",
        title: "全景一日游",
        desc: "午门→三大殿→乾清宫→坤宁宫→御花园→东六宫→珍宝馆",
        duration: "约6-8小时",
        imageUrl: spot.imageUrl?.replace("/400/300", "/200/150"),
      },
    ],
    foods: [
      {
        name: `${spot.name}角楼咖啡`,
        price: "¥40-60",
        desc: "网红打卡地，宫廷风格咖啡馆",
        imageUrl: "https://picsum.photos/id/30/400/300",
      },
      {
        name: `${spot.name}特色餐厅`,
        price: "¥50-80",
        desc: "当地特色美食",
        imageUrl: "https://picsum.photos/id/31/400/300",
      },
    ],
    comments: [
      {
        user: "旅游达人小王",
        avatar: "https://picsum.photos/id/40/40/40",
        rating: 5,
        content: "非常震撼！建议花一整天时间慢慢逛。",
        date: "2024-05-20",
        likes: 15,
        reply: "感谢您的评价，欢迎再来！",
        images: [],
      },
      {
        user: "爱吃的小李",
        avatar: "https://picsum.photos/id/41/40/40",
        rating: 4,
        content: "景色很美，就是人有点多，记得提前预约门票。",
        date: "2024-05-15",
        likes: 8,
        reply: null,
        images: [],
      },
      {
        user: "摄影爱好者",
        avatar: "https://picsum.photos/id/42/40/40",
        rating: 5,
        content: "拍照圣地！每一个角落都能出片。",
        date: "2024-05-10",
        likes: 22,
        reply: "期待您的大片分享！",
        images: [],
      },
    ],
  };

  return createResponse(true, detail);
};

// ==================== 热门景点接口 Mock ====================
export const mockGetHotSpots = async () => {
  await delay(300);

  const hotSpots = [...mockSpots]
    .sort((a, b) => b.rating - a.rating)
    .slice(0, 6)
    .map((spot) => ({
      id: spot.id,
      name: spot.name,
      intro: spot.intro,
      tags: spot.tags.slice(0, 3),
      rating: spot.rating,
      imageUrl: spot.imageUrl,
    }));

  return createResponse(true, hotSpots);
};
