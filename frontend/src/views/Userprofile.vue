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
      <!-- 用户卡片（带背景） -->
      <div class="user-card" :style="{ backgroundImage: userStore.userInfo.bg_image ? `url(${userStore.userInfo.bg_image})` : '' }">
        <div class="user-card-overlay"></div>
        <div class="user-avatar-wrapper">
          <div class="user-avatar" @click="triggerAvatarUpload">
            <img :src="userStore.userInfo.avatar || `https://picsum.photos/seed/${userStore.userInfo.username}/100/100`" alt="头像" />
            <div class="avatar-edit-badge">
              <span>📷</span>
            </div>
          </div>
          <div class="level-badge" :class="'level-' + (userStats.level || userStore.userInfo.level || 1)">
            Lv.{{ userStats.level || userStore.userInfo.level || 1 }}
          </div>
        </div>
        <input type="file" ref="avatarInput" accept="image/*" @change="handleAvatarUpload" style="display:none" />
        <div class="user-info-text">
          <h3>{{ userStore.userInfo.nickname || userStore.userInfo.username }}</h3>
          <p class="user-username">@{{ userStore.userInfo.username }}</p>
          <p class="user-bio" v-if="userStore.userInfo.bio">{{ userStore.userInfo.bio }}</p>
          <p class="user-bio placeholder-bio" v-else @click="openEditModal">点击编辑个人简介 →</p>
        </div>
      </div>

      <!-- 统计卡片 -->
      <div class="stats-grid">
        <div class="stat-card" @click="goToFavorites">
          <div class="stat-value">{{ userStats.favorites_count }}</div>
          <div class="stat-label"><Icon name="heart" :size="14" color="#e91e63" /> 收藏</div>
        </div>
        <div class="stat-card" @click="goToHistory">
          <div class="stat-value">{{ userStats.history_count }}</div>
          <div class="stat-label"><Icon name="history" :size="14" /> 浏览</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">{{ userStats.comments_count }}</div>
          <div class="stat-label"><Icon name="comment" :size="14" /> 评论</div>
        </div>
      </div>

      <!-- 信息卡片 -->
      <div class="info-card">
        <div class="info-title"><Icon name="user" :size="18" /> 基本信息</div>
        <div class="info-item">
          <span class="info-icon"><Icon name="user" :size="16" /></span>
          <span class="info-label">用户名</span>
          <span class="info-value">{{ userStore.userInfo.username }}</span>
        </div>
        <div class="info-item">
          <span class="info-icon">📧</span>
          <span class="info-label">邮箱</span>
          <span class="info-value">{{ userStore.userInfo.email || '未绑定' }}</span>
        </div>
        <div class="info-item">
          <span class="info-icon">📱</span>
          <span class="info-label">手机</span>
          <span class="info-value">{{ userStore.userInfo.phone || '未绑定' }}</span>
        </div>
        <div class="info-item">
          <span class="info-icon">⚧</span>
          <span class="info-label">性别</span>
          <span class="info-value">{{ genderText || '未设置' }}</span>
        </div>
        <div class="info-item">
          <span class="info-icon">📅</span>
          <span class="info-label">注册时间</span>
          <span class="info-value">{{ userStore.userInfo.joinDate || '2024-01-01' }}</span>
        </div>
      </div>

      <!-- 功能菜单 -->
      <div class="menu-list">
        <div class="menu-item" @click="openEditModal">
          <span class="menu-icon">✏️</span>
          <span class="menu-title">编辑资料</span>
          <span class="menu-arrow">→</span>
        </div>
        <div class="menu-item" @click="goToHistory">
          <span class="menu-icon"><Icon name="history" :size="18" /></span>
          <span class="menu-title">我的历史记录</span>
          <span class="menu-badge">{{ userStats.history_count }}</span>
          <span class="menu-arrow">→</span>
        </div>
        <div class="menu-item" @click="goToFavorites">
          <span class="menu-icon"><Icon name="heart" :size="18" color="#e91e63" /></span>
          <span class="menu-title">我的收藏</span>
          <span class="menu-badge">{{ userStats.favorites_count }}</span>
          <span class="menu-arrow">→</span>
        </div>
        <div class="menu-item" @click="goToSettings">
          <span class="menu-icon">⚙️</span>
          <span class="menu-title">设置</span>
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
            <input type="text" v-model="editForm.nickname" placeholder="请输入昵称" />
          </div>
          <div class="form-group">
            <label>个人简介</label>
            <textarea v-model="editForm.bio" rows="3" placeholder="简单介绍一下自己..." maxlength="100"></textarea>
            <span class="char-count">{{ editForm.bio.length }}/100</span>
          </div>
          <div class="form-group">
            <label>邮箱</label>
            <input type="email" v-model="editForm.email" placeholder="请输入邮箱" />
          </div>
          <div class="form-group">
            <label>手机号</label>
            <input type="tel" v-model="editForm.phone" placeholder="请输入手机号" />
          </div>
          <div class="form-group">
            <label>性别</label>
            <div class="gender-select">
              <span class="gender-option" :class="{ active: editForm.gender === '男' }" @click="editForm.gender = '男'">🙋 男</span>
              <span class="gender-option" :class="{ active: editForm.gender === '女' }" @click="editForm.gender = '女'">🙆 女</span>
              <span class="gender-option" :class="{ active: editForm.gender === '保密' }" @click="editForm.gender = '保密'">🤫 保密</span>
            </div>
          </div>
          <div class="form-group">
            <label>个人主页背景</label>
            <div class="bg-presets">
              <span v-for="(bg, idx) in bgPresets" :key="idx" class="bg-option" :class="{ active: editForm.bg_image === bg }"
                :style="{ background: bg }" @click="editForm.bg_image = bg">
              </span>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn-cancel" @click="closeEditModal">取消</button>
          <button class="btn-confirm" @click="saveUserInfo" :disabled="saving">
            {{ saving ? '保存中...' : '保存' }}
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
import { updateUserInfo as apiUpdateUserInfo, uploadAvatar as apiUploadAvatar, getUserStats as apiGetUserStats } from "@/api/index.js";

