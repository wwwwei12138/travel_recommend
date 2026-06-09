<template>
  <div class="home">
    <!-- 顶部导航 -->
    <div class="header">
      <div class="header-top">
        <h1>🏝️ 景点推荐</h1>
        <div class="header-actions">
          <span class="history-icon" @click="goToHistory">📋</span>
        </div>
      </div>
      <p>发现身边的美好风景</p>
    </div>

    <div class="container">
      <!-- 搜索输入框 -->
      <div class="search-box">
        <input
          type="text"
          v-model="keyword"
          placeholder="搜索景点、目的地..."
          @keyup.enter="handleSearch"
        />
        <button @click="handleSearch">🔍 搜索</button>
      </div>

      <!-- 功能入口区域 -->
      <div class="function-grid">
        <div class="function-item" @click="goToImageRec">
          <div class="function-icon camera">📷</div>
          <span>拍照识景</span>
          <span class="function-desc">上传图片识别</span>
        </div>
        <div class="function-item" @click="goToTextRecommend">
          <div class="function-icon search">🔍</div>
          <span>文本推荐</span>
          <span class="function-desc">输入关键词搜索</span>
        </div>
        <div class="function-item" @click="goToHistory">
          <div class="function-icon history">📋</div>
          <span>历史记录</span>
          <span class="function-desc">浏览/搜索/收藏</span>
        </div>
      </div>

      <!-- 热门景点标题 -->
      <div class="section-title">
        <h2>🔥 热门推荐</h2>
        <span class="more" @click="goToTextRecommend">查看更多 →</span>
      </div>

      <!-- 热门景点卡片列表 -->
      <div class="spot-list" v-if="hotSpots.length > 0">
        <div
          class="spot-card"
          v-for="item in hotSpots"
          :key="item.id"
          @click="goToDetail(item.id)"
        >
          <div class="card-image">
            <img
              :src="item.imageUrl"
              :alt="item.name"
              @error="handleImageError"
            />
            <span class="rating">⭐ {{ item.rating }}</span>
          </div>
          <div class="card-info">
            <h3>{{ item.name }}</h3>
            <p class="intro">{{ item.intro.substring(0, 40) }}...</p>
            <div class="tags">
              <span v-for="tag in item.tags.slice(0, 3)" :key="tag">{{
                tag
              }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 加载骨架屏 -->
      <div class="skeleton-list" v-else>
        <div class="skeleton-card" v-for="i in 4" :key="i">
          <div class="skeleton-img"></div>
          <div class="skeleton-info">
            <div class="skeleton-title"></div>
            <div class="skeleton-text"></div>
            <div class="skeleton-tag"></div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRouter } from "vue-router";
import { getHotSpots } from "@/api/index.js";

const router = useRouter();
const keyword = ref("");
const hotSpots = ref([]);

// 图片加载失败兜底
const handleImageError = (event) => {
  event.target.src =
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='400' height='300' viewBox='0 0 400 300'%3E%3Crect width='400' height='300' fill='%23667eea'/%3E%3Ctext x='50%25' y='50%25' text-anchor='middle' dy='.3em' fill='white' font-size='20'%3E🏞️%3C/text%3E%3C/svg%3E";
};

onMounted(async () => {
  try {
    const res = await getHotSpots();
    if (res.success && res.data && res.data.length > 0) {
      hotSpots.value = res.data;
    } else {
      console.log("接口返回数据为空");
    }
  } catch (error) {
    console.error("加载热门景点失败:", error);
  }
});

const handleSearch = () => {
  if (keyword.value.trim()) {
    router.push({ path: "/text-recommend", query: { keyword: keyword.value } });
  }
};

const goToImageRec = () => {
  router.push("/image-recognize");
};

const goToTextRecommend = () => {
  router.push("/text-recommend");
};

const goToHistory = () => {
  router.push("/history");
};

const goToDetail = (id) => {
  router.push(`/detail/${id}`);
};
</script>

<style scoped>
.home {
  min-height: 100vh;
  background: #f5f7fa;
  padding-bottom: 40px;
}

