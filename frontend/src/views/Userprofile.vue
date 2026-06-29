<template>
  <div class="user-profile">
    <!-- 顶部导航 -->
    <div class="profile-header">
      <div class="header-back" @click="goBack"><Icon name="back" :size="16" /> 返回</div>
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
      <div class="user-card" :style="{ backgroundImage: userStore.userInfo.bg_image ? `url(${userStore.userInfo.bg_image})` : '' }">
        <div class="user-card-overlay"></div>
        <div class="user-avatar-wrapper">
          <div class="user-avatar" @click="triggerAvatarUpload">
            <img :src="userStore.userInfo.avatar || `https://picsum.photos/seed/${userStore.userInfo.username}/100/100`" alt="头像" />
            <div class="avatar-edit-badge"><Icon name="photo" :size="14" /></div>
          </div>
          <div class="level-badge" :class="'level-' + (userStats.level || userStore.userInfo.level || 1)">Lv.{{ userStats.level || userStore.userInfo.level || 1 }}</div>
        </div>
        <input type="file" ref="avatarInput" accept="image/*" @change="handleAvatarUpload" style="display:none" />
        <div class="user-info-text">
          <h3>{{ userStore.userInfo.nickname || userStore.userInfo.username }}</h3>
          <p class="user-username">@{{ userStore.userInfo.username }}</p>
          <p class="user-bio" v-if="userStore.userInfo.bio">{{ userStore.userInfo.bio }}</p>
          <p class="user-bio placeholder-bio" v-else @click="openEditModal">点击编辑个人简介 <Icon name="arrow_right" :size="14" /></p>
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
          <span class="info-icon"><Icon name="edit" :size="16" /></span>
          <span class="info-label">邮箱</span>
          <span class="info-value">{{ userStore.userInfo.email || '未绑定' }}</span>
        </div>
        <div class="info-item">
          <span class="info-icon"><Icon name="settings" :size="16" /></span>
          <span class="info-label">手机</span>
          <span class="info-value">{{ userStore.userInfo.phone || '未绑定' }}</span>
        </div>
        <div class="info-item">
          <span class="info-icon"><Icon name="user" :size="16" /></span>
          <span class="info-label">性别</span>
          <span class="info-value">{{ genderText || '未设置' }}</span>
        </div>
        <div class="info-item">
          <span class="info-icon"><Icon name="calendar" :size="16" /></span>
          <span class="info-label">注册时间</span>
          <span class="info-value">{{ userStore.userInfo.joinDate || '2024-01-01' }}</span>
        </div>
      </div>

      <!-- 功能菜单 -->
      <div class="menu-list">
        <div class="menu-item" @click="openEditModal">
          <span class="menu-icon"><Icon name="edit" :size="18" /></span>
          <span class="menu-title">编辑资料</span>
          <span class="menu-arrow"><Icon name="arrow_right" :size="16" color="#ccc" /></span>
        </div>
        <div class="menu-item" @click="goToHistory">
          <span class="menu-icon"><Icon name="history" :size="18" /></span>
          <span class="menu-title">我的历史记录</span>
          <span class="menu-badge">{{ userStats.history_count }}</span>
          <span class="menu-arrow"><Icon name="arrow_right" :size="16" color="#ccc" /></span>
        </div>
        <div class="menu-item" @click="goToFavorites">
          <span class="menu-icon"><Icon name="heart" :size="18" color="#e91e63" /></span>
          <span class="menu-title">我的收藏</span>
          <span class="menu-badge">{{ userStats.favorites_count }}</span>
          <span class="menu-arrow"><Icon name="arrow_right" :size="16" color="#ccc" /></span>
        </div>
        <div class="menu-item" @click="goToSettings">
          <span class="menu-icon"><Icon name="settings" :size="18" /></span>
          <span class="menu-title">设置</span>
          <span class="menu-arrow"><Icon name="arrow_right" :size="16" color="#ccc" /></span>
        </div>
        <div class="menu-item" @click="handleLogout">
          <span class="menu-icon"><Icon name="logout" :size="18" /></span>
          <span class="menu-title">退出登录</span>
          <span class="menu-arrow"><Icon name="arrow_right" :size="16" color="#ccc" /></span>
        </div>
      </div>
    </div>

    <!-- 编辑资料弹窗 -->
    <div class="modal-overlay" v-if="showEditModal" @click="closeEditModal">
      <div class="modal-container" @click.stop>
        <div class="modal-header">
          <h3>编辑资料</h3>
          <button class="modal-close" @click="closeEditModal"><Icon name="close" :size="18" /></button>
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
              <span class="gender-option" :class="{ active: editForm.gender === '男' }" @click="editForm.gender = '男'"> 男</span>
              <span class="gender-option" :class="{ active: editForm.gender === '女' }" @click="editForm.gender = '女'"> 女</span>
              <span class="gender-option" :class="{ active: editForm.gender === '保密' }" @click="editForm.gender = '保密'"> 保密</span>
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
import { ref, computed, onMounted } from "vue"
import { useRouter } from "vue-router"
import { useUserStore } from "@/stores/user"
import { updateUserInfo as apiUpdateUserInfo, uploadAvatar as apiUploadAvatar, getUserStats as apiGetUserStats } from "@/api/index.js"

