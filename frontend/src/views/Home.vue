<template>
  <div class="home">
    <!-- 顶部导航 -->
    <div class="header">
      <div class="header-top">
        <h1><Icon name="home" :size="28" style="margin-right:6px" />景点推荐</h1>
        <div class="header-actions">
          <span class="header-icon" @click="goToProfile"><Icon name="user" :size="22" /></span>
          <span class="header-icon" @click="goToHistory"><Icon name="history" :size="22" /></span>
        </div>
      </div>
      <p>发现身边的美好风景</p>
    </div>

    <div class="container">
      <!-- AI 问答搜索栏 -->
      <div class="search-box ai-search-box">
        <div class="ai-search-icon"></div>
        <button class="ocr-btn" @click="$refs.ocrInput.click()" :disabled="ocrLoading" title="OCR">📷</button>
        <input type="file" ref="ocrInput" accept="image/*" style="display:none" @change="onOcrImage" />
        <input
          type="text"
          v-model="keyword"
          placeholder="试试问AI：推荐适合拍照的景点、周边美食..."
          @keyup.enter="handleSearch"
          class="ai-input"
        />
        <button @click="handleSearch" class="ai-search-btn" :disabled="isLoading">
          <span class="btn-text">{{ isLoading ? '思考中...' : 'AI 问答' }}</span>
          <span class="btn-icon">✨</span>
        </button>
      </div>

      <!-- OCR 识别结果 -->
      <div class="ai-result" v-if="showOcrResult && ocrReply">
        <div class="ai-result-header">
          <span class="ai-avatar">📷</span>
          <span class="ai-name">图片识别</span>
          <button class="close-btn" @click="showOcrResult = false"><Icon name="close" :size="12" /></button>
        </div>
        <div class="ai-reply" v-html="ocrReplyHtml"></div>
      </div>

      <!-- AI 问答结果 -->
      <div class="ai-result" v-if="showAIResult">
        <div class="ai-result-header">
          <span class="ai-avatar"><Icon name="ai" :size="32" /></span>
          <span class="ai-name">旅小宝</span>
          <button class="close-btn" @click="showAIResult = false"><Icon name="close" :size="12" /></button>
        </div>
        <div class="ai-reply" v-html="aiReplyHtml"></div>
        <div class="ai-spots" v-if="aiSpots.length > 0">
          <div class="ai-spot-item" v-for="spot in aiSpots" :key="spot.id" @click="goToDetail(spot.id)">
            <span class="spot-name">{{ spot.name }}</span>
            <span class="spot-arrow"><Icon name="arrow_right" :size="16" color="#667eea" /></span>
          </div>
        </div>
      </div>

      <!-- 功能入口区域 -->
      <div class="function-grid">
        <div class="function-item" @click="goToImageRec">
          <div class="function-icon"><Icon name="camera" :size="32" /></div>
          <span>拍照识景</span>
          <span class="function-desc">上传图片识别</span>
        </div>
        <div class="function-item" @click="goToTextRecommend">
          <div class="function-icon"><Icon name="search" :size="32" /></div>
          <span>文本推荐</span>
          <span class="function-desc">输入关键词搜索</span>
        </div>
        <div class="function-item" @click="goToHistory">
          <div class="function-icon"><Icon name="history" :size="32" /></div>
          <span>历史记录</span>
          <span class="function-desc">浏览/搜索/收藏</span>
        </div>
      </div>

      <!-- 热门景点标题 -->
      <div class="section-title">
        <h2><Icon name="hot" :size="22" color="#ff6b6b" /> 热门推荐</h2>
        <span class="more" @click="goToTextRecommend">查看更多 <Icon name="arrow_right" :size="14" /></span>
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
              :src="item.imageUrl || item.image_url"
              :alt="item.name"
              @error="handleImageError"
            />
            <span class="rating"><Icon name="star" :size="12" color="#ff9800" /> {{ item.rating || 0 }}</span>
          </div>
          <div class="card-info">
            <h3>{{ item.name }}</h3>
            <p class="intro">
              {{ (item.intro || item.description || "").substring(0, 40) }}...
            </p>
            <div class="tags">
              <span v-for="tag in (item.tags || []).slice(0, 3)" :key="tag">{{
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
import { ref, computed, onMounted } from "vue";
import { useRouter } from "vue-router";
import { getHotSpots, aiChat } from "@/api/index.js";
import { useUserStore } from "@/stores/user";

const router = useRouter();
const userStore = useUserStore();
const keyword = ref(""); const ocrLoading = ref(false);
const hotSpots = ref([]);

// OCR 状态（独立于AI问答）
const ocrReply = ref("");
const showOcrResult = ref(false);

// AI 问答状态
const isLoading = ref(false);
const aiReply = ref("");
const aiSpots = ref([]);
const showAIResult = ref(false);

// 将 Markdown 风格文本转为 HTML（简单处理）
const aiReplyHtml = computed(() => {
  if (!aiReply.value) return "";
  return aiReply.value
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/\n/g, "<br>");
});

// OCR 结果也支持 Markdown 转 HTML
const ocrReplyHtml = computed(() => {
  if (!ocrReply.value) return "";
  return ocrReply.value
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/\n/g, "<br>");
});

