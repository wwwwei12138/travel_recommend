<template>
  <div class="history">
    <!-- 顶部导航 -->
    <div class="header">
      <div class="back-btn" @click="goBack">← 返回</div>
      <h2>历史记录</h2>
      <div class="clear-btn" @click="showClearConfirm" v-if="hasAnyData">
        清空
      </div>
    </div>

    <div class="container">
      <!-- Tab 切换 -->
      <div class="tabs">
        <div
          class="tab"
          :class="{ active: activeTab === 'view' }"
          @click="switchTab('view')"
        >
          👁️ 浏览记录
          <span class="count" v-if="viewHistory.length">{{
            viewHistory.length
          }}</span>
        </div>
        <div
          class="tab"
          :class="{ active: activeTab === 'search' }"
          @click="switchTab('search')"
        >
          🔍 搜索记录
          <span class="count" v-if="searchHistory.length">{{
            searchHistory.length
          }}</span>
        </div>
        <div
          class="tab"
          :class="{ active: activeTab === 'image' }"
          @click="switchTab('image')"
        >
          📷 图片识别记录
          <span class="count" v-if="imageHistory.length">{{
            imageHistory.length
          }}</span>
        </div>
        <div
          class="tab"
          :class="{ active: activeTab === 'collect' }"
          @click="switchTab('collect')"
        >
          ❤️ 我的收藏
          <span class="count" v-if="collectHistory.length">{{
            collectHistory.length
          }}</span>
        </div>
      </div>

      <!-- ==================== 浏览记录 ==================== -->
      <div class="history-list" v-if="activeTab === 'view'">
        <div v-if="viewHistory.length > 0">
          <div
            class="history-item"
            v-for="(item, index) in viewHistory"
            :key="item.id + index"
            @click="goToDetail(item.id)"
          >
            <img :src="item.imageUrl" :alt="item.name" />
            <div class="item-info">
              <h3>{{ item.name }}</h3>
              <div class="rating">⭐ {{ item.rating }}</div>
              <div class="time">{{ formatTime(item.viewedAt) }}</div>
            </div>
            <div class="delete-btn" @click.stop="deleteViewItem(index)">🗑️</div>
          </div>
        </div>
        <div class="empty-state" v-else>
          <div class="empty-icon">👁️</div>
          <p>暂无浏览记录</p>
          <button class="go-btn" @click="goToHome">去首页逛逛</button>
        </div>
      </div>

      <!-- ==================== 搜索记录 ==================== -->
      <div class="history-list" v-if="activeTab === 'search'">
        <div v-if="searchHistory.length > 0">
          <div
            class="history-item search-item"
            v-for="(item, index) in searchHistory"
            :key="index"
          >
            <div class="search-icon">🔍</div>
            <div class="item-info">
              <h3>{{ item.keyword }}</h3>
              <div class="time">{{ formatTime(item.searchedAt) }}</div>
            </div>
            <div class="search-again" @click.stop="searchAgain(item.keyword)">
              重新搜索
            </div>
            <div class="delete-btn" @click.stop="deleteSearchItem(index)">
              🗑️
            </div>
          </div>
        </div>
        <div class="empty-state" v-else>
          <div class="empty-icon">🔍</div>
          <p>暂无搜索记录</p>
          <button class="go-btn" @click="goToTextRecommend">去搜索</button>
        </div>
      </div>

      <!-- ==================== 图片识别记录 ==================== -->
      <div class="history-list" v-if="activeTab === 'image'">
        <div v-if="imageHistory.length > 0">
          <div
            class="history-item image-item"
            v-for="(item, index) in imageHistory"
            :key="index"
            @click="goToDetail(item.resultId)"
          >
            <img :src="item.previewImage" alt="识别图片" />
            <div class="item-info">
              <h3>{{ item.spotName || "识别结果" }}</h3>
              <div class="confidence">
                匹配度：{{ (item.confidence * 100).toFixed(0) }}%
              </div>
              <div class="time">{{ formatTime(item.recognizedAt) }}</div>
            </div>
            <div class="delete-btn" @click.stop="deleteImageItem(index)">
              🗑️
            </div>
          </div>
        </div>
        <div class="empty-state" v-else>
          <div class="empty-icon">📷</div>
          <p>暂无图片识别记录</p>
          <button class="go-btn" @click="goToImageRecognize">去拍照识景</button>
        </div>
      </div>

      <!-- ==================== 我的收藏 ==================== -->
      <div class="history-list" v-if="activeTab === 'collect'">
        <div v-if="collectHistory.length > 0">
          <div
            class="history-item"
            v-for="item in collectHistory"
            :key="item.id"
            @click="goToDetail(item.id)"
          >
            <img :src="item.imageUrl" :alt="item.name" />
            <div class="item-info">
              <h3>{{ item.name }}</h3>
              <div class="rating">⭐ {{ item.rating }}</div>
              <div class="time">{{ formatTime(item.collectedAt) }}</div>
            </div>
            <div class="delete-btn" @click.stop="deleteCollectItem(item.id)">
              🗑️
            </div>
          </div>
        </div>
        <div class="empty-state" v-else>
          <div class="empty-icon">❤️</div>
          <p>暂无收藏</p>
          <p class="hint">在景点详情页点击❤️收藏你喜欢的景点</p>
        </div>
      </div>
    </div>

    <!-- 清空确认弹窗 -->
    <div class="modal" v-if="showModal" @click.self="showModal = false">
      <div class="modal-content">
        <div class="modal-title">清空确认</div>
        <div class="modal-body">
          {{ getClearMessage() }}
        </div>
        <div class="modal-buttons">
          <button class="cancel-btn" @click="showModal = false">取消</button>
          <button class="confirm-btn" @click="confirmClear">清空</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { useRouter } from "vue-router";

