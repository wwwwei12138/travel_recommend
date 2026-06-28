<template>
  <div class="user-profile">
    <!-- 顶部导航 -->
    <div class="profile-header">
      <div class="header-back" @click="goBack"><span>←</span> 返回</div>
      <h2>个人中心</h2>
      <div class="header-placeholder"></div>
    </div>

    <!-- 未登录状态 -->
    <div class="not-logged-in" v-if="!userStore.isLoggedIn">
      <div class="empty-avatar"><Icon name="user" :size="48" /></div>
      <p>您还未登录</p>
      <button class="login-btn" @click="goToLogin">去登录</button>
      <p class="hint">登录后可以收藏景点、发表评论、查看历史记录</p>
    </div>

    <!-- 已登录状态 -->
    <div v-else class="profile-content">
      <!-- 用户卡片 -->
      <div class="user-card">
        <div class="user-avatar">
          <img :src="userStore.userInfo.avatar" alt="头像" />
          <div class="avatar-edit" @click="openEditModal">
            <span>✏️</span>
          </div>
        </div>
        <h3>
          {{ userStore.userInfo.nickname || userStore.userInfo.username }}
        </h3>
        <p>@{{ userStore.userInfo.username }}</p>
        <button class="edit-profile-btn" @click="openEditModal">
          编辑资料
        </button>
      </div>

      <!-- 统计卡片 -->
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-value">{{ favoritesCount }}</div>
          <div class="stat-label"><Icon name="heart" :size="14" color="#e91e63" /> 收藏</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">{{ viewHistory.length }}</div>
          <div class="stat-label"><Icon name="history" :size="14" /> 浏览</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">{{ commentsCount }}</div>
          <div class="stat-label"><Icon name="comment" :size="14" /> 评论</div>
        </div>
      </div>

      <!-- 信息卡片 -->
      <div class="info-card">
        <div class="info-title"><Icon name="history" :size="18" /> 基本信息</div>
        <div class="info-item">
          <span class="info-icon"><Icon name="user" :size="16" /></span>
          <span class="info-label">用户名</span>
          <span class="info-value">{{ userStore.userInfo.username }}</span>
        </div>
        <div class="info-item">
          <span class="info-icon">📧</span>
          <span class="info-label">邮箱</span>
          <span class="info-value">{{
            userStore.userInfo.email || "未绑定"
          }}</span>
        </div>
        <div class="info-item">
          <span class="info-icon">📅</span>
          <span class="info-label">注册时间</span>
          <span class="info-value">{{
            userStore.userInfo.joinDate || "2024-01-01"
          }}</span>
        </div>
      </div>

      <!-- 菜单列表 -->
      <div class="menu-list">
        <div class="menu-item" @click="goToHistory">
          <span class="menu-icon"><Icon name="history" :size="18" /></span>
          <span class="menu-title">我的历史记录</span>
          <span class="menu-arrow">→</span>
        </div>
        <div class="menu-item" @click="goToFavorites">
          <span class="menu-icon"><Icon name="heart" :size="18" color="#e91e63" /></span>
          <span class="menu-title">我的收藏</span>
          <span class="menu-arrow">→</span>
        </div>
        <div class="menu-item" @click="handleLogout">
          <span class="menu-icon">🚪</span>
          <span class="menu-title">退出登录</span>
          <span class="menu-arrow">→</span>
        </div>
      </div>
    </div>

    <!-- 编辑资料弹窗 -->
    <div class="modal-overlay" v-if="showEditModal" @click="closeEditModal">
      <div class="modal-container" @click.stop>
        <div class="modal-header">
          <h3>编辑资料</h3>
          <button class="modal-close" @click="closeEditModal">×</button>
        </div>
        <div class="modal-body">
          <div class="form-group">
            <label>昵称</label>
            <input
              type="text"
              v-model="editForm.nickname"
              placeholder="请输入昵称"
            />
          </div>
          <div class="form-group">
            <label>邮箱</label>
            <input
              type="email"
              v-model="editForm.email"
              placeholder="请输入邮箱"
            />
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn-cancel" @click="closeEditModal">取消</button>
          <button class="btn-confirm" @click="saveUserInfo" :disabled="saving">
            {{ saving ? "保存中..." : "保存" }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { useRouter } from "vue-router";
import { useUserStore } from "@/stores/user";
import { updateUserInfo as apiUpdateUserInfo } from "@/api/index.js";

const router = useRouter();
const userStore = useUserStore();

const showEditModal = ref(false);
const saving = ref(false);

const editForm = ref({
  nickname: "",
  email: "",
});

// 统计数据
const favoritesCount = computed(() => {
  const collects = localStorage.getItem("collectedSpots");
  return collects ? JSON.parse(collects).length : 0;
});

const viewHistory = ref([]);
const commentsCount = ref(0);

// 打开编辑弹窗
const openEditModal = () => {
  editForm.value.nickname = userStore.userInfo?.nickname || "";
  editForm.value.email = userStore.userInfo?.email || "";
  showEditModal.value = true;
};

// 关闭编辑弹窗
const closeEditModal = () => {
  showEditModal.value = false;
};

// 保存用户信息
const saveUserInfo = async () => {
  const newUserInfo = {
    ...userStore.userInfo,
    nickname: editForm.value.nickname || userStore.userInfo.nickname,
    email: editForm.value.email || userStore.userInfo.email,
  };

  saving.value = true;

  try {
    // 调用更新接口
    const res = await apiUpdateUserInfo(newUserInfo);

    if (res.success) {
      userStore.updateUserInfo(newUserInfo);
      alert("保存成功");
      closeEditModal();
    } else {
      alert(res.message || "保存失败");
    }
  } catch (error) {
    console.error("保存失败:", error);
    alert("保存失败，请重试");
  } finally {
    saving.value = false;
  }
};

onMounted(() => {
  const history = localStorage.getItem("viewHistory");
  viewHistory.value = history ? JSON.parse(history) : [];
  commentsCount.value = 5;
});

const goBack = () => {
  router.back();
};

const goToHistory = () => {
  router.push("/history");
};

const goToFavorites = () => {
  router.push("/history?tab=collect");
};

const goToLogin = () => {
  router.push("/login");
};

const handleLogout = () => {
  if (confirm("确定要退出登录吗？")) {
    userStore.logout();
    alert("已退出登录");
    router.push("/");
  }
};
</script>

<style scoped>
.user-profile {
  min-height: 100vh;
  background: #f5f7fa;
  padding-bottom: 40px;
}

/* 头部导航 */
.profile-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  background: white;
  border-bottom: 1px solid #eee;
  position: sticky;
  top: 0;
  z-index: 10;
}