// ==================== OCR 图片识别 ====================

const onOcrImage = async (e) => {
  const file = e.target.files[0]
  if (!file) return
  ocrLoading.value = true
  showOcrResult.value = false
  ocrReply.value = ""
  const formData = new FormData()
  formData.append("image", file)
  try {
    const r = await fetch("/api/v1/ocr", { method: "POST", body: formData })
    const d = await r.json()
    if (d.code === 200 && d.data && d.data.reply) {
      ocrReply.value = d.data.reply
      showOcrResult.value = true
    } else {
      ocrReply.value = d.data?.reply || "识别失败，请重试"
      showOcrResult.value = true
    }
  } catch (err) {
    ocrReply.value = "OCR识别失败: " + err.message
    showOcrResult.value = true
  } finally {
    ocrLoading.value = false
    e.target.value = ""
  }
}
const checkLogin = (actionName = "执行此操作") => {
  if (!userStore.isLoggedIn) {
    alert(`请先登录后再${actionName}`);
    router.push("/login");
    return false;
  }
  return true;
};

// 图片加载失败兜底
const handleImageError = (event) => {
  event.target.src =
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='400' height='300' viewBox='0 0 400 300'%3E%3Crect width='400' height='300' fill='%23667eea'/%3E%3Ctext x='50%25' y='50%25' text-anchor='middle' dy='.3em' fill='white' font-size='20'%3E🏞️%3C/text%3E%3C/svg%3E";
};

onMounted(async () => {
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
    hotSpots.value = spotsData;
    console.log("热门景点加载成功:", spotsData.length, "条");
  } catch (error) {
    console.error("加载热门景点失败:", error);
  }
});

// ==================== AI 智能问答 ====================
const handleSearch = async () => {
  const query = keyword.value.trim();
  if (!query) {
    alert("请输入您的问题");
    return;
  }

  isLoading.value = true;
  aiReply.value = "";
  aiSpots.value = [];
  showAIResult.value = false;

  try {
    const response = await aiChat(query);

    if (response.code === 200) {
      const data = response.data || {};
      aiReply.value = data.reply || "抱歉，我没有找到相关信息";
      if (data.spots && Array.isArray(data.spots)) {
        aiSpots.value = data.spots;
      }
      showAIResult.value = true;
    } else {
      aiReply.value = response.message || "AI 服务暂时不可用，请稍后再试";
      showAIResult.value = true;
    }
  } catch (error) {
    console.error("AI 问答请求失败:", error);
    aiReply.value = "网络连接失败，请检查网络后重试";
    showAIResult.value = true;
  } finally {
    isLoading.value = false;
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

const goToProfile = () => {
  if (!checkLogin("查看个人中心")) {
    return;
  }
  router.push("/profile");
};
</script>

<style scoped>
/* ==================== 基础样式 ==================== */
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

.header-icon {
  cursor: pointer;
  padding: 8px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.2);
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background 0.2s;
}

.header-icon:hover {
  background: rgba(255, 255, 255, 0.35);
}

.header p {
  font-size: 14px;
  opacity: 0.9;
}

.container {
  padding: 0 16px;
}

/* ==================== AI 问答搜索栏样式 ==================== */
.search-box {
  display: flex;
  gap: 12px;
  margin-top: -30px;
  margin-bottom: 20px;
}

.ai-search-box {
  background: white;
  border-radius: 28px;
  padding: 4px 4px 4px 16px;
  box-shadow: 0 4px 16px rgba(102, 126, 234, 0.25);
  border: 2px solid rgba(102, 126, 234, 0.15);
  transition: all 0.3s ease;
  align-items: center;
  width: 100%;
}

.ai-search-box:focus-within {
  border-color: #667eea;
  box-shadow: 0 4px 24px rgba(102, 126, 234, 0.35);
}

.ai-search-icon {
  display: flex;
  align-items: center;
  margin-right: 4px;
  flex-shrink: 0;
}

.ai-input {
  flex: 1;
  height: 48px;
  padding: 0 12px;
  border: none;
  background: transparent;
  font-size: 15px;
  outline: none;
  color: #333;
}

.ai-input::placeholder {
  color: #aaa;
  font-size: 14px;
}

.ai-search-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  height: 48px;
  padding: 0 22px;
  border: none;
  border-radius: 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s ease;
  white-space: nowrap;
  flex-shrink: 0;
}