const router = useRouter();
const activeTab = ref("view");
const showModal = ref(false);

// ==================== 数据 ====================
const viewHistory = ref([]); // 浏览记录
const searchHistory = ref([]); // 搜索记录
const imageHistory = ref([]); // 图片识别记录
const collectHistory = ref([]); // 收藏记录

// 是否有数据
const hasAnyData = computed(() => {
  if (activeTab.value === "view") return viewHistory.value.length > 0;
  if (activeTab.value === "search") return searchHistory.value.length > 0;
  if (activeTab.value === "image") return imageHistory.value.length > 0;
  return collectHistory.value.length > 0;
});

// ==================== 加载数据 ====================
const loadViewHistory = () => {
  const data = localStorage.getItem("viewHistory");
  viewHistory.value = data ? JSON.parse(data) : [];
};

const loadSearchHistory = () => {
  const data = localStorage.getItem("searchHistory");
  searchHistory.value = data ? JSON.parse(data) : [];
};

const loadImageHistory = () => {
  const data = localStorage.getItem("imageHistory");
  imageHistory.value = data ? JSON.parse(data) : [];
};

const loadCollectHistory = () => {
  const data = localStorage.getItem("collectedSpots");
  collectHistory.value = data ? JSON.parse(data) : [];
};

const loadAllData = () => {
  loadViewHistory();
  loadSearchHistory();
  loadImageHistory();
  loadCollectHistory();
};

// ==================== 删除单项 ====================
const deleteViewItem = (index) => {
  viewHistory.value.splice(index, 1);
  localStorage.setItem("viewHistory", JSON.stringify(viewHistory.value));
};

const deleteSearchItem = (index) => {
  searchHistory.value.splice(index, 1);
  localStorage.setItem("searchHistory", JSON.stringify(searchHistory.value));
};

const deleteImageItem = (index) => {
  imageHistory.value.splice(index, 1);
  localStorage.setItem("imageHistory", JSON.stringify(imageHistory.value));
};

const deleteCollectItem = (id) => {
  collectHistory.value = collectHistory.value.filter((item) => item.id !== id);
  localStorage.setItem("collectedSpots", JSON.stringify(collectHistory.value));
};

// ==================== 清空功能 ====================
const getClearMessage = () => {
  if (activeTab.value === "view") return "确定要清空所有浏览记录吗？";
  if (activeTab.value === "search") return "确定要清空所有搜索记录吗？";
  if (activeTab.value === "image") return "确定要清空所有图片识别记录吗？";
  return "确定要清空所有收藏吗？";
};

const showClearConfirm = () => {
  showModal.value = true;
};

const confirmClear = () => {
  if (activeTab.value === "view") {
    localStorage.removeItem("viewHistory");
    viewHistory.value = [];
  } else if (activeTab.value === "search") {
    localStorage.removeItem("searchHistory");
    searchHistory.value = [];
  } else if (activeTab.value === "image") {
    localStorage.removeItem("imageHistory");
    imageHistory.value = [];
  } else {
    localStorage.removeItem("collectedSpots");
    collectHistory.value = [];
  }
  showModal.value = false;
};

