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
          <Icon name="history" :size="16" /> 浏览记录
          <span class="count" v-if="viewHistory.length">{{
            viewHistory.length
          }}</span>
        </div>
        <div
          class="tab"
          :class="{ active: activeTab === 'search' }"
          @click="switchTab('search')"
        >
          <Icon name="search" :size="16" /> 搜索记录
          <span class="count" v-if="searchHistory.length">{{
            searchHistory.length
          }}</span>
        </div>
        <div
          class="tab"
          :class="{ active: activeTab === 'image' }"
          @click="switchTab('image')"
        >
          <Icon name="camera" :size="16" /> 图片识别记录
          <span class="count" v-if="imageHistory.length">{{
            imageHistory.length
          }}</span>
        </div>
        <div
          class="tab"
          :class="{ active: activeTab === 'collect' }"
          @click="switchTab('collect')"
        >
          <Icon name="heart" :size="16" color="#e91e63" /> 我的收藏
          <span class="count" v-if="collectHistory.length">{{
            collectHistory.length
          }}</span>
        </div>
      </div>

      <!-- ==================== 未登录提示 ==================== -->
      <div class="not-logged-in" v-if="!isLoggedIn">
        <div class="empty-icon"><Icon name="lock" :size="36" /></div>
        <p>请先登录查看历史记录</p>
        <button class="login-btn" @click="goToLogin">去登录</button>
      </div>

      <!-- ==================== 浏览记录 ==================== -->
      <div class="history-list" v-else-if="activeTab === 'view'">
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
              <div class="rating"><Icon name="star" :size="14" color="#ff9800" /> {{ item.rating }}</div>
              <div class="time">{{ formatTime(item.viewedAt) }}</div>
            </div>
            <div
              class="delete-btn"
              @click.stop="deleteViewItem(index, item.id)"
            >
              🗑️
            </div>
          </div>
        </div>
        <div class="empty-state" v-else>
          <div class="empty-icon"><Icon name="history" :size="36" /></div>
          <p>暂无浏览记录</p>
          <button class="go-btn" @click="goToHome">去首页逛逛</button>
        </div>
      </div>

      <!-- ==================== 搜索记录 ==================== -->
      <div class="history-list" v-else-if="activeTab === 'search'">
        <div v-if="searchHistory.length > 0">
          <div
            class="history-item search-item"
            v-for="(item, index) in searchHistory"
            :key="index"
          >
            <div class="search-icon"><Icon name="search" :size="28" /></div>
            <div class="item-info">
              <h3>{{ item.keyword }}</h3>
              <div class="time">{{ formatTime(item.searchedAt) }}</div>
            </div>
            <div class="search-again" @click.stop="searchAgain(item.keyword)">
              重新搜索
            </div>
            <div
              class="delete-btn"
              @click.stop="deleteSearchItem(index, item.keyword)"
            >
              🗑️
            </div>
          </div>
        </div>
        <div class="empty-state" v-else>
          <div class="empty-icon"><Icon name="search" :size="36" /></div>
          <p>暂无搜索记录</p>
          <button class="go-btn" @click="goToTextRecommend">去搜索</button>
        </div>
      </div>

      <!-- ==================== 图片识别记录 ==================== -->
      <div class="history-list" v-else-if="activeTab === 'image'">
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
            <div
              class="delete-btn"
              @click.stop="deleteImageItem(index, item.id)"
            >
              🗑️
            </div>
          </div>
        </div>
        <div class="empty-state" v-else>
          <div class="empty-icon"><Icon name="camera" :size="36" /></div>
          <p>暂无图片识别记录</p>
          <button class="go-btn" @click="goToImageRecognize">去拍照识景</button>
        </div>
      </div>

      <!-- ==================== 我的收藏 ==================== -->
      <div class="history-list" v-else-if="activeTab === 'collect'">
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
              <div class="rating"><Icon name="star" :size="14" color="#ff9800" /> {{ item.rating }}</div>
              <div class="time">{{ formatTime(item.collectedAt) }}</div>
            </div>
            <div class="delete-btn" @click.stop="deleteCollectItem(item.id)">
              🗑️
            </div>
          </div>
        </div>
        <div class="empty-state" v-else>
          <div class="empty-icon"><Icon name="heart" :size="36" color="#e91e63" /></div>
          <p>暂无收藏</p>
          <p class="hint">在景点详情页点击<Icon name="heart" :size="12" color="#e91e63" />收藏你喜欢的景点</p>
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
import { useUserStore } from "@/stores/user";
import {
  getViewHistory,
  getSearchHistory,
  getImageHistory,
  getFavorites,
  removeFavorite,
} from "@/api/index.js";