.ai-search-btn:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.ai-search-btn:hover:not(:disabled) {
  transform: scale(1.02);
  box-shadow: 0 4px 16px rgba(102, 126, 234, 0.4);
}

.ai-search-btn:active:not(:disabled) {
  transform: scale(0.96);
}

.btn-icon {
  font-size: 16px;
}

/* ==================== AI 问答结果样式 ==================== */
.ai-result {
  background: white;
  border-radius: 16px;
  padding: 16px;
  margin-bottom: 16px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(-8px); }
  to { opacity: 1; transform: translateY(0); }
}

.ai-result-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.ai-avatar {
  font-size: 28px;
}

.ai-name {
  font-size: 15px;
  font-weight: bold;
  color: #667eea;
  flex: 1;
}

/* 关闭按钮 */
.close-btn {
  width: 24px; height: 24px; border: none; border-radius: 50%;
  background: #f0f0f0; color: #999; font-size: 12px;
  cursor: pointer; display: flex; align-items: center;
  justify-content: center; transition: all 0.2s;
  flex-shrink: 0;
}
.close-btn:hover { background: #ff4d4f; color: #fff; }

.ai-reply {
  font-size: 14px;
  color: #333;
  line-height: 1.7;
  white-space: pre-wrap;
}

.ai-reply :deep(strong) {
  color: #667eea;
}

.ai-spots {
  margin-top: 12px;
  border-top: 1px solid #eee;
  padding-top: 10px;
}

.ai-spot-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 12px;
  background: #f5f7fa;
  border-radius: 10px;
  margin-bottom: 6px;
  cursor: pointer;
  transition: background 0.2s;
}

.ai-spot-item:hover {
  background: #eef0ff;
}

.spot-name {
  font-size: 14px;
  font-weight: 600;
  color: #333;
}

.spot-arrow {
  color: #667eea;
  font-size: 16px;
}

/* ==================== 功能入口样式 ==================== */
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

/* ==================== 热门景点样式 ==================== */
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

/* ==================== 骨架屏样式 ==================== */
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
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

/* ==================== 移动端适配 ==================== */

.ocr-btn {
  display:inline-flex; align-items:center; justify-content:center;
  width:36px; height:36px; border:none; border-radius:50%;
  background:transparent; cursor:pointer; font-size:18px;
  flex-shrink:0; transition:all 0.2s; margin-right:2px;
}
.ocr-btn:hover { background:rgba(102,126,234,0.1); transform:scale(1.1); }
.ocr-btn:disabled { opacity:0.5; cursor:not-allowed; transform:none; }
.ocr-btn:active:not(:disabled) { transform:scale(0.9); }
@media (max-width: 480px) {
  .ai-search-box {
    padding: 4px 4px 4px 12px;
  }

  .ai-input {
    font-size: 14px;
    height: 44px;
  }

  .ai-search-btn {
    padding: 0 16px;
    height: 44px;
    font-size: 13px;
  }

  .btn-text {
    display: none;
  }

  .btn-icon {
    font-size: 20px;
  }
}
</style>