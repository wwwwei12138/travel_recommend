// src/mock/index.js

// 景点 Mock 数据数组
export const mockSpots = [
  {
    id: 1,
    name: "故宫博物院",
    intro: "明清两代皇家宫殿，世界文化遗产，中国最大的古代文化艺术博物馆。",
    tags: ["历史建筑", "文化遗产", "博物馆"],
    confidence: 0.95,
    imageUrl: "https://picsum.photos/id/104/400/300",
    rating: 4.8,
    reviews: 12580,
    address: "北京市东城区景山前街4号",
    openingHours: "08:30-17:00（周一闭馆）",
    price: 60,
  },
  {
    id: 2,
    name: "长城",
    intro: "中国古代伟大的军事防御工程，世界七大奇迹之一。",
    tags: ["历史建筑", "世界奇迹", "登山"],
    confidence: 0.92,
    imageUrl: "https://picsum.photos/id/135/400/300",
    rating: 4.9,
    reviews: 23890,
    address: "北京市延庆区八达岭长城景区",
    openingHours: "06:30-19:00",
    price: 40,
  },
  {
    id: 3,
    name: "西湖",
    intro: '杭州著名风景名胜，被誉为"人间天堂"。',
    tags: ["自然风光", "湖泊", "游船"],
    confidence: 0.88,
    imageUrl: "https://picsum.photos/id/96/400/300",
    rating: 4.7,
    reviews: 18920,
    address: "浙江省杭州市西湖区",
    openingHours: "全天开放",
    price: 0,
  },
  {
    id: 4,
    name: "外滩",
    intro: "上海地标景点，黄浦江畔的万国建筑博览群。",
    tags: ["城市风光", "夜景", "建筑"],
    confidence: 0.85,
    imageUrl: "https://picsum.photos/id/49/400/300",
    rating: 4.6,
    reviews: 15230,
    address: "上海市黄浦区中山东一路",
    openingHours: "全天开放",
    price: 0,
  },
  {
    id: 5,
    name: "张家界国家森林公园",
    intro: "世界自然遗产，阿凡达取景地，独特的石英砂岩峰林地貌。",
    tags: ["自然风光", "登山", "摄影"],
    confidence: 0.9,
    imageUrl: "https://picsum.photos/id/120/400/300",
    rating: 4.9,
    reviews: 10250,
    address: "湖南省张家界市武陵源区",
    openingHours: "07:00-18:00",
    price: 248,
  },
  {
    id: 6,
    name: "鼓浪屿",
    intro: "万国建筑博览，钢琴之岛，世界文化遗产。",
    tags: ["海岛", "文艺", "建筑"],
    confidence: 0.87,
    imageUrl: "https://picsum.photos/id/20/400/300",
    rating: 4.5,
    reviews: 8750,
    address: "福建省厦门市思明区",
    openingHours: "全天开放（需乘船）",
    price: 35,
  },
  {
    id: 7,
    name: "兵马俑",
    intro: "世界第八大奇迹，秦始皇陵的陪葬坑。",
    tags: ["历史遗迹", "考古", "文化遗产"],
    confidence: 0.93,
    imageUrl: "https://picsum.photos/id/108/400/300",
    rating: 4.8,
    reviews: 11320,
    address: "陕西省西安市临潼区",
    openingHours: "08:30-18:00",
    price: 120,
  },
  {
    id: 8,
    name: "丽江古城",
    intro: "世界文化遗产，纳西族文化中心，小桥流水人家。",
    tags: ["古城", "民俗", "文艺"],
    confidence: 0.89,
    imageUrl: "https://picsum.photos/id/90/400/300",
    rating: 4.6,
    reviews: 14560,
    address: "云南省丽江市古城区",
    openingHours: "全天开放",
    price: 50,
  },
];

// 根据ID获取景点详情
export const getSpotById = (id) => {
  return mockSpots.find((spot) => spot.id === Number(id));
};

// 根据关键词搜索景点
export const searchSpotsByText = (keyword) => {
  if (!keyword) return [];
  const lowerKeyword = keyword.toLowerCase();
  return mockSpots.filter(
    (spot) =>
      spot.name.toLowerCase().includes(lowerKeyword) ||
      spot.tags.some((tag) => tag.toLowerCase().includes(lowerKeyword)),
  );
};