const router = useRouter();
const userStore = useUserStore();

const showEditModal = ref(false);
const saving = ref(false);
const uploading = ref(false);
const avatarInput = ref(null);

// 统计数据
const userStats = ref({
  comments_count: 0,
  history_count: 0,
  favorites_count: 0,
  level: 1,
});

// 背景预设
const bgPresets = [
  'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
  'linear-gradient(135deg, #f093fb 0%, #f5576c 100%)',
  'linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)',
  'linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)',
  'linear-gradient(135deg, #fa709a 0%, #fee140 100%)',
  'linear-gradient(135deg, #a18cd1 0%, #fbc2eb 100%)',
];

const editForm = ref({
  nickname: "",
  email: "",
  bio: "",
  gender: "",
  phone: "",
  bg_image: "",
});

const genderText = computed(() => {
  const g = userStore.userInfo.gender;
  if (g === '男') return '🙋 男';
  if (g === '女') return '🙆 女';
  if (g === '保密') return '🤫 保密';
  return '';
});

// 打开编辑弹窗
const openEditModal = () => {
  const info = userStore.userInfo || {};
  editForm.value = {
    nickname: info.nickname || "",
    email: info.email || "",
    bio: info.bio || "",
    gender: info.gender || "",
    phone: info.phone || "",
    bg_image: info.bg_image || "",
  };
  showEditModal.value = true;
};

const closeEditModal = () => {
  showEditModal.value = false;
};

// 触发头像上传
const triggerAvatarUpload = () => {
  avatarInput.value.click();
};

// 处理头像上传
const handleAvatarUpload = async (e) => {
  const file = e.target.files[0];
  if (!file) return;

  uploading.value = true;

  // 先做本地预览（使用临时URL，不会污染最终头像）
  const tempUrl = URL.createObjectURL(file);
  const previousAvatar = userStore.userInfo.avatar;
  userStore.userInfo.avatar = tempUrl;

  try {
    const res = await apiUploadAvatar(file, userStore.userInfo.id);
    if (res.success && res.data && res.data.avatar) {
      // 优先使用服务器返回的头像URL（持久化地址）
      userStore.userInfo.avatar = res.data.avatar;
      userStore.updateUserInfo({ ...userStore.userInfo });
      alert('头像上传成功');
    } else {
      // 上传失败，恢复原头像
      userStore.userInfo.avatar = previousAvatar;
    }
  } catch (error) {
    console.error("头像上传失败:", error);
    userStore.userInfo.avatar = previousAvatar;
    alert("头像上传失败，请重试");
  } finally {
    uploading.value = false;
    e.target.value = "";
    // 释放临时URL
    if (tempUrl) URL.revokeObjectURL(tempUrl);
  }
};

// 保存用户信息
const saveUserInfo = async () => {
  const newUserInfo = {
    ...userStore.userInfo,
    id: userStore.userInfo.id,
    user_id: userStore.userInfo.id,
    nickname: editForm.value.nickname || userStore.userInfo.nickname,
    email: editForm.value.email || userStore.userInfo.email,
    bio: editForm.value.bio || "",
    gender: editForm.value.gender || "",
    phone: editForm.value.phone || "",
    bg_image: editForm.value.bg_image || "",
  };

  saving.value = true;
  try {
    const res = await apiUpdateUserInfo(newUserInfo);
    if (res.success) {
      userStore.updateUserInfo({ ...newUserInfo, ...(res.data || {}) });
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

// 加载统计数据
const loadStats = async () => {
  if (!userStore.userInfo || !userStore.userInfo.id) return;
  try {
    const res = await apiGetUserStats(userStore.userInfo.id);
    if (res.success && res.data) {
      userStats.value = res.data;
    }
  } catch (error) {
    console.error("加载统计失败:", error);
  }
};

onMounted(() => {
  loadStats();
});

const goBack = () => router.back();
const goToHistory = () => router.push("/history");
const goToFavorites = () => router.push("/history?tab=collect");
const goToSettings = () => router.push("/settings");
const goToLogin = () => router.push("/login");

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
  position: relative;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  background-size: cover;
  background-position: center;
  border-radius: 24px;
  padding: 32px 20px 24px;
  text-align: center;
  color: white;
  margin-bottom: 20px;
  overflow: hidden;
}

.user-card-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.3);
  z-index: 0;
}