.header-back {
  font-size: 16px;
  cursor: pointer;
  padding: 8px 0;
  color: #666;
}

.header-back span {
  font-size: 18px;
  margin-right: 4px;
}

.profile-header h2 {
  font-size: 18px;
  color: #333;
}

.header-placeholder {
  width: 50px;
}

/* 未登录状态 */
.not-logged-in {
  text-align: center;
  padding: 80px 20px;
  background: white;
  margin: 20px;
  border-radius: 24px;
}

.empty-avatar {
  font-size: 80px;
  margin-bottom: 16px;
}

.not-logged-in p {
  color: #666;
  margin: 8px 0;
}

.not-logged-in .hint {
  font-size: 12px;
  color: #999;
  margin-top: 16px;
}

.login-btn {
  margin-top: 20px;
  padding: 12px 40px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 30px;
  font-size: 16px;
  font-weight: bold;
  cursor: pointer;
}

/* 已登录内容 */
.profile-content {
  padding: 20px;
}

/* 用户卡片 */
.user-card {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 24px;
  padding: 32px 20px;
  text-align: center;
  color: white;
  margin-bottom: 20px;
  position: relative;
}

.user-avatar {
  position: relative;
  display: inline-block;
  margin-bottom: 16px;
}

.user-avatar img {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  object-fit: cover;
  border: 3px solid rgba(255, 255, 255, 0.3);
}

