<template>
  <div class="settings-page">
    <Header title="设置" :showBack="true" />

    <div class="container">
      <div class="section">
        <div class="section-title">关于</div>
        <div class="about-card">
          <div class="app-name">旅游景点智能推荐系统</div>
          <div class="version">版本 1.0.0</div>
          <div class="desc">基于图像识别与自然语言处理的旅游景点智能推荐系统，帮助您发现身边的美好风景。</div>
        </div>
      </div>

      <div class="section">
        <div class="section-title danger-zone">危险操作</div>
        <div class="danger-card">
          <div class="danger-info">
            <div class="danger-title">注销账号</div>
            <div class="danger-desc">注销后将无法恢复，所有数据将被清除</div>
          </div>
          <button class="danger-btn" @click="showConfirm = true">注销账号</button>
        </div>
      </div>
    </div>

    <!-- 确认弹窗 -->
    <div class="modal-overlay" v-if="showConfirm" @click="showConfirm = false">
      <div class="modal-container" @click.stop>
        <div class="modal-header">
          <h3>确认注销</h3>
          <button class="modal-close" @click="showConfirm = false"><Icon name="close" :size="18" /></button>
        </div>
        <div class="modal-body">
          <div class="warning-icon"><Icon name="warning" :size="48" color="#e74c3c" /></div>
          <p class="warning-text">确定要注销账号吗？</p>
          <p class="warning-desc">此操作不可逆，账号注销后所有数据将被清除。建议您先退出登录，确认不再使用后再注销。</p>
        </div>
        <div class="modal-footer">
          <button class="btn-cancel" @click="showConfirm = false">取消</button>
          <button class="btn-danger" @click="handleDelete" :disabled="deleting">
            {{ deleting ? '注销中...' : '确认注销' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue"
import { useRouter } from "vue-router"
import { useUserStore } from "@/stores/user"
import { deleteAccount } from "@/api/index.js"
import Header from "@/components/Header.vue"

const router = useRouter()
const userStore = useUserStore()
const showConfirm = ref(false)
const deleting = ref(false)

const handleDelete = async () => {
  deleting.value = true
  try {
    const res = await deleteAccount(userStore.userInfo.id)
    if (res.success) {
      alert("账号已注销")
      userStore.logout()
      router.push("/")
    } else {
      alert(res.message || "注销失败")
    }
  } catch {
    alert("注销失败，请重试")
  } finally {
    deleting.value = false
    showConfirm.value = false
  }
}
</script>

<style scoped>
.settings-page { min-height: 100vh; background: #f5f7fa; }
.container { padding: 20px; }
.section { margin-bottom: 24px; }
.section-title { font-size: 14px; color: #999; margin-bottom: 10px; padding-left: 4px; font-weight: bold; }
.section-title.danger-zone { color: #e74c3c; }

.about-card { background: white; border-radius: 16px; padding: 20px; box-shadow: 0 2px 8px rgba(0,0,0,.05); }
.app-name { font-size: 18px; font-weight: bold; color: #333; margin-bottom: 6px; }
.version { font-size: 13px; color: #999; margin-bottom: 10px; }
.desc { font-size: 13px; color: #666; line-height: 1.6; }

.danger-card { background: white; border-radius: 16px; padding: 16px; box-shadow: 0 2px 8px rgba(0,0,0,.05); display: flex; align-items: center; gap: 12px; }
.danger-info { flex: 1; }
.danger-title { font-size: 15px; font-weight: bold; color: #333; margin-bottom: 4px; }
.danger-desc { font-size: 12px; color: #999; }
.danger-btn {
  padding: 8px 16px; border: 1px solid #e74c3c; border-radius: 8px;
  background: white; color: #e74c3c; font-size: 13px; cursor: pointer; white-space: nowrap;
}
.danger-btn:hover { background: #fff5f5; }

.modal-overlay { position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,.5); display: flex; align-items: center; justify-content: center; z-index: 1000; }
.modal-container { width: 90%; max-width: 360px; background: white; border-radius: 20px; overflow: hidden; }
.modal-header { display: flex; justify-content: space-between; align-items: center; padding: 16px 20px; border-bottom: 1px solid #eee; }
.modal-header h3 { font-size: 18px; color: #333; }
.modal-close { background: none; border: none; cursor: pointer; color: #999; padding: 4px; }
.modal-body { padding: 24px 20px; text-align: center; }
.warning-icon { margin-bottom: 12px; }
.warning-text { font-size: 16px; font-weight: bold; color: #333; margin-bottom: 8px; }
.warning-desc { font-size: 13px; color: #666; line-height: 1.5; }
.modal-footer { display: flex; border-top: 1px solid #eee; }
.modal-footer button { flex: 1; padding: 14px; border: none; background: white; font-size: 15px; cursor: pointer; }
.btn-cancel { color: #999; border-right: 1px solid #eee; }
.btn-danger { color: #e74c3c; font-weight: bold; }
.btn-danger:disabled { opacity: .6; }
</style>