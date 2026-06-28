<template>
  <div class="text-recommend">
    <Header title="文本推荐" :showBack="true" />

    <div class="container">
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

      <div class="hot-tags">
        <span class="tag-title">
          <Icon name="hot" :size="16" color="#ff6b6b" /> 热门搜索：
        </span>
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

      <div class="loading-container" v-if="loading">
        <div class="loading-spinner"></div>
        <p>正在搜索景点...</p>
      </div>

      <div class="result-section" v-else-if="searched">
        <div class="ai-panel" v-if="aiAnswer">
          <h3>AI 总结推荐</h3>
          <p>{{ aiAnswer }}</p>
        </div>

        <div
          class="nlp-panel"
          v-if="nlpKeywords.length || nlpIntents.length || nlpSentiment"
        >
          <div class="nlp-row" v-if="nlpKeywords.length">
            <span class="nlp-label">关键词</span>
            <div class="chip-list">
              <span v-for="word in nlpKeywords" :key="word">{{ word }}</span>
            </div>
          </div>
          <div class="nlp-row" v-if="nlpIntents.length">
            <span class="nlp-label">意图</span>
            <div class="chip-list">
              <span v-for="intent in nlpIntents" :key="intent">
                {{ intent }}
              </span>
            </div>
          </div>
          <div class="nlp-row" v-if="nlpSentiment">
            <span class="nlp-label">情感</span>
            <div class="chip-list">
              <span>{{ nlpSentiment }}</span>
            </div>
          </div>
        </div>

        <div v-if="searchResults.length > 0">
          <div class="result-header">
            <h3><Icon name="history" :size="16" /> 推荐景点</h3>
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
                <div class="rating-badge">
                  <Icon name="star" :size="12" color="#ff9800" />
                  {{ item.rating }}
                </div>
              </div>
              <div class="card-info">
                <h3>{{ item.name }}</h3>
                <p class="intro">{{ shortText(item.intro, 60) }}</p>
                <p class="match-reason" v-if="item.matchReason">
                  {{ item.matchReason }}
                </p>
                <div class="tags">
                  <span v-for="tag in item.tags.slice(0, 3)" :key="tag">
                    {{ tag }}
                  </span>
                </div>
                <div class="card-footer">
                  <span class="price">
                    {{ item.price === 0 ? "免费" : "¥" + item.price }}
                  </span>
                  <span class="reviews">{{ item.reviews }}条评论</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="empty-state compact" v-else>
          <div class="empty-icon"><Icon name="search" :size="36" /></div>
          <p>{{ errorMessage || "暂无匹配结果，可尝试更换关键词" }}</p>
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
      </div>

      <div class="recommend-section" v-else>
        <h3>✨ 猜你喜欢</h3>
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
              <p class="intro">{{ shortText(item.intro, 40) }}</p>
              <div class="tags">
                <span v-for="tag in item.tags.slice(0, 2)" :key="tag">
                  {{ tag }}
                </span>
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
  smartRecommend,
  getSearchHistory,
  saveSearchHistory as apiSaveSearchHistory,
  clearSearchHistory as apiClearSearchHistory,
} from "@/api/index.js";
import { useUserStore } from "@/stores/user";

// 只控制搜索历史是否走本地 Mock；推荐接口由 api/index.js 自己决定。
const USE_MOCK_HISTORY = true;

const router = useRouter();
const route = useRoute();
const userStore = useUserStore();

const keyword = ref(route.query.keyword || "");
const searchResults = ref([]);
const total = ref(0);
const loading = ref(false);
const searched = ref(false);
const searchHistoryList = ref([]);
const aiAnswer = ref("");
const nlpKeywords = ref([]);
const nlpIntents = ref([]);
const nlpSentiment = ref("");
const errorMessage = ref("");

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

const recommendSpots = ref([
  {
    id: 1,
    name: "故宫博物院",
    intro: "明清两代皇家宫殿，世界文化遗产。",
    tags: ["历史建筑", "文化遗产"],
    rating: 4.8,
    imageUrl: "https://picsum.photos/id/104/400/300",
    price: 60,
    reviews: 12580,
  },
  {
    id: 2,
    name: "长城",
    intro: "中国古代伟大的军事防御工程，世界七大奇迹之一。",
    tags: ["历史建筑", "世界奇迹"],
    rating: 4.9,
    imageUrl: "https://picsum.photos/id/135/400/300",
    price: 40,
    reviews: 23890,
  },
  {
    id: 3,
    name: "西湖",
    intro: '杭州著名风景名胜，被誉为"人间天堂"。',
    tags: ["自然风光", "湖泊"],
    rating: 4.7,
    imageUrl: "https://picsum.photos/id/96/400/300",
    price: 0,
    reviews: 18920,
  },
  {
    id: 4,
    name: "张家界",
    intro: "世界自然遗产，阿凡达取景地。",
    tags: ["自然风光", "登山"],
    rating: 4.9,
    imageUrl: "https://picsum.photos/id/120/400/300",
    price: 248,
    reviews: 10250,
  },
]);

const suggestTags = ["自然风光", "历史建筑", "博物馆", "海岛", "古城"];

const checkLogin = (actionName = "执行此操作") => {
  if (!userStore.isLoggedIn) {
    alert(`请先登录后再${actionName}`);
    router.push("/login");
    return false;
  }
  return true;
};