// ==================== 接口配置（从 api/index.js 同步） ====================
// 注意：USE_MOCK 的值需要与 api/index.js 中的保持一致
// 当前 api/index.js 中 USE_MOCK = true，如需调用真实接口请改为 false
const USE_MOCK = true; // 此变量仅用于判断，实际调用由 api 函数内部处理

const router = useRouter();
const userStore = useUserStore();
const activeTab = ref("view");
const showModal = ref(false);

// 登录状态
const isLoggedIn = computed(() => userStore.isLoggedIn);

// ==================== 数据 ====================
const viewHistory = ref([]); // 浏览记录
const searchHistory = ref([]); // 搜索记录
const imageHistory = ref([]); // 图片识别记录
const collectHistory = ref([]); // 收藏记录

// 是否有数据
const hasAnyData = computed(() => {
  if (!isLoggedIn.value) return false;
  if (activeTab.value === "view") return viewHistory.value.length > 0;
  if (activeTab.value === "search") return searchHistory.value.length > 0;
  if (activeTab.value === "image") return imageHistory.value.length > 0;
  return collectHistory.value.length > 0;
});

// ==================== 登录检查方法 ====================
const checkLogin = (actionName = "执行此操作") => {
  if (!userStore.isLoggedIn) {
    alert(`请先登录后再${actionName}`);
    router.push("/login");
    return false;
  }
  return true;
};

// ==================== 加载数据（根据 USE_MOCK 切换） ====================
const loadViewHistory = async () => {
  if (USE_MOCK) {
    // Mock 模式：从 localStorage 读取
    const data = localStorage.getItem("viewHistory");
    viewHistory.value = data ? JSON.parse(data) : [];
  } else {
    // 真实接口模式：调用后端 API
    try {
      const res = await getViewHistory();
      if (res.success && res.data) {
        viewHistory.value = res.data;
      } else {
        viewHistory.value = [];
      }
    } catch (error) {
      console.error("加载浏览历史失败:", error);
      viewHistory.value = [];
    }
  }
};

const loadSearchHistory = async () => {
  if (USE_MOCK) {
    // Mock 模式：从 localStorage 读取
    const data = localStorage.getItem("searchHistory");
    searchHistory.value = data ? JSON.parse(data) : [];
  } else {
    // 真实接口模式：调用后端 API
    try {
      const res = await getSearchHistory();
      if (res.success && res.data) {
        searchHistory.value = res.data;
      } else {
        searchHistory.value = [];
      }
    } catch (error) {
      console.error("加载搜索历史失败:", error);
      searchHistory.value = [];
    }
  }
};

const loadImageHistory = async () => {
  if (USE_MOCK) {
    // Mock 模式：从 localStorage 读取
    const data = localStorage.getItem("imageHistory");
    imageHistory.value = data ? JSON.parse(data) : [];
  } else {
    // 真实接口模式：调用后端 API
    try {
      const res = await getImageHistory();
      if (res.success && res.data) {
        imageHistory.value = res.data;
      } else {
        imageHistory.value = [];
      }
    } catch (error) {
      console.error("加载图片识别历史失败:", error);
      imageHistory.value = [];
    }
  }
};

const loadCollectHistory = async () => {
  if (USE_MOCK) {
    // Mock 模式：从 localStorage 读取
    const data = localStorage.getItem("collectedSpots");
    collectHistory.value = data ? JSON.parse(data) : [];
  } else {
    // 真实接口模式：调用后端 API
    try {
      const res = await getFavorites();
      if (res.success && res.data) {
        collectHistory.value = res.data;
      } else {
        collectHistory.value = [];
      }
    } catch (error) {
      console.error("加载收藏列表失败:", error);
      collectHistory.value = [];
    }
  }
};

const loadAllData = async () => {
  // 未登录时不加载数据
  if (!isLoggedIn.value) {
    viewHistory.value = [];
    searchHistory.value = [];
    imageHistory.value = [];
    collectHistory.value = [];
    return;
  }

  // 并行加载所有数据
  await Promise.all([
    loadViewHistory(),
    loadSearchHistory(),
    loadImageHistory(),
    loadCollectHistory(),
  ]);
};

// ==================== 删除单项 ====================
const deleteViewItem = async (index, itemId) => {
  if (!checkLogin("删除记录")) return;

  if (USE_MOCK) {
    // Mock 模式：从 localStorage 删除
    viewHistory.value.splice(index, 1);
    localStorage.setItem("viewHistory", JSON.stringify(viewHistory.value));
  } else {
    // 真实接口模式：调用后端 API（需要后端提供删除浏览记录接口）
    try {
      // TODO: 调用删除浏览记录接口
      // const res = await deleteViewHistoryItem(itemId);
      // if (res.success) {
      //   viewHistory.value.splice(index, 1);
      // }
      // 暂时只在前端移除
      viewHistory.value.splice(index, 1);
    } catch (error) {
      console.error("删除浏览记录失败:", error);
      alert("删除失败，请重试");
    }
  }
};