// ==================== 跳转功能 ====================
const switchTab = (tab) => {
  activeTab.value = tab;
  loadAllData();
};

const goBack = () => {
  router.back();
};

const goToHome = () => {
  router.push("/");
};

const goToTextRecommend = () => {
  router.push("/text-recommend");
};

const goToImageRecognize = () => {
  router.push("/image-recognize");
};

const goToDetail = (id) => {
  router.push(`/detail/${id}`);
};

const searchAgain = (keyword) => {
  router.push({ path: "/text-recommend", query: { keyword } });
};

// ==================== 格式化时间 ====================
const formatTime = (timeStr) => {
  if (!timeStr) return "";
  const date = new Date(timeStr);
  const now = new Date();
  const diff = now - date;

  if (diff < 60000) return "刚刚";
  if (diff < 3600000) return `${Math.floor(diff / 60000)}分钟前`;
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}小时前`;
  if (diff < 604800000) return `${Math.floor(diff / 86400000)}天前`;
  return `${date.getMonth() + 1}月${date.getDate()}日`;
};

onMounted(() => {
  loadAllData();
});
</script>

<style scoped>
.history {
  min-height: 100vh;
  background: #f5f7fa;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  background: white;
  border-bottom: 1px solid #eee;
  position: sticky;
  top: 0;
  z-index: 10;
}

.back-btn {
  font-size: 16px;
  cursor: pointer;
  padding: 8px;
}

.header h2 {
  font-size: 18px;
}

.clear-btn {
  font-size: 14px;
  color: #e91e63;
  cursor: pointer;
  padding: 8px;
}

.container {
  padding: 16px;
}

.tabs {
  display: flex;
  background: white;
  border-radius: 40px;
  margin-bottom: 20px;
  overflow: hidden;
  flex-wrap: wrap;
}

.tab {
  flex: 1;
  text-align: center;
  padding: 12px 8px;
  font-size: 13px;
  color: #666;
  cursor: pointer;
  transition: all 0.3s;
  white-space: nowrap;
}

.tab.active {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.count {
  display: inline-block;
  margin-left: 4px;
  background: rgba(0, 0, 0, 0.1);
  padding: 0 5px;
  border-radius: 10px;
  font-size: 11px;
}

.tab.active .count {
  background: rgba(255, 255, 255, 0.3);
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.history-item {
  display: flex;
  align-items: center;
  background: white;
  border-radius: 16px;
  padding: 12px;
  gap: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.history-item img {
  width: 60px;
  height: 60px;
  border-radius: 12px;
  object-fit: cover;
}

.search-item .search-icon {
  width: 60px;
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  color: white;
}

.image-item {
  cursor: pointer;
}

.item-info {
  flex: 1;
}

.item-info h3 {
  font-size: 16px;
  margin-bottom: 4px;
  color: #333;
}

.rating,
.confidence {
  font-size: 12px;
  color: #ff9800;
  margin-bottom: 4px;
}

.time {
  font-size: 11px;
  color: #999;
}

.delete-btn {
  padding: 8px;
  font-size: 18px;
  color: #ccc;
  cursor: pointer;
}

.search-again {
  font-size: 12px;
  color: #667eea;
  background: #f0f0ff;
  padding: 6px 12px;
  border-radius: 20px;
  cursor: pointer;
  margin-right: 8px;
}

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

.go-btn {
  margin-top: 20px;
  padding: 10px 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 25px;
  font-size: 14px;
  cursor: pointer;
}

.modal {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-content {
  width: 280px;
  background: white;
  border-radius: 20px;
  overflow: hidden;
}

.modal-title {
  text-align: center;
  padding: 20px 20px 0;
  font-size: 18px;
  font-weight: bold;
}

.modal-body {
  text-align: center;
  padding: 16px 20px;
  font-size: 14px;
  color: #666;
}

.modal-buttons {
  display: flex;
  border-top: 1px solid #eee;
}

.cancel-btn,
.confirm-btn {
  flex: 1;
  padding: 14px;
  border: none;
  background: white;
  font-size: 16px;
  cursor: pointer;
}

.cancel-btn {
  color: #999;
  border-right: 1px solid #eee;
}

.confirm-btn {
  color: #e91e63;
}
</style>