.avatar-edit {
  position: absolute;
  bottom: 0;
  right: 0;
  background: rgba(255, 255, 255, 0.9);
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: #667eea;
  font-size: 12px;
}

.user-card h3 {
  font-size: 20px;
  margin-bottom: 4px;
}

.user-card p {
  font-size: 13px;
  opacity: 0.85;
  margin-bottom: 16px;
}

.edit-profile-btn {
  background: rgba(255, 255, 255, 0.2);
  border: 1px solid rgba(255, 255, 255, 0.3);
  color: white;
  padding: 6px 20px;
  border-radius: 20px;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.3s;
}

.edit-profile-btn:hover {
  background: rgba(255, 255, 255, 0.3);
}

/* 统计卡片 */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 20px;
}

.stat-card {
  background: white;
  border-radius: 16px;
  padding: 16px;
  text-align: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #333;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 12px;
  color: #999;
}

/* 信息卡片 */
.info-card {
  background: white;
  border-radius: 16px;
  padding: 16px;
  margin-bottom: 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.info-title {
  font-size: 15px;
  font-weight: bold;
  color: #333;
  padding-bottom: 12px;
  border-bottom: 1px solid #eee;
  margin-bottom: 12px;
}

.info-item {
  display: flex;
  align-items: center;
  padding: 12px 0;
  border-bottom: 1px solid #f0f0f0;
}

.info-item:last-child {
  border-bottom: none;
}

.info-icon {
  width: 32px;
  font-size: 16px;
}

.info-label {
  width: 70px;
  font-size: 13px;
  color: #999;
}

.info-value {
  flex: 1;
  font-size: 14px;
  color: #333;
}

/* 菜单列表 */
.menu-list {
  background: white;
  border-radius: 16px;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.menu-item {
  display: flex;
  align-items: center;
  padding: 16px;
  border-bottom: 1px solid #f0f0f0;
  cursor: pointer;
  transition: background 0.2s;
}

.menu-item:last-child {
  border-bottom: none;
}

.menu-item:hover {
  background: #f8f9fa;
}

.menu-icon {
  font-size: 20px;
  margin-right: 12px;
}

.menu-title {
  flex: 1;
  font-size: 15px;
  color: #333;
}

.menu-arrow {
  color: #ccc;
  font-size: 14px;
}

/* 弹窗 */
.modal-overlay {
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

.modal-container {
  width: 90%;
  max-width: 360px;
  background: white;
  border-radius: 20px;
  overflow: hidden;
  animation: modalFadeIn 0.2s ease;
}

@keyframes modalFadeIn {
  from {
    opacity: 0;
    transform: scale(0.95);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-bottom: 1px solid #eee;
}

.modal-header h3 {
  font-size: 18px;
  color: #333;
}

.modal-close {
  background: none;
  border: none;
  font-size: 24px;
  cursor: pointer;
  color: #999;
}

.modal-body {
  padding: 20px;
}

.modal-body .form-group {
  margin-bottom: 16px;
}

.modal-body .form-group label {
  display: block;
  font-size: 14px;
  color: #666;
  margin-bottom: 6px;
}

.modal-body .form-group input {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #ddd;
  border-radius: 12px;
  font-size: 14px;
  outline: none;
}

.modal-body .form-group input:focus {
  border-color: #667eea;
}

.modal-footer {
  display: flex;
  border-top: 1px solid #eee;
}

.modal-footer button {
  flex: 1;
  padding: 14px;
  border: none;
  background: white;
  font-size: 15px;
  cursor: pointer;
}

.btn-cancel {
  color: #999;
  border-right: 1px solid #eee;
}

.btn-confirm {
  color: #667eea;
  font-weight: bold;
}

.btn-confirm:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
</style>
