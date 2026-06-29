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
        imageUrl: "https://picsum.photos/seed/角楼咖啡/400/300",
      },
      {
        name: `${spot.name}特色餐厅`,
        price: "¥50-80",
        desc: "当地特色美食",
        imageUrl: "https://picsum.photos/seed/特色餐厅/400/300",
      },
    ],
    comments: [
      {
        user: "旅游达人小王",
        avatar: "https://picsum.photos/seed/user1/40/40",
        rating: 5,
        content: "非常震撼！建议花一整天时间慢慢逛。",
        date: "2024-05-20",
        likes: 15,
        reply: "感谢您的评价，欢迎再来！",
        images: [],
      },
      {
        user: "爱吃的小李",
        avatar: "https://picsum.photos/seed/user2/40/40",
        rating: 4,
        content: "景色很美，就是人有点多，记得提前预约门票。",
        date: "2024-05-15",
        likes: 8,
        reply: null,
        images: [],
      },
      {
        user: "摄影爱好者",
        avatar: "https://picsum.photos/seed/user3/40/40",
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

// ==================== AI 智能问答接口 Mock ====================
export const mockAIChat = async (query) => {
  await delay(300);

  if (!query || query.trim() === "") {
    return createResponse(true, { reply: "请输入您的问题", spots: [] });
  }

  // 简单的关键词回复
  const responses = [
    { keywords: ["故宫", "北京", "天安门"], reply: "🏛️ 推荐您去**北京故宫博物院**！作为世界文化遗产，故宫是明清两代的皇家宫殿，拥有600年历史。建议提前在官网预约门票，旺季门票60元，淡季40元。周边还有天安门广场、景山公园可以一并游玩。🚇 地铁1号线天安门东站可达。" },
    { keywords: ["杭州", "西湖", "江南"], reply: "🌊 **杭州西湖**是必去之地！\"欲把西湖比西子，淡妆浓抹总相宜\"。推荐环湖骑行（约10公里），断桥残雪、雷峰夕照都是经典景点。周边还有灵隐寺、龙井村品茶。🛶 建议安排2天时间，第一天游西湖，第二天去西溪湿地。" },
    { keywords: ["海边", "海滩", "度假", "三亚", "厦门"], reply: "🏖️ 想要海边度假，推荐**三亚**！亚龙湾的沙滩质量最好，适合游泳；蜈支洲岛是潜水胜地；海棠湾有免税店。🌴 如果预算有限，**厦门鼓浪屿**也是不错的选择，文艺小清新风格，适合慢节奏旅行。" },
    { keywords: ["爬山", "登山", "山", "黄山", "庐山"], reply: "⛰️ **黄山**有\"五岳归来不看山，黄山归来不看岳\"的美誉，奇松、怪石、云海、温泉四绝闻名。如果想去避暑，**江西庐山**夏季平均气温22°C，是绝佳的避暑胜地。建议穿舒适的运动鞋，备好雨具。" },
    { keywords: ["美食", "小吃", "吃"], reply: "🍜 推荐您去**成都**和**西安**！成都的火锅、串串、担担面让人流连忘返，宽窄巷子和锦里都是美食聚集地。西安的回民街有羊肉泡馍、肉夹馍、凉皮等西北特色美食。🥟 记得空着肚子去！" },
    { keywords: ["周末", "亲子", "带孩子"], reply: "👨‍👩‍👧‍👦 推荐**上海迪士尼乐园**！适合全家游玩，项目丰富。如果想去自然风光，**广州长隆野生动物世界**可以让孩子们近距离接触动物。🏕️ 周末短途游还可以考虑城市周边的古镇或农家乐。" },
  ];

  const lowerQuery = query.toLowerCase();
  for (const item of responses) {
    if (item.keywords.some(k => lowerQuery.includes(k))) {
      return createResponse(true, { reply: item.reply, spots: [] });
    }
  }

  return createResponse(true, {
    reply: `🤖 关于"${query}"，我推荐您去当地的热门景点看看！建议通过文本推荐功能搜索具体景点，或者浏览首页的热门推荐。如果您能提供更具体的需求（如城市、季节、预算等），我可以给您更精准的推荐哦！`,
    spots: [],
  });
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
