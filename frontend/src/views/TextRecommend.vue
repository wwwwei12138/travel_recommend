<template>
  <div class="text-recommend">
    <!-- 顶部导航 -->
    <Header title="文本推荐" :showBack="true" />

    <div class="container">
      <!-- ==================== 搜索输入框 ==================== -->
      <div class="search-box">
        <input
          type="text"
          v-model="keyword"
          placeholder="输入景点名称或关键词，如：故宫、长城、自然风光..."
          @keyup.enter="handleSearch"
          @input="handleInput"
        />
        <button @click="handleSearch" :disabled="loading || !keyword.trim()">
          {{ loading ? "搜索中..." : "搜索" }}
        </button>
      </div>

      <!-- ==================== 热门搜索标签 ==================== -->
      <div class="hot-tags">
        <span class="tag-title"><Icon name="hot" :size="16" color="#ff6b6b" /> 热门搜索：</span>
        <span
          class="tag"
          v-for="tag in hotTags"
          :key="tag"
          @click="
            keyword = tag;
            handleSearch();
          "
        >
          {{ tag }}
        </span>
      </div>

      <!-- ==================== 搜索历史 ==================== -->
      <div
        class="search-history"
        v-if="searchHistoryList.length > 0 && !searched"
      >
        <div class="history-header">
          <span><Icon name="history" :size="16" /> 最近搜索</span>
          <span class="clear-history" @click="clearSearchHistory">清空</span>
        </div>
        <div class="history-list">
          <span
            class="history-item"
            v-for="(item, index) in searchHistoryList"
            :key="index"
            @click="
              keyword = item.keyword;
              handleSearch();
            "
          >
            {{ item.keyword }}
          </span>
        </div>
      </div>

      <!-- ==================== 加载状态 ==================== -->
      <div class="loading-container" v-if="loading">
        <div class="loading-spinner"></div>
        <p>正在搜索景点...</p>
      </div>

      <!-- ==================== 搜索结果列表 ==================== -->
      <div class="result-section" v-else-if="searchResults.length > 0">
        <div class="result-header">
          <h3><Icon name="history" :size="16" /> 搜索结果</h3>
          <span>共找到 {{ total }} 个相关景点</span>
        </div>
      <div class="spot-list">
          <div
            class="spot-card"
            v-for="item in searchResults"
            :key="item.id"
            @click="goToDetail(item.id)"
          >
            <div class="card-image">
              <img :src="item.imageUrl" :alt="item.name" loading="lazy" />
              <div class="rating-badge"><Icon name="star" :size="12" color="#ff9800" /> {{ item.rating }}</div>
            </div>
            <div class="card-info">
              <h3>{{ item.name }}</h3>
              <p class="intro">{{ item.intro.substring(0, 60) }}...</p>
              <div class="tags">
                <span v-for="tag in item.tags.slice(0, 3)" :key="tag">{{
                  tag
                }}</span>
              </div>
              <!-- 匹配度和推荐理由 -->
              <div class="match-info">
                <span class="match-score" v-if="item.match_score !== undefined">
                  <span class="score-bar" :style="scoreBarStyle(item.match_score)"></span>
                  <span class="score-text">{{ Math.round(item.match_score * 100) }}% 匹配</span>
                </span>
              </div>
              <p class="match-reason" v-if="item.match_reason"><Icon name="lightbulb" :size="14" color="#667eea" /> {{ item.match_reason }}</p>
              <div class="card-footer">
                <span class="price">{{
                  item.price === 0 ? "免费" : "¥" + item.price
                }}</span>
                <span class="reviews">{{ item.reviews }}条评论</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- ==================== 无数据缺省页面 ==================== -->
      <div
        class="empty-state"
        v-else-if="searched && searchResults.length === 0"
      >
        <div class="empty-icon"><Icon name="search" :size="36" /></div>
        <p>未找到相关景点</p>
        <p class="hint">试试其他关键词吧~ 如：故宫、长城、西湖</p>
        <div class="suggest-tags">
          <span
            class="suggest-tag"
            v-for="tag in suggestTags"
            :key="tag"
            @click="
              keyword = tag;
              handleSearch();
            "
          >
            {{ tag }}
          </span>
        </div>
      </div>

      <!-- ==================== 初始推荐 ==================== -->
      <div class="recommend-section" v-else>
        <h3><Icon name="sparkle" :size="18" color="#ff6b6b" /> 猜你喜欢</h3>
        <div class="spot-list">
          <div
            class="spot-card"
            v-for="item in recommendSpots"
            :key="item.id"
            @click="goToDetail(item.id)"
          >
            <div class="card-image">
              <img :src="item.imageUrl" :alt="item.name" loading="lazy" />
            </div>
            <div class="card-info">
              <h3>{{ item.name }}</h3>
              <p class="intro">{{ item.intro.substring(0, 40) }}...</p>
              <div class="tags">
                <span v-for="tag in item.tags.slice(0, 2)" :key="tag">{{
                  tag
                }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue";
import { useRouter, useRoute } from "vue-router";
import Header from "@/components/Header.vue";
import {
  recByText,
  getHotSpots,
  getSearchHistory,
  saveSearchHistory as apiSaveSearchHistory,
  clearSearchHistory as apiClearSearchHistory,
} from "@/api/index.js";
import { useUserStore } from "@/stores/user";

// ==================== 接口配置（从 api/index.js 同步） ====================
// 注意：USE_MOCK 的值需要与 api/index.js 中的保持一致
// 当前 api/index.js 中 USE_MOCK = false，调用真实后端接口
const USE_MOCK = false;

const router = useRouter();
const route = useRoute();
const userStore = useUserStore();

// ==================== 响应式数据 ====================
const keyword = ref(route.query.keyword || ""); // 搜索关键词
const searchResults = ref([]); // 搜索结果
const total = ref(0); // 结果总数
const loading = ref(false); // 加载状态
const searched = ref(false); // 是否已搜索过
const searchHistoryList = ref([]); // 搜索历史

// 热门搜索标签
const hotTags = [
  "故宫",
  "长城",
  "西湖",
  "张家界",
  "丽江古城",
  "鼓浪屿",
  "兵马俑",
  "外滩",
];

const recommendSpots = ref([]);

// 建议标签（搜索无结果时显示）
const suggestTags = ["自然风光", "历史建筑", "博物馆", "海岛", "古城"];

// ==================== 登录检查方法 ====================
const checkLogin = (actionName = "执行此操作") => {
  if (!userStore.isLoggedIn) {
    alert(`请先登录后再${actionName}`);
    router.push("/login");
    return false;
  }
  return true;
};

// ==================== 搜索历史管理（根据 USE_MOCK 切换） ====================
const loadSearchHistory = async () => {
  // 未登录用户不加载搜索历史
  if (!userStore.isLoggedIn) {
    searchHistoryList.value = [];
    return;
  }

  if (USE_MOCK) {
    // Mock 模式：从 localStorage 读取
    const history = localStorage.getItem("searchHistory");
    if (history) {
      searchHistoryList.value = JSON.parse(history).slice(0, 10);
    }
  } else {
    // 真实接口模式：调用后端 API
    try {
      const res = await getSearchHistory();
      if (res.success && res.data) {
        searchHistoryList.value = res.data.slice(0, 10);
      } else {
        searchHistoryList.value = [];
      }
    } catch (error) {
      console.error("加载搜索历史失败:", error);
      searchHistoryList.value = [];
    }
  }
};

const saveSearchHistory = async (keyword) => {
  // 未登录用户不保存搜索历史
  if (!userStore.isLoggedIn) {
    return;
  }

  if (USE_MOCK) {
    // Mock 模式：保存到 localStorage
    const histories = JSON.parse(localStorage.getItem("searchHistory") || "[]");
    // 去重（删除相同关键词的旧记录）
    const newHistories = histories.filter((item) => item.keyword !== keyword);
    // 将新搜索记录添加到最前面
    newHistories.unshift({ keyword, searchedAt: new Date().toISOString() });
    // 只保留最近 20 条
    const finalHistories = newHistories.slice(0, 20);
    localStorage.setItem("searchHistory", JSON.stringify(finalHistories));
    searchHistoryList.value = finalHistories.slice(0, 10);
  } else {
    // 真实接口模式：调用后端 API
    try {
      const res = await apiSaveSearchHistory(keyword);
      if (res.success) {
        // 重新加载搜索历史
        await loadSearchHistory();
      }
    } catch (error) {
      console.error("保存搜索历史失败:", error);
    }
  }
};

const clearSearchHistory = async () => {
  // 未登录用户不能清空
  if (!checkLogin("清空搜索历史")) {
    return;
  }

  if (USE_MOCK) {
    // Mock 模式：从 localStorage 清空
    localStorage.removeItem("searchHistory");
    searchHistoryList.value = [];
  } else {
    // 真实接口模式：调用后端 API
    try {
      const res = await apiClearSearchHistory();
      if (res.success) {
        searchHistoryList.value = [];
      } else {
        alert(res.message || "清空失败");
      }
    } catch (error) {
      console.error("清空搜索历史失败:", error);
      alert("清空失败，请重试");
    }
  }
};

// ==================== 输入防抖 ====================
let debounceTimer = null;
const handleInput = () => {
  if (debounceTimer) clearTimeout(debounceTimer);
  // 输入时不自动搜索，只清空搜索结果（可选）
};

// ==================== 核心搜索功能 ====================
const handleSearch = async () => {
  const searchKeyword = keyword.value.trim();
  if (!searchKeyword) {
    alert("请输入搜索关键词");
    return;
  }

  // 保存搜索历史（仅登录用户）
  await saveSearchHistory(searchKeyword);

  loading.value = true;
  searched.value = true;

  try {
    // recByText 接口内部已根据 USE_MOCK 自动切换 Mock/真实接口
    const res = await recByText(searchKeyword);

    if (res.success) {
      if (res.data.results && res.data.results.length > 0) {
        searchResults.value = res.data.results;
        total.value = res.data.total || res.data.results.length;
      } else {
        searchResults.value = [];
        total.value = 0;
      }
    } else {
      searchResults.value = [];
      total.value = 0;
      alert(res.message || "搜索失败，请重试");
    }
  } catch (error) {
    console.error("搜索错误:", error);
    searchResults.value = [];
    total.value = 0;

    // 错误处理
    if (!navigator.onLine) {
      alert("网络连接失败，请检查网络后重试");
    } else {
      alert("搜索失败，请稍后重试");
    }
  } finally {
    loading.value = false;
  }
};

  // ==================== 匹配度进度条样式 ====================
  const scoreBarStyle = (score) => {
    const pct = Math.round(score * 100);
    let color = "#e74c3c";
    if (pct >= 80) color = "#27ae60";
    else if (pct >= 60) color = "#2ecc71";
    else if (pct >= 40) color = "#f39c12";
    else if (pct >= 20) color = "#e67e22";
    return { width: pct + "%", background: color };
  };

  // ==================== 跳转到详情页 ====================
  const goToDetail = (id) => {
    router.push(`/detail/${id}`);
  };

// ==================== 加载初始推荐（猜你喜欢-随机5个） ====================
const loadRecommendSpots = async () => {
  try {
    const res = await getHotSpots();
    let spotsData = [];
    if (res.success || res.code === 200) {
      if (res.data && res.data.items) {
        spotsData = res.data.items;
      } else if (Array.isArray(res.data)) {
        spotsData = res.data;
      } else if (res.data && Array.isArray(res.data.results)) {
        spotsData = res.data.results;
      } else if (res.data && Array.isArray(res.data.recommendations)) {
        spotsData = res.data.recommendations;
      }
    }
    // 随机打乱并只取前5个
    const shuffled = [...spotsData].sort(() => Math.random() - 0.5);
    recommendSpots.value = shuffled.slice(0, 5);
  } catch (error) {
    console.error("加载推荐景点失败:", error);
  }
};

// ==================== 初始化加载 ====================
onMounted(() => {
  loadSearchHistory();
  loadRecommendSpots();

  // 如果 URL 带有搜索参数，自动执行搜索
  if (route.query.keyword) {
    keyword.value = route.query.keyword;
    handleSearch();
  }
});
</script>

<style scoped>
.text-recommend {
  min-height: 100vh;
  background: #f5f7fa;
  padding-bottom: 40px;
}

.container {
  padding: 16px;
}

/* ==================== 搜索框 ==================== */
.search-box {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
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
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
  transition: box-shadow 0.2s;
}

.search-box input:focus {
  box-shadow: 0 2px 12px rgba(102, 126, 234, 0.3);
}

.search-box button {
  width: 88px;
  height: 48px;
  border: none;
  border-radius: 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  font-size: 14px;
  font-weight: bold;
  cursor: pointer;
  transition: opacity 0.2s;
}

.search-box button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* ==================== 热门标签 ==================== */
.hot-tags {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 20px;
  padding: 12px 0;
  border-bottom: 1px solid #eee;
}

.tag-title {
  font-size: 13px;
  color: #999;
}

.tag {
  font-size: 13px;
  color: #667eea;
  background: #f0f0ff;
  padding: 6px 14px;
  border-radius: 20px;
  cursor: pointer;
  transition: all 0.2s;
}

.tag:hover {
  background: #667eea;
  color: white;
}

/* ==================== 搜索历史 ==================== */
.search-history {
  background: white;
  border-radius: 16px;
  padding: 16px;
  margin-bottom: 20px;
}

.history-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  font-size: 14px;
  color: #666;
}