.user-avatar-wrapper {
  position: relative;
  z-index: 1;
  display: inline-block;
  margin-bottom: 12px;
}

.user-avatar {
  position: relative;
  display: inline-block;
  cursor: pointer;
}

.user-avatar img {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  object-fit: cover;
  border: 3px solid rgba(255, 255, 255, 0.5);
  transition: transform 0.3s;
}

.user-avatar:hover img {
  transform: scale(1.05);
}

.avatar-edit-badge {
  position: absolute;
  bottom: 0;
  right: -4px;
  background: rgba(255, 255, 255, 0.95);
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.2);
}

/* 等级徽章 */
.level-badge {
  position: absolute;
  top: -4px;
  right: -8px;
  min-width: 22px;
  height: 22px;
  border-radius: 11px;
  font-size: 11px;
  font-weight: bold;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 6px;
  color: white;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.3);
}

.level-badge.level-1 { background: #9e9e9e; }
.level-badge.level-2 { background: #4caf50; }
.level-badge.level-3 { background: #2196f3; }
.level-badge.level-4 { background: #ff9800; }
.level-badge.level-5 { background: linear-gradient(135deg, #ff6b6b, #feca57); }

.user-info-text {
  position: relative;
  z-index: 1;
}

.user-info-text h3 {
  font-size: 20px;
  margin-bottom: 4px;
}

.user-username {
  font-size: 13px;
  opacity: 0.8;
  margin-bottom: 8px;
}

.user-bio {
  font-size: 13px;
  opacity: 0.9;
  line-height: 1.5;
  max-width: 280px;
  margin: 0 auto;
}

.placeholder-bio {
  opacity: 0.6;
  cursor: pointer;
  font-style: italic;
}

.placeholder-bio:hover {
  opacity: 1;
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
  cursor: pointer;
  transition: transform 0.2s;
}

.stat-card:hover {
  transform: translateY(-2px);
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
  text-align: center;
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
  width: 24px;
  text-align: center;
}

.menu-title {
  flex: 1;
  font-size: 15px;
  color: #333;
}

.menu-badge {
  background: #667eea;
  color: white;
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 10px;
  margin-right: 8px;
  min-width: 20px;
  text-align: center;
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
  max-width: 400px;
  max-height: 85vh;
  background: white;
  border-radius: 20px;
  overflow-y: auto;
  animation: modalFadeIn 0.2s ease;
}

@keyframes modalFadeIn {
  from { opacity: 0; transform: scale(0.95); }
  to { opacity: 1; transform: scale(1); }
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-bottom: 1px solid #eee;
  position: sticky;
  top: 0;
  background: white;
  z-index: 1;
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
  margin-bottom: 18px;
}

.modal-body .form-group label {
  display: block;
  font-size: 14px;
  color: #666;
  margin-bottom: 6px;
  font-weight: bold;
}

.modal-body .form-group input,
.modal-body .form-group textarea {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #ddd;
  border-radius: 12px;
  font-size: 14px;
  outline: none;
  transition: border-color 0.2s;
  box-sizing: border-box;
}

.modal-body .form-group input:focus,
.modal-body .form-group textarea:focus {
  border-color: #667eea;
}

.modal-body .form-group textarea {
  resize: vertical;
  min-height: 60px;
}

.char-count {
  display: block;
  text-align: right;
  font-size: 11px;
  color: #999;
  margin-top: 4px;
}

/* 性别选择 */
.gender-select {
  display: flex;
  gap: 10px;
}

.gender-option {
  flex: 1;
  text-align: center;
  padding: 10px;
  border: 2px solid #eee;
  border-radius: 12px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.2s;
}

.gender-option.active {
  border-color: #667eea;
  background: #f0f0ff;
  color: #667eea;
  font-weight: bold;
}

/* 背景预设 */
.bg-presets {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.bg-option {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  cursor: pointer;
  border: 3px solid transparent;
  transition: all 0.2s;
}

.bg-option.active {
  border-color: #667eea;
  transform: scale(1.1);
}

.modal-footer {
  display: flex;
  border-top: 1px solid #eee;
  position: sticky;
  bottom: 0;
  background: white;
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