.header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 40px 20px 60px;
  color: white;
  border-radius: 0 0 30px 30px;
}

.header-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-top h1 {
  font-size: 28px;
  margin-bottom: 8px;
}

.header-actions {
  display: flex;
  gap: 16px;
}

.history-icon {
  font-size: 24px;
  cursor: pointer;
  padding: 8px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.2);
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.header p {
  font-size: 14px;
  opacity: 0.9;
}

.container {
  padding: 0 16px;
}

.search-box {
  display: flex;
  gap: 12px;
  margin-top: -30px;
  margin-bottom: 20px;
}

.search-box input {
  flex: 1;
  height: 48px;
  padding: 0 18px;
  border: none;
  border-radius: 24px;
  background: white;
  font-size: 14px;
  outline: none;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.search-box button {
  width: 80px;
  height: 48px;
  border: none;
  border-radius: 24px;
  background: white;
  color: #667eea;
  font-size: 14px;
  font-weight: bold;
  cursor: pointer;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.function-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 24px;
}

.function-item {
  background: white;
  border-radius: 16px;
  padding: 16px 8px;
  text-align: center;
  cursor: pointer;
  transition: transform 0.2s;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.function-item:active {
  transform: scale(0.96);
}

.function-icon {
  font-size: 32px;
  margin-bottom: 8px;
}

.function-item span:nth-child(2) {
  font-size: 14px;
  font-weight: bold;
  display: block;
  color: #333;
}

.function-desc {
  font-size: 10px;
  color: #999;
  margin-top: 4px;
  display: block;
}

.section-title {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 16px;
}

.section-title h2 {
  font-size: 18px;
  color: #333;
}

.section-title .more {
  font-size: 12px;
  color: #999;
  cursor: pointer;
}

.section-title .more:hover {
  color: #667eea;
}

.spot-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.spot-card {
  display: flex;
  background: white;
  border-radius: 16px;
  overflow: hidden;
  cursor: pointer;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
  transition: transform 0.2s;
}

.spot-card:active {
  transform: scale(0.98);
}

.card-image {
  position: relative;
  width: 120px;
  flex-shrink: 0;
}

.card-image img {
  width: 100%;
  height: 120px;
  object-fit: cover;
}

.card-image .rating {
  position: absolute;
  bottom: 8px;
  left: 8px;
  background: rgba(0, 0, 0, 0.6);
  color: #ff9800;
  padding: 2px 6px;
  border-radius: 10px;
  font-size: 11px;
}

.card-info {
  flex: 1;
  padding: 12px;
}

.card-info h3 {
  font-size: 16px;
  margin-bottom: 6px;
  color: #333;
}

.card-info .intro {
  font-size: 12px;
  color: #666;
  margin-bottom: 8px;
  line-height: 1.4;
}

.tags {
  display: flex;
  gap: 8px;
}

.tags span {
  font-size: 10px;
  color: #667eea;
  background: #f0f0ff;
  padding: 2px 8px;
  border-radius: 10px;
}

.skeleton-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.skeleton-card {
  display: flex;
  background: white;
  border-radius: 16px;
  overflow: hidden;
  padding: 12px;
}

.skeleton-img {
  width: 100px;
  height: 100px;
  background: #e0e0e0;
  border-radius: 12px;
  animation: pulse 1.5s infinite;
}

.skeleton-info {
  flex: 1;
  margin-left: 12px;
}

.skeleton-title {
  width: 60%;
  height: 18px;
  background: #e0e0e0;
  border-radius: 4px;
  margin-bottom: 8px;
  animation: pulse 1.5s infinite;
}

.skeleton-text {
  width: 90%;
  height: 12px;
  background: #e0e0e0;
  border-radius: 4px;
  margin-bottom: 8px;
  animation: pulse 1.5s infinite;
}

.skeleton-tag {
  width: 40%;
  height: 16px;
  background: #e0e0e0;
  border-radius: 4px;
  animation: pulse 1.5s infinite;
}

@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}
</style>