const loadSearchHistory = async () => {
  if (!userStore.isLoggedIn) {
    searchHistoryList.value = [];
    return;
  }

  if (USE_MOCK_HISTORY) {
    const history = localStorage.getItem("searchHistory");
    searchHistoryList.value = history ? JSON.parse(history).slice(0, 10) : [];
    return;
  }

  try {
    const res = await getSearchHistory();
    searchHistoryList.value = res.success && res.data ? res.data.slice(0, 10) : [];
  } catch (error) {
    console.error("加载搜索历史失败:", error);
    searchHistoryList.value = [];
  }
};

const saveSearchHistory = async (value) => {
  if (!userStore.isLoggedIn) {
    return;
  }

  if (USE_MOCK_HISTORY) {
    const histories = JSON.parse(localStorage.getItem("searchHistory") || "[]");
    const newHistories = histories.filter((item) => item.keyword !== value);
    newHistories.unshift({ keyword: value, searchedAt: new Date().toISOString() });
    const finalHistories = newHistories.slice(0, 20);
    localStorage.setItem("searchHistory", JSON.stringify(finalHistories));
    searchHistoryList.value = finalHistories.slice(0, 10);
    return;
  }

  try {
    const res = await apiSaveSearchHistory(value);
    if (res.success) {
      await loadSearchHistory();
    }
  } catch (error) {
    console.error("保存搜索历史失败:", error);
  }
};

const clearSearchHistory = async () => {
  if (!checkLogin("清空搜索历史")) {
    return;
  }

  if (USE_MOCK_HISTORY) {
    localStorage.removeItem("searchHistory");
    searchHistoryList.value = [];
    return;
  }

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
};

let debounceTimer = null;
const handleInput = () => {
  if (debounceTimer) clearTimeout(debounceTimer);
};

const shortText = (text = "", maxLength = 60) => {
  const value = String(text || "");
  return value.length > maxLength ? `${value.slice(0, maxLength)}...` : value;
};

const resetSearchState = () => {
  aiAnswer.value = "";
  nlpKeywords.value = [];
  nlpIntents.value = [];
  nlpSentiment.value = "";
  errorMessage.value = "";
};

const handleSearch = async () => {
  const searchKeyword = keyword.value.trim();
  if (!searchKeyword) {
    alert("查询内容不能为空");
    return;
  }

  await saveSearchHistory(searchKeyword);

  loading.value = true;
  searched.value = true;
  resetSearchState();

  try {
    const res = await smartRecommend(searchKeyword);

    if (res.success) {
      const data = res.data || {};
      const analysis = data.nlp_analysis || data.nlpAnalysis || {};
      const results = data.recommendations || data.results || [];

      aiAnswer.value = data.aiAnswer || data.ai_answer || "";
      nlpKeywords.value = Array.isArray(analysis.keywords) ? analysis.keywords : [];
      nlpIntents.value = Array.isArray(analysis.intent) ? analysis.intent : [];
      nlpSentiment.value = analysis.sentiment || "";
      searchResults.value = results;
      total.value = data.total || results.length;
      errorMessage.value = res.message || data.message || "";
    } else {
      searchResults.value = [];
      total.value = 0;
      errorMessage.value = res.message || "搜索失败，请重试";
      alert(errorMessage.value);
    }
  } catch (error) {
    console.error("搜索错误:", error);
    searchResults.value = [];
    total.value = 0;
    errorMessage.value = navigator.onLine
      ? "搜索失败，请稍后重试"
      : "网络连接失败，请检查网络后重试";
    alert(errorMessage.value);
  } finally {
    loading.value = false;
  }
};

const goToDetail = (id) => {
  router.push(`/detail/${id}`);
};

onMounted(() => {
  loadSearchHistory();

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
  display: inline-flex;
  align-items: center;
  gap: 4px;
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

.history-header span:first-child {
  display: inline-flex;
  align-items: center;
  gap: 4px;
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

.ai-panel,
.nlp-panel {
  background: white;
  border-radius: 8px;
  padding: 14px;
  margin-bottom: 14px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.ai-panel h3 {
  font-size: 16px;
  color: #283046;
  margin-bottom: 8px;
}

.ai-panel p {
  font-size: 14px;
  color: #3f4758;
  line-height: 1.7;
}

.nlp-row {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  margin-bottom: 10px;
}

.nlp-row:last-child {
  margin-bottom: 0;
}

.nlp-label {
  flex: 0 0 48px;
  color: #667085;
  font-size: 13px;
  line-height: 24px;
}

.chip-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.chip-list span {
  font-size: 12px;
  color: #245b47;
  background: #eaf6ef;
  padding: 4px 10px;
  border-radius: 8px;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 16px;
}

.result-header h3 {
  display: inline-flex;
  align-items: center;
  gap: 4px;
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
  display: inline-flex;
  align-items: center;
  gap: 2px;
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

.match-reason {
  font-size: 12px;
  color: #245b47;
  background: #f1f8f4;
  border-radius: 8px;
  padding: 6px 8px;
  line-height: 1.4;
  margin-bottom: 8px;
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

.empty-state {
  text-align: center;
  padding: 60px 20px;
  background: white;
  border-radius: 20px;
}

.empty-state.compact {
  border-radius: 8px;
  padding: 44px 20px;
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

.recommend-section h3 {
  font-size: 16px;
  margin-bottom: 16px;
  color: #333;
}
</style>