const router = useRouter()
const userStore = useUserStore()
const showEditModal = ref(false)
const saving = ref(false)
const uploading = ref(false)
const avatarInput = ref(null)
const userStats = ref({ comments_count: 0, history_count: 0, favorites_count: 0, level: 1 })
const bgPresets = [
  "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
  "linear-gradient(135deg, #f093fb 0%, #f5576c 100%)",
  "linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)",
  "linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)",
  "linear-gradient(135deg, #fa709a 0%, #fee140 100%)",
  "linear-gradient(135deg, #a18cd1 0%, #fbc2eb 100%)",
]
const editForm = ref({ nickname: "", email: "", bio: "", gender: "", phone: "", bg_image: "" })
const genderText = computed(() => {
  const g = userStore.userInfo.gender
  if (g === "男") return "男"
  if (g === "女") return "女"
  return g || ""
})
const openEditModal = () => { showEditModal.value = true; const i = userStore.userInfo || {}; editForm.value = { nickname: i.nickname || "", email: i.email || "", bio: i.bio || "", gender: i.gender || "", phone: i.phone || "", bg_image: i.bg_image || "" } }
const closeEditModal = () => { showEditModal.value = false }
const triggerAvatarUpload = () => { avatarInput.value.click() }
const handleAvatarUpload = async (e) => {
  const file = e.target.files[0]; if (!file) return
  uploading.value = true
  const tempUrl = URL.createObjectURL(file)
  const prev = userStore.userInfo.avatar
  userStore.userInfo.avatar = tempUrl
  try {
    const res = await apiUploadAvatar(file, userStore.userInfo.id)
    if (res.success && res.data?.avatar) { userStore.userInfo.avatar = res.data.avatar; userStore.updateUserInfo({ ...userStore.userInfo }) } else { userStore.userInfo.avatar = prev }
  } catch { userStore.userInfo.avatar = prev } finally { uploading.value = false; e.target.value = ""; if (tempUrl) URL.revokeObjectURL(tempUrl) }
}
const saveUserInfo = async () => {
  saving.value = true
  try {
    const res = await apiUpdateUserInfo({ ...userStore.userInfo, ...editForm.value })
    if (res.success) { userStore.updateUserInfo({ ...userStore.userInfo, ...editForm.value }); alert("保存成功"); closeEditModal() } else { alert(res.message || "保存失败") }
  } catch { alert("保存失败") } finally { saving.value = false }
}
const loadStats = async () => {
  if (!userStore.userInfo?.id) return
  try { const res = await apiGetUserStats(userStore.userInfo.id); if (res.success && res.data) userStats.value = res.data } catch {}
}
onMounted(loadStats)
const goBack = () => router.back()
const goToHistory = () => router.push("/history")
const goToFavorites = () => router.push("/history?tab=collect")
const goToSettings = () => router.push("/settings")
const goToLogin = () => router.push("/login")
const handleLogout = () => { if (confirm("确定要退出登录吗？")) { userStore.logout(); router.push("/") } }
</script>