const deleteSearchItem = async (index, keyword) => {
  if (!checkLogin("删除记录")) return;

  if (USE_MOCK) {
    // Mock 模式：从 localStorage 删除
    searchHistory.value.splice(index, 1);
    localStorage.setItem("searchHistory", JSON.stringify(searchHistory.value));
  } else {
    // 真实接口模式：调用后端 API（需要后端提供删除搜索记录接口）
    try {
      // TODO: 调用删除搜索记录接口
      searchHistory.value.splice(index, 1);
    } catch (error) {
      console.error("删除搜索记录失败:", error);
      alert("删除失败，请重试");
    }
  }
};

const deleteImageItem = async (index, itemId) => {
  if (!checkLogin("删除记录")) return;

  if (USE_MOCK) {
    // Mock 模式：从 localStorage 删除
    imageHistory.value.splice(index, 1);
    localStorage.setItem("imageHistory", JSON.stringify(imageHistory.value));
  } else {
    // 真实接口模式：调用后端 API（需要后端提供删除识别记录接口）
    try {
      // TODO: 调用删除识别记录接口
      imageHistory.value.splice(index, 1);
    } catch (error) {
      console.error("删除识别记录失败:", error);
      alert("删除失败，请重试");
    }
  }
};

const deleteCollectItem = async (id) => {
  if (!checkLogin("删除收藏")) return;

  if (USE_MOCK) {
    // Mock 模式：从 localStorage 删除
    collectHistory.value = collectHistory.value.filter(
      (item) => item.id !== id,
    );
    localStorage.setItem(
      "collectedSpots",
      JSON.stringify(collectHistory.value),
    );
  } else {
    // 真实接口模式：调用后端 API
    try {
      const res = await removeFavorite(id);
      if (res.success) {
        collectHistory.value = collectHistory.value.filter(
          (item) => item.id !== id,
        );
        alert("取消收藏成功");
      } else {
        alert(res.message || "取消收藏失败");
      }
    } catch (error) {
      console.error("取消收藏失败:", error);
      alert("操作失败，请重试");
    }
  }
};

// ==================== 清空功能 ====================
const getClearMessage = () => {
  if (activeTab.value === "view") return "确定要清空所有浏览记录吗？";
  if (activeTab.value === "search") return "确定要清空所有搜索记录吗？";
  if (activeTab.value === "image") return "确定要清空所有图片识别记录吗？";
  return "确定要清空所有收藏吗？";
};

const showClearConfirm = () => {
  if (!checkLogin("清空")) return;
  showModal.value = true;
};

const confirmClear = async () => {
  if (!checkLogin("清空")) {
    showModal.value = false;
    return;
  }

  if (USE_MOCK) {
    // Mock 模式：从 localStorage 清空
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
  } else {
    // 真实接口模式：调用后端 API（需要后端提供批量删除接口）
    try {
      if (activeTab.value === "collect") {
        // 收藏需要逐个删除
        for (const item of collectHistory.value) {
          await removeFavorite(item.id);
        }
        collectHistory.value = [];
      } else {
        // TODO: 调用清空历史记录接口
        // const res = await clearHistory(activeTab.value);
        // if (res.success) {
        //   if (activeTab.value === "view") viewHistory.value = [];
        //   else if (activeTab.value === "search") searchHistory.value = [];
        //   else if (activeTab.value === "image") imageHistory.value = [];
        // }
      }
      alert("清空成功");
    } catch (error) {
      console.error("清空失败:", error);
      alert("清空失败，请重试");
    }
  }
  showModal.value = false;
};

// ==================== 跳转功能 ====================
const switchTab = async (tab) => {
  activeTab.value = tab;
  await loadAllData();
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

const goToLogin = () => {
  router.push("/login");
};

const goToDetail = (id) => {
  router.push(`/detail/${id}`);
};

const searchAgain = (keyword) => {
  if (!checkLogin("搜索")) return;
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

/* 未登录提示 */
.not-logged-in {
  text-align: center;
  padding: 80px 20px;
  background: white;
  border-radius: 20px;
}

.not-logged-in .empty-icon {
  font-size: 64px;
  margin-bottom: 16px;
}

.not-logged-in p {
  color: #666;
  margin: 8px 0;
}

.login-btn {
  margin-top: 20px;
  padding: 12px 30px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 25px;
  font-size: 14px;
  cursor: pointer;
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