.clear-history {
  font-size: 12px;
  color: #e91e63;
  cursor: pointer;
}

.history-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.history-item {
  font-size: 13px;
  color: #333;
  background: #f5f5f5;
  padding: 6px 14px;
  border-radius: 20px;
  cursor: pointer;
  transition: background 0.2s;
}

.history-item:hover {
  background: #e0e0e0;
}

/* ==================== 加载状态 ==================== */
.loading-container {
  text-align: center;
  padding: 80px 20px;
  background: white;
  border-radius: 16px;
}

.loading-spinner {
  width: 40px;
  height: 40px;
  margin: 0 auto 16px;
  border: 3px solid #f0f0ff;
  border-top-color: #667eea;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

/* ==================== 搜索结果 ==================== */
.result-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 16px;
}

.result-header h3 {
  font-size: 16px;
  color: #333;
}

.result-header span {
  font-size: 12px;
  color: #999;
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
  transition:
    transform 0.2s,
    box-shadow 0.2s;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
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

.rating-badge {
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

.intro {
  font-size: 12px;
  color: #666;
  margin-bottom: 8px;
  line-height: 1.4;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 8px;
}

.tags span {
  font-size: 10px;
  color: #667eea;
  background: #f0f0ff;
  padding: 2px 8px;
  border-radius: 10px;
}

/* 匹配度和推荐理由样式 */
.match-info {
  margin-bottom: 6px;
}
.match-score {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  width: 100%;
}
.score-bar {
  height: 6px;
  border-radius: 3px;
  transition: width 0.5s ease;
  display: inline-block;
  max-width: 80px;
}
.score-text {
  font-size: 11px;
  font-weight: bold;
  color: #666;
  white-space: nowrap;
}
.match-reason {
  font-size: 11px;
  color: #667eea;
  margin: 4px 0 8px;
  line-height: 1.4;
}

.card-footer {
  display: flex;
  gap: 12px;
  font-size: 12px;
}

.price {
  color: #e91e63;
  font-weight: bold;
}

.reviews {
  color: #999;
}

/* ==================== 无数据缺省页面 ==================== */
.empty-state {
  text-align: center;
  padding: 60px 20px;
  background: white;
  border-radius: 20px;
}

.empty-icon {
  font-size: 64px;
  margin-bottom: 16px;
}

.empty-state p {
  color: #666;
  margin: 8px 0;
}

.hint {
  font-size: 12px;
  color: #999;
}

.suggest-tags {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
  margin-top: 20px;
}

.suggest-tag {
  font-size: 13px;
  color: #667eea;
  background: #f0f0ff;
  padding: 8px 16px;
  border-radius: 25px;
  cursor: pointer;
  transition: all 0.2s;
}

.suggest-tag:hover {
  background: #667eea;
  color: white;
}

/* ==================== 初始推荐 ==================== */
.recommend-section h3 {
  font-size: 16px;
  margin-bottom: 16px;
  color: #333;
}
</style>
