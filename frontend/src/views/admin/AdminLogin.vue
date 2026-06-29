<template>
  <div class="admin-login">
    <div class="login-card">
      <div class="login-header">
        <div class="icon">&#x2699;</div>
        <h1>后台管理系统</h1>
        <p>景点推荐系统管理平台</p>
      </div>
      <form @submit.prevent="handleLogin">
        <div class="field">
          <label>管理员账号</label>
          <input v-model="form.username" placeholder="请输入管理员账号" required />
        </div>
        <div class="field">
          <label>密码</label>
          <input type="password" v-model="form.password" placeholder="请输入密码" required />
        </div>
        <p v-if="error" class="error">{{ error }}</p>
        <button type="submit" :disabled="loading">{{ loading ? '验证中...' : '登 录' }}</button>
      </form>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from "vue"
import { useRouter } from "vue-router"
import { useAdminStore } from "@/stores/admin"

const router = useRouter()
const adminStore = useAdminStore()
const form = reactive({ username: "", password: "" })
const loading = ref(false)
const error = ref("")

const handleLogin = async () => {
  if (!form.username || !form.password) { error.value = "请填写完整"; return }
  loading.value = true; error.value = ""
  try {
    const res = await fetch("/api/v1/admin/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(form)
    })
    const data = await res.json()
    if (data.code === 200 && data.data) {
      adminStore.login(data.data.user, data.data.token)
      router.push("/admin/dashboard")
    } else {
      error.value = data.message || "登录失败"
    }
  } catch (e) {
    error.value = "网络错误"
  } finally { loading.value = false }
}
</script>

<style scoped>
.admin-login {
  min-height: 100vh; display: flex; align-items: center; justify-content: center;
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
}
.login-card {
  width: 400px; padding: 40px; background: rgba(255,255,255,.95); border-radius: 16px;
  box-shadow: 0 20px 60px rgba(0,0,0,.3);
}
.login-header { text-align: center; margin-bottom: 32px; }
.login-header .icon { font-size: 48px; margin-bottom: 8px; }
.login-header h1 { font-size: 22px; color: #1a1a2e; margin: 0 0 4px; }
.login-header p { font-size: 14px; color: #888; margin: 0; }
.field { margin-bottom: 18px; }
.field label { display: block; font-size: 13px; color: #555; margin-bottom: 6px; }
.field input {
  width: 100%; padding: 11px 14px; border: 1px solid #ddd; border-radius: 8px;
  font-size: 14px; outline: none; box-sizing: border-box;
}
.field input:focus { border-color: #0f3460; box-shadow: 0 0 0 3px rgba(15,52,96,.1); }
.error { color: #e74c3c; font-size: 13px; margin: 0 0 12px; }
button {
  width: 100%; padding: 12px; background: #0f3460; color: #fff; border: none;
  border-radius: 8px; font-size: 15px; font-weight: bold; cursor: pointer;
}
button:hover { background: #1a1a2e; }
button:disabled { opacity: .6; }
</style>