<style scoped>
.user-profile { min-height: 100vh; background: #f5f7fa; padding-bottom: 40px; }

/* 头部导航 */
.profile-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 16px 20px; background: white; border-bottom: 1px solid #eee;
  position: sticky; top: 0; z-index: 10;
}
.header-back { font-size: 16px; cursor: pointer; padding: 8px 0; color: #666; display: flex; align-items: center; gap: 4px; }
.profile-header h2 { font-size: 18px; color: #333; }
.header-placeholder { width: 50px; }

/* 未登录 */
.not-logged-in { text-align: center; padding: 80px 20px; background: white; margin: 20px; border-radius: 24px; }
.not-logged-in p { color: #666; margin: 8px 0; }
.login-btn { margin-top: 20px; padding: 12px 40px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border: none; border-radius: 30px; font-size: 16px; font-weight: bold; cursor: pointer; }

.profile-content { padding: 20px; }

/* 用户卡片 */
.user-card { position: relative; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); background-size: cover; border-radius: 24px; padding: 32px 20px 24px; text-align: center; color: white; margin-bottom: 20px; overflow: hidden; }
.user-card-overlay { position: absolute; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,.3); z-index: 0; }
.user-avatar-wrapper { position: relative; z-index: 1; display: inline-block; margin-bottom: 12px; }
.user-avatar { position: relative; display: inline-block; cursor: pointer; }
.user-avatar img { width: 80px; height: 80px; border-radius: 50%; object-fit: cover; border: 3px solid rgba(255,255,255,.5); }
.avatar-edit-badge { position: absolute; bottom: 0; right: -4px; background: rgba(255,255,255,.95); width: 28px; height: 28px; border-radius: 50%; display: flex; align-items: center; justify-content: center; box-shadow: 0 2px 6px rgba(0,0,0,.2); }
.level-badge { position: absolute; top: -4px; right: -8px; min-width: 22px; height: 22px; border-radius: 11px; font-size: 11px; font-weight: bold; display: flex; align-items: center; justify-content: center; padding: 0 6px; color: white; }
.level-badge.level-1 { background: #9e9e9e; }
.level-badge.level-2 { background: #4caf50; }
.user-info-text { position: relative; z-index: 1; }
.user-info-text h3 { font-size: 20px; margin-bottom: 4px; }
.user-username { font-size: 13px; opacity: .8; margin-bottom: 8px; }
.user-bio { font-size: 13px; opacity: .9; line-height: 1.5; max-width: 280px; margin: 0 auto; }
.placeholder-bio { opacity: .6; cursor: pointer; font-style: italic; }

/* 统计 */
.stats-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 20px; }
.stat-card { background: white; border-radius: 16px; padding: 16px; text-align: center; box-shadow: 0 2px 8px rgba(0,0,0,.05); cursor: pointer; }
.stat-value { font-size: 28px; font-weight: bold; color: #333; margin-bottom: 4px; }
.stat-label { font-size: 12px; color: #999; }

/* 信息卡片 */
.info-card { background: white; border-radius: 16px; padding: 16px; margin-bottom: 20px; box-shadow: 0 2px 8px rgba(0,0,0,.05); }
.info-title { font-size: 15px; font-weight: bold; color: #333; padding-bottom: 12px; border-bottom: 1px solid #eee; margin-bottom: 12px; }
.info-item { display: flex; align-items: center; padding: 12px 0; border-bottom: 1px solid #f0f0f0; }
.info-item:last-child { border-bottom: none; }
.info-icon { width: 32px; font-size: 16px; text-align: center; }
.info-label { width: 70px; font-size: 13px; color: #999; }
.info-value { flex: 1; font-size: 14px; color: #333; }

/* 弹窗 */
.modal-overlay { position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,.5); display: flex; align-items: center; justify-content: center; z-index: 1000; }
.modal-container { width: 90%; max-width: 400px; max-height: 85vh; background: white; border-radius: 20px; overflow-y: auto; }
.modal-header { display: flex; justify-content: space-between; align-items: center; padding: 16px 20px; border-bottom: 1px solid #eee; position: sticky; top: 0; background: white; }
.modal-header h3 { font-size: 18px; color: #333; }
.modal-close { background: none; border: none; cursor: pointer; color: #999; padding: 4px; }
.modal-body { padding: 20px; }
.modal-body .form-group { margin-bottom: 18px; }
.modal-body .form-group label { display: block; font-size: 14px; color: #666; margin-bottom: 6px; font-weight: bold; }
.modal-body .form-group input,
.modal-body .form-group textarea { width: 100%; padding: 10px 12px; border: 1px solid #ddd; border-radius: 12px; font-size: 14px; outline: none; box-sizing: border-box; }
.modal-body .form-group input:focus,
.modal-body .form-group textarea:focus { border-color: #667eea; }
.modal-body .form-group textarea { resize: vertical; min-height: 60px; }
.char-count { display: block; text-align: right; font-size: 11px; color: #999; margin-top: 4px; }
.gender-select { display: flex; gap: 10px; }
.gender-option { flex: 1; text-align: center; padding: 10px; border: 2px solid #eee; border-radius: 12px; cursor: pointer; font-size: 14px; }
.gender-option.active { border-color: #667eea; background: #f0f0ff; color: #667eea; font-weight: bold; }
.bg-presets { display: flex; gap: 10px; flex-wrap: wrap; }
.bg-option { width: 48px; height: 48px; border-radius: 12px; cursor: pointer; border: 3px solid transparent; }
.bg-option.active { border-color: #667eea; transform: scale(1.1); }
.modal-footer { display: flex; border-top: 1px solid #eee; position: sticky; bottom: 0; background: white; }
.modal-footer button { flex: 1; padding: 14px; border: none; background: white; font-size: 15px; cursor: pointer; }
.btn-cancel { color: #999; border-right: 1px solid #eee; }
.btn-confirm { color: #667eea; font-weight: bold; }
.btn-confirm:disabled { opacity: .6; cursor: not-allowed; }

/* 菜单 */
.menu-list { background: white; border-radius: 16px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,.05); }
.menu-item { display: flex; align-items: center; padding: 16px; border-bottom: 1px solid #f0f0f0; cursor: pointer; }
.menu-item:last-child { border-bottom: none; }
.menu-item:hover { background: #f8f9fa; }
.menu-icon { margin-right: 12px; width: 24px; text-align: center; }
.menu-title { flex: 1; font-size: 15px; color: #333; }
.menu-badge { background: #667eea; color: white; font-size: 11px; padding: 2px 8px; border-radius: 10px; margin-right: 8px; min-width: 20px; text-align: center; }
.menu-arrow { color: #ccc; }
</style